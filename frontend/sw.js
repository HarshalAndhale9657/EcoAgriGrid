/* =========================================================
   EcoAgriGrid Service Worker — sw.js
   Handles background push notifications from Firebase Cloud Messaging.
   This file MUST be in the root of the frontend directory (not in /js/).
   ========================================================= */

// Import FCM service worker scripts
importScripts('https://www.gstatic.com/firebasejs/10.9.0/firebase-app-compat.js');
importScripts('https://www.gstatic.com/firebasejs/10.9.0/firebase-messaging-compat.js');

// Initialize Firebase in the service worker
firebase.initializeApp({
    apiKey: "AIzaSyABU206gxQUHe5QXZy44clpVyLf0P_wlzo",
    authDomain: "ecoagrigrid-iot.firebaseapp.com",
    projectId: "ecoagrigrid-iot",
    storageBucket: "ecoagrigrid-iot.firebasestorage.app",
    messagingSenderId: "166938166934",
    appId: "1:166938166934:web:3eb31cb0145429936ca4b7"
});

const messaging = firebase.messaging();

// Handle background messages (tab not in focus)
messaging.onBackgroundMessage((payload) => {
    console.log('[SW] Background push received:', payload);

    const { title, body, icon, badge, tag } = payload.notification || {};
    const data = payload.data || {};

    const notificationOptions = {
        body: body || 'EcoAgriGrid alert',
        icon: icon || '/images/hydro_ai_agent.png',
        badge: badge || '/images/hydro_ai_agent.png',
        tag: tag || 'hydro-alert',       // deduplicates: same tag replaces old notification
        vibrate: [200, 100, 200],
        requireInteraction: data.critical === 'true', // stay until dismissed if critical
        data: {
            url: data.url || '/hydroponics.html'
        },
        actions: [
            { action: 'view', title: '📊 View Dashboard' },
            { action: 'dismiss', title: 'Dismiss' }
        ]
    };

    self.registration.showNotification(
        title || '🌱 EcoAgriGrid Alert',
        notificationOptions
    );
});

// Handle notification click — open dashboard
self.addEventListener('notificationclick', (event) => {
    event.notification.close();

    if (event.action === 'dismiss') return;

    const targetUrl = event.notification.data?.url || '/hydroponics.html';

    event.waitUntil(
        clients.matchAll({ type: 'window', includeUncontrolled: true })
            .then((clientList) => {
                for (const client of clientList) {
                    if (client.url.includes('hydroponics') && 'focus' in client) {
                        return client.focus();
                    }
                }
                return clients.openWindow(targetUrl);
            })
    );
});
