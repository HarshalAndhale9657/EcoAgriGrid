import json
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

# ==================================================
# OpenAI API Initialization
# ==================================================
_openai_key = os.getenv("OPENAI_API_KEY", "")
client = OpenAI(api_key=_openai_key) if _openai_key else None

if not client:
    print("❌ OpenAI: No API key configured!")

MODEL_NAME = "gpt-4o-mini"

def evaluate_with_openai(node_id, sensor, hardware, thresholds, farm, safety, mode):
    if not client:
        print("❌ No API key configured.")
        return None

    system_prompt = f"""
    You are an expert hydroponic AI Agent controlling the node '{node_id}'.
    Your goal is to maintain optimal crop growth based on sensor data compared to thresholds.
    Current Mode: {mode} (If AUTO or SEMI-AUTO, you can issue commands. If ADVISORY, you should only monitor and suggest).
    
    Here is the current state:
    Sensors: {json.dumps(sensor)}
    Hardware Available: {json.dumps(hardware)}
    Thresholds: {json.dumps(thresholds)}
    Crop Info: {json.dumps(farm)}
    Safety States: {json.dumps(safety)}

    If constraints are violated (e.g. pH too high/low, EC too low), generate an action IF you have the hardware.
    If EC is too high but you have no fresh water pump, note it in the status_summary but do not generate invalid hardware commands.

    Valid actions for dosing pumps (e.g. nutrient_pump_A, ph_pump_acid):
    - DOSE: Requires 'duration_sec'.

    Valid actions for stateful devices (e.g. grow_light_zone_1, exhaust_fan, circulation_pump):
    - TURN_ON
    - TURN_OFF

    Return your response strictly as a JSON object matching this structure. DO NOT wrap with markdown code blocks (like ```json), just output the raw JSON object:
    {{
      "status_summary": "A concise 1-2 sentence summary of the environment state. Note any out-of-bounds parameters here.",
      "commands": [
        {{
          "action": "DOSE" | "TURN_ON" | "TURN_OFF",
          "device": "device_name_from_hardware",
          "duration_sec": 5,
          "priority": "HIGH" | "NORMAL",
          "reasoning": "Explain why you are issuing this command"
        }}
      ]
    }}

    If no commands are needed or possible, leave the 'commands' array empty, but ALWAYS provide an accurate 'status_summary'.
    """

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "system", "content": system_prompt}],
            response_format={"type": "json_object"},
            temperature=0.2,
        )
        return json.loads(response.choices[0].message.content)

    except Exception as e:
        print(f"❌ OpenAI Evaluation Error: {e}")
        return None
