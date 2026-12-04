
import requests
from django.conf import settings


DIRECTIONS_URL = (
    "https://api.heigit.org/openrouteservice/v2/"
    "directions/driving-hgv/geojson"
)


class DirectionsError(Exception):
    pass


def get_alternative_routes(origin, destination):
    api_key = settings.OPENROUTESERVICE_API_KEY

    if not api_key:
        raise DirectionsError("API key is not configured.")

    payload = {
        "coordinates": [
            [origin["longitude"], origin["latitude"]],
            [destination["longitude"], destination["latitude"]],
        ],
        "alternative_routes": {
            "target_count": 3,
            "share_factor": 0.6,
            "weight_factor": 1.4,
        },
    }

    try:
        response = requests.post(
            DIRECTIONS_URL,
            json=payload,
            headers={
                "Authorization": api_key,
                "Content-Type": "application/json",
            },
            timeout=30,
        )

        response.raise_for_status()
        data = response.json()

    except requests.HTTPError as exc:
        response = exc.response
        raise DirectionsError(
            f"Routing API returned HTTP {response.status_code}: "
            f"{response.text[:1000]}"
        ) from exc

    except requests.RequestException as exc:
        raise DirectionsError(
            f"Could not connect to routing API: {exc}"
        ) from exc

    except ValueError as exc:
        raise DirectionsError(
            "Routing API returned invalid JSON."
        ) from exc

    features = data.get("features", [])

    if not features:
        raise DirectionsError("Routing API returned no routes.")

    routes = []

    for index, feature in enumerate(features, start=1):
        properties = feature.get("properties", {})
        summary = properties.get("summary", {})
        geometry = feature.get("geometry", {})

        routes.append({
            "id": index,
            "distance_meters": summary.get("distance"),
            "duration_seconds": summary.get("duration"),
            "geometry": geometry.get("coordinates", []),
        })

    return routes
