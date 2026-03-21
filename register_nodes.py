import os
import firebase_admin
from firebase_admin import credentials, db
from dotenv import load_dotenv

load_dotenv()
cred_path = os.getenv("FIREBASE_CREDENTIALS_PATH", "ecoagrigrid-iot-firebase-adminsdk.json")
cred = credentials.Certificate(cred_path)
db_url = os.getenv("FIREBASE_DATABASE_URL", "https://ecoagrigrid-iot-default-rtdb.asia-southeast1.firebasedatabase.app/")
firebase_admin.initialize_app(cred, {'databaseURL': db_url})

nodes_ref = db.reference("hydroponics/nodes")

nodes_ref.update({
    "node_03": {
        "active": True,
        "label": "Node 03",
        "crop": "Unknown",
        "location": "Unknown"
    },
    "node_1": {
        "active": True,
        "label": "Node 1",
        "crop": "Unknown",
        "location": "Unknown"
    }
})
print("Successfully registered node_03 and node_1.")
