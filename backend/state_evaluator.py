def evaluate_state(sensor, crop_db, crop, stage):

    report = []

    ec = sensor["ec"]
    ph = sensor["ph"]
    air_temp = sensor["temperature_air"]

    crop_stage = crop_db[crop][stage]

    # EC
    if ec < crop_stage["ec"]["min"]:
        report.append(("EC_LOW", crop_stage["ec"]["min"] - ec))

    if ec > crop_stage["ec"]["max"]:
        report.append(("EC_HIGH", ec - crop_stage["ec"]["max"]))

    # PH
    if ph < crop_stage["ph"]["min"]:
        report.append(("PH_LOW", crop_stage["ph"]["min"] - ph))

    if ph > crop_stage["ph"]["max"]:
        report.append(("PH_HIGH", ph - crop_stage["ph"]["max"]))

    # TEMP
    if air_temp > crop_stage["air_temp"]["max"]:
        report.append(("TEMP_HIGH", air_temp - crop_stage["air_temp"]["max"]))

    return report