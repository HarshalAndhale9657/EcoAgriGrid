import time
import threading
from hydro_agent_loop import run_cycle

import traceback

INTERVAL = 60

def start_scheduler(node_id):

    def loop():
        while True:
            try:
                print("Hydro Agent Cycle Running...")
                run_cycle(node_id)
            except Exception as e:
                print("Hydro Agent Error:", e)
                traceback.print_exc()

            time.sleep(INTERVAL)

    thread = threading.Thread(target=loop)
    thread.daemon = True
    thread.start()