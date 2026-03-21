import time

def get_growth_stage(planting_timestamp):

    days = (time.time() - planting_timestamp) / 86400

    if days <= 7:
        return "seedling"
    elif days <= 25:
        return "vegetative"
    else:
        return "maturity"