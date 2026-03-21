/**
 * EcoAgriGrid — notifications.js
 * Handles FCM Web Push notification permission, token registration,
 * and forwards the FCM token to the backend for storage in Firebase.
 */

const VAPID_PUBLIC_KEY = ""; // Leave blank — FCM handles this internally via messagingSenderId

// FCM Messaging instance (from the IoT app)
let _messaging = null;

/**
 * Register the service worker and request notification permission.
 * Called on page load from hydroponics.js.
 */
async function initPushNotifications() {
    if (!('serviceWorker' in navigator) || !('Notification' in window)) {
        console.warn('Push notifications not supported in this browser.');
        updateBellUI('unsupported');
        return;
    }

    // Register service worker
    try {
        await navigator.serviceWorker.register('/sw.js');
        console.log('✅ Service worker registered.');
    } catch (err) {
        console.error('SW registration failed:', err);
        return;
    }

    // Update bell based on current permission state (no prompt yet)
    updateBellUI(Notification.permission);
}

/**
 * Called when the user clicks the notification bell button.
 * Requests permission and subscribes to FCM push.
 */
async function requestNotificationPermission() {
    const permission = await Notification.requestPermission();
    updateBellUI(permission);

    if (permission !== 'granted') {
        console.warn('Notification permission denied.');
        return;
    }

    try {
        // Get FCM messaging for iotApp (the hydroponics database app)
        if (!_messaging) {
            _messaging = iotApp.messaging();
        }

        const token = await _messaging.getToken({
            serviceWorkerRegistration: await navigator.serviceWorker.ready
        });

        if (token) {
            console.log('✅ FCM token obtained:', token.substring(0, 20) + '...');
            await saveFCMToken(token);
            showNotifToast('✅ Alerts enabled! You\'ll be notified even when this tab is closed.');
        }
    } catch (err) {
        console.error('FCM token error:', err);
        showNotifToast('⚠️ Could not enable notifications. Check browser settings.', '#e74c3c');
    }
}

/**
 * Save the FCM token to Firebase so the backend can send pushes to it.
 */
async function saveFCMToken(token) {
    const DB = iotApp.database();
    const NODE_ID = "node_02";
    const tokenRef = DB.ref(`hydroponics/${NODE_ID}/push_tokens/${sanitizeTokenKey(token)}`);
    await tokenRef.set({
        token: token,
        registered_at: Math.floor(Date.now() / 1000),
        user_agent: navigator.userAgent.substring(0, 100)
    });
    console.log('📱 FCM token saved to Firebase.');
}

/** Firebase keys can't have . / # $ [ ] */
function sanitizeTokenKey(token) {
    return token.replace(/[.#$[\]]/g, '_').substring(0, 100);
}

/** Update the notification bell icon in the header */
function updateBellUI(permission) {
    const bell = document.getElementById('notifBell');
    if (!bell) return;

    const states = {
        'granted':     { icon: '🔔', title: 'Notifications enabled',  color: '#50c878' },
        'denied':      { icon: '🔕', title: 'Notifications blocked',   color: '#e74c3c' },
        'default':     { icon: '🔔', title: 'Enable push alerts',      color: '#888'    },
        'unsupported': { icon: '🚫', title: 'Not supported',           color: '#555'    }
    };
    const s = states[permission] || states['default'];
    bell.innerHTML = s.icon;
    bell.title = s.title;
    bell.style.color = s.color;
    bell.style.borderColor = s.color;
}

function showNotifToast(msg, bg = '#50c878') {
    if (typeof Toastify !== 'undefined') {
        Toastify({ text: msg, style: { background: bg }, duration: 5000 }).showToast();
    }
}
