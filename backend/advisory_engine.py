def generate_advisory(issue, deviation, crop, stage):

    if issue == "EC_HIGH":
        return f"EC slightly high for {crop} in {stage} stage. Consider diluting nutrient solution."

    if issue == "EC_LOW":
        return f"EC below optimal range for {crop}. Nutrient dosing recommended."

    if issue == "TEMP_HIGH":
        return "Air temperature high. Improve ventilation or cooling to avoid growth stress."

    if issue == "PH_HIGH":
        return "pH high. Nutrient absorption may reduce. Consider pH correction."

    if issue == "PH_LOW":
        return "pH low. Risk of root stress. Adjust solution balance."

    return "Parameter deviation detected."