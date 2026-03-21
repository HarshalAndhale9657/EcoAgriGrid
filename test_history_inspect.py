import os
import firebase_admin
from firebase_admin import credentials, db
from dotenv import load_dotenv
import json

load_dotenv()
cred = credentials.Certificate(os.getenv("FIREBASE_CREDENTIALS_PATH", "ecoagrigrid-iot-firebase-adminsdk.json"))
if not firebase_admin._apps:
    firebase_admin.initialize_app(cred, {
        'databaseURL': os.getenv("FIREBASE_DATABASE_URL", "https://ecoagrigrid-iot-default-rtdb.firebaseio.com/")
    })

history = db.reference("hydroponics/node_02/sensor_history").get()
print("raw history:", json.dumps(history, indent=2))
