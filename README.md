# EcoAgriGrid

A control centre for hydroponic farms where an LLM (GPT-4o-mini) reads sensor data from Firebase, compares it with crop-specific thresholds and proposes pump and light commands. Built to explore replacing fixed if-this-then-that rules with context-aware decisions that sit behind safety checks and optional human approval.

## What it does

- **LLM decision loop:** every 60 seconds, per node, the backend sends sensors, available hardware, thresholds, crop info and safety state to GPT-4o-mini and gets back a JSON status summary plus commands (`DOSE`, `TURN_ON`, `TURN_OFF`) with reasoning.
- **Three autonomy modes:** `ADVISORY` (log only), `SEMI_AUTO` (commands wait in the queue as `WAITING_CONFIRMATION` for approval on the dashboard) and `AUTO`.
- **Rule-based safety layer:** emergency stop, dry-run protection when the tank sensor is disconnected, and sensor-failure handling run outside the LLM (`backend/safety_agent.py`).
- **Crop profiles and schedules:** thresholds are synced from `backend/crop_profiles.json` (5 crops); scheduled tasks such as a morning nutrient dose only fire if a sensor check confirms they are needed.
- **Dashboard and chat:** a static web dashboard with live readings, Chart.js history, manual overrides, push notifications (FCM) and a chat widget backed by a small Flask API (`POST /hydro/chat`).
- **Multi-node:** nodes registered under `hydroponics/nodes` in Firebase each get their own agent and scheduler thread.

## How it works

```mermaid
graph LR
  ESP[ESP32 node or mock simulator] -->|telemetry| FB[(Firebase Realtime DB)]
  FB --> AG[Python agent: safety rules + GPT-4o-mini]
  AG -->|commands / logs| FB
  FB <--> UI[Web dashboard]
  UI -->|chat| API[Flask :8080]
  API --> AG
```

The hardware side is not in this repo: `backend/mock_hardware_simulator.py` stands in for an ESP32 by executing queued commands and writing results back.

## Quickstart

Requires Python 3.10+, a Firebase project (Realtime Database, Cloud Messaging) and an OpenAI API key.

```bash
git clone https://github.com/HarshalAndhale9657/EcoAgriGrid.git
cd EcoAgriGrid
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
# import firebase_hydro_import.json into your Realtime Database root, add a .env, then
python backend/main.py                             # agent + chat API on :8080
```

Serve `frontend/` with any static server (or `firebase.json` hosting) after putting your own web config in `frontend/js/firebase-config.js`. The chat widget calls `http://localhost:8080`.

| Variable | Purpose | Default |
|---|---|---|
| `OPENAI_API_KEY` | GPT-4o-mini calls | none |
| `FIREBASE_CREDENTIALS_PATH` | Firebase Admin service-account JSON (keep out of git) | `ecoagrigrid-iot-firebase-adminsdk.json` |
| `FIREBASE_DATABASE_URL` | Realtime Database URL | project default in `backend/main.py` |

## Tech stack

Python, OpenAI API (GPT-4o-mini), Firebase Realtime Database and Admin SDK, APScheduler-style threaded schedulers, Flask, vanilla JS with Chart.js and Toastify, ESP32 sensors (DHT22, DS18B20, analog pH/EC) as the intended hardware.

## Limitations

- Not validated on a real farm; the repo contains no firmware and the demonstrated hardware path is the simulator.
- LLM output is only loosely validated, so use `ADVISORY` or `SEMI_AUTO` before trusting `AUTO` with real pumps.
- The dashboard needs the Firebase project and its rules to be set up by you; `firebase-config.js` holds the author's public web config.
- Only `node_02` has sample data; there are no automated tests (`test_history*.py` are manual scripts).

## License

[MIT](LICENSE)
