"""Train the Drona Kavach C-RNN track classifier (drone / bird / airplane / helicopter / background).

Input: windows produced by build_sequences.py  (DATA/train, DATA/val, optional DATA/test).

    python ml/crnn/train_crnn.py --data ml/data/sequences --out ml/checkpoints/crnn_v1

Runs on a local RTX 3060 (6 GB) with the defaults (AMP on, batch 32 x 16 frames x 96 px),
and on Kaggle / Colab GPUs unchanged. Outputs in --out:
    best.pt          best checkpoint (by --select-metric on val), loadable with common.load_crnn
    last.pt          latest checkpoint (use --resume to continue)
    history.csv      per-epoch loss and validation metrics
    metrics.json     final val/test metrics of best.pt: per-class precision / recall / F1,
                     confusion matrix, drone-vs-rest precision / recall, and the false-alarm
                     rate on birds / planes / helicopters (how often a distractor is called a drone)

Box metrics (IoU, mAP@50:95, precision, recall of the full YOLO + C-RNN pipeline against
ground-truth boxes) are computed by evaluate_pipeline.py, because the C-RNN classifies tracks
and does not draw boxes itself.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
import sys
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader, WeightedRandomSampler

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    BACKGROUND, CRNN, CRNN_CLASSES, DRONE, KIN_CX, KIN_HFLIP_NEGATE, CRNNConfig,
    SequenceDataset, save_checkpoint,
)

NUM_CLASSES = len(CRNN_CLASSES)
DISTRACTORS = [i for i, c in enumerate(CRNN_CLASSES) if c not in ("drone", "background")]


# --------------------------------------------------------------------------- setup


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", type=Path, required=True, help="root with train/ val/ [test/]")
    p.add_argument("--out", type=Path, required=True)
    # model
    p.add_argument("--backbone", default="mobilenet_v3_small",
                   choices=("mobilenet_v3_small", "mobilenet_v3_large", "efficientnet_b0", "resnet18"))
    p.add_argument("--no-pretrained", dest="pretrained", action="store_false",
                   help="random backbone init (no ImageNet download)")
    p.add_argument("--seq-len", type=int, default=16)
    p.add_argument("--hidden", type=int, default=192)
    p.add_argument("--layers", type=int, default=2)
    p.add_argument("--unidirectional", action="store_true",
                   help="causal GRU (slightly weaker, but can be run frame by frame)")
    p.add_argument("--dropout", type=float, default=0.3)
    # optimisation
    p.add_argument("--epochs", type=int, default=40)
    p.add_argument("--batch-size", type=int, default=32)
    p.add_argument("--lr", type=float, default=3e-4)
    p.add_argument("--backbone-lr-mult", type=float, default=0.3)
    p.add_argument("--weight-decay", type=float, default=0.05)
    p.add_argument("--warmup-epochs", type=float, default=1.0)
    p.add_argument("--freeze-backbone-epochs", type=int, default=1,
                   help="train only the GRU/head first so random layers don't wreck pretrained features")
    p.add_argument("--label-smoothing", type=float, default=0.05)
    p.add_argument("--balance", choices=("sampler", "loss", "none"), default="sampler",
                   help="handle class imbalance by resampling or by loss weights")
    p.add_argument("--grad-clip", type=float, default=1.0)
    p.add_argument("--no-amp", dest="amp", action="store_false")
    p.add_argument("--no-augment", dest="augment", action="store_false")
    # bookkeeping
    p.add_argument("--select-metric", default="drone_f1",
                   choices=("drone_f1", "macro_f1", "accuracy", "neg_false_alarm"),
                   help="validation metric that picks best.pt")
    p.add_argument("--patience", type=int, default=8, help="early stop after N epochs w/o improvement")
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--device", default="auto")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--resume", type=Path, help="last.pt to continue from")
    p.add_argument("--max-batches", type=int, default=0, help="debug: cap batches per epoch")
    return p.parse_args(argv)


def seed_everything(seed: int):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def worker_init(worker_id: int):
    s = torch.initial_seed() % 2**32
    np.random.seed(s + worker_id)
    random.seed(s + worker_id)


def pick_device(name: str) -> torch.device:
    if name != "auto":
        return torch.device(name)
    if torch.cuda.is_available():
        return torch.device("cuda")
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def kin_stats(ds: SequenceDataset, max_items: int = 4000) -> tuple[torch.Tensor, torch.Tensor]:
    """Per-feature mean/std of kinematics over (a sample of) the training windows."""
    idx = np.random.permutation(len(ds))[:max_items]
    rows = []
    for i in idx:
        with np.load(ds.rows[i]["path"]) as d:
            rows.append(d["kin"][d["mask"].astype(bool)])
    allk = np.concatenate(rows)
    mean, std = allk.mean(0), allk.std(0)
    std[std < 1e-6] = 1.0
    return torch.from_numpy(mean).float(), torch.from_numpy(std).float()


# --------------------------------------------------------------------------- augmentation


def augment(crops: torch.Tensor, kin: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    """Sequence-consistent augmentation on GPU. crops (B,T,3,H,W) float [0,1], kin (B,T,K).

    The same random transform is applied to every frame of a sequence, so motion stays real.
    """
    b = crops.shape[0]
    dev = crops.device

    flip = torch.rand(b, device=dev) < 0.5
    if flip.any():
        crops[flip] = crops[flip].flip(-1)
        k = kin[flip]
        k[..., list(KIN_HFLIP_NEGATE)] *= -1
        k[..., KIN_CX] = 1.0 - k[..., KIN_CX]
        kin[flip] = k

    shape = (b, 1, 1, 1, 1)
    bright = torch.empty(shape, device=dev).uniform_(0.7, 1.3)
    contrast = torch.empty(shape, device=dev).uniform_(0.7, 1.3)
    mean = crops.mean(dim=(1, 2, 3, 4), keepdim=True)
    crops = (crops - mean) * contrast + mean * bright

    gray = torch.rand(b, device=dev) < 0.15  # IR / dusk footage is near-greyscale
    if gray.any():
        crops[gray] = crops[gray].mean(dim=2, keepdim=True).expand_as(crops[gray])

    blur = torch.rand(b, device=dev) < 0.2  # distant targets are soft
    if blur.any():
        x = crops[blur]
        bt, t = x.shape[:2]
        x = F.avg_pool2d(x.flatten(0, 1), 3, stride=1, padding=1, count_include_pad=False)
        crops[blur] = x.view(bt, t, *x.shape[1:])

    crops = crops + torch.randn_like(crops) * 0.02
    kin = kin + torch.randn_like(kin) * kin.abs().mean(dim=(0, 1), keepdim=True) * 0.05
    return crops.clamp_(0, 1), kin


# --------------------------------------------------------------------------- metrics


def classification_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    cm = np.zeros((NUM_CLASSES, NUM_CLASSES), dtype=np.int64)
    np.add.at(cm, (y_true, y_pred), 1)
    tp = np.diag(cm).astype(float)
    pred_n, true_n = cm.sum(0), cm.sum(1)
    prec = np.divide(tp, pred_n, out=np.zeros_like(tp), where=pred_n > 0)
    rec = np.divide(tp, true_n, out=np.zeros_like(tp), where=true_n > 0)
    f1 = np.divide(2 * prec * rec, prec + rec, out=np.zeros_like(tp), where=(prec + rec) > 0)
    present = true_n > 0

    # "Is it a drone?" — the decision the alarm actually depends on.
    is_drone_t, is_drone_p = y_true == DRONE, y_pred == DRONE
    d_tp = int((is_drone_t & is_drone_p).sum())
    d_prec = d_tp / max(int(is_drone_p.sum()), 1)
    d_rec = d_tp / max(int(is_drone_t.sum()), 1)

    distr = np.isin(y_true, DISTRACTORS)
    false_alarm = float((distr & is_drone_p).sum() / max(int(distr.sum()), 1))
    per_distractor = {
        CRNN_CLASSES[c]: float(cm[c, DRONE] / max(true_n[c], 1)) for c in DISTRACTORS if true_n[c] > 0
    }
    bg_as_drone = float(cm[BACKGROUND, DRONE] / max(true_n[BACKGROUND], 1)) if true_n[BACKGROUND] else None

    return {
        "n": int(len(y_true)),
        "accuracy": float(tp.sum() / max(len(y_true), 1)),
        "macro_precision": float(prec[present].mean()) if present.any() else 0.0,
        "macro_recall": float(rec[present].mean()) if present.any() else 0.0,
        "macro_f1": float(f1[present].mean()) if present.any() else 0.0,
        "per_class": {
            c: {"precision": float(prec[i]), "recall": float(rec[i]), "f1": float(f1[i]),
                "support": int(true_n[i])}
            for i, c in enumerate(CRNN_CLASSES)
        },
        "drone_precision": float(d_prec),
        "drone_recall": float(d_rec),
        "drone_f1": float(2 * d_prec * d_rec / (d_prec + d_rec)) if d_prec + d_rec else 0.0,
        "false_alarm_rate_distractors": false_alarm,
        "distractor_called_drone_rate": per_distractor,
        "background_called_drone_rate": bg_as_drone,
        "confusion_matrix": {"labels": list(CRNN_CLASSES), "rows_true_cols_pred": cm.tolist()},
    }


def score_of(m: dict, name: str) -> float:
    return -m["false_alarm_rate_distractors"] if name == "neg_false_alarm" else m[name]


def print_metrics(tag: str, m: dict):
    print(f"  {tag}: acc {m['accuracy']:.3f}  macro-F1 {m['macro_f1']:.3f}  "
          f"drone P/R/F1 {m['drone_precision']:.3f}/{m['drone_recall']:.3f}/{m['drone_f1']:.3f}  "
          f"distractor->drone {m['false_alarm_rate_distractors']:.3f}")


def print_report(tag: str, m: dict):
    print(f"\n== {tag} ({m['n']} windows) ==")
    print(f"{'class':<12}{'precision':>10}{'recall':>10}{'f1':>10}{'support':>10}")
    for c, v in m["per_class"].items():
        print(f"{c:<12}{v['precision']:>10.3f}{v['recall']:>10.3f}{v['f1']:>10.3f}{v['support']:>10}")
    print("confusion (rows = true, cols = predicted):")
    labels = m["confusion_matrix"]["labels"]
    print(" " * 12 + "".join(f"{lab[:9]:>10}" for lab in labels))
    for lab, row in zip(labels, m["confusion_matrix"]["rows_true_cols_pred"], strict=False):
        print(f"{lab:<12}" + "".join(f"{v:>10}" for v in row))
    print_metrics("summary", m)


# --------------------------------------------------------------------------- loops


def to_device(batch, device):
    crops, kin, mask, y = batch
    crops = crops.to(device, non_blocking=True).float().div_(255.0)
    return crops, kin.to(device, non_blocking=True), mask.to(device, non_blocking=True), \
        y.to(device, non_blocking=True)


@torch.no_grad()
def evaluate(model, loader, device, amp: bool, max_batches: int = 0) -> tuple[dict, float]:
    model.eval()
    ys, ps, loss_sum, n = [], [], 0.0, 0
    for bi, batch in enumerate(loader):
        if max_batches and bi >= max_batches:
            break
        crops, kin, mask, y = to_device(batch, device)
        with torch.autocast(device.type, enabled=amp):
            logits = model(crops, kin, mask)
        loss_sum += F.cross_entropy(logits.float(), y, reduction="sum").item()
        n += len(y)
        ys.append(y.cpu().numpy())
        ps.append(logits.argmax(1).cpu().numpy())
    if n == 0:
        raise RuntimeError("evaluation split is empty")
    return classification_metrics(np.concatenate(ys), np.concatenate(ps)), loss_sum / n


def lr_factor(step: int, total: int, warmup: int) -> float:
    if step < warmup:
        return (step + 1) / max(warmup, 1)
    progress = (step - warmup) / max(total - warmup, 1)
    return 0.02 + 0.98 * 0.5 * (1 + math.cos(math.pi * min(progress, 1.0)))


def main(argv=None):
    a = parse_args(argv)
    seed_everything(a.seed)
    device = pick_device(a.device)
    amp = a.amp and device.type == "cuda"
    if device.type == "cuda":
        torch.backends.cudnn.benchmark = True
    a.out.mkdir(parents=True, exist_ok=True)
    print(f"device {device}  amp {amp}")

    train_ds = SequenceDataset(a.data / "train", a.seq_len, train=True)
    val_ds = SequenceDataset(a.data / "val", a.seq_len, train=False)
    test_ds = SequenceDataset(a.data / "test", a.seq_len, train=False) \
        if (a.data / "test" / "index.csv").exists() else None

    counts = np.bincount(train_ds.labels, minlength=NUM_CLASSES)
    print("train windows per class:", dict(zip(CRNN_CLASSES, counts.tolist(), strict=False)))
    print(f"val windows {len(val_ds)}" + (f"  test windows {len(test_ds)}" if test_ds else ""))
    if (counts == 0).any():
        print("WARNING: classes with no training data:",
              [c for c, n in zip(CRNN_CLASSES, counts, strict=False) if n == 0])

    # Inverse-frequency weights (sqrt-damped so tiny classes are not over-repeated).
    inv = np.where(counts > 0, 1.0 / np.sqrt(np.maximum(counts, 1)), 0.0)
    class_w = inv / inv[counts > 0].mean()

    loader_kw = dict(batch_size=a.batch_size, num_workers=a.workers, pin_memory=device.type == "cuda",
                     worker_init_fn=worker_init, persistent_workers=a.workers > 0)
    if a.balance == "sampler":
        sample_w = class_w[np.array(train_ds.labels)]
        sampler = WeightedRandomSampler(torch.as_tensor(sample_w, dtype=torch.double),
                                        num_samples=len(train_ds), replacement=True)
        train_dl = DataLoader(train_ds, sampler=sampler, drop_last=True, **loader_kw)
    else:
        train_dl = DataLoader(train_ds, shuffle=True, drop_last=True, **loader_kw)
    if len(train_dl) == 0:
        sys.exit(f"not enough training windows ({len(train_ds)}) for batch size {a.batch_size}")
    val_dl = DataLoader(val_ds, shuffle=False, **loader_kw)
    test_dl = DataLoader(test_ds, shuffle=False, **loader_kw) if test_ds else None
    loss_w = torch.tensor(class_w, dtype=torch.float32, device=device) if a.balance == "loss" else None

    cfg = CRNNConfig(seq_len=a.seq_len, crop_size=int(train_ds[0][0].shape[-1]), backbone=a.backbone,
                     hidden=a.hidden, layers=a.layers, bidirectional=not a.unidirectional,
                     dropout=a.dropout)
    model = CRNN(cfg, pretrained=a.pretrained).to(device)
    mean, std = kin_stats(train_ds)
    model.kin_mean.copy_(mean.to(device))
    model.kin_std.copy_(std.to(device))
    n_params = sum(p.numel() for p in model.parameters())
    print(f"model {a.backbone} + GRU({cfg.hidden}x{cfg.layers}, bi={cfg.bidirectional})  "
          f"{n_params / 1e6:.2f}M params")

    opt = torch.optim.AdamW(
        [{"params": list(model.backbone_parameters()), "lr": a.lr * a.backbone_lr_mult, "base": a.backbone_lr_mult},
         {"params": model.head_parameters(), "lr": a.lr, "base": 1.0}],
        weight_decay=a.weight_decay,
    )
    scaler = torch.amp.GradScaler(device.type, enabled=amp)
    steps_per_epoch = min(len(train_dl), a.max_batches) if a.max_batches else len(train_dl)
    total_steps = steps_per_epoch * a.epochs
    warmup_steps = int(steps_per_epoch * a.warmup_epochs)

    start_epoch, best, best_epoch, step = 1, -float("inf"), 0, 0
    if a.resume:
        ck = torch.load(a.resume, map_location=device, weights_only=False)
        model.load_state_dict(ck["model"])
        opt.load_state_dict(ck["optimizer"])
        scaler.load_state_dict(ck["scaler"])
        start_epoch, best, best_epoch = ck["epoch"] + 1, ck["best"], ck["best_epoch"]
        step = (start_epoch - 1) * steps_per_epoch
        print(f"resumed from {a.resume} at epoch {start_epoch}")

    hist_path = a.out / "history.csv"
    hist_fields = ["epoch", "lr", "train_loss", "train_acc", "val_loss", "val_accuracy", "val_macro_f1",
                   "val_drone_precision", "val_drone_recall", "val_drone_f1", "val_false_alarm", "seconds"]
    if not a.resume or not hist_path.exists():
        with open(hist_path, "w", newline="") as fh:
            csv.writer(fh).writerow(hist_fields)

    for epoch in range(start_epoch, a.epochs + 1):
        t0 = time.time()
        model.train()
        frozen = epoch <= a.freeze_backbone_epochs and a.pretrained
        for p_ in model.backbone_parameters():
            p_.requires_grad_(not frozen)
        if frozen:
            model.backbone.eval()  # keep BatchNorm statistics of the pretrained net

        loss_sum, correct, seen = 0.0, 0, 0
        for bi, batch in enumerate(train_dl):
            if a.max_batches and bi >= a.max_batches:
                break
            for g in opt.param_groups:
                g["lr"] = a.lr * g["base"] * lr_factor(step, total_steps, warmup_steps)
            crops, kin, mask, y = to_device(batch, device)
            if a.augment:
                crops, kin = augment(crops, kin)
            with torch.autocast(device.type, enabled=amp):
                logits = model(crops, kin, mask)
            loss = F.cross_entropy(logits.float(), y, weight=loss_w, label_smoothing=a.label_smoothing)
            opt.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            if a.grad_clip:
                scaler.unscale_(opt)
                torch.nn.utils.clip_grad_norm_(model.parameters(), a.grad_clip)
            scaler.step(opt)
            scaler.update()
            step += 1
            loss_sum += loss.item() * len(y)
            correct += (logits.argmax(1) == y).sum().item()
            seen += len(y)

        vm, vloss = evaluate(model, val_dl, device, amp, a.max_batches)
        secs = time.time() - t0
        lr_now = opt.param_groups[1]["lr"]
        print(f"epoch {epoch:3d}/{a.epochs}  loss {loss_sum / seen:.4f}  acc {correct / seen:.3f}  "
              f"val_loss {vloss:.4f}  lr {lr_now:.2e}  {secs:.0f}s" + ("  [backbone frozen]" if frozen else ""))
        print_metrics("val", vm)
        with open(hist_path, "a", newline="") as fh:
            csv.writer(fh).writerow([epoch, f"{lr_now:.3e}", f"{loss_sum / seen:.5f}", f"{correct / seen:.4f}",
                                     f"{vloss:.5f}", f"{vm['accuracy']:.4f}", f"{vm['macro_f1']:.4f}",
                                     f"{vm['drone_precision']:.4f}", f"{vm['drone_recall']:.4f}",
                                     f"{vm['drone_f1']:.4f}", f"{vm['false_alarm_rate_distractors']:.4f}",
                                     f"{secs:.1f}"])

        score = score_of(vm, a.select_metric)
        if score > best:
            best, best_epoch = score, epoch
            run_args = {k: str(v) if isinstance(v, Path) else v for k, v in vars(a).items()}
            save_checkpoint(a.out / "best.pt", model, epoch=epoch, val_metrics=vm, args=run_args)
            print(f"  new best {a.select_metric} = {score:.4f} -> best.pt")
        save_checkpoint(a.out / "last.pt", model, epoch=epoch, best=best, best_epoch=best_epoch,
                        optimizer=opt.state_dict(), scaler=scaler.state_dict(), config_full=asdict(cfg))
        if epoch - best_epoch >= a.patience:
            print(f"early stop: no {a.select_metric} improvement for {a.patience} epochs")
            break

    # Final report with the best weights.
    ck = torch.load(a.out / "best.pt", map_location=device, weights_only=False)
    model.load_state_dict(ck["model"])
    results = {"best_epoch": best_epoch, "select_metric": a.select_metric}
    results["val"], _ = evaluate(model, val_dl, device, amp)
    print_report(f"VAL  (best epoch {best_epoch})", results["val"])
    if test_dl:
        results["test"], _ = evaluate(model, test_dl, device, amp)
        print_report("TEST", results["test"])
    (a.out / "metrics.json").write_text(json.dumps(results, indent=2))
    print(f"\nsaved {a.out / 'best.pt'} and {a.out / 'metrics.json'}")
    print("next: python ml/crnn/evaluate_pipeline.py --clips <test clips> --detector <yolo.pt> "
          f"--crnn {a.out / 'best.pt'}   (IoU, mAP@50:95, precision, recall)")


if __name__ == "__main__":
    main()
