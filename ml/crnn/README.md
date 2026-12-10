# C-RNN track classifier

The YOLO detector looks at one frame at a time, so a distant drone and a bird can look the same.
The C-RNN looks at a **track**: the last 16 crops of one object plus how its box moves. It then
decides `drone | bird | airplane | helicopter | background`. Birds flap and weave, planes fly
straight at constant speed, and drones hover and stop abruptly. Tracks the C-RNN calls
`background` are dropped, which removes the detector's clutter false positives.

```
frame -> YOLO26 -> ByteTrack -> per-track buffer (crops + kinematics) -> C-RNN -> final label
                                                       |
                         MobileNetV3 per crop -> GRU over time (+ motion features) -> attention -> classes
```

## Files

| File | Purpose |
|---|---|
| `common.py` | Classes, motion features, cropping, the `CRNN` model, dataset, `load_crnn()` |
| `build_sequences.py` | Labelled clips/videos → 16-frame track windows (`.npz` + `index.csv`) |
| `train_crnn.py` | Trains the C-RNN, picks the best epoch, writes `best.pt` + `metrics.json` |
| `evaluate_pipeline.py` | YOLO alone vs. YOLO + C-RNN: **IoU, mAP@50:95, precision, recall** |
| `metrics.py` | COCO-style box metrics (unit-tested in `tests/`) |
| `tests/make_synthetic_clips.py` | Fake sky clips for a 2-minute smoke test |

## Data layout

```
ml/data/clips/{train,val,test}/<clip_id>/images/000001.jpg
ml/data/clips/{train,val,test}/<clip_id>/labels/000001.txt   # "<cls> <cx> <cy> <w> <h> [track_id]"
ml/data/videos/{train,val,test}/<class_name>/*.mp4           # optional: one class per video
```

Class ids default to `0 drone, 1 bird, 2 airplane, 3 helicopter`. Use `--names` to remap
another dataset's ids, e.g. `--names bird,drone`. Splits are by clip, so frames of one video
never end up in both train and test. If there are no split folders, clips are split 70/15/15
automatically.

## Run

```bash
pip install -r ml/requirements.txt

# 1. windows from ground-truth tracks
python ml/crnn/build_sequences.py --clips ml/data/clips --out ml/data/sequences --source gt
# 2. (recommended, once the detector is trained) add the detector's own tracks, incl. its
#    false positives labelled "background"
python ml/crnn/build_sequences.py --clips ml/data/clips --out ml/data/sequences \
    --source detector --weights ml/checkpoints/detector.pt --tag det_
#    class-labelled videos without boxes (e.g. bird footage) also work in detector mode:
python ml/crnn/build_sequences.py --videos ml/data/videos --out ml/data/sequences \
    --source detector --weights ml/checkpoints/detector.pt --tag vid_

# 3. train (RTX 3060 6 GB: defaults fit; lower --batch-size if you hit out-of-memory)
python ml/crnn/train_crnn.py --data ml/data/sequences --out ml/checkpoints/crnn_v1

# 4. judge the whole pipeline on test clips
python ml/crnn/evaluate_pipeline.py --clips ml/data/clips/test \
    --detector ml/checkpoints/detector.pt --crnn ml/checkpoints/crnn_v1/best.pt \
    --out ml/reports/pipeline_eval.json
```

Smoke test, no real data needed:

```bash
python ml/crnn/tests/make_synthetic_clips.py --out /tmp/synth
python ml/crnn/build_sequences.py --clips /tmp/synth --out /tmp/seq
python ml/crnn/train_crnn.py --data /tmp/seq --out /tmp/ckpt --epochs 5 --batch-size 16
python -m pytest ml/crnn/tests
```

### Kaggle / Colab

Turn on a GPU and internet (for ImageNet weights), clone the repo, and upload
`ml/data/sequences` as a Kaggle dataset (or build it in the notebook):

```bash
!git clone https://github.com/<you>/drona-kavach && cd drona-kavach && pip install -q ultralytics
!python ml/crnn/train_crnn.py --data /kaggle/input/<your-sequences> --out /kaggle/working/crnn_v1 \
    --batch-size 64 --workers 4
```

If the session times out, continue with `--resume /kaggle/working/crnn_v1/last.pt`.

## Metrics

| Where | Metric | Meaning |
|---|---|---|
| `evaluate_pipeline.py` | **mAP@50:95** | Mean AP over IoU thresholds 0.50–0.95: finds the objects *and* boxes them tightly |
| | mAP@50 | Same at the loose IoU 0.5 |
| | **Precision** | Of the boxes shown at `--conf`, how many are correct (IoU ≥ 0.5, right class) |
| | **Recall** | Of the real objects, how many were found |
| | **IoU** | Mean IoU of the correct boxes (how tight the boxes are) |
| | bird/airplane/helicopter called drone | **The false-alarm rate the C-RNN exists to reduce** |
| `train_crnn.py` | per-class precision / recall / F1, confusion matrix | Track-level classification quality |
| | drone precision / recall, distractor→drone rate | Same questions, per track window |

The C-RNN classifies tracks and does not draw boxes. So IoU and mAP only apply to the full
pipeline, which `evaluate_pipeline.py` measures with the detector alone and with the C-RNN added.
Both columns use the same tracker output, so the difference between them is the C-RNN's
contribution. The README's headline numbers should come from this script on the held-out test split.

## Public data to start with

- Svanström et al., *A dataset for multi-sensor drone detection* (IR/visible video of drones,
  birds, airplanes, helicopters + audio)
- Anti-UAV (RGB + IR drone tracking videos with per-frame boxes)
- Drone-vs-Bird Detection Challenge (77 videos; access on request)
- Roboflow Universe drone-vs-bird sets, BirDrone (images: detector training only, no motion)
