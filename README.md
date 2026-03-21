# 🌱 EcoAgriGrid: AI-Powered Hydroponics Control Center

<div align="center">
  <h3>Intelligent, multi-node, autonomous hydroponics management powered by the Gemini LLM.</h3>
</div>

<br />

## 📖 Overview

The **EcoAgriGrid Hydroponics AI Agent** is a production-ready, highly decoupled system for managing commercial and personal hydroponics setups. Rather than relying on hardcoded C++ logic on microcontrollers, this project turns the ESP32 into a "Thin Client" that simply streams sensor data and executes commands. 

The heavy lifting—anomaly detection, crop-specific thresholding, cross-sensor analysis, and decision-making—is handled by a Python-based AI Backend powered by the **Gemini Large Language Model**.

---

## 🚨 The Problem Statement: The Fragility of Modern Hydroponics

### 1. The Global Agricultural Context
By 2050, global food demand is projected to increase by **60%**, yet traditional soil-based agriculture already consumes **70% of the world's freshwater** and is increasingly disrupted by climate change. Controlled Environment Agriculture (CEA), specifically hydroponics, offers a sustainable alternative: it utilizes up to **90% less water** and yields **10x more produce** per acre. 

### 2. The Bottleneck: Rigid Automation & Yield Loss
Despite its immense potential, hydroponics is a highly volatile and unforgiving environment. Because crops grow in water rather than soil, the system lacks natural chemical buffering. A sudden deviation in pH or Electrical Conductivity (EC) can cause irreversible nutrient lockout or root death within **24 to 48 hours**.

Currently, **over 80%** of automated hydroponic systems rely on traditional, rigid microcontroller logic (e.g., `if pH < 5.5 then Turn_On_Pump()`). This "dumb automation" creates severe negative impacts:
- **Catastrophic Blind Dosing:** Rule-based systems lack contextual awareness. If a sensor drifts, gets dirty, or disconnects, a traditional controller will relentlessly dump acid or nutrients into the water reservoir to "fix" the false reading, effectively poisoning the entire crop. 
- **Yield Destruction:** Due to delayed human intervention, sensor anomalies, and automation misfires, small-to-medium hydroponic farmers report annual crop losses averaging **20% to 30%**.
- **Alert Fatigue & Operational Paralysis:** Existing IoT setups bombard growers with raw data alerts (e.g., "Warning: Temp High"). The farmer must stop working, manually interpret the data, calculate the required correction, and travel to the greenhouse to fix it. This creates a massive bottleneck for scaling operations.

**The Solution Gap:** The industry desperately needs to move beyond passive monitoring and rigid rules. It requires a resilient, **context-aware AI agent** capable of analyzing complex multi-sensor telemetry, understanding crop-specific biology, and safely calculating exact corrective commands autonomously—replicating the real-time decisions of an expert agronomist.

---

## ✨ Key Features & Capabilities

- 🧠 **LLM-Driven Anomaly Resolution**: The system doesn't just trigger an alarm; it analyzes the context (e.g., *EC is 4.0, max is 3.0 mS/cm*) and generates the exact JSON command needed to fix it (e.g., `DOSE fresh_water_pump for 10 seconds`).
- 🤖 **3-Tiered Automation Modes**:
  - **ADVISORY**: The AI leaves text suggestions in the log but touches no hardware.
  - **SEMI-AUTO (Human-in-the-Loop)**: The AI queues commands as `WAITING_CONFIRMATION`. The user must click "Approve" on the web dashboard before the ESP32 executes them.
  - **FULL AUTO**: Commands are immediately sent to the ESP32 for execution.
- 🌍 **Dynamic Multi-Node Support**: Capable of managing an infinite number of independent grow zones. The backend auto-discovers nodes from the Firebase registry and spins up parallel AI agents for each one.
- 📱 **Real-Time Web Dashboard**: A responsive, vanilla JS/CSS frontend connecting directly to Firebase. Features live telemetry, interactive charts, and a hardware override panel.
- ⏰ **Smart Sensor-Aware Scheduled Tasks**: Go beyond blind cron jobs. Schedule a `morning_nutrient_topup`, and the AI will check if the EC actually needs topping up before dosing.
- 🔔 **FCM Browser Push Notifications**: Get notified of anomalies instantly, even when the dashboard tab is closed.
- 🛡️ **Anti-Spam & Cooldowns**: Built-in cooling periods prevent the AI from repeatedly dumping nutrients into the tank while waiting for the water to mix.

---

## 🏗️ Architecture

The entire system revolves around **Firebase Realtime Database** acting as the single source of truth/message broker.

```text
┌──────────────┐         reads telemetry          ┌──────────────────┐
│              │ ───────────────────────────────> │                  │
│ ESP32 Node 1 │    Firebase Realtime Database    │ Python Backend   │
│ (Thin Client)│ <─────────────────────────────── │ (AI Agent / LLM) │
│              │         writes commands          │                  │
└──────────────┘                                  └──────────────────┘
       ^                                                   ^
       │                 reads real-time data              │
       │               receives push alerts                │
       └───────────────────────────────────────────────────┘
                       ┌──────────────────┐
                       │                  │
                       │   Web Dashboard  │
                       │    (Frontend)    │
                       │                  │
                       └──────────────────┘
```

---

## 📂 Component Breakdown

### 1. The Python Backend (`backend/`)
- **`main.py`**: The standalone microservice entry point. Initializes Firebase and starts the background agent loops.
- **`hydro_agent_loop.py`**: The main heartbeat. Runs every 60 seconds per node. Pulls sensors, checks thresholds, and flags anomalies.
- **`crop_profiles.json`**: The central biological intelligence database. Contains optimum thresholds for different crops natively synced to Firebase.
- **`ai_decision_engine.py`**: Constructs the prompt for Gemini when an anomaly is found, asking it to generate a corrective action.
- **`task_scheduler.py`**: Reads "cron-like" jobs from Firebase and executes them, but only if the sensor conditions (e.g., `check_sensor: ec`, `check_below_min: true`) are met.
- **`push_notifier.py`**: Uses the Firebase Admin SDK to send FCM push alerts to registered browser clients.
- **`command_cooldown.py`**: Enforces a time lock on specific devices (e.g., nutrient pumps) so the AI doesn't double-dose before the water mixes.

### 2. The Web Frontend (`frontend/`)
- **`hydroponics.html / css / js`**: A dark-mode, mobile-responsive dashboard. Includes a node-switching dropdown that instantly detaches and reattaches Firebase listeners without reloading the page.
- **`sw.js` & `notifications.js`**: Service worker implementation for receiving background Firebase Cloud Messaging (FCM) payloads.
- **`Chart.js`**: Renders live historical trend overlays for pH and EC.
- **`Toastify.js`**: Used for non-intrusive UI alerts when switching nodes or modes.

### 3. The ESP32 Hardware
- Acts as a dumb terminal. 
- Loops through sensors (pH gravity analog, EC, DS18B20 Water Temp, DHT22 Air Temp/Humidity) and pushes `currentState` to Firebase.
- Subscribes to `hydroponics/node_id/command_queue`. When a new `PENDING` command arrives, it parses the JSON (`device`, `action`, `duration_sec`), drives the GPIO relay HIGH for the requested duration, and marks the command as `SUCCESS`.

---

## 🚀 Installation & Setup

### 1. Firebase Setup
You need a Firebase project with:
1. **Realtime Database** enabled.
2. **Cloud Messaging (FCM V1)** enabled.
3. A Service Account Key JSON.

### 2. Database Structure Initialization
Import the provided JSON blueprint into your Firebase root to set up the necessary schema:
```text
hydroponics/
  nodes/
    node_02/          <-- Node registry (Add more here)
  node_02/
    crop_details/     <-- Crop info: name, location, planting date
    sensors/          <-- Hardware pushes here
    devices/          <-- Hardware reads/updates state here
    command_queue/    <-- AI pushes commands here
    scheduled_tasks/  <-- Smart crons
```

### 3. Backend Setup
```bash
python -m venv venv
source venv/Scripts/activate  # (Windows) or 'source venv/bin/activate' (Mac/Linux)
pip install -r requirements.txt
python backend/main.py
```
*Note: Ensure your `.env` contains your `GEMINI_API_KEY`s and Firebase config path.*

### 4. Frontend Setup
Deploy the `frontend/` folder to any static host (Vercel, Netlify, GitHub Pages, or serve it directly via the Flask backend routes). Update `js/firebase-config.js` with your Firebase web configuration credentials.

---

## 🔮 Roadmap

- [x] Multi-node dynamic discovery.
- [x] Notification permission flow and push alerts.
- [x] Sensor-aware scheduled tasks preventing blind dosing.
- [x] Mobile-responsive UI overhaul.
- [ ] **Data Logging Pipeline**: Export 30-day historical `sensor_fault` data to BigQuery for long-term yield analysis.
- [ ] **Computer Vision**: Integrate ESP32-CAM images with Gemini Vision to detect tip burn or leaf necrosis before sensors catch EC spikes.
