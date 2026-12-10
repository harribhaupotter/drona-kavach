# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Layout

Monorepo, being rebuilt from a MAHA Hackathon Challenge 1.0 prototype (April 2025, team project). The first two commits are snapshots of the hackathon code with their original dates; the old separate repos in `../drona kavach/` are kept only for reference.

- `apps/web/`: Next.js dashboard (still the hackathon code: mock data only, not connected to the API yet)
- `services/api/`: hackathon backend scripts (`main.py` FastAPI YOLO `/detect`, `summarizer.py` Flask Whisper+Gemini, `train_model.py`), due to be restructured
- `ml/crnn/`: the C-RNN track classifier (new, working, tested)
- `data/samples/`: local media, gitignored

The roadmap is `docs/ROADMAP.md`. Phases: Phase 1 makes the resume claims true (live webcam → WebSocket → API, GPU/CPU fallback, config via env), Phase 2 covers detector + C-RNN, Phase 3 friendly/unauthorized, Phase 4 passive sensors, Phase 5 prop features, Phase 6 polish.

## ML (`ml/crnn/`)

```bash
pip install -r ml/requirements.txt                    # torch/torchvision, opencv, ultralytics, pytest
python -m pytest ml/crnn/tests                        # metric unit tests
python -m pytest ml/crnn/tests/test_metrics.py::test_perfect_predictions   # single test
# end-to-end smoke test on synthetic clips
python ml/crnn/tests/make_synthetic_clips.py --out /tmp/synth
python ml/crnn/build_sequences.py --clips /tmp/synth --out /tmp/seq
python ml/crnn/train_crnn.py --data /tmp/seq --out /tmp/ckpt --epochs 5 --batch-size 16
python ml/crnn/evaluate_pipeline.py --clips /tmp/synth/test --detector yolo26n.pt --crnn /tmp/ckpt/best.pt
```

How the pieces fit:
- Pipeline: YOLO26 detector → ByteTrack → per-track buffer of 16 crops + kinematics → C-RNN → final class, with `background` meaning "drop the box". Detector classes are `drone, bird, airplane, helicopter` (`common.DETECTOR_CLASSES`); the C-RNN adds `background` (`common.CRNN_CLASSES`). Class order is part of the checkpoint contract (`load_crnn` checks it).
- `common.py` is the single source for the model, the kinematics features and cropping. `build_sequences.py` (training data) and `evaluate_pipeline.py` (inference) must produce identical inputs: kinematics are computed over the track history, not the window alone (eval keeps `seq_len + 2` boxes for that). If you change a feature, both change together, and old `.npz` windows and checkpoints become invalid.
- Kinematics standardisation (`kin_mean`/`kin_std`) is computed from the train split and stored as model buffers inside the checkpoint.
- Horizontal-flip augmentation must also negate `vx`, `ax`, `sin_turn` and mirror `cx` (`KIN_HFLIP_NEGATE`, `KIN_CX`).
- Splits are by clip, never by window, to prevent leakage.

**Models are judged by IoU, mAP@50:95, precision and recall.** These are box metrics, so they come from `evaluate_pipeline.py` (detector alone vs. detector + C-RNN, sharing the same tracker output). `train_crnn.py` reports track-level per-class precision/recall/F1 and the distractor→drone false-alarm rate. `metrics.py` implements COCO-style 101-point AP.

## Domain rules

A drone is **friendly** only if it matches an approved flight authorization: registered identity (Remote ID serial / MAC), operator, mission type, **scheduled time window**, **approved airspace boundary (polygon)** and **maximum altitude**. Flying outside the window, above the ceiling, outside its boundary or inside a no-fly zone makes it **unauthorized even if the hardware is registered**. A visual drone with no electronic ID is unauthorized.

Active countermeasures (jamming, spoofing, DEW, smoke, net drone) are illegal for civilians: UI-only simulations, clearly labelled.

## Web (`apps/web/`)

```bash
npm install && npm run dev   # http://localhost:3000
npm run lint && npm run build
```

- Works as a single page: `app/page.tsx` switches sections via Navbar's `onNavClick`, importing the other `page.tsx` files as components (planned: real routes).
- `react-leaflet` must be loaded with `next/dynamic` + `ssr: false`.
- shadcn primitives live in `components/ui/`; project components in `components/ui/customComponents/`.

## Backend (`services/api/`, legacy)

`main.py` hard-pins CUDA and loads `runs/detect/train/weights/best.pt`, which doesn't exist. `summarizer.py` reads `GEMINI_API_KEY` from the environment (a key was once hardcoded in the hackathon code; never reintroduce literals). Config is meant to go through `.env`, see `.env.example`.
