
RISK_SCORES = {
    "low": 0,
    "moderate": 1,
    "high": 2,
    "severe": 3,
    "no_travel": 4,
}


def summarize_route(route):
    checkpoints = route.get("checkpoints", [])

    if not checkpoints:
        raise ValueError(
            f"Route {route.get('id')} has no checkpoints."
        )

    severe_miles = 0
    high_miles = 0
    no_travel_miles = 0
    total_miles = 0
    weighted_risk = 0
    previous_distance = 0

    for checkpoint in checkpoints:
        distance = checkpoint["distance_from_start_miles"]
        risk = checkpoint["overall_risk"]

        if risk not in RISK_SCORES:
            raise ValueError(f"Invalid risk level: {risk}")

        segment_miles = distance - previous_distance

        if segment_miles < 0:
            raise ValueError("Checkpoint distances must be ordered.")

        if risk == "severe":
            severe_miles += segment_miles
        elif risk == "high":
            high_miles += segment_miles
        elif risk == "no_travel":
            no_travel_miles += segment_miles

        weighted_risk += RISK_SCORES[risk] * segment_miles
        total_miles += segment_miles
        previous_distance = distance

    average_risk = (
        weighted_risk / total_miles if total_miles else 0
    )

    return {
        "id": route["id"],
        "distance_meters": route["distance_meters"],
        "duration_seconds": route["duration_seconds"],
        "total_miles": total_miles,
        "severe_miles": severe_miles,
        "high_miles": high_miles,
        "no_travel_miles": no_travel_miles,
        "average_risk": average_risk,
    }


def recommend_best_route(routes):
    summaries = [
        summarize_route(route)
        for route in routes
    ]

    safe_routes = [
        route for route in summaries
        if route["no_travel_miles"] == 0
    ]

    recommended_route_id = None

    if safe_routes:
        best_route = min(
            safe_routes,
            key=lambda route: (
                route["severe_miles"],
                route["high_miles"],
                route["average_risk"],
                route["duration_seconds"],
            ),
        )

        recommended_route_id = best_route["id"]

    # Round values only after selecting the best route.
    for route in summaries:
        for field in (
            "total_miles",
            "severe_miles",
            "high_miles",
            "no_travel_miles",
            "average_risk",
        ):
            route[field] = round(route[field], 2)

        route["is_recommended"] = (
            route["id"] == recommended_route_id
        )

    return {
        "recommended_route_id": recommended_route_id,
        "routes": summaries,
    }
