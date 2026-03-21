import json
import os
from openai import OpenAI
from dotenv import load_dotenv
from firebase_admin import db
from command_queue_writer import push_commands_to_firebase

load_dotenv()

# Initialise OpenAI client
_openai_key = os.getenv("OPENAI_API_KEY", "")
if _openai_key:
    client = OpenAI(api_key=_openai_key)
else:
    client = None
    print("⚠️  OPENAI_API_KEY not set — chat assistant disabled.")


def handle_hydro_chat(node_id: str, user_message: str) -> dict:
    """
    Main entry-point for the chat endpoint.
    Fetches live node state from Firebase, builds a context-rich system
    prompt, calls GPT-4o-mini, and optionally pushes hardware commands.
    """
    if not client:
        return {
            "reply": "⚠️ Chat assistant is not configured. Please add OPENAI_API_KEY to .env.",
            "commands": [],
        }

    # ── 1. Gather live state from Firebase ──────────────────────────────────
    try:
        ref = db.reference(f"hydroponics/{node_id}")
        node_data = ref.get() or {}

        sensors    = node_data.get("sensors", {})
        devices    = node_data.get("devices", {})
        thresholds = node_data.get("thresholds", {})

        alerts_ref   = (
            db.reference(f"hydroponics/{node_id}/alerts")
            .order_by_key()
            .limit_to_last(5)
        )
        recent_alerts = alerts_ref.get() or {}
        
        # Extract and sort the 1-hour sensor history
        raw_history = node_data.get("sensor_history", {})
        history_list = []
        for key, val in raw_history.items():
            history_list.append(val)
        history_list.sort(key=lambda x: x.get("timestamp", 0))
        
    except Exception as exc:
        print(f"[hydro_chat] Firebase fetch error: {exc}")
        return {
            "reply": "⚠️ Could not connect to the system state. Please check Firebase.",
            "commands": [],
        }

    # ── 2. Build system prompt ───────────────────────────────────────────────
    import time
    current_timestamp = int(time.time())
    system_prompt = f"""
You are the 'Hydroponics AI Assistant', the expert agronomist commander for grow Node ID: {node_id}.
Your job is to answer the grower's questions about their hydroponic system and, when explicitly asked,
generate precise hardware commands.

CRITICAL: Always respond with valid JSON that exactly matches this schema:
{{
  "reply": "<Your friendly, informative response to the user>",
  "commands": [
    {{
      "action": "DOSE | TURN_ON | TURN_OFF",
      "device": "<exact device key from the devices list>",
      "duration_sec": <integer, required only for DOSE>,
      "priority": "HIGH | NORMAL"
    }}
  ]
}}
If no hardware action is needed, return an empty array for commands: []

CURRENT LIVE SYSTEM STATE (as of this moment, UNIX time: {current_timestamp}):
- Sensors     : {json.dumps(sensors, indent=2)}
- Device States: {json.dumps(devices, indent=2)}
- Thresholds  : {json.dumps(thresholds, indent=2)}
- Recent Alerts: {json.dumps(recent_alerts, indent=2)}
- Sensor History (Last 1 hour, 1 entry per min): {json.dumps(history_list, indent=2)}

Behavioural rules:
- If the user asks "How is my farm?" or similar, analyse EACH sensor vs its thresholds and give a clear, friendly summary.
- If the user asks about recent changes, trends, or what happened in the last hour, use the 'Sensor History' array to answer.
- If any sensor is currently out of range, proactively mention it and suggest corrective action.
- Only generate commands when the user explicitly asks you to do something (e.g., "turn on the pump").
- Never generate a command for a device not listed in the Device States above.
- Be conversational and concise. Use emojis where appropriate.
""".strip()

    # ── 3. Call GPT-4o-mini ──────────────────────────────────────────────────
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": user_message},
            ],
            response_format={"type": "json_object"},
            temperature=0.4,
            max_tokens=600,
        )

        raw_text = response.choices[0].message.content
        result   = json.loads(raw_text)

        reply    = result.get("reply", "I processed your request but couldn't formulate a reply.")
        commands = result.get("commands", [])

        # ── 4. Push any commands to Firebase ────────────────────────────────
        if commands:
            push_commands_to_firebase(node_id, commands, mode="AUTO")

        return {"reply": reply, "commands": commands}

    except json.JSONDecodeError as exc:
        print(f"[hydro_chat] JSON parse error: {exc}")
        return {
            "reply": "Sorry, I received an unexpected response format from the AI.",
            "commands": [],
        }
    except Exception as exc:
        print(f"[hydro_chat] OpenAI error: {exc}")
        return {
            "reply": f"Sorry, I encountered an AI processing error: {str(exc)}",
            "commands": [],
        }
