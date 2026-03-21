import os
import firebase_admin
from firebase_admin import credentials, db
from dotenv import load_dotenv

load_dotenv()
cred_path = os.getenv("FIREBASE_CREDENTIALS_PATH", "ecoagrigrid-iot-firebase-adminsdk.json")
cred = credentials.Certificate(cred_path)
db_url = os.getenv("FIREBASE_DATABASE_URL", "https://ecoagrigrid-iot-default-rtdb.asia-southeast1.firebasedatabase.app/")
firebase_admin.initialize_app(cred, {'databaseURL': db_url})

nodes = ["node_02", "node_03", "node_1"]
for idx, node_id in enumerate(nodes):
    ref = db.reference(f"hydroponics/{node_id}/crop_details")
    ref.set({
        "crop": "Lettuce" if "2" in node_id else ("Tomatoes" if "3" in node_id else "Basil"),
        "location": "Main Greenhouse Zone " + str(idx + 1),
        "planting_date": "2026-03-01",
        "expected_harvest": "2026-04-15"
    })
print("Successfully injected crop_details into all nodes!")
