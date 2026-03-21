import time
from firebase_admin import db
from ai_log_writer import write_ai_log

def push_commands_to_firebase(node_id, commands, mode):
    if not commands:
        return

    for cmd in commands:
        action = cmd.get("action")
        device = cmd.get("device")
        reasoning = cmd.get("reasoning", "")
        priority = cmd.get("priority", "NORMAL")

        # --- ADVISORY MODE: Log recommendation only, never write to command_queue ---
        if mode == "ADVISORY":
            write_ai_log(node_id, f"[ADVISORY] Recommended {action} on {device}: {reasoning}")
            print(f"📋 [ADVISORY] Logged recommendation: {action} {device}")
            continue

        # --- Write AI reasoning to logs for AUTO and SEMI_AUTO as well ---
        write_ai_log(node_id, f"[{mode}] AI issued {action} on {device}: {reasoning}")
        print(f"🤖 [{mode}] Command: {action} {device} -> {reasoning}")

        # Determine the command status based on mode
        status = "WAITING_CONFIRMATION" if mode == "SEMI_AUTO" else "PENDING"

        ts = int(time.time())
        cmd_id = f"cmd_{int(time.time()*1000)}"
        cmd_ref = db.reference(f"hydroponics/{node_id}/command_queue")

        if action == "DOSE":
            payload = {
                "action": "DOSE",
                "device": device,
                "duration_sec": cmd.get("duration_sec", 1),
                "priority": priority,
                "reasoning": reasoning,
                "status": status,
                "target_controller": node_id,
                "created_at": ts,
                "executed_at": 0
            }
            cmd_ref.child(cmd_id).set(payload)

        elif action in ["TURN_ON", "TURN_OFF"]:
            payload = {
                "action": action,
                "device": device,
                "priority": priority,
                "reasoning": reasoning,
                "status": status,
                "target_controller": node_id,
                "created_at": ts,
                "executed_at": 0
            }

            # In AUTO mode, also directly update the device state
            if mode == "AUTO":
                state_val = "ON" if action == "TURN_ON" else "OFF"
                dev_ref = db.reference(f"hydroponics/{node_id}/devices/{device}")
                dev_ref.update({"state": state_val, "mode": "AUTO"})

            cmd_ref.child(cmd_id).set(payload)

        time.sleep(0.1)

