import json
import urllib.request
import urllib.error

data = json.dumps({
    "node_id": "node_02",
    "message": "What changes made in last 1 hour?"
}).encode('utf-8')

req = urllib.request.Request(
    'http://localhost:8080/hydro/chat', 
    data=data, 
    headers={'Content-Type': 'application/json'}
)

try:
    with urllib.request.urlopen(req) as response:
        result = json.loads(response.read().decode())
        print("BOT REPLY:\n", result.get("reply"))
        print("COMMANDS:\n", result.get("commands"))
except urllib.error.URLError as e:
    print("Error:", e)
