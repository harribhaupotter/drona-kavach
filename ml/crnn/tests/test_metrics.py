import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from metrics import Frame, average_precision, box_iou, distractor_confusions, evaluate  # noqa: E402

NAMES = ["drone", "bird", "airplane", "helicopter"]


def frame(gt, gt_cls, pred, pred_cls, scores):
    return Frame(np.array(gt, float).reshape(-1, 4), np.array(gt_cls, int),
                 np.array(pred, float).reshape(-1, 4), np.array(pred_cls, int), np.array(scores, float))


def test_box_iou():
    assert box_iou([[0, 0, 10, 10]], [[0, 0, 10, 10]])[0, 0] == pytest.approx(1.0)
    assert box_iou([[0, 0, 10, 10]], [[5, 0, 15, 10]])[0, 0] == pytest.approx(50 / 150)
    assert box_iou([[0, 0, 1, 1]], [[2, 2, 3, 3]])[0, 0] == 0.0


def test_perfect_predictions():
    f = frame([[0, 0, 10, 10], [20, 20, 40, 40]], [0, 1], [[0, 0, 10, 10], [20, 20, 40, 40]], [0, 1], [0.9, 0.8])
    r = evaluate([f], NAMES)
    assert r["precision"] == 1.0 and r["recall"] == 1.0
    assert r["mean_iou"] == pytest.approx(1.0)
    assert r["map50"] == pytest.approx(1.0) and r["map50_95"] == pytest.approx(1.0)


def test_false_positive_and_miss():
    # one drone found, one bird box predicted as drone (FP), the bird is missed (FN)
    f = frame([[0, 0, 10, 10], [50, 50, 60, 60]], [0, 1], [[0, 0, 10, 10], [50, 50, 60, 60]], [0, 0], [0.9, 0.8])
    r = evaluate([f], NAMES)
    assert r["per_class"]["drone"]["precision"] == 0.5
    assert r["per_class"]["drone"]["recall"] == 1.0
    assert r["per_class"]["bird"]["recall"] == 0.0
    assert r["recall"] == 0.5
    d = distractor_confusions([f], NAMES)
    assert d["bird"]["rate"] == 1.0


def test_loose_box_hurts_map50_95_not_map50():
    # IoU 0.62 passes thresholds 0.50, 0.55, 0.60 and fails 0.65..0.95 -> AP50 = 1, AP50:95 = 3/10
    f = frame([[0, 0, 10, 10]], [0], [[0, 0, 10, 6.2]], [0], [0.9])
    r = evaluate([f], NAMES)
    assert r["map50"] == pytest.approx(1.0)
    assert r["map50_95"] == pytest.approx(0.3)
    assert r["mean_iou"] == pytest.approx(0.62)


def test_ap_ordering():
    # high-score FP before the TP halves precision at full recall
    assert average_precision(np.array([0.9, 0.8]), np.array([False, True]), 1) == pytest.approx(0.5)
    assert average_precision(np.array([0.9, 0.8]), np.array([True, False]), 1) == pytest.approx(1.0)
    assert np.isnan(average_precision(np.array([]), np.array([], bool), 0))
