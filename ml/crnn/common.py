"""Shared pieces of the Drona Kavach C-RNN track classifier.

The C-RNN looks at a *sequence* of crops of one tracked object (plus how the box
moves) and decides whether it is a drone, bird, airplane, helicopter or background
clutter. Single-frame detectors confuse a distant drone with a bird; motion over
time (hovering, abrupt stops vs. flapping, gliding, straight-line flight) separates them.

Used by build_sequences.py, train_crnn.py, evaluate_pipeline.py and, later, the API.
"""

from __future__ import annotations

import csv
import math
from dataclasses import asdict, dataclass, fields
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn.utils.rnn import pack_padded_sequence, pad_packed_sequence
from torch.utils.data import Dataset

# Classes the YOLO detector is trained on (order = label-file ids).
DETECTOR_CLASSES: tuple[str, ...] = ("drone", "bird", "airplane", "helicopter")
# The C-RNN adds "background" so it can reject false-positive tracks (clouds, leaves, glare).
CRNN_CLASSES: tuple[str, ...] = (*DETECTOR_CLASSES, "background")
DRONE = CRNN_CLASSES.index("drone")
BACKGROUND = CRNN_CLASSES.index("background")

KIN_FEATURES: tuple[str, ...] = (
    "cx", "cy", "w", "h",          # box centre and size, normalised to image size
    "vx", "vy", "ax", "ay",        # velocity / acceleration of the centre per frame
    "speed", "dlog_area",          # speed, relative change of box area (approach / recede)
    "log_aspect",                  # box shape (gliding wings vs. compact quad)
    "cos_turn", "sin_turn",        # heading change per frame (erratic vs. straight flight)
)
NUM_KIN = len(KIN_FEATURES)
# Features whose sign flips under a horizontal image flip (used by augmentation).
KIN_HFLIP_NEGATE = tuple(KIN_FEATURES.index(n) for n in ("vx", "ax", "sin_turn"))
KIN_CX = KIN_FEATURES.index("cx")

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


# --------------------------------------------------------------------------- geometry


def kinematics(boxes: np.ndarray, img_w: int, img_h: int) -> np.ndarray:
    """Per-frame motion features for one track.

    boxes: (T, 4) xyxy in pixels, one row per observed frame, in time order.
    Returns (T, NUM_KIN) float32. Compute over the *whole* track, then slice windows,
    so the first frame of a window still has a valid velocity.
    """
    b = np.asarray(boxes, dtype=np.float64)
    bw = np.clip(b[:, 2] - b[:, 0], 1.0, None)
    bh = np.clip(b[:, 3] - b[:, 1], 1.0, None)
    cx = (b[:, 0] + b[:, 2]) / 2.0 / img_w
    cy = (b[:, 1] + b[:, 3]) / 2.0 / img_h
    w, h = bw / img_w, bh / img_h

    vx = np.diff(cx, prepend=cx[:1])
    vy = np.diff(cy, prepend=cy[:1])
    ax = np.diff(vx, prepend=vx[:1])
    ay = np.diff(vy, prepend=vy[:1])
    speed = np.hypot(vx, vy)
    log_area = np.log(w * h)
    dlog_area = np.diff(log_area, prepend=log_area[:1])
    log_aspect = np.log(bw / bh)

    heading = np.arctan2(vy, vx)
    turn = np.diff(heading, prepend=heading[:1])
    turn = (turn + math.pi) % (2 * math.pi) - math.pi
    # Heading is meaningless while (nearly) stationary: treat as "no turn".
    still = speed < 1e-4
    still_prev = np.concatenate([[True], still[:-1]])
    turn[still | still_prev] = 0.0

    feats = np.stack(
        [cx, cy, w, h, vx, vy, ax, ay, speed, dlog_area, log_aspect, np.cos(turn), np.sin(turn)],
        axis=1,
    )
    return feats.astype(np.float32)


def square_crop(frame: np.ndarray, box, size: int, context: float = 1.5) -> np.ndarray:
    """Square crop centred on the box, with some surrounding context, resized to size x size.

    Out-of-frame regions are filled by replicating the border, so boxes at the edge work.
    """
    import cv2  # local import: training from prebuilt sequences does not need OpenCV

    x1, y1, x2, y2 = (float(v) for v in box)
    cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    side = max(x2 - x1, y2 - y1, 4.0) * context
    scale = size / side
    m = np.array(
        [[scale, 0.0, size / 2.0 - scale * cx], [0.0, scale, size / 2.0 - scale * cy]],
        dtype=np.float32,
    )
    return cv2.warpAffine(
        frame, m, (size, size), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
    )


# --------------------------------------------------------------------------- model


@dataclass
class CRNNConfig:
    num_classes: int = len(CRNN_CLASSES)
    num_kin: int = NUM_KIN
    seq_len: int = 16
    crop_size: int = 96
    backbone: str = "mobilenet_v3_small"
    embed_dim: int = 256
    kin_dim: int = 64
    hidden: int = 192
    layers: int = 2
    bidirectional: bool = True
    dropout: float = 0.3

    @classmethod
    def from_dict(cls, d: dict) -> CRNNConfig:
        names = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in d.items() if k in names})


def build_backbone(name: str, pretrained: bool) -> tuple[nn.Module, int]:
    """CNN feature extractor (ImageNet-pretrained) and its output channel count."""
    from torchvision import models

    if name == "mobilenet_v3_small":
        w = models.MobileNet_V3_Small_Weights.IMAGENET1K_V1 if pretrained else None
        return models.mobilenet_v3_small(weights=w).features, 576
    if name == "mobilenet_v3_large":
        w = models.MobileNet_V3_Large_Weights.IMAGENET1K_V2 if pretrained else None
        return models.mobilenet_v3_large(weights=w).features, 960
    if name == "efficientnet_b0":
        w = models.EfficientNet_B0_Weights.IMAGENET1K_V1 if pretrained else None
        return models.efficientnet_b0(weights=w).features, 1280
    if name == "resnet18":
        w = models.ResNet18_Weights.IMAGENET1K_V1 if pretrained else None
        m = models.resnet18(weights=w)
        return nn.Sequential(*list(m.children())[:-2]), 512
    raise ValueError(f"unknown backbone {name!r}")


class CRNN(nn.Module):
    """CNN encoder per crop -> GRU over time (+ kinematics) -> attention pooling -> classes."""

    def __init__(self, cfg: CRNNConfig, pretrained: bool = True):
        super().__init__()
        self.cfg = cfg
        self.backbone, feat_dim = build_backbone(cfg.backbone, pretrained)
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.proj = nn.Sequential(
            nn.Linear(feat_dim, cfg.embed_dim), nn.LayerNorm(cfg.embed_dim), nn.GELU()
        )
        self.kin = nn.Sequential(
            nn.Linear(cfg.num_kin, cfg.kin_dim), nn.GELU(),
            nn.Linear(cfg.kin_dim, cfg.kin_dim), nn.GELU(),
        )
        self.rnn = nn.GRU(
            cfg.embed_dim + cfg.kin_dim,
            cfg.hidden,
            num_layers=cfg.layers,
            batch_first=True,
            bidirectional=cfg.bidirectional,
            dropout=cfg.dropout if cfg.layers > 1 else 0.0,
        )
        out = cfg.hidden * (2 if cfg.bidirectional else 1)
        self.attn = nn.Linear(out, 1)
        self.head = nn.Sequential(
            nn.LayerNorm(out), nn.Dropout(cfg.dropout), nn.Linear(out, cfg.num_classes)
        )
        self.register_buffer("img_mean", torch.tensor(IMAGENET_MEAN).view(1, 3, 1, 1))
        self.register_buffer("img_std", torch.tensor(IMAGENET_STD).view(1, 3, 1, 1))
        # Kinematics standardisation, filled from the training set and saved with the weights.
        self.register_buffer("kin_mean", torch.zeros(cfg.num_kin))
        self.register_buffer("kin_std", torch.ones(cfg.num_kin))

    def backbone_parameters(self):
        return self.backbone.parameters()

    def head_parameters(self):
        skip = {id(p) for p in self.backbone.parameters()}
        return [p for p in self.parameters() if id(p) not in skip]

    def forward(self, crops: torch.Tensor, kin: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
        """crops (B,T,3,H,W) float in [0,1]; kin (B,T,K) raw features; mask (B,T) bool valid.

        Valid steps must come first (padding at the end). Returns logits (B, num_classes).
        """
        b, t = crops.shape[:2]
        x = (crops.flatten(0, 1) - self.img_mean) / self.img_std
        f = self.proj(self.pool(self.backbone(x)).flatten(1)).view(b, t, -1)
        k = self.kin((kin - self.kin_mean) / self.kin_std)
        seq = torch.cat([f, k], dim=-1)

        lengths = mask.sum(1).clamp(min=1).cpu()
        packed = pack_padded_sequence(seq, lengths, batch_first=True, enforce_sorted=False)
        h, _ = self.rnn(packed)
        h, _ = pad_packed_sequence(h, batch_first=True, total_length=t)

        score = self.attn(h).squeeze(-1).float().masked_fill(~mask, float("-inf"))
        weights = score.softmax(dim=1).unsqueeze(-1).to(h.dtype)
        return self.head((weights * h).sum(dim=1))


def save_checkpoint(path: Path, model: CRNN, **extra) -> None:
    torch.save(
        {
            "model": model.state_dict(),
            "config": asdict(model.cfg),
            "classes": list(CRNN_CLASSES),
            "kin_features": list(KIN_FEATURES),
            **extra,
        },
        path,
    )


def load_crnn(path: str | Path, device: str | torch.device = "cpu") -> CRNN:
    """Load a trained C-RNN for inference (no pretrained download needed)."""
    ckpt = torch.load(path, map_location=device, weights_only=False)
    if list(ckpt.get("classes", CRNN_CLASSES)) != list(CRNN_CLASSES):
        raise ValueError(f"checkpoint classes {ckpt['classes']} != {CRNN_CLASSES}")
    model = CRNN(CRNNConfig.from_dict(ckpt["config"]), pretrained=False)
    model.load_state_dict(ckpt["model"])
    return model.to(device).eval()


# --------------------------------------------------------------------------- dataset

INDEX_FIELDS = ("path", "label", "clip_id", "track_id", "start", "length")


def read_index(split_dir: Path) -> list[dict]:
    with open(split_dir / "index.csv", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["label"] = int(r["label"])
        r["path"] = str(split_dir / r["path"])
    return rows


class SequenceDataset(Dataset):
    """Windows written by build_sequences.py: one .npz per window.

    npz keys: crops (T,S,S,3) uint8 RGB, kin (T,K) float32, mask (T,) bool, label ().
    """

    def __init__(self, split_dir: Path, seq_len: int, train: bool,
                 min_len: int = 6, tail_drop_p: float = 0.3):
        self.rows = read_index(split_dir)
        self.seq_len = seq_len
        self.train = train
        self.min_len = min_len
        self.tail_drop_p = tail_drop_p

    @property
    def labels(self) -> list[int]:
        return [r["label"] for r in self.rows]

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, i: int):
        row = self.rows[i]
        with np.load(row["path"]) as d:
            crops, kin, mask = d["crops"], d["kin"], d["mask"].astype(bool)
        n = int(mask.sum())
        crops, kin = crops[:n], kin[:n]
        t = self.seq_len

        if n > t:  # stored window longer than requested: take a (random) slice
            s = np.random.randint(0, n - t + 1) if self.train else (n - t) // 2
            crops, kin, n = crops[s:s + t], kin[s:s + t], t
        if self.train and n > self.min_len and np.random.rand() < self.tail_drop_p:
            # Teach the model to decide from short, young tracks too.
            n = np.random.randint(self.min_len, n + 1)
            crops, kin = crops[:n], kin[:n]

        out_c = np.zeros((t, *crops.shape[1:]), dtype=np.uint8)
        out_k = np.zeros((t, kin.shape[1]), dtype=np.float32)
        out_m = np.zeros(t, dtype=bool)
        out_c[:n], out_k[:n], out_m[:n] = crops, kin, True
        return (
            torch.from_numpy(out_c).permute(0, 3, 1, 2).contiguous(),  # (T,3,S,S) uint8
            torch.from_numpy(out_k),
            torch.from_numpy(out_m),
            row["label"],
        )
