
from datetime import datetime, timezone

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .services.geocoding import geocode_location, GeocodingError
from .services.directions import get_alternative_routes, DirectionsError
from .services.checkpoints import generate_checkpoints
from .services.weather import get_checkpoint_weather, WeatherError
from .services.risk import calculate_checkpoint_risk
from .services.recommendation import recommend_best_route


@api_view(["POST"])
def calculate_routes(request):
    origin_name = request.data.get("origin")
    destination_name = request.data.get("destination")
    departure_time = request.data.get("departure_time")
    load_weight = request.data.get("load_weight")
    interval = request.data.get("checkpoint_interval_miles", 10)

    if not isinstance(origin_name, str) or not origin_name.strip():
        return Response(
            {"error": "Origin is required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not isinstance(destination_name, str) or not destination_name.strip():
        return Response(
            {"error": "Destination is required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not isinstance(departure_time, str):
        return Response(
            {"error": "Departure time is required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        departure_time = datetime.fromisoformat(
            departure_time.replace("Z", "+00:00")
        )

        if departure_time.tzinfo is None:
            raise ValueError

    except ValueError:
        return Response(
            {"error": "Departure time must be a valid ISO 8601 datetime with timezone."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        load_weight = float(load_weight)

        if load_weight <= 0:
            raise ValueError

    except (TypeError, ValueError):
        return Response(
            {"error": "Load weight must be a positive number in pounds."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        interval = int(interval)

        if interval not in (10, 25, 50):
            raise ValueError

    except (TypeError, ValueError):
        return Response(
            {"error": "Checkpoint interval must be 10, 25 or 50 miles."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    departure_time = departure_time.astimezone(timezone.utc)

    try:
        origin = geocode_location(origin_name.strip())
        destination = geocode_location(destination_name.strip())

        routes = get_alternative_routes(origin, destination)

        for route in routes:
            checkpoints = generate_checkpoints(
                route,
                departure_time,
                interval_miles=interval,
            )

            for checkpoint in checkpoints:
                weather = get_checkpoint_weather(
                    checkpoint["latitude"],
                    checkpoint["longitude"],
                    checkpoint["eta"],
                    forecast_start_time=departure_time,
                    load_weight=load_weight,
                )

                # Calculate risk for each hourly forecast.
                for forecast in weather["hourly_forecast"]:
                    forecast_risk = calculate_checkpoint_risk(
                        forecast,
                        load_weight,
                    )
                    forecast.update(forecast_risk)

                # Calculate risk for the checkpoint's estimated arrival time.
                risk = calculate_checkpoint_risk(weather, load_weight)

                checkpoint.update(weather)
                checkpoint.update(risk)

            route["checkpoints"] = checkpoints

        recommendation = recommend_best_route(routes)

    except (GeocodingError, DirectionsError, WeatherError) as exc:
        return Response(
            {"error": str(exc)},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    except ValueError as exc:
        return Response(
            {"error": str(exc)},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Add recommendation summaries to the detailed route data.
    summaries = {
        route["id"]: route
        for route in recommendation["routes"]
    }

    for route in routes:
        summary = summaries[route["id"]]

        route.update(summary)
        route["is_recommended"] = (
            route["id"] == recommendation["recommended_route_id"]
        )

    return Response({
        "origin": origin,
        "destination": destination,
        "departure_time": departure_time.isoformat(),
        "load_weight": load_weight,
        "checkpoint_interval_miles": interval,
        "recommended_route_id": recommendation["recommended_route_id"],
        "routes": routes,
    })
