# Drona Kavach

A real-time drone-threat monitoring system. Camera frames go through a YOLO26 detector and a
ByteTrack tracker. A **C-RNN track classifier** then separates drones from birds, planes and
helicopters by how they move, which cuts false alarms. Detected drones are judged **friendly or
unauthorized** against approved flight plans: time window, operator, mission, airspace boundary
and altitude ceiling. The dashboard shows live detections, a map, alerts and network/RF sensor data.

> Status: being rebuilt from a hackathon prototype into a production-grade project.
> See [docs/ROADMAP.md](docs/ROADMAP.md).

## Origins

Drona Kavach began at **MAHA Hackathon Challenge 1.0** (April 2025), a Government of
Maharashtra IT Department hackathon run with the Digital India BHASHINI Division.
Our team of four (Ayush Bangar, Harsh Antarkar, Varun Bramhankar and Shreyas Pathak)
cleared the screening stages and was selected as a **Grand Finale finalist**, presenting
the anti-drone system at the finale in Mumbai. This repository rebuilds that prototype
into a production-grade system.

## Repository layout

```
apps/web/          Next.js dashboard
services/api/      FastAPI inference + events API (being restructured)
services/sensors/  passive sensor agents: Wi-Fi / Remote ID / acoustic (planned)
ml/                detector + C-RNN training, evaluation, model cards
infra/             Docker / compose (planned)
docs/              architecture, screenshots
```

## Model quality

Judged on held-out test clips with `ml/crnn/evaluate_pipeline.py`, using **IoU, mAP@50:95,
precision and recall** for the detector alone vs. detector + C-RNN. Results will be published
here once training on real data is complete.

## Quick start (ML smoke test)

```bash
pip install -r ml/requirements.txt
python ml/crnn/tests/make_synthetic_clips.py --out /tmp/synth
python ml/crnn/build_sequences.py --clips /tmp/synth --out /tmp/seq
python ml/crnn/train_crnn.py --data /tmp/seq --out /tmp/ckpt --epochs 5 --batch-size 16
```

Configuration lives in `.env` (copy `.env.example`). Secrets are never committed.

## Legal note

Receiving broadcast Remote ID and reading Wi-Fi management frames is passive. RF jamming, GPS
spoofing and other active countermeasures are illegal for civilians in India and most other
countries, so they appear in the dashboard **only as labelled simulations**.
