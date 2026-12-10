"""Box-level detection metrics: IoU, precision, recall, mAP@50 and mAP@50:95 (COCO-style).

Precision / recall are reported at a fixed confidence threshold and IoU 0.5.
Mean IoU is the average IoU of true-positive matches (how tight the boxes are).
AP uses 101-point interpolation over IoU thresholds 0.50:0.05:0.95, like COCO and Ultralytics.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

IOU_THRESHOLDS = np.round(np.arange(0.50, 0.951, 0.05), 2)


def box_iou(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """IoU matrix between xyxy boxes a (N,4) and b (M,4)."""
    a = np.asarray(a, dtype=np.float64).reshape(-1, 4)
    b = np.asarray(b, dtype=np.float64).reshape(-1, 4)
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)))
    tl = np.maximum(a[:, None, :2], b[None, :, :2])
    br = np.minimum(a[:, None, 2:], b[None, :, 2:])
    inter = np.prod(np.clip(br - tl, 0, None), axis=2)
    area_a = np.prod(np.clip(a[:, 2:] - a[:, :2], 0, None), axis=1)
    area_b = np.prod(np.clip(b[:, 2:] - b[:, :2], 0, None), axis=1)
    return inter / (area_a[:, None] + area_b[None, :] - inter + 1e-12)


@dataclass
class Frame:
    """Ground truth and predictions of one image."""

    gt_boxes: np.ndarray            # (G,4) xyxy
    gt_classes: np.ndarray          # (G,) int
    pred_boxes: np.ndarray          # (P,4)
    pred_classes: np.ndarray        # (P,)
    pred_scores: np.ndarray         # (P,)
    meta: dict = field(default_factory=dict)


def _match(frame: Frame, cls: int, thr: float, conf: float = 0.0):
    """Greedy COCO matching for one class in one frame. -> (scores, tp flags, tp ious, n_gt)."""
    g = frame.gt_boxes[frame.gt_classes == cls]
    sel = (frame.pred_classes == cls) & (frame.pred_scores >= conf)
    p, s = frame.pred_boxes[sel], frame.pred_scores[sel]
    order = np.argsort(-s, kind="stable")
    p, s = p[order], s[order]
    tp = np.zeros(len(p), dtype=bool)
    ious = np.zeros(len(p))
    if len(p) and len(g):
        iou = box_iou(p, g)
        taken = np.zeros(len(g), dtype=bool)
        for i in range(len(p)):
            cand = np.where(~taken & (iou[i] >= thr))[0]
            if len(cand):
                j = cand[np.argmax(iou[i, cand])]
                taken[j] = True
                tp[i] = True
                ious[i] = iou[i, j]
    return s, tp, ious, len(g)


def average_precision(scores: np.ndarray, tp: np.ndarray, n_gt: int) -> float:
    if n_gt == 0:
        return float("nan")
    if len(scores) == 0:
        return 0.0
    order = np.argsort(-scores, kind="stable")
    tp = tp[order]
    ctp = np.cumsum(tp)
    cfp = np.cumsum(~tp)
    recall = ctp / n_gt
    precision = ctp / np.maximum(ctp + cfp, 1e-12)
    # precision envelope (monotonically decreasing), then 101-point sampling
    precision = np.maximum.accumulate(precision[::-1])[::-1]
    points = np.linspace(0, 1, 101)
    idx = np.searchsorted(recall, points, side="left")
    sampled = np.where(idx < len(precision), precision[np.minimum(idx, len(precision) - 1)], 0.0)
    return float(sampled.mean())


def evaluate(frames: list[Frame], class_names: list[str], conf: float = 0.25) -> dict:
    """All metrics over a list of frames. Classes without ground truth are left out of means."""
    nc = len(class_names)
    ap = np.full((nc, len(IOU_THRESHOLDS)), np.nan)
    per_class = {}
    tot_tp = tot_fp = tot_gt = 0
    all_tp_ious = []

    for c in range(nc):
        for ti, thr in enumerate(IOU_THRESHOLDS):
            ss, tps, n_gt = [], [], 0
            for f in frames:
                s, tp, _, g = _match(f, c, thr)
                ss.append(s)
                tps.append(tp)
                n_gt += g
            ap[c, ti] = average_precision(np.concatenate(ss), np.concatenate(tps), n_gt)

        # operating point: conf threshold, IoU 0.5
        tp_n = fp_n = gt_n = 0
        ious = []
        for f in frames:
            _, tp, iou, g = _match(f, c, 0.5, conf)
            tp_n += int(tp.sum())
            fp_n += int((~tp).sum())
            gt_n += g
            ious.extend(iou[tp].tolist())
        tot_tp, tot_fp, tot_gt = tot_tp + tp_n, tot_fp + fp_n, tot_gt + gt_n
        all_tp_ious += ious
        per_class[class_names[c]] = {
            "gt": gt_n,
            "tp": tp_n,
            "fp": fp_n,
            "fn": gt_n - tp_n,
            "precision": tp_n / max(tp_n + fp_n, 1),
            "recall": tp_n / gt_n if gt_n else float("nan"),
            "mean_iou": float(np.mean(ious)) if ious else float("nan"),
            "ap50": float(ap[c, 0]),
            "ap50_95": float(np.nanmean(ap[c])) if not np.isnan(ap[c]).all() else float("nan"),
        }

    valid = ~np.isnan(ap[:, 0])
    return {
        "conf_threshold": conf,
        "precision": tot_tp / max(tot_tp + tot_fp, 1),
        "recall": tot_tp / max(tot_gt, 1),
        "mean_iou": float(np.mean(all_tp_ious)) if all_tp_ious else 0.0,
        "map50": float(ap[valid, 0].mean()) if valid.any() else 0.0,
        "map50_95": float(ap[valid].mean()) if valid.any() else 0.0,
        "per_class": per_class,
    }


def distractor_confusions(frames: list[Frame], class_names: list[str], conf: float = 0.25) -> dict:
    """How often a bird / airplane / helicopter ground-truth box gets a *drone* prediction on it.

    This is the false-alarm number the C-RNN is meant to drive down.
    """
    drone = class_names.index("drone")
    out = {}
    for c, name in enumerate(class_names):
        if c == drone:
            continue
        hit = total = 0
        for f in frames:
            g = f.gt_boxes[f.gt_classes == c]
            if not len(g):
                continue
            total += len(g)
            sel = (f.pred_classes == drone) & (f.pred_scores >= conf)
            if sel.any():
                hit += int((box_iou(g, f.pred_boxes[sel]).max(1) >= 0.5).sum())
        if total:
            out[name] = {"gt_boxes": total, "called_drone": hit, "rate": hit / total}
    # drone predictions on frames that contain no drone at all (sky, clutter, other objects)
    fp_frames = sum(
        1 for f in frames
        if not (f.gt_classes == drone).any() and ((f.pred_classes == drone) & (f.pred_scores >= conf)).any()
    )
    no_drone = sum(1 for f in frames if not (f.gt_classes == drone).any())
    out["frames_without_drone_alarmed"] = {"frames": no_drone, "alarmed": fp_frames,
                                           "rate": fp_frames / no_drone if no_drone else float("nan")}
    return out
