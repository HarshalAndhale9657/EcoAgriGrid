<div align="center">
  <img src="https://img.shields.io/badge/Status-Production_Ready-success?style=for-the-badge&logo=appveyor" />
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue?style=for-the-badge&logo=python" />
  <img src="https://img.shields.io/badge/OpenAI-GPT--4o--mini-black?style=for-the-badge&logo=openai" />
  <img src="https://img.shields.io/badge/Firebase-Realtime_DB-orange?style=for-the-badge&logo=firebase" />
  <h1>🌱 EcoAgriGrid</h1>
  <h3>AI-Powered, Autonomous Hydroponics Control Center</h3>
  <p>Winning hackathon project transforming rigid hardware automation into context-aware, LLM-driven agricultural intelligence.</p>
</div>

---

## 📖 The Problem: Fragile "Dumb" Automation

By 2050, global food demand will increase by **60%**, while traditional agriculture already consumes **70% of the world's freshwater**. Controlled Environment Agriculture (CEA), like hydroponics, uses **90% less water** and yields **10x more produce**.

**The Catch:** Hydroponics is unforgiving. A sudden deviation in pH or Electrical Conductivity (EC) can cause root death within 24 hours. Current industrial systems rely on rigid `If-This-Then-That` microcontroller logic. 
- ❌ **Blind Dosing:** If a sensor drifts, traditional systems continuously dump acid into the reservoir, poisoning the crop.
- ❌ **Overwhelming Alerts:** Farmers face alert fatigue, receiving raw data instead of actionable solutions.
- ❌ **Yield Loss:** Automation misfires result in a 20-30% annual crop loss for medium-scale farmers.

## ✨ The Solution: EcoAgriGrid

**EcoAgriGrid** fundamentally abstracts decision-making away from the hardware. It turns IoT microcontrollers (ESP32) into **Thin Clients** that simply stream telemetry and execute API commands. The heavy lifting is routed to our highly decoupled Python backend powered by the **GPT-4o** Large Language Model.

The AI analyzes complex multi-variable telemetry, references biological crop profiles, and generates exact JSON commands to correct anomalies—replicating the real-time decisions of an expert agronomist.

### 🌟 Key Capabilities
- 🧠 **Context-Aware LLM Engine:** Instead of triggering an alarm, the AI understands the biological context (e.g., "EC is 4.0, max is 3.0 mS/cm") and generates precise corrective commands (`DOSE fresh_water_pump for 10s`).
- 🛡️ **3-Tiered Autonomy:**
  - **Advisory:** AI suggests actions in logs.
  - **Semi-Auto:** Commands are queued as `WAITING_CONFIRMATION` pending human approval on the dashboard.
  - **Full-Auto:** Closed-loop, zero-touch operational control.
- 🌍 **Infinitely Scalable Multi-Node Support:** Auto-discovers new greenhouse zones via Firebase registry, dynamically spinning up parallel AI worker threads.
- 📱 **Real-Time PWA Dashboard:** Responsive web interface connecting directly to Firebase for sub-second live telemetry, historic Chart.js overlays, and manual hardware overrides.
- ⏰ **Smart Pre-Condition Scheduling:** Cron jobs that logically check sensor states before executing (e.g., check water level before morning nutrient cycle).
- 🔔 **FCM Push Notifications:** Background browser alerts for critical anomalies.

---

## 🏗️ System Architecture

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

## 🛠️ Tech Stack
- **AI/Logic:** Python 3, OpenAI GPT-4o-mini API
- **Realtime Broker:** Firebase Realtime Database & Admin SDK
- **Frontend:** HTML5/CSS3, Vanilla JavaScript, Chart.js, Toastify
- **Hardware Integrations:** ESP32, DHT22 (Air), DS18B20 (Water), Analog pH/EC sensors

---

## 🚀 Quick Setup

### 1. Cloud & Database Configuration
1. Create a Firebase project with **Realtime Database** & **Cloud Messaging**.
2. Generate a Service Account Key JSON.
3. Import `firebase_hydro_import.json` into your Realtime Database root to structure your initial farm configuration.

### 2. Microservice Backend
```bash
git clone https://github.com/HarshalAndhale9657/EcoAgriGrid.git
cd EcoAgriGrid

# Setup virtual environment
python -m venv venv
source venv/Scripts/activate # Windows
# source venv/bin/activate # Mac/Linux

# Install dependencies
pip install -r requirements.txt

# Create .env file with your credentials
# OPENAI_API_KEY=your_key
# FIREBASE_CREDENTIALS_PATH=ecoagrigrid-iot-firebase-adminsdk.json

# Start the AI Agent Service
python backend/main.py
```

### 3. Frontend Dashboard
Serve the `frontend/` directory using any static web server (Vercel, Netlify, or a local Live Server). Ensure `js/firebase-config.js` is populated with your public Firebase web config.

---

## 🔮 Future Roadmap (Scaling from Hackathon to Enterprise)
- [ ] **Predictive Yield Analysis:** Export sensor/fault history to BigQuery for long-term ML regression models.
- [ ] **Computer Vision Integration:** Incorporate ESP32-CAM streams so the AI can detect leaf tip burn or necrosis before chemical sensors register EC spikes.
- [ ] **Mesh Networking:** Allow offline hardware communication for deep-rural greenhouses with intermittent internet.

<br/>
<div align="center">
  <i>Built with ❤️ for sustainable agriculture and next-gen hardware abstraction.</i>
</div>
