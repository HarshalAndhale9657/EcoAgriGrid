// PASTE YOUR FIREBASE CONFIGURATION OBJECT HERE
// This object should contain your actual API keys and project details from Firebase.

const firebaseConfig = {
    apiKey: "AIzaSyAcSYQB6teMZQOztyV4-Y-W0whdEVxx1Ic",
    authDomain: "ecoagrigrid.firebaseapp.com",
    projectId: "ecoagrigrid",
    storageBucket: "ecoagrigrid.firebasestorage.app",
    messagingSenderId: "75284412151",
    appId: "1:75284412151:web:82d231e466249dffa085f2",
    measurementId: "G-X8EE57T9BV"
};

// Initialize Default Firebase App (Used for Authentication across the site)
firebase.initializeApp(firebaseConfig);
const auth = firebase.auth();

// Configure Secondary App specifically for IoT Realtime Database
const iotConfig = {
    apiKey: "AIzaSyABU206gxQUHe5QXZy44clpVyLf0P_wlzo",
    authDomain: "ecoagrigrid-iot.firebaseapp.com",
    databaseURL: "https://ecoagrigrid-iot-default-rtdb.asia-southeast1.firebasedatabase.app",
    projectId: "ecoagrigrid-iot",
    storageBucket: "ecoagrigrid-iot.firebasestorage.app",
    messagingSenderId: "166938166934",
    appId: "1:166938166934:web:3eb31cb0145429936ca4b7",
    measurementId: "G-F67TJ31VRH"
};

// Initialize Secondary App
const iotApp = firebase.initializeApp(iotConfig, "iotApp");