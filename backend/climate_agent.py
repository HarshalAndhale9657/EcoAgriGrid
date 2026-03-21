import time
from ai_log_writer import write_ai_log
from command_executor import (
    execute_fan,
    execute_humidifier,
    execute_light,
    execute_circulation_pump
)
from command_cooldown import can_execute_command, update_command_time


def handle_climate_control(node_id, sensor, thresholds, hardware, settings):

    temp = sensor.get("temperature_air")
    humidity = sensor.get("humidity")

    mode = settings.get("automation_mode", "ADVISORY")

    temp_max = thresholds["air_temperature"]["max"]
    temp_min = thresholds["air_temperature"]["min"]

    hum_max = thresholds["humidity"]["max"]
    hum_min = thresholds["humidity"]["min"]

    # ==========================
    # FAN CONTROL
    # ==========================

    if hardware.get("fan_present", False):

        if temp > temp_max:

            if mode == "AUTO" and can_execute_command(node_id):
                execute_fan(node_id, "ON")
                update_command_time(node_id)
                write_ai_log(node_id, "Fan AUTO started due to high temperature")

            elif mode == "SEMI_AUTO":
                write_ai_log(node_id, "Temperature high → Recommend turning ON exhaust fan")

            else:
                write_ai_log(node_id, "Temperature high. Improve ventilation.")

        elif temp < temp_min:
            execute_fan(node_id, "OFF")

    # ==========================
    # HUMIDIFIER CONTROL
    # ==========================

    if hardware.get("humidifier_present", False):

        if humidity < hum_min:

            if mode == "AUTO" and can_execute_command(node_id):
                execute_humidifier(node_id, "ON")
                update_command_time(node_id)
                write_ai_log(node_id, "Humidifier AUTO started (humidity low)")

            elif mode == "SEMI_AUTO":
                write_ai_log(node_id, "Humidity low → Recommend humidifier ON")

        elif humidity > hum_max:
            execute_humidifier(node_id, "OFF")

    # ==========================
    # LIGHT PHOTOPERIOD CONTROL
    # ==========================

    if hardware.get("light_present", False):

        light_hours = thresholds.get("light_hours", 18)

        current_hour = time.localtime().tm_hour

        if current_hour < light_hours:

            if mode == "AUTO":
                execute_light(node_id, "ON")
            elif mode == "SEMI_AUTO":
                write_ai_log(node_id, "Photoperiod incomplete → Recommend light ON")

        else:
            execute_light(node_id, "OFF")

    # ==========================
    # CIRCULATION INTELLIGENT CONTROL
    # ==========================

    circulation_mode = hardware.get("circulation_mode", "CONTINUOUS")

    if circulation_mode == "INTERVAL":

        if sensor.get("temperature_water") > thresholds["water_temperature"]["max"]:

            execute_circulation_pump(node_id, "ON")
            write_ai_log(node_id, "Water temp high → circulation boosted")
