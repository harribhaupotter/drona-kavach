"""Turn labelled clips / videos into fixed-length track windows for the C-RNN.

Input layouts (split folders train/ val/ test/ are optional; without them clips are
split 70/15/15 by clip id, never by frame, so windows of one clip never leak across splits):

  --clips ROOT    ROOT/[split/]<clip_id>/images/*.jpg|png
                  ROOT/[split/]<clip_id>/labels/<same stem>.txt
                  label line: "<class_id> <cx> <cy> <w> <h> [track_id]"  (YOLO, normalised)
  --videos ROOT   ROOT/[split/]<class_name>/*.mp4   (one class per video, e.g. a bird clip)

Sources of tracks:
  --source gt        link ground-truth boxes over time (track_id column if present,
                     otherwise greedy IoU / distance linking). Needs --clips.
  --source detector  run YOLO + ByteTrack (--weights). Tracks that match ground truth take its
                     class; unmatched tracks become "background" (the detector's own false
                     positives, exactly what the C-RNN must learn to reject). With --videos
                     every track takes the folder's class.
  Using both (build once with gt, once with detector into the same --out) works well.

Output: OUT/<split>/<clip>__<track>__<start>.npz + OUT/<split>/index.csv
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CRNN_CLASSES, DETECTOR_CLASSES, INDEX_FIELDS, kinematics, square_crop  # noqa: E402

SPLITS = ("train", "val", "test")
IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp"}
VID_EXT = {".mp4", ".avi", ".mov", ".mkv"}


# --------------------------------------------------------------------------- helpers


def box_iou(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)))
    tl = np.maximum(a[:, None, :2], b[None, :, :2])
    br = np.minimum(a[:, None, 2:], b[None, :, 2:])
    inter = np.prod(np.clip(br - tl, 0, None), axis=2)
    area_a = np.prod(a[:, 2:] - a[:, :2], axis=1)
    area_b = np.prod(b[:, 2:] - b[:, :2], axis=1)
    return inter / (area_a[:, None] + area_b[None, :] - inter + 1e-9)


def split_of(clip_id: str) -> str:
    h = int(hashlib.md5(clip_id.encode()).hexdigest(), 16) % 100
    return "train" if h < 70 else "val" if h < 85 else "test"


def discover(root: Path, is_unit) -> list[tuple[str, Path]]:
    """[(split, path)] using split folders when present, hashing otherwise."""
    if any((root / s).is_dir() for s in SPLITS):
        return [(s, p) for s in SPLITS if (root / s).is_dir()
                for p in sorted((root / s).iterdir()) if is_unit(p)]
    return [(split_of(p.name), p) for p in sorted(root.iterdir()) if is_unit(p)]


def read_labels(path: Path, w: int, h: int, names: list[str]):
    """-> list of (class_name, xyxy pixels, track_id or None)."""
    out = []
    if not path.exists():
        return out
    for line in path.read_text().splitlines():
        parts = line.split()
        if len(parts) < 5:
            continue
        cid = int(float(parts[0]))
        if cid >= len(names) or names[cid] not in CRNN_CLASSES:
            continue
        cx, cy, bw, bh = (float(v) for v in parts[1:5])
        box = np.array([(cx - bw / 2) * w, (cy - bh / 2) * h, (cx + bw / 2) * w, (cy + bh / 2) * h])
        tid = parts[5] if len(parts) > 5 else None
        out.append((names[cid], box, tid))
    return out


class Track:
    def __init__(self, tid: str):
        self.tid = tid
        self.frames: list[int] = []
        self.boxes: list[np.ndarray] = []
        self.crops: list[np.ndarray] = []
        self.votes: Counter = Counter()

    def add(self, fi: int, box: np.ndarray, crop: np.ndarray, vote: str | None):
        self.frames.append(fi)
        self.boxes.append(box)
        self.crops.append(crop)
        if vote:
            self.votes[vote] += 1


class GreedyLinker:
    """Links per-frame GT boxes into tracks when label files have no track ids."""

    def __init__(self, max_gap: int):
        self.max_gap = max_gap
        self.active: list[tuple[str, str, np.ndarray, int]] = []  # (tid, cls, last_box, last_frame)
        self.next_id = 0

    def assign(self, fi: int, dets: list[tuple[str, np.ndarray]]) -> list[str]:
        self.active = [a for a in self.active if fi - a[3] <= self.max_gap]
        tids: list[str | None] = [None] * len(dets)
        used: set[int] = set()
        cands = []
        for di, (cls, box) in enumerate(dets):
            for ai, (_, acls, abox, _) in enumerate(self.active):
                if acls != cls:
                    continue
                iou = box_iou(box[None], abox[None])[0, 0]
                size = max(abox[2] - abox[0], abox[3] - abox[1], 1.0)
                dist = np.hypot(*(((box[:2] + box[2:]) - (abox[:2] + abox[2:])) / 2)) / size
                if iou > 0.1 or dist < 2.0:  # small fast drones barely overlap frame to frame
                    cands.append((-iou, dist, di, ai))
        for _, _, di, ai in sorted(cands):
            if tids[di] is None and ai not in used:
                tids[di] = self.active[ai][0]
                used.add(ai)
        for di in range(len(dets)):
            if tids[di] is None:
                tids[di] = f"g{self.next_id}"
                self.next_id += 1
        tid_to_ai = {a[0]: i for i, a in enumerate(self.active)}
        for di, (cls, box) in enumerate(dets):
            entry = (tids[di], cls, box, fi)
            if tids[di] in tid_to_ai:
                self.active[tid_to_ai[tids[di]]] = entry
            else:
                self.active.append(entry)
        return tids  # type: ignore[return-value]


# --------------------------------------------------------------------------- writing


class Writer:
    def __init__(self, out: Path, args):
        self.out, self.args = out, args
        self.rows: dict[str, list[dict]] = defaultdict(list)
        self.counts: dict[str, Counter] = defaultdict(Counter)

    def write_track(self, split: str, clip_id: str, tr: Track, label: str, img_w: int, img_h: int):
        a = self.args
        n = len(tr.frames)
        if n < a.min_len or label not in CRNN_CLASSES:
            return
        kin = kinematics(np.stack(tr.boxes), img_w, img_h)
        crops = np.stack(tr.crops)
        starts = [0] if n <= a.seq_len else list(range(0, n - a.seq_len + 1, a.stride))
        if n > a.seq_len and starts[-1] != n - a.seq_len:
            starts.append(n - a.seq_len)
        split_dir = self.out / split
        split_dir.mkdir(parents=True, exist_ok=True)
        lab = CRNN_CLASSES.index(label)
        for s in starts:
            e = min(s + a.seq_len, n)
            m = e - s
            c = np.zeros((a.seq_len, *crops.shape[1:]), np.uint8)
            k = np.zeros((a.seq_len, kin.shape[1]), np.float32)
            mask = np.zeros(a.seq_len, bool)
            c[:m], k[:m], mask[:m] = crops[s:e], kin[s:e], True
            safe_clip = clip_id.replace("/", "_")
            name = f"{a.tag}{safe_clip}__{tr.tid}__{tr.frames[s]:06d}.npz"
            save = np.savez_compressed if a.compress else np.savez
            save(split_dir / name, crops=c, kin=k, mask=mask, label=np.int64(lab))
            self.rows[split].append({"path": name, "label": lab, "clip_id": clip_id,
                                     "track_id": tr.tid, "start": tr.frames[s], "length": m})
            self.counts[split][label] += 1

    def finish(self):
        for split, rows in self.rows.items():
            idx = self.out / split / "index.csv"
            existing = []
            if idx.exists():  # append mode: keep windows from earlier builds (other source)
                new_paths = {r["path"] for r in rows}
                with open(idx, newline="") as fh:
                    existing = [r for r in csv.DictReader(fh) if r["path"] not in new_paths]
            with open(idx, "w", newline="") as fh:
                wr = csv.DictWriter(fh, fieldnames=INDEX_FIELDS)
                wr.writeheader()
                wr.writerows(existing + rows)
        for split in SPLITS:
            if self.counts[split]:
                print(f"[{split}] windows written: {dict(self.counts[split])}")


# --------------------------------------------------------------------------- sources


def load_rgb(path: Path) -> np.ndarray:
    import cv2

    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if img is None:
        raise RuntimeError(f"cannot read {path}")
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


def clip_frames(clip: Path):
    imgs = sorted(p for p in (clip / "images").iterdir() if p.suffix.lower() in IMG_EXT)
    return imgs[:: max(1, ARGS.frame_step)]


def run_gt_clip(split: str, clip: Path, writer: Writer, names: list[str]):
    a = ARGS
    tracks: dict[str, Track] = {}
    linker = GreedyLinker(a.max_gap)
    w = h = 0
    for fi, img_path in enumerate(clip_frames(clip)):
        frame = load_rgb(img_path)
        h, w = frame.shape[:2]
        labels = read_labels(clip / "labels" / f"{img_path.stem}.txt", w, h, names)
        if not labels:
            continue
        if all(t is not None for _, _, t in labels):
            tids = [f"t{t}" for _, _, t in labels]
        else:
            tids = linker.assign(fi, [(c, b) for c, b, _ in labels])
        for (cls, box, _), tid in zip(labels, tids, strict=False):
            tr = tracks.setdefault(tid, Track(tid))
            tr.add(fi, box, square_crop(frame, box, a.crop_size, a.context), cls)
    for tr in tracks.values():
        label = tr.votes.most_common(1)[0][0]
        writer.write_track(split, clip.name, tr, label, w, h)


def detector_tracks(frames_iter, model):
    """Run YOLO + ByteTrack over (frame, gt_labels_or_None) pairs -> (tracks, w, h)."""
    a = ARGS
    tracks: dict[str, Track] = {}
    w = h = 0
    for fi, (frame, gt) in enumerate(frames_iter):
        h, w = frame.shape[:2]
        res = model.track(frame[:, :, ::-1], persist=fi > 0, tracker=a.tracker, conf=a.conf,
                          imgsz=a.imgsz, verbose=False)[0]
        if res.boxes is None or res.boxes.id is None:
            continue
        boxes = res.boxes.xyxy.cpu().numpy()
        ids = res.boxes.id.int().cpu().tolist()
        vote_for = [None] * len(boxes)
        if gt is not None:
            if gt:
                gt_boxes = np.stack([b for _, b, _ in gt])
                iou = box_iou(boxes, gt_boxes)
                for i in range(len(boxes)):
                    j = int(iou[i].argmax())
                    vote_for[i] = gt[j][0] if iou[i, j] >= a.iou_match else "background"
            else:
                vote_for = ["background"] * len(boxes)
        for box, tid, vote in zip(boxes, ids, vote_for, strict=False):
            tr = tracks.setdefault(f"d{tid}", Track(f"d{tid}"))
            tr.add(fi, box, square_crop(frame, box, a.crop_size, a.context), vote)
    return tracks, w, h


def run_detector_clip(split, clip, writer, names, model):
    def frames():
        for img_path in clip_frames(clip):
            frame = load_rgb(img_path)
            hh, ww = frame.shape[:2]
            yield frame, read_labels(clip / "labels" / f"{img_path.stem}.txt", ww, hh, names)

    tracks, w, h = detector_tracks(frames(), model)
    for tr in tracks.values():
        n = sum(tr.votes.values())
        label = tr.votes.most_common(1)[0][0]
        if label != "background" and tr.votes["background"] > n / 2:
            label = "background"
        writer.write_track(split, clip.name, tr, label, w, h)


def run_detector_video(split, video: Path, label: str, writer, model):
    import cv2

    def frames():
        cap = cv2.VideoCapture(str(video))
        i = 0
        while True:
            ok, bgr = cap.read()
            if not ok:
                break
            if i % max(1, ARGS.frame_step) == 0:
                yield cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), None
            i += 1
        cap.release()

    tracks, w, h = detector_tracks(frames(), model)
    for tr in tracks.values():
        writer.write_track(split, f"{label}_{video.stem}", tr, label, w, h)


# --------------------------------------------------------------------------- main


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--clips", type=Path, help="labelled frame clips root")
    p.add_argument("--videos", type=Path, help="class-folder videos root (detector source only)")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--source", choices=("gt", "detector"), default="gt")
    p.add_argument("--weights", help="YOLO weights for --source detector")
    p.add_argument("--names", default=",".join(DETECTOR_CLASSES),
                   help="class names in label-file id order (remaps other datasets)")
    p.add_argument("--seq-len", type=int, default=16)
    p.add_argument("--stride", type=int, default=8)
    p.add_argument("--min-len", type=int, default=8)
    p.add_argument("--crop-size", type=int, default=96)
    p.add_argument("--context", type=float, default=1.5, help="crop side = box side * context")
    p.add_argument("--frame-step", type=int, default=1, help="use every n-th frame")
    p.add_argument("--max-gap", type=int, default=3, help="GT linker: frames a track may skip")
    p.add_argument("--iou-match", type=float, default=0.3, help="detector track <-> GT match IoU")
    p.add_argument("--conf", type=float, default=0.15, help="detector confidence (keep low)")
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--tracker", default="bytetrack.yaml")
    p.add_argument("--tag", default="", help="filename prefix, e.g. 'det_' to keep sources apart")
    p.add_argument("--no-compress", dest="compress", action="store_false")
    return p.parse_args(argv)


def main(argv=None):
    global ARGS
    ARGS = a = parse_args(argv)
    if not a.clips and not a.videos:
        sys.exit("give --clips and/or --videos")
    if a.videos and a.source != "detector":
        sys.exit("--videos needs --source detector (videos have no boxes)")
    names = [n.strip() for n in a.names.split(",")]
    writer = Writer(a.out, a)

    model = None
    if a.source == "detector":
        if not a.weights:
            sys.exit("--source detector needs --weights")
        from ultralytics import YOLO

        model = YOLO(a.weights)

    if a.clips:
        units = discover(a.clips, lambda p: (p / "images").is_dir())
        print(f"{len(units)} clips")
        for i, (split, clip) in enumerate(units, 1):
            print(f"  [{i}/{len(units)}] {split}/{clip.name}", flush=True)
            if a.source == "gt":
                run_gt_clip(split, clip, writer, names)
            else:
                run_detector_clip(split, clip, writer, names, model)

    if a.videos:
        def is_class_dir(p: Path):
            return p.is_dir() and p.name in CRNN_CLASSES
        units = []
        has_splits = any((a.videos / s).is_dir() for s in SPLITS)
        roots = [(s, a.videos / s) for s in SPLITS if (a.videos / s).is_dir()] if has_splits \
            else [(None, a.videos)]
        for split, root in roots:
            for cdir in sorted(p for p in root.iterdir() if is_class_dir(p)):
                for v in sorted(cdir.iterdir()):
                    if v.suffix.lower() in VID_EXT:  # no split folders: split per video, not per class
                        units.append((split or split_of(f"{cdir.name}/{v.stem}"), v, cdir.name))
        print(f"{len(units)} videos")
        for i, (split, vid, label) in enumerate(units, 1):
            print(f"  [{i}/{len(units)}] {split}/{label}/{vid.name}", flush=True)
            run_detector_video(split, vid, label, writer, model)

    writer.finish()


ARGS: argparse.Namespace

if __name__ == "__main__":
    main()
