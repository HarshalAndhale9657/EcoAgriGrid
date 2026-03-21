import json
import itertools
import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

# ==================================================
# Multi-Key Round-Robin Pool
# Keys are loaded from the GEMINI_API_KEYS variable in .env
# The engine will automatically rotate on 429 errors.
# ==================================================
raw_keys = os.getenv("GEMINI_API_KEYS", "")
API_KEYS = [k.strip() for k in raw_keys.split(",")] if raw_keys else []

if not API_KEYS:
    print("❌ Gemini: No API keys configured!")

# Cycle iterator — next() will rotate endlessly through the keys
_key_cycle = itertools.cycle(enumerate(API_KEYS))
_current_key_index = 0

MODEL_NAME = "models/gemini-2.5-flash"


def _get_model(api_key: str):
    """Create a fresh Gemini model instance with the given API key."""
    genai.configure(api_key=api_key)
    return genai.GenerativeModel(MODEL_NAME)


def evaluate_with_gemini(node_id, sensor, hardware, thresholds, farm, safety, mode):
    if not API_KEYS:
        print("❌ No API keys configured.")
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

    # Try all available keys before giving up
    for attempt in range(len(API_KEYS)):
        idx, api_key = next(_key_cycle)
        try:
            print(f"🔑 Using API Key #{idx + 1}")
            m = _get_model(api_key)
            response = m.generate_content(
                system_prompt,
                generation_config=genai.GenerationConfig(
                    response_mime_type="application/json"
                )
            )
            return json.loads(response.text)

        except Exception as e:
            err_str = str(e)
            is_key_error = (
                "429" in err_str
                or "quota" in err_str.lower()
                or "400" in err_str
                or "API_KEY_INVALID" in err_str
                or "api key expired" in err_str.lower()
                or "key expired" in err_str.lower()
            )
            if is_key_error:
                print(f"⚠️  Key #{idx + 1} unusable ({('quota exceeded' if '429' in err_str else 'expired/invalid')}). Trying next key...")
                continue  # rotate to next key
            else:
                print(f"Gemini Evaluation Error (Key #{idx + 1}): {e}")
                return None

    print("❌ All API keys exhausted or rate-limited. Returning None.")
    return None
