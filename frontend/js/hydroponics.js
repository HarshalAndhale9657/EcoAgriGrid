// Wait for Firebase to load and config to be set
document.addEventListener("DOMContentLoaded", () => {
    const DB = iotApp.database();

    // ── Active node (mutable) ────────────────────────────
    let NODE_ID = "node_02";

    // Track all active Firebase listeners so we can detach on node switch
    let _activeRefs = [];

    function dbOn(path, event, cb) {
        const ref = DB.ref(path);
        ref.on(event, cb);
        _activeRefs.push({ ref, event });
        return ref;
    }
    function dbOnLimited(path, event, limit, cb) {
        const ref = DB.ref(path).limitToLast(limit);
        ref.on(event, cb);
        _activeRefs.push({ ref, event });
        return ref;
    }

    function detachAllListeners() {
        _activeRefs.forEach(({ ref, event }) => ref.off(event));
        _activeRefs = [];
    }

    function getPaths() {
        return {
            SENSOR_PATH:   `hydroponics/${NODE_ID}/sensors`,
            DEVICES_PATH:  `hydroponics/${NODE_ID}/devices`,
            SETTINGS_PATH: `hydroponics/${NODE_ID}/settings`,
            LOGS_PATH:     `hydroponics/${NODE_ID}/ai_logs`,
            ALERTS_PATH:   `hydroponics/${NODE_ID}/alerts`,
            STATUS_PATH:   `hydroponics/${NODE_ID}/system_status`,
            QUEUE_PATH:    `hydroponics/${NODE_ID}/command_queue`,
        };
    }

    // ── Populate node dropdown from Firebase ─────────────
    DB.ref("hydroponics/nodes").once('value', (snap) => {
        const nodes = snap.val();
        const select = document.getElementById('nodeSwitcher');
        if (!nodes || !select) return;

        select.innerHTML = ''; // clear default
        Object.entries(nodes).forEach(([nid, cfg]) => {
            if (!cfg || !cfg.active) return;
            const opt = document.createElement('option');
            opt.value = nid;
            opt.textContent = `Node: ${cfg.label || nid}`;
            if (nid === NODE_ID) opt.selected = true;
            select.appendChild(opt);
        });
    });

    // ── Node switch handler ───────────────────────────────
    document.getElementById('nodeSwitcher').addEventListener('change', (e) => {
        NODE_ID = e.target.value;
        // Reset chart
        chartLabels = [];
        chartData = { ph: [], ec: [], water_temp: [], air_temp: [], humidity: [], water_level: [] };
        if (chartInstance) chartInstance.update();

        detachAllListeners();
        attachListeners(); // re-wire to new node

        Toastify({ text: `🌿 Switched to ${NODE_ID}`, style: { background: '#50c878' }, duration: 2500 }).showToast();
    });

    let chartInstance = null;
    const MAX_DATA_POINTS = 20;
    let chartLabels = [];
    let chartData = { ph: [], ec: [], water_temp: [], air_temp: [], humidity: [], water_level: [] };
    let activeModalSensor = null;
    let modalChartInstance = null;

    initChart();
    attachListeners();
    initChatbot();

    document.getElementById("connStatus").innerText = "Connected to Realtime Network";
    document.getElementById("connStatus").style.color = "#50c878";

    function attachListeners() {
        const { SENSOR_PATH, DEVICES_PATH, SETTINGS_PATH, LOGS_PATH,
                ALERTS_PATH, STATUS_PATH, QUEUE_PATH } = getPaths();

        // 0. Listen for Crop Profile Details
        dbOn(`hydroponics/${NODE_ID}/crop_details`, 'value', (snap) => {
            const cropData = snap.val();
            if (cropData) {
                document.getElementById('cropName').innerText = cropData.crop || "Unknown Crop";
                document.getElementById('cropLocation').innerText = cropData.location || "Unknown Zone";
                document.getElementById('plantingDate').innerText = cropData.planting_date || "--";
                
                const cropImg = document.getElementById('cropImage');
                if(cropImg && cropData.crop) {
                    cropImg.src = `images/${cropData.crop.toLowerCase()}.png`;
                    cropImg.style.display = 'block';
                    cropImg.onerror = () => { cropImg.style.display = 'none'; };
                }
            } else {
                document.getElementById('cropName').innerText = "Unknown Crop";
                document.getElementById('cropLocation').innerText = "Unknown Zone";
                document.getElementById('plantingDate').innerText = "--";
                if(document.getElementById('cropImage')) document.getElementById('cropImage').style.display = 'none';
            }
        });

        // 1. Listen for sensor updates
        dbOn(SENSOR_PATH, 'value', (snapshot) => {
            const data = snapshot.val();
            if(data) updateGauges(data);
        });

        // 2. Listen for mode changes
        dbOn(SETTINGS_PATH + "/automation_mode", 'value', (snap) => {
            const mode = snap.val() || "ADVISORY";
            document.querySelectorAll('.mode-btn').forEach(b => b.classList.remove('active'));
            const btn = document.querySelector(`.mode-btn[data-mode="${mode}"]`);
            if(btn) btn.classList.add('active');
            document.getElementById('agentStatusBadge').innerText = `Agent: ${mode}`;
        });

        // 2b. Listen for system_status — show health badge in header
        dbOn(STATUS_PATH, 'value', (snap) => {
            const st = snap.val();
            if (!st) return;
            const badge = document.getElementById('agentStatusBadge');
            const icons = { OPTIMAL: '🟢', WARNING: '🟡', ACTION_TAKEN: '🔴' };
            const colors = { OPTIMAL: '#50c878', WARNING: '#f59e0b', ACTION_TAKEN: '#ef4444' };
            const icon = icons[st.overall] || '⚪';
            const color = colors[st.overall] || '#888';
            let label = `${icon} ${st.overall.replace('_', ' ')}`;
            if (st.active_issues && st.active_issues.length > 0) {
                label += ` — ${st.active_issues[0]}`;
            } else if (st.last_action) {
                label += ` — ${st.last_action}`;
            }
            badge.innerText = label;
            badge.style.borderColor = color;
            badge.style.color = color;
        });

        // 3. Listen for device statuses
        dbOn(DEVICES_PATH, 'value', (snap) => {
            const devices = snap.val();
            if(devices) renderDevices(devices);
        });

        // 4. Listen for AI Logs
        dbOnLimited(LOGS_PATH, 'value', 15, (snap) => {
            const logs = snap.val();
            if(logs) renderLogs(logs);
        });

        // Handle Mode Buttons Clicks
        document.querySelectorAll('.mode-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const mode = e.target.getAttribute('data-mode');
                DB.ref(SETTINGS_PATH).update({ automation_mode: mode });
                Toastify({ text: `AI Agent switched to ${mode}`, style: { background: "#50c878" } }).showToast();
            });
        });

        // 5. Listen for Alerts
        let isFirstAlertFetch = true;
        DB.ref(ALERTS_PATH).limitToLast(1).on('child_added', (snap) => {
            if(isFirstAlertFetch) return; // Skip initial load
            const alertData = snap.val();
            if(alertData) {
                Toastify({ 
                    text: `⚠️ ALERT: ${alertData.type} (Value: ${alertData.value})`, 
                    style: { background: "#e74c3c" },
                    duration: 7000,
                    close: true
                }).showToast();
            }
        });
        DB.ref(ALERTS_PATH).once('value', () => { isFirstAlertFetch = false; });

        // 6. Gauge Click Listeners for Modal
        document.querySelectorAll('.sensor-card.clickable').forEach(card => {
            card.addEventListener('click', (e) => {
                const sensor = e.currentTarget.getAttribute('data-sensor');
                openModal(sensor);
            });
        });

        document.getElementById('closeModalBtn').addEventListener('click', () => {
            document.getElementById('graphModal').classList.remove('active');
            activeModalSensor = null;
        });

        // 7. SEMI_AUTO: Watch command_queue for pending approvals
        //    FIX: Use orderByChild+startAt so Firebase only sends commands
        //    created AFTER this page load — historical commands are never replayed.
        let approvalCmdKey = null;
        // QUEUE_PATH already destructured from getPaths() above
        const PAGE_LOAD_TS = Math.floor(Date.now() / 1000); // Unix seconds at page load
        const STALE_THRESHOLD_SEC = 300; // 5 minutes — extra safety net

        DB.ref(QUEUE_PATH)
            .orderByChild('created_at')
            .startAt(PAGE_LOAD_TS)
            .on('child_added', (snap) => {
                const cmd = snap.val();
                if (!cmd || cmd.status !== 'WAITING_CONFIRMATION') return;

                // Safety net: reject anything older than 5 min (handles clock skew)
                const cmdAge = PAGE_LOAD_TS - (cmd.created_at || 0);
                if (cmdAge > STALE_THRESHOLD_SEC) return;

                approvalCmdKey = snap.key;
                const actionLabel = cmd.action || 'COMMAND';
                const deviceLabel = (cmd.device || 'Unknown Device').replace(/_/g, ' ');

                document.getElementById('approvalDevice').innerText = `🔌 ${deviceLabel}`;
                document.getElementById('approvalAction').innerText = actionLabel;
                document.getElementById('approvalReasoning').innerText = cmd.reasoning || 'AI determined this action is required.';
                document.getElementById('approvalDuration').innerText = cmd.duration_sec ? `⏱ Duration: ${cmd.duration_sec} seconds` : '';
                document.getElementById('approvalModal').classList.add('active');
            });

        document.getElementById('approvalApproveBtn').addEventListener('click', () => {
            if (!approvalCmdKey) return;
            DB.ref(`${QUEUE_PATH}/${approvalCmdKey}`).update({ status: 'PENDING' });
            DB.ref(`hydroponics/${NODE_ID}/ai_logs`).push({
                message: `User APPROVED command: ${approvalCmdKey}`,
                timestamp: Math.floor(Date.now() / 1000)
            });
            Toastify({ text: '✅ Command Approved! ESP32 will execute shortly.', style: { background: '#50c878' }, duration: 4000 }).showToast();
            document.getElementById('approvalModal').classList.remove('active');
            approvalCmdKey = null;
        });

        document.getElementById('approvalRejectBtn').addEventListener('click', () => {
            if (!approvalCmdKey) return;
            DB.ref(`${QUEUE_PATH}/${approvalCmdKey}`).update({ status: 'REJECTED' });
            DB.ref(`hydroponics/${NODE_ID}/ai_logs`).push({
                message: `User REJECTED command: ${approvalCmdKey}`,
                timestamp: Math.floor(Date.now() / 1000)
            });
            Toastify({ text: '❌ Command Rejected.', style: { background: '#e74c3c' }, duration: 4000 }).showToast();
            document.getElementById('approvalModal').classList.remove('active');
            approvalCmdKey = null;
        });
    }

    function updateGauges(data) {
        const thresholds_local = {
            ph: { min: 5.5, max: 7.0 },
            ec: { min: 0.5, max: 3.5 },
            water_temp: { min: 15, max: 30 },
            air_temp: { min: 15, max: 35 },
            humidity: { min: 30, max: 80 }
        };

        const setVal = (id, statusId, raw, decimals, thKey) => {
            if (raw === undefined || raw === null) return;
            const val = parseFloat(raw);
            document.getElementById(id).innerText = val.toFixed(decimals);
            const el = document.getElementById(statusId);
            if (el && thKey) {
                const t = thresholds_local[thKey];
                if (t) {
                    el.className = 'sensor-status';
                    if (val < t.min || val > t.max) {
                        el.classList.add(val < t.min * 0.8 || val > t.max * 1.2 ? 'danger' : 'warning');
                    }
                }
            }
        };

        if(data.ph_sensor) setVal('val-ph','status-ph', data.ph_sensor.value, 2, 'ph');
        if(data.ec_sensor) setVal('val-ec','status-ec', data.ec_sensor.value, 2, 'ec');
        if(data.water_temp_sensor) setVal('val-wtemp','status-wtemp', data.water_temp_sensor.value, 1, 'water_temp');
        if(data.air_temp_sensor) setVal('val-atemp','status-atemp', data.air_temp_sensor.value, 1, 'air_temp');
        if(data.humidity_sensor) setVal('val-humidity','status-humidity', data.humidity_sensor.value, 1, 'humidity');
        if(data.water_level_sensor) setVal('val-wlevel','status-wlevel', data.water_level_sensor.value, 1, null);

        // Update Chart array
        const now = new Date().toLocaleTimeString();
        chartLabels.push(now);
        chartData.ph.push(data.ph_sensor ? data.ph_sensor.value : 0);
        chartData.ec.push(data.ec_sensor ? data.ec_sensor.value : 0);
        chartData.water_temp.push(data.water_temp_sensor ? data.water_temp_sensor.value : 0);
        chartData.air_temp.push(data.air_temp_sensor ? data.air_temp_sensor.value : 0);
        chartData.humidity.push(data.humidity_sensor ? data.humidity_sensor.value : 0);
        chartData.water_level.push(data.water_level_sensor ? data.water_level_sensor.value : 0);

        if(chartLabels.length > MAX_DATA_POINTS) {
            chartLabels.shift();
            for(let key in chartData) chartData[key].shift();
        }
        if(chartInstance) chartInstance.update('none'); 
        if(modalChartInstance && activeModalSensor) updateModalChart(activeModalSensor);
    }

    function initChart() {
        const ctx = document.getElementById('hydroChart').getContext('2d');
        chartInstance = new Chart(ctx, {
            type: 'line',
            data: {
                labels: chartLabels,
                datasets: [
                    {
                        label: 'pH Level',
                        data: chartData.ph,
                        borderColor: '#ff9ff3',
                        backgroundColor: 'rgba(255, 159, 243, 0.1)',
                        fill: true,
                        tension: 0.4,
                        yAxisID: 'y'
                    },
                    {
                        label: 'EC (mS/cm)',
                        data: chartData.ec,
                        borderColor: '#48dbfb',
                        backgroundColor: 'rgba(72, 219, 251, 0.1)',
                        fill: true,
                        tension: 0.4,
                        yAxisID: 'y1'
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: { type: 'linear', display: true, position: 'left', title: {display:true, text:'pH', color:'#fff'} },
                    y1: { type: 'linear', display: true, position: 'right', grid: { drawOnChartArea: false }, title: {display:true, text:'EC', color:'#fff'} }
                },
                plugins: {
                    legend: { labels: { color: '#fff' } }
                }
            }
        });
    }

    function openModal(sensor) {
        activeModalSensor = sensor;
        const modal = document.getElementById('graphModal');
        const titleEl = document.getElementById('modalSensorTitle');
        const ctx = document.getElementById('modalChart').getContext('2d');
        
        const sensorTitles = {
            ph: "pH Level History", ec: "EC (mS/cm) History",
            water_temp: "Water Temperature History", air_temp: "Air Temperature History",
            humidity: "Humidity History", water_level: "Water Level History"
        };
        const sensorColors = {
            ph: "#ff9ff3", ec: "#48dbfb",
            water_temp: "#1dd1a1", air_temp: "#ff6b6b",
            humidity: "#54a0ff", water_level: "#00d2d3"
        };
        
        titleEl.innerText = sensorTitles[sensor] || "Sensor History";
        if(modalChartInstance) modalChartInstance.destroy();
        
        modalChartInstance = new Chart(ctx, {
            type: 'line',
            data: {
                labels: chartLabels,
                datasets: [{
                    label: sensorTitles[sensor] || "Value",
                    data: chartData[sensor],
                    borderColor: sensorColors[sensor] || '#50c878',
                    backgroundColor: (sensorColors[sensor] || '#50c878') + '20',
                    fill: true,
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: { 
                    y: { 
                        type: 'linear', display: true,
                        ticks: { color: '#fff' }, title: { display:false } 
                    },
                    x: { ticks: { color: '#fff' } }
                },
                plugins: { legend: { labels: { color: '#fff' } } }
            }
        });
        
        modal.classList.add('active');
    }

    function updateModalChart(sensor) {
        if(!modalChartInstance) return;
        modalChartInstance.data.labels = chartLabels;
        modalChartInstance.data.datasets[0].data = chartData[sensor];
        modalChartInstance.update('none');
    }

    function renderDevices(devices) {
        const list = document.getElementById('deviceList');
        list.innerHTML = "";
        
        // Render only registered devices 
        Object.keys(devices).forEach(devName => {
            const attr = devices[devName];
            if (!attr.present) return; // Skip if hardware is not attached
            
            const state = attr.state || "OFF";
            const isChecked = state === "ON" ? "checked" : "";
            const displayName = devName.replace(/_/g, ' ');
            
            let html = `
            <div class="device-item">
                <div class="device-info">
                    <h4>${displayName}</h4>
                </div>
                <label class="switch">
                    <!-- Bind the click event correctly -->
                    <input type="checkbox" ${isChecked} onchange="toggleDevice('${devName}', this.checked)">
                    <span class="slider"></span>
                </label>
            </div>`;
            list.innerHTML += html;
        });
    }

    // Global toggle function for the HTML inline handler
    window.toggleDevice = function(devName, isOn) {
        const newState = isOn ? "ON" : "OFF";
        DB.ref(`${DEVICES_PATH}/${devName}`).update({ state: newState });
        Toastify({ text: `Set ${devName.replace(/_/g, ' ')} to ${newState}`, style: { background: "#48dbfb" } }).showToast();
        // Also inform the AI Agent that a manual override happened
        DB.ref(LOGS_PATH).push({
            message: `User overridden device ${devName} to ${newState}`,
            timestamp: Math.floor(Date.now() / 1000)
        });
    };

    function renderLogs(logs) {
        const list = document.getElementById('aiLogs');
        list.innerHTML = "";
        const logArray = Object.values(logs).sort((a,b) => b.timestamp - a.timestamp);
        logArray.forEach(log => {
            let t = new Date(log.timestamp * 1000).toLocaleTimeString();
            const isAdvisory = log.message && log.message.includes('[ADVISORY]');
            const isWarning = log.message && (log.message.includes('too high') || log.message.includes('too low') || log.message.includes('Anomaly'));
            const msgClass = isAdvisory ? 'advisory' : isWarning ? 'warning' : '';
            list.innerHTML += `<div class="log-entry"><span class="log-time">${t}</span><span class="log-message ${msgClass}">${log.message}</span></div>`;
        });
    }

    function initChatbot() {
        const chatBtn = document.getElementById('chatWidgetBtn');
        const chatPanel = document.getElementById('chatPanel');
        const chatClose = document.getElementById('chatCloseBtn');
        const chatSend = document.getElementById('chatSendBtn');
        const chatInput = document.getElementById('chatInput');
        const chatBody = document.getElementById('chatBody');

        if(!chatBtn) return;

        chatBtn.addEventListener('click', () => chatPanel.classList.add('active'));
        chatClose.addEventListener('click', () => chatPanel.classList.remove('active'));

        const sendChatMessage = async () => {
            const msg = chatInput.value.trim();
            if(!msg) return;

            // Add user bubble
            const userHtml = `<div class="chat-bubble chat-user">${msg}</div>`;
            chatBody.insertAdjacentHTML('beforeend', userHtml);
            chatInput.value = "";
            chatBody.scrollTop = chatBody.scrollHeight;

            // Add loading bubble
            const loadId = 'load-' + Date.now();
            const loadHtml = `<div class="chat-bubble chat-ai" id="${loadId}">Thinking...</div>`;
            chatBody.insertAdjacentHTML('beforeend', loadHtml);
            chatBody.scrollTop = chatBody.scrollHeight;

            try {
                // Ensure this URL matches backend API endpoint
                const res = await fetch("http://localhost:8080/hydro/chat", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({ node_id: NODE_ID, message: msg })
                });
                
                const data = await res.json();
                document.getElementById(loadId).innerText = data.reply || "Done.";
                
                if(data.commands && data.commands.length > 0) {
                    data.commands.forEach(c => {
                        const cmdHtml = `<div style="font-size:11px; color:#50c878; margin-top:5px;">[EXECUTED ${c.action} on ${c.device}]</div>`;
                        document.getElementById(loadId).insertAdjacentHTML('beforeend', cmdHtml);
                    });
                }
            } catch(e) {
                document.getElementById(loadId).innerText = "Error reaching AI backend.";
            }
            chatBody.scrollTop = chatBody.scrollHeight;
        };

        chatSend.addEventListener('click', sendChatMessage);
        chatInput.addEventListener('keypress', (e) => {
            if(e.key === 'Enter') sendChatMessage();
        });
    }
});
