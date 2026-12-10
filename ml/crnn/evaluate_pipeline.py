"""Judge the detector alone vs. detector + C-RNN on labelled test clips.

Reports, for both pipelines: IoU (mean IoU of correct boxes), mAP@50, mAP@50:95, precision and
recall (overall and per class), plus how often birds / planes / helicopters get called "drone".

    python ml/crnn/evaluate_pipeline.py --clips ml/data/clips/test \
        --detector ml/checkpoints/detector.pt --crnn ml/checkpoints/crnn_v1/best.pt \
        --out ml/reports/pipeline_eval.json

Clip layout is the same as build_sequences.py (<clip>/images, <clip>/labels in YOLO format).
The C-RNN runs causally, the way it will in production: at each frame it only sees the track's
past crops. Until a track has --min-len frames, the detector's own class is kept.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_sequences import IMG_EXT, load_rgb, read_labels  # noqa: E402
from common import BACKGROUND, CRNN_CLASSES, DETECTOR_CLASSES, kinematics, load_crnn, square_crop  # noqa: E402
from metrics import Frame, distractor_confusions, evaluate  # noqa: E402

CLASSES = list(DETECTOR_CLASSES)


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--clips", type=Path, required=True, help="folder of test clips")
    p.add_argument("--detector", required=True, help="YOLO weights (.pt / .onnx)")
    p.add_argument("--crnn", type=Path, help="C-RNN checkpoint; omit to evaluate the detector only")
    p.add_argument("--names", default=",".join(DETECTOR_CLASSES), help="label-file class names, id order")
    p.add_argument("--conf", type=float, default=0.25, help="operating confidence for P / R / IoU")
    p.add_argument("--det-conf", type=float, default=0.05, help="detector threshold (low, for mAP)")
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--tracker", default="bytetrack.yaml")
    p.add_argument("--min-len", type=int, default=6, help="frames before the C-RNN overrides the detector")
    p.add_argument("--crnn-every", type=int, default=2, help="re-run the C-RNN on a track every n frames")
    p.add_argument("--ema", type=float, default=0.6, help="smoothing of C-RNN probabilities per track")
    p.add_argument("--context", type=float, default=1.5)
    p.add_argument("--device", default="auto")
    p.add_argument("--out", type=Path, help="write the full results as JSON")
    return p.parse_args(argv)


class TrackState:
    def __init__(self):
        self.boxes: list[np.ndarray] = []
        self.crops: list[np.ndarray] = []
        self.probs: np.ndarray | None = None
        self.since = 0


@torch.no_grad()
def crnn_probs(model, device, states: list[TrackState], img_w: int, img_h: int) -> np.ndarray:
    t, size = model.cfg.seq_len, model.cfg.crop_size
    crops = np.zeros((len(states), t, size, size, 3), np.uint8)
    kin = np.zeros((len(states), t, model.cfg.num_kin), np.float32)
    mask = np.zeros((len(states), t), bool)
    for i, st in enumerate(states):
        k = kinematics(np.stack(st.boxes[-(t + 2):]), img_w, img_h)[-t:]  # +2: valid velocity/accel
        n = len(k)
        crops[i, :n] = np.stack(st.crops[-n:])
        kin[i, :n], mask[i, :n] = k, True
    c = torch.from_numpy(crops).to(device).permute(0, 1, 4, 2, 3).float().div_(255)
    logits = model(c, torch.from_numpy(kin).to(device), torch.from_numpy(mask).to(device))
    return logits.float().softmax(-1).cpu().numpy()


def main(argv=None):
    a = parse_args(argv)
    from ultralytics import YOLO

    device = torch.device("cuda" if a.device == "auto" and torch.cuda.is_available()
                          else "cpu" if a.device == "auto" else a.device)
    detector = YOLO(a.detector)
    # Map the detector's own class names onto ours by name, so any detector works.
    det_map = {i: CLASSES.index(n.lower()) for i, n in detector.names.items() if n.lower() in CLASSES}
    if not det_map:
        sys.exit(f"detector classes {detector.names} share no names with {CLASSES}")
    model = load_crnn(a.crnn, device) if a.crnn else None
    names = [n.strip() for n in a.names.split(",")]
    keep = max(model.cfg.seq_len + 2, 32) if model else 0

    clips = sorted(p for p in a.clips.iterdir() if (p / "images").is_dir())
    if not clips:
        sys.exit(f"no clips with images/ under {a.clips}")
    frames_det: list[Frame] = []
    frames_fused: list[Frame] = []

    for ci, clip in enumerate(clips, 1):
        print(f"[{ci}/{len(clips)}] {clip.name}", flush=True)
        tracks: dict[int, TrackState] = {}
        imgs = sorted(p for p in (clip / "images").iterdir() if p.suffix.lower() in IMG_EXT)
        for fi, img_path in enumerate(imgs):
            frame = load_rgb(img_path)
            h, w = frame.shape[:2]
            gt = read_labels(clip / "labels" / f"{img_path.stem}.txt", w, h, names)
            gt = [(CLASSES.index(c), b) for c, b, _ in gt if c in CLASSES]
            gt_boxes = np.array([b for _, b in gt]).reshape(-1, 4)
            gt_cls = np.array([c for c, _ in gt], dtype=int)

            res = detector.track(frame[:, :, ::-1], persist=fi > 0, tracker=a.tracker, conf=a.det_conf,
                                 imgsz=a.imgsz, verbose=False)[0]
            bx = res.boxes
            boxes = bx.xyxy.cpu().numpy() if bx is not None else np.zeros((0, 4))
            scores = bx.conf.cpu().numpy() if bx is not None else np.zeros(0)
            raw_cls = bx.cls.int().cpu().numpy() if bx is not None else np.zeros(0, int)
            ids = bx.id.int().cpu().numpy() if bx is not None and bx.id is not None else None
            ok = np.array([c in det_map for c in raw_cls], dtype=bool)
            boxes, scores, raw_cls = boxes[ok], scores[ok], raw_cls[ok]
            ids = ids[ok] if ids is not None else None
            cls = np.array([det_map[c] for c in raw_cls], dtype=int)
            frames_det.append(Frame(gt_boxes, gt_cls, boxes, cls, scores, {"clip": clip.name, "i": fi}))

            if model is None:
                continue
            f_boxes, f_cls, f_scores = [], [], []
            due: list[tuple[int, TrackState]] = []
            for j in range(len(boxes)):
                if ids is None:  # untracked box: nothing to reason over, keep detector output
                    f_boxes.append(boxes[j]); f_cls.append(cls[j]); f_scores.append(scores[j])
                    continue
                st = tracks.setdefault(int(ids[j]), TrackState())
                st.boxes.append(boxes[j])
                st.crops.append(square_crop(frame, boxes[j], model.cfg.crop_size, a.context))
                st.boxes, st.crops = st.boxes[-keep:], st.crops[-keep:]
                st.since += 1
                if len(st.boxes) >= a.min_len and (st.probs is None or st.since >= a.crnn_every):
                    due.append((j, st))
            if due:
                probs = crnn_probs(model, device, [s for _, s in due], w, h)
                for (_, st), p in zip(due, probs, strict=False):
                    st.probs = p if st.probs is None else a.ema * st.probs + (1 - a.ema) * p
                    st.since = 0
            for j in range(len(boxes)):
                if ids is None:
                    break
                st = tracks[int(ids[j])]
                if st.probs is None:  # young track: trust the detector for now
                    f_boxes.append(boxes[j]); f_cls.append(cls[j]); f_scores.append(scores[j])
                    continue
                k = int(st.probs.argmax())
                if k == BACKGROUND:  # C-RNN rejects the track: drop the box
                    continue
                f_boxes.append(boxes[j])
                f_cls.append(CLASSES.index(CRNN_CLASSES[k]))
                f_scores.append(float(np.sqrt(scores[j] * st.probs[k])))
            frames_fused.append(Frame(gt_boxes, gt_cls, np.array(f_boxes).reshape(-1, 4),
                                      np.array(f_cls, dtype=int), np.array(f_scores, dtype=float)))

    results = {"clips": len(clips), "frames": len(frames_det),
               "detector": evaluate(frames_det, CLASSES, a.conf)}
    results["detector"]["distractors"] = distractor_confusions(frames_det, CLASSES, a.conf)
    if model is not None:
        results["detector_plus_crnn"] = evaluate(frames_fused, CLASSES, a.conf)
        results["detector_plus_crnn"]["distractors"] = distractor_confusions(frames_fused, CLASSES, a.conf)

    report(results)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(results, indent=2))
        print(f"\nwrote {a.out}")


def report(r: dict):
    cols = [k for k in ("detector", "detector_plus_crnn") if k in r]
    conf = r['detector']['conf_threshold']
    print(f"\n{r['clips']} clips, {r['frames']} frames  (P / R / IoU at conf {conf}, IoU 0.5)")
    print(f"{'metric':<34}" + "".join(f"{c:>20}" for c in cols))
    for key, label in (("precision", "precision"), ("recall", "recall"), ("mean_iou", "mean IoU (TP boxes)"),
                       ("map50", "mAP@50"), ("map50_95", "mAP@50:95")):
        print(f"{label:<34}" + "".join(f"{r[c][key]:>20.4f}" for c in cols))
    for name in CLASSES:
        for key in ("precision", "recall", "mean_iou", "ap50_95"):
            vals = [r[c]["per_class"][name][key] for c in cols]
            if all(np.isnan(v) for v in vals):
                continue
            print(f"{name + ' ' + key:<34}" + "".join(f"{v:>20.4f}" for v in vals))
    for name in CLASSES[1:]:
        if name in r[cols[0]]["distractors"]:
            vals = [r[c]["distractors"][name]["rate"] for c in cols]
            print(f"{name + ' called drone':<34}" + "".join(f"{v:>20.4f}" for v in vals))
    vals = [r[c]["distractors"]["frames_without_drone_alarmed"]["rate"] for c in cols]
    print(f"{'drone alarm on drone-free frames':<34}" + "".join(f"{v:>20.4f}" for v in vals))


if __name__ == "__main__":
    main()
