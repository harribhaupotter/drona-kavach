# Drona Kavach: from hackathon prototype to a production-grade showcase

## Context

Drona Kavach began as a team project at MAHA Hackathon Challenge 1.0 (April 2025), where it reached the Grand Finale. The project description claims:

1. A real-time drone-threat dashboard with **live webcam frame capture**, aerial object detection and **network traffic analysis**.
2. An inference API with **GPU/CPU fallback**, annotated evidence images, **configurable model weights** and a **secure, deployment-ready configuration**.

The main selling point is YOLO detection plus a **C-RNN that rejects false positives** such as birds and planes. The goal is to make every claim true, keep the ideas that were only mock-ups visible as clearly labelled simulations, and then extend the system into a multi-sensor defence platform.

### What exists today vs. the claims

| Claim | Reality in code |
|---|---|
| Live webcam capture | `app/live-cam/page.tsx` shows grey placeholder boxes. No camera access, no calls to the backend. |
| Aerial object detection | `main.py` `/detect` works only if the weights exist. They don't: `best.pt` and `drone_dataset/` are missing. `ultralytics` and `opencv` are missing from `requirements.txt`. |
| C-RNN false-positive filter | **Does not exist** anywhere. |
| Network traffic analysis | `app/network/page.tsx` shows hardcoded chart numbers. |
| GPU/CPU fallback | Hard-pinned to `cuda`, so it crashes on machines without a GPU. |
| Configurable weights | Paths are hardcoded. |
| Secure config | Gemini key was hardcoded in `summarizer.py` (now read from the environment). CORS allows `*`. No authentication, no environment variables. |
| Map, timeline, alerts | All mock data. "Send Police Alert" only adds a row to React state. |
| Actions/Analysis cards | Buttons with no handlers: RF jamming, GPS spoofing, MAC blacklist, DEW, smoke screen, security drone, trace operator, forensics, reports, risk assessment. |
| Summarizer | Separate Flask app on port 8002, with temp-file collisions. It works only with ffmpeg installed and a valid key. |

Bugs that also need fixing: `/detect` stops at the first COCO "drone", but COCO has no drone class, so that branch never fires. Routing is a single page that imports `page.tsx` files. The `actions/` and `analysis/` routes duplicate components that are inlined in `app/page.tsx`. The page title is still "Create Next App". `test_main.http` is stale.

---

## Phase 0: Safety and repo setup (done)

1. **Secrets audit:** the hardcoded Gemini key was removed (it is read from `.env`), the tree was scanned clean with gitleaks, and a gitleaks pre-commit hook blocks new secrets.
2. Create the **`drona-kavach` monorepo** as a fresh repo. The hackathon code is imported as two snapshot commits carrying their original April 2025 dates:
   ```
   apps/web/            Next.js dashboard
   services/api/        FastAPI: detection, events, fusion, alerts, reports
   services/sensors/    standalone sensor agents (wifi/remote-id, audio, rf)
   ml/                  training notebooks + scripts, dataset configs, model cards
   infra/               docker-compose, Dockerfiles
   docs/                architecture diagram, screenshots, demo GIF
   .github/workflows/   CI
   ```
3. Add a root `README.md` (architecture diagram, demo video, quick start), `.env.example` + `scripts/init_env.py` (generates local secrets), no license until the team decides, `CLAUDE.md` (moved from the parent folder), pre-commit hooks, and `.gitignore` entries for weights, datasets and `.env`.

---

## Phase 1: Make every resume claim true (core fix)

### Backend: `services/api`
- **Tooling:** Python 3.12, `uv` (pyproject + lockfile), `ruff` (lint and format), `pyright`, `pytest` + `httpx`. Replace the bloated `requirements.txt`: drop the unused vertexai, moviepy, transformers and similar packages.
- **Structure:** `app/main.py` (app factory), `core/config.py` (pydantic-settings), `api/routes/*`, `ml/detector.py`, `db/`, `schemas/`.
- **Config (`pydantic-settings`, `.env`):** `MODEL_PATH`, `DEVICE=auto|cuda|cpu`, `CONF_THRESHOLD`, `IMG_SIZE`, `CORS_ORIGINS`, `GEMINI_API_KEY`, `DATABASE_URL`, `JWT_SECRET`, alert channel settings.
- **Detector service:** load the model once at startup (FastAPI lifespan). `DEVICE=auto` uses `torch.cuda.is_available()` and falls back to CPU, and an **ONNX export** gives fast CPU inference. Run a single model (the retrained multi-class detector from Phase 2) instead of two. Return *all* detections. Produce annotated evidence JPEGs and save them to disk or object storage with a DB row.
- **Endpoints:**
  - `GET /health`, `GET /ready` (model loaded)
  - `POST /api/v1/detect` (image upload or base64; kept for compatibility)
  - `WS /api/v1/stream`: the browser sends JPEG frames, the server replies with detections and track IDs. This is the "real-time" claim.
  - `GET /api/v1/events`, `GET /api/v1/events/{id}/evidence`
  - `POST /api/v1/alerts` (real notifier, see below), `GET /api/v1/alerts`
- **Persistence:** SQLAlchemy 2 + Alembic. SQLite for local demos, Postgres in docker-compose. Tables: `detection_event`, `track`, `alert`, `zone`, `drone_registry`, `sensor_event`.
- **Security:** CORS allow-list, JWT operator login (one seeded admin is enough), request size limits, rate limiting (`slowapi`), no secrets in code.
- **Summarizer:** merge it into FastAPI as `POST /api/v1/reports`. Gemini (the `google-genai` SDK, current Flash model) writes an incident report from the structured event log. A Whisper transcript of an uploaded clip is optional. Use `tempfile` to avoid file collisions. Delete Flask.

### Frontend: `apps/web`
- Upgrade to **Next.js 16.x / React 19.2**, Tailwind v4, and ESLint 9 flat config run directly (`next lint` was removed in 16). Use Node 24 LTS.
- Replace the switch-based single page with **real App Router routes** and a shared `(dashboard)/layout.tsx` containing the Navbar. Delete the duplicate components.
- **Live Cam:** `getUserMedia` webcam, plus "upload video" and "demo clip" sources for people without a drone. Throttled frame capture (about 5–10 fps) over the WebSocket. A `<canvas>` overlay draws boxes, labels, track IDs and the friendly/unauthorized colour.
- Server data through **TanStack Query** (already a dependency), with a typed client generated from FastAPI's OpenAPI spec (`openapi-typescript`). Validate with Zod.
- Map, Timeline and Alerts read real events. **Drop `mapbox-gl`** and keep Leaflet with free tiles (no key needed). Remove unused dependencies.
- Add a "SIMULATED" badge component for prop features (Phase 5).

### Infrastructure
- Multi-stage Dockerfiles (an API image in CPU and CUDA variants, and a web image). `docker-compose.yml` runs web + api + postgres (+ redis later).
- **GitHub Actions:** lint, typecheck and test for both apps; build Docker images and push to GHCR; Playwright smoke test against compose.
- Weights are hosted on **Hugging Face Hub** (or GitHub Releases) and downloaded at startup or build time, never committed.

---

## Phase 2: The selling point, a detector plus a temporal C-RNN

**Metrics used to judge models: IoU, mAP@50:95, precision, recall.** The detector is judged on them directly. The C-RNN classifies tracks and draws no boxes, so it is judged by the same four metrics on the *whole pipeline*: `ml/crnn/evaluate_pipeline.py` reports detector-only vs. detector + C-RNN on held-out test clips, plus the bird/plane/helicopter→drone confusion rate. `train_crnn.py` additionally reports track-level per-class precision/recall/F1.

**Status:** the C-RNN code is done and smoke-tested in `ml/crnn/` (`common.py`, `build_sequences.py`, `train_crnn.py`, `evaluate_pipeline.py`, `metrics.py` + tests). The next step is data: collect the clip datasets and train the YOLO26 detector, then the C-RNN.

**Hardware:** an RTX 3060 6 GB *is* enough to fine-tune YOLO26n/s at 640 px (batch about 8–16, AMP) and to train the small C-RNN. Use Kaggle (free P100/T4×2, 30 h/week) or Colab for the larger or longer runs and hyperparameter sweeps. Keep every run reproducible with `ml/` scripts plus notebooks that call them.

### Stage A: multi-class detector (Ultralytics **YOLO26**, the current model, NMS-free and edge-oriented)
- Classes: `drone`, `bird`, `airplane`, `helicopter`. Training on the distractor classes explicitly is the first line of false-positive defence.
- Data: Roboflow Universe drone-vs-bird sets, BirDrone, the Svanström multi-sensor dataset (videos of drones, birds, planes and helicopters), and Anti-UAV (IR/RGB). Request access to the Drone-vs-Bird challenge set. Merge them with a script in `ml/data/` (deduplication and class remapping). Keep a held-out test split.
- Export `best.pt` → ONNX (and TensorRT optionally). Publish to HF Hub with a model card (mAP50, mAP50-95, per-class precision and recall, confusion matrix).

### Stage B: tracker + C-RNN track classifier (this is the "C-RNN")
- Run **ByteTrack** (built into Ultralytics: `model.track(...)`) to get a track ID for each object across frames.
- For each track, buffer the last N (about 16) crops and box kinematics (velocity, acceleration, size change).
- **C-RNN:** a small CNN encoder (MobileNetV3/EfficientNet-B0, pretrained) per crop → GRU/LSTM over the sequence, with the kinematics concatenated → `drone | bird | airplane | helicopter | other`. Birds flap and change heading erratically, planes move in straight lines at constant speed, and drones hover and stop abruptly. Temporal motion is exactly what a single-frame YOLO model cannot see.
- Training data: crop sequences built automatically from the labelled videos (Svanström, Anti-UAV, Drone-vs-Bird) using the tracker.
- Final decision = fusion of YOLO class confidence and the C-RNN sequence probability. **Measure it:** report the false-positive rate on bird and plane clips with YOLO alone vs. YOLO + C-RNN. That number is the headline metric for the README.
- Optional extension: an **acoustic CNN** on mel spectrograms (Svanström audio) as a second modality.

---

## Phase 3: Friendly vs. unauthorized drones

**Rule:** a friendly drone has a documented *flight authorization*: time window, operator, mission type and approved airspace boundary. A drone flying outside its scheduled hours, above its permitted altitude, outside its boundary or inside a restricted no-fly zone is **unauthorized even if its hardware is familiar**. Familiar hardware is necessary but never sufficient.

1. **Data model**
   - `drone_registry`: known airframes, keyed by Remote ID serial and/or Wi-Fi/BLE MAC, plus model and owner organisation.
   - `operator`: name, licence/UIN (e.g. DigitalSky RPC number), contact.
   - `flight_authorization`: `drone_id`, `operator_id`, `mission_type` (survey, delivery, security patrol, media, training...), `window_start` / `window_end` (recurring schedules allowed), `boundary` (GeoJSON polygon), `max_altitude_m`, `status` (approved/revoked), approver and notes.
   - `no_fly_zone`: GeoJSON polygon, altitude band, active schedule, severity.
2. **Identity sources:** Remote ID (ASTM F3411 / ASD-STAN over Wi-Fi beacon/NAN and BLE) gives serial, drone position/altitude and operator position. The Wi-Fi sensor gives MAC/OUI. A camera alone gives no identity.
3. **Decision engine** (pure, unit-tested function `assess(track, identity, now)` → `verdict + reasons[]`):
   - no electronic identity on a visually confirmed drone → **UNAUTHORIZED (non-compliant)**
   - identity not in the registry → **UNAUTHORIZED (unknown)**
   - registered, but no *active* authorization covering `now` → **UNAUTHORIZED (outside schedule)**
   - position outside `boundary` → **UNAUTHORIZED (outside approved airspace)**
   - altitude > `max_altitude_m` → **UNAUTHORIZED (above ceiling)**
   - inside any active `no_fly_zone` → **UNAUTHORIZED (restricted zone)**, which always wins, even over an authorization
   - otherwise → **FRIENDLY** (shown with operator and mission)
   Every verdict carries machine-readable reasons (shown in the UI and the incident report). Verdicts are re-evaluated on every position update, so a friendly drone that drifts out of its boundary flips to unauthorized live.
4. **Geometry:** `shapely` on the backend for authoritative point-in-polygon and altitude checks; `@turf/turf` on the frontend only to draw and preview.
5. **UI:** a flight-authorization form (draw the boundary on the Leaflet map, pick window, ceiling, mission, operator), no-fly-zone editor, green/red overlay on live cam, map and timeline, and a verdict panel listing the reasons.
6. **Demo without hardware:** a Remote ID simulator replays scripted flights: an on-plan friendly flight, the same drone outside its hours, the same drone breaching its ceiling, an unknown serial, and a non-broadcasting drone.

---

## Phase 4: Multi-sensor defence with cheap, legal, *passive* sensors

**About the question "detecting RC signals through cameras":** a normal camera cannot see radio signals. Cameras give visual and thermal detection only. RF detection needs a radio receiver. Each sensor below is a small standalone agent in `services/sensors/`. Agents POST `sensor_event`s (or publish to Redis Streams) and the API's **fusion engine** combines them into one threat score per incident.

| Sensor | Hardware (approx. cost) | What it detects | Implementation |
|---|---|---|---|
| Visual | Webcam / IP cam (existing) | Drone shape and motion | Phase 2 pipeline |
| **Wi-Fi monitor** (this becomes the real "network packet analysis") | USB Wi-Fi adapter with monitor mode, e.g. MT7921AU/RTL8812AU (₹1.5–3k) | Beacons and probe requests from Wi-Fi drones (Tello, Parrot, many cheap FPV/toy drones, DJI Wi-Fi models). Drone vendor identified by **MAC OUI** (DJI, Parrot, Ryze...). Wi-Fi Remote ID beacons | `scapy` sniffer on 802.11 **management frames only** (no payload capture). Signal strength (RSSI) used for proximity. Feeds the **MAC Blacklist** (now real) |
| **Remote ID receiver** | ESP32-C3/S3 (₹500), or the phone app OpenDroneID | BLE + Wi-Fi Remote ID: serial, GPS, **operator location** | `opendroneid` firmware/parsers. Powers "Trace Operator" for real |
| **Acoustic** | USB mic / ReSpeaker array (₹1–5k) | Rotor harmonics (drones have distinctive 100 Hz–several kHz tones) | Mel-spectrogram CNN, optional direction of arrival with a mic array |
| **RF spectrum** (optional, advanced) | HackRF One or similar 1 MHz–6 GHz SDR (₹25–35k). An RTL-SDR (₹3k) is cheap but tops out about 1.7 GHz, so it **cannot** see 2.4/5.8 GHz control links | Energy bursts and frequency-hopping patterns on 2.4/5.8 GHz (DJI OcuSync, ELRS, FrSky) | GNU Radio / `pyhackrf` → spectrogram → small CNN (trained on the public DroneRF dataset). Detection only, no decoding |
| Thermal (optional) | FLIR Lepton / TOPDON (₹15–25k) | Night detection; warm motors vs. birds | Same YOLO pipeline on IR (Anti-UAV has IR data) |

**Fusion:** each modality gives a confidence. Incidents are correlated by time window and bearing, and a weighted score is mapped to the threat levels LOW/MED/HIGH/CRITICAL. That drives alerts, the map marker and the timeline. Each sensor's status is shown on a "Sensors" health page. Every agent also has a **replay/simulation mode**, so the full system can be demoed on a laptop with no hardware.

**Legal note (include in the README):** receiving and decoding broadcast Remote ID and reading Wi-Fi management frames is passive. Do **not** capture payloads of networks you don't own. Jamming, spoofing and takeover are illegal for civilians in India (Indian Telegraph/Wireless Telegraphy Acts) and the US (FCC), so they stay simulated.

---

## Phase 5: Prop features, now implemented or honestly simulated

| UI card | Becomes |
|---|---|
| Send Police Alert / Test Alert | **Real:** Telegram bot notifier (the single alert channel). "Test" sends a test message |
| MAC Blacklist | **Real:** CRUD list used by the Wi-Fi sensor |
| Trace Operator | **Real** when Remote ID is present (operator GPS on the map); otherwise "unknown" |
| Incident Reports | **Real:** Gemini-generated incident narrative + evidence images → downloadable PDF |
| Forensic Analysis | **Real:** incident detail page (all sensor events, track replay, evidence gallery) |
| Risk Assessment | **Real:** fusion score history, per-zone heatmap |
| Security Measures | **Real:** zone/geofence editor + detection thresholds |
| Network page | **Real:** Wi-Fi sensor dashboard (devices seen, drone OUIs, RSSI over time) instead of fake Mbps |
| Live Cam grid | **Real:** multiple sources (webcam, uploaded video, RTSP via backend) |
| RF Jamming, GPS Spoofing, Directed Energy, Smoke Screen, Security Drone (Net/Spy) | **SIMULATED countermeasures:** a "response playbook" with a confirmation dialog. It logs the action to the incident timeline and animates the effect on the map. Clearly marked "Simulation: not legal for civilian use" |

---

## Phase 6: Production polish
- Observability: structured JSON logs (`structlog`), Prometheus `/metrics` (inference latency, FPS, queue depth). Sentry is optional.
- Tests: unit tests (detector with a tiny fixture model, fusion rules, registry classification), API tests, Playwright e2e on the demo clip. Target meaningful coverage of the `services/api` core.
- Performance: frame batching, dropping stale frames under load, ONNX Runtime on CPU, an FPS counter on the UI.
- **Demo, not hosting:** no always-on deployment. The system runs locally with `docker compose up`, and a recorded **demo video** (screen capture of live detection, friendly/unauthorized verdicts, map, alerts and simulated sensors) is linked from the README. "Demo mode" (recorded clip + simulated sensors) makes the recording repeatable.
- README: architecture diagram, metrics table (mAP, FP reduction from the C-RNN, FPS on CPU/GPU), demo GIF, legal note, quick start (`docker compose up`).

---

## Keys, tokens and accounts needed

| Item | Needed for | Required? |
|---|---|---|
| **Gemini API key** (new one, Google AI Studio) | Incident report generation | Yes, if reports are kept |
| **Kaggle API token** (`kaggle.json`) | Kaggle notebooks/datasets from the CLI | For training |
| **Roboflow API key** | Downloading drone-vs-bird datasets | For training |
| **Hugging Face token** (write) | Pushing weights + model card to the Hub | Yes |
| Drone-vs-Bird challenge access (request form) | Extra training video | Optional |
| **Telegram bot token + chat ID** (via @BotFather) | Real alerts | Yes, for alerts |
| `JWT_SECRET`, `POSTGRES_PASSWORD` | Auth, DB (self-generated) | Yes (generated locally) |
| GHCR | Docker images | No key: uses the built-in `GITHUB_TOKEN` |
| Map tiles | Leaflet + OSM/CARTO dark tiles | **No key** (drop Mapbox) |

---

## Recommended order and rough effort
1. Phase 0: ½ day
2. Phase 1 with a temporary off-the-shelf drone model from HF/Roboflow, so the pipeline works end to end early: 4–6 days
3. Phase 2 detector + C-RNN training and evaluation: 5–8 days (mostly data wrangling)
4. Phase 3 friendly/unauthorized + Remote ID simulator: 2–3 days
5. Phase 5 props → real/simulated: 3–4 days
6. Phase 4 sensors (Wi-Fi + Remote ID first, then audio; RF/thermal only if you buy hardware): 4–7 days
7. Phase 6 polish and deploy: 2–3 days

## Verification
- `docker compose up` → open the dashboard, log in, choose the demo clip → boxes, track IDs and friendly/unauthorized colours appear. An event is stored, evidence downloads, and the timeline and map update live.
- Unplug the GPU or set `DEVICE=cpu` → the API still serves (ONNX), and `/ready` reports the device.
- Bird/plane clips: `ml/eval.py` prints the false-positive rate for YOLO-only vs. YOLO + C-RNN. The README numbers come from this script.
- Remote ID simulator: an on-plan registered drone → FRIENDLY; the same drone outside its time window, above `max_altitude_m`, outside its boundary or inside a no-fly zone → UNAUTHORIZED with the matching reason; an unknown or missing serial → UNAUTHORIZED; a Telegram alert is received for each unauthorized verdict.
- `ml/crnn/evaluate_pipeline.py` on the test split prints IoU, mAP@50:95, precision and recall for detector vs. detector + C-RNN.
- Wi-Fi sensor (with monitor-mode adapter) near a Tello/phone hotspot named like a drone → appears on the Network page.
- CI green on every PR: ruff, pyright, pytest, eslint, tsc, Playwright.
