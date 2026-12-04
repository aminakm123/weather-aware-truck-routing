
import requests
from django.conf import settings


GEOCODING_URL = "https://api.heigit.org/pelias/v1/search"


class GeocodingError(Exception):
    pass


def geocode_location(place):
    api_key = settings.OPENROUTESERVICE_API_KEY

    if not api_key:
        raise GeocodingError(
            "OpenRouteService API key is not configured."
        )

    try:
        response = requests.get(
            GEOCODING_URL,
            params={
                "text": place,
                "size": 1,
                "boundary.country": "IN",
            },
            headers={
                "Authorization": api_key,
            },
            timeout=15,
        )

        response.raise_for_status()
        data = response.json()

    except requests.HTTPError as exc:
        status_code = exc.response.status_code
        raise GeocodingError(
            f"Geocoding API returned HTTP {status_code}: "
            f"{exc.response.text[:300]}"
        ) from exc

    except requests.RequestException as exc:
        raise GeocodingError(
             f"Could not connect to the geocoding service: {exc}"
        ) from exc

    except ValueError as exc:
        raise GeocodingError(
            "Geocoding service returned an invalid response."
        ) from exc

    features = data.get("features", [])

    if not features:
        raise GeocodingError(
            f"No location found for '{place}'."
        )

    feature = features[0]
    coordinates = feature["geometry"]["coordinates"]

    return {
        "name": feature["properties"].get("label", place),
        "longitude": coordinates[0],
        "latitude": coordinates[1],
    }
