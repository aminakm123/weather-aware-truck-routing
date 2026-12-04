
def classify_wind(wind_mph, load_weight):
    if wind_mph >= 55:
        return "no_travel"

    if wind_mph >= 45:
        if load_weight > 30000:
            return "no_travel"
        return "severe"

    if wind_mph >= 35:
        if load_weight > 40000:
            return "severe"
        return "high"

    if wind_mph >= 25:
        return "moderate"

    return "low"


def classify_rain(rain_in_per_hour):
    if rain_in_per_hour > 1.0:
        return "no_travel"
    if rain_in_per_hour >= 0.5:
        return "severe"
    if rain_in_per_hour >= 0.25:
        return "high"
    if rain_in_per_hour >= 0.10:
        return "moderate"
    return "low"


def classify_snow(snow_in_per_hour):
    if snow_in_per_hour > 3.0:
        return "no_travel"
    if snow_in_per_hour >= 2.0:
        return "severe"
    if snow_in_per_hour >= 1.0:
        return "high"
    if snow_in_per_hour >= 0.5:
        return "moderate"
    return "low"


def calculate_checkpoint_risk(weather, load_weight):
    wind_risk = classify_wind(
        weather["wind_mph"], load_weight
    )
    rain_risk = classify_rain(
        weather["rain_in_per_hour"]
    )
    snow_risk = classify_snow(
        weather["snow_in_per_hour"]
    )

    risk_order = [
        "low",
        "moderate",
        "high",
        "severe",
        "no_travel",
    ]

    overall_risk = max(
        [wind_risk, rain_risk, snow_risk],
        key=risk_order.index,
    )

    return {
        "wind_risk": wind_risk,
        "rain_risk": rain_risk,
        "snow_risk": snow_risk,
        "overall_risk": overall_risk,
    }
