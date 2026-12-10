"""Generate tiny synthetic sky clips in the real clip layout, for smoke-testing the pipeline.

Each class gets a characteristic shape *and* motion, so a working C-RNN visibly learns:
  drone       compact cross, hovers with jitter, then darts and stops
  bird        V shape that flaps (shape changes every few frames), wavy path
  airplane    long thin body, straight line at constant speed
  helicopter  blob with rotor bar, slow steady drift
  background  faint random speck (labelled only in the C-RNN data via detector mode; here unused)

    python ml/crnn/tests/make_synthetic_clips.py --out /tmp/synth --clips-per-class 6
"""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np

CLASSES = ("drone", "bird", "airplane", "helicopter")


def path(cls: str, n: int, rng: np.random.Generator, w: int, h: int) -> np.ndarray:
    p = np.zeros((n, 2))
    pos = rng.uniform([0.2 * w, 0.2 * h], [0.8 * w, 0.8 * h])
    if cls == "drone":
        vel = np.zeros(2)
        for i in range(n):
            if rng.random() < 0.08:
                vel = rng.normal(0, 6, 2)
            vel *= 0.6
            pos = pos + vel + rng.normal(0, 0.6, 2)
            p[i] = pos
    elif cls == "bird":
        d = rng.normal(0, 1, 2)
        d /= np.linalg.norm(d)
        for i in range(n):
            pos = pos + d * 3 + np.array([0, 4 * np.sin(i / 2.0)]) + rng.normal(0, 1.0, 2)
            p[i] = pos
    elif cls == "airplane":
        d = rng.normal(0, 1, 2)
        d /= np.linalg.norm(d)
        for i in range(n):
            pos = pos + d * 4
            p[i] = pos
    else:
        d = rng.normal(0, 1, 2)
        d /= np.linalg.norm(d)
        for i in range(n):
            pos = pos + d * 1.2 + rng.normal(0, 0.2, 2)
            p[i] = pos
    return np.clip(p, [15, 15], [w - 15, h - 15])


def draw(img, cls: str, c, i: int, s: int):
    x, y = int(c[0]), int(c[1])
    col = (40, 40, 40)
    if cls == "drone":
        cv2.line(img, (x - s, y - s), (x + s, y + s), col, 2)
        cv2.line(img, (x - s, y + s), (x + s, y - s), col, 2)
        for dx, dy in ((-s, -s), (s, s), (-s, s), (s, -s)):
            cv2.circle(img, (x + dx, y + dy), 2, col, -1)
        return (x - s - 2, y - s - 2, x + s + 2, y + s + 2)
    if cls == "bird":
        up = (i // 3) % 2 == 0
        dy = -s if up else s // 2
        cv2.line(img, (x - s, y + dy), (x, y), col, 2)
        cv2.line(img, (x, y), (x + s, y + dy), col, 2)
        return (x - s - 1, y - s - 1, x + s + 1, y + s + 1)
    if cls == "airplane":
        cv2.line(img, (x - 2 * s, y), (x + 2 * s, y), col, 3)
        cv2.line(img, (x, y - s), (x, y + s), col, 2)
        return (x - 2 * s - 2, y - s - 2, x + 2 * s + 2, y + s + 2)
    cv2.ellipse(img, (x, y), (s, s // 2 + 1), 0, 0, 360, col, -1)
    cv2.line(img, (x - s - 4, y - s // 2 - 3), (x + s + 4, y - s // 2 - 3), col, 1)
    return (x - s - 5, y - s // 2 - 5, x + s + 5, y + s // 2 + 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--clips-per-class", type=int, default=6)
    ap.add_argument("--frames", type=int, default=40)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    w, h = 320, 240
    for split, mult in (("train", 1.0), ("val", 0.5), ("test", 0.5)):
        for ci, cls in enumerate(CLASSES):
            for k in range(max(1, int(a.clips_per_class * mult))):
                clip = a.out / split / f"{cls}_{k:03d}"
                (clip / "images").mkdir(parents=True, exist_ok=True)
                (clip / "labels").mkdir(parents=True, exist_ok=True)
                traj = path(cls, a.frames, rng, w, h)
                size = int(rng.integers(5, 9))
                sky = np.linspace(235, 190, h)[:, None, None].repeat(w, 1).repeat(3, 2)
                for i in range(a.frames):
                    img = np.clip(sky + rng.normal(0, 4, sky.shape), 0, 255).astype(np.uint8)
                    x1, y1, x2, y2 = draw(img, cls, traj[i], i, size)
                    cv2.imwrite(str(clip / "images" / f"{i:05d}.jpg"), img)
                    cx, cy = (x1 + x2) / 2 / w, (y1 + y2) / 2 / h
                    bw, bh = (x2 - x1) / w, (y2 - y1) / h
                    (clip / "labels" / f"{i:05d}.txt").write_text(f"{ci} {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f} 1\n")
    print(f"wrote synthetic clips to {a.out}")


if __name__ == "__main__":
    main()
