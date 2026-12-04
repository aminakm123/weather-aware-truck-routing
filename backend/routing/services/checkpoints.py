import math
from datetime import timedelta


MILES_TO_METERS = 1609.344
EARTH_RADIUS_METERS = 6371000


def calculate_distance(point1, point2):
    lon1, lat1 = map(math.radians, point1)
    lon2, lat2 = map(math.radians, point2)

    lat_difference = lat2 - lat1
    lon_difference = lon2 - lon1

    a = (
        math.sin(lat_difference / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(lon_difference / 2) ** 2
    )

    return 2 * EARTH_RADIUS_METERS * math.asin(math.sqrt(a))


def generate_checkpoints(route, departure_time, interval_miles=10):
    if interval_miles not in (10, 25, 50):
        raise ValueError("Interval must be 10, 25 or 50 miles.")

    coordinates = route.get("geometry", [])

    if len(coordinates) < 2:
        raise ValueError("Route must contain at least two coordinates.")

    duration_seconds = route.get("duration_seconds")

    if duration_seconds is None or duration_seconds < 0:
        raise ValueError("Route has an invalid duration.")

    segments = []
    total_distance = 0

    for index in range(len(coordinates) - 1):
        start = coordinates[index]
        end = coordinates[index + 1]

        segment_distance = calculate_distance(start, end)

        segments.append({
            "start": start,
            "end": end,
            "distance": segment_distance,
            "start_distance": total_distance,
        })

        total_distance += segment_distance

    if total_distance == 0:
        raise ValueError("Route geometry has no measurable distance.")

    interval_meters = interval_miles * MILES_TO_METERS

    checkpoint_distances = [
        distance
        for distance in range(
            int(interval_meters),
            int(total_distance) + 1,
            int(interval_meters),
        )
    ]

    # Include the destination as the final checkpoint.
    if not checkpoint_distances or checkpoint_distances[-1] < total_distance:
        checkpoint_distances.append(total_distance)

    checkpoints = []

    for distance in checkpoint_distances:
        for segment in segments:
            segment_end = (
                segment["start_distance"] + segment["distance"]
            )

            if distance <= segment_end:
                if segment["distance"] == 0:
                    continue

                fraction = (
                    distance - segment["start_distance"]
                ) / segment["distance"]

                start_lon, start_lat = segment["start"]
                end_lon, end_lat = segment["end"]

                longitude = start_lon + (
                    end_lon - start_lon
                ) * fraction

                latitude = start_lat + (
                    end_lat - start_lat
                ) * fraction

                break

        progress = distance / total_distance

        arrival_time = departure_time + timedelta(
            seconds=duration_seconds * progress
        )

        checkpoints.append({
            "distance_from_start_miles": round(
                distance / MILES_TO_METERS, 2
            ),
            "longitude": longitude,
            "latitude": latitude,
            "eta": arrival_time.isoformat(),
            "is_destination": math.isclose(distance, total_distance),
        })

    return checkpoints