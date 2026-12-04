
import requests
from datetime import datetime, timedelta, timezone


WEATHER_URL = "https://api.open-meteo.com/v1/forecast"


class WeatherError(Exception):
    pass


def get_checkpoint_weather(
    latitude,
    longitude,
    arrival_time,
    forecast_start_time=None,
    load_weight=0,
):
    if isinstance(arrival_time, str):
        try:
            arrival_time = datetime.fromisoformat(arrival_time)
        except ValueError as exc:
            raise WeatherError("Invalid checkpoint arrival time.") from exc

    if arrival_time.tzinfo is None:
        raise WeatherError("Arrival time must include a timezone.")

    arrival_time = arrival_time.astimezone(timezone.utc)

    if forecast_start_time is None:
        forecast_start_time = arrival_time
    elif isinstance(forecast_start_time, str):
        try:
            forecast_start_time = datetime.fromisoformat(
                forecast_start_time
            )
        except ValueError as exc:
            raise WeatherError("Invalid forecast start time.") from exc

    if forecast_start_time.tzinfo is None:
        raise WeatherError("Forecast start time must include a timezone.")

    forecast_start_time = forecast_start_time.astimezone(timezone.utc)
    forecast_end_time = forecast_start_time + timedelta(hours=48)

    try:
        response = requests.get(
            WEATHER_URL,
            params={
                "latitude": latitude,
                "longitude": longitude,
                "hourly": "wind_speed_10m,rain,snowfall",
                "wind_speed_unit": "mph",
                "precipitation_unit": "inch",
                "timezone": "UTC",
                "forecast_days": 14,
            },
            timeout=15,
        )

        response.raise_for_status()
        data = response.json()

    except requests.RequestException as exc:
        raise WeatherError(
            "Could not connect to the weather service."
        ) from exc

    except ValueError as exc:
        raise WeatherError(
            "Weather service returned invalid JSON."
        ) from exc

    hourly = data.get("hourly", {})
    times = hourly.get("time", [])

    if not times:
        raise WeatherError("No hourly weather data available.")

    try:
        forecast_times = [
            datetime.fromisoformat(value).replace(tzinfo=timezone.utc)
            for value in times
        ]

        nearest_index = min(
            range(len(forecast_times)),
            key=lambda index: abs(
                (forecast_times[index] - arrival_time).total_seconds()
            ),
        )

       
        checkpoint_forecast_time = forecast_times[nearest_index]

        difference = abs(
            (checkpoint_forecast_time - arrival_time).total_seconds()
        )

        if difference > 1800:
            raise WeatherError(
                f"No weather forecast available near checkpoint ETA "
                f"{arrival_time.isoformat()}. Available forecast range: "
                f"{forecast_times[0].isoformat()} to "
                f"{forecast_times[-1].isoformat()}."
            )

        wind = hourly["wind_speed_10m"][nearest_index]
        rain = hourly["rain"][nearest_index]
        snowfall = hourly["snowfall"][nearest_index]

        if wind is None or rain is None or snowfall is None:
            raise WeatherError(
                "Weather data is incomplete for this checkpoint."
            )

        hourly_forecast = []

        for hour_offset in range(49):
            target_time = forecast_start_time + timedelta(hours=hour_offset)

            nearest_index = min(
                range(len(forecast_times)),
                key=lambda index: abs(
                    (forecast_times[index] - target_time).total_seconds()
                ),
            )

            forecast_time = forecast_times[nearest_index]

            difference = abs(
                (forecast_time - target_time).total_seconds()
            )

            if difference > 1800:
                raise WeatherError(
                    f"Weather forecast is unavailable for hour {hour_offset} "
                    f"of the 48-hour forecast window."
                )

            forecast_wind = hourly["wind_speed_10m"][nearest_index]
            forecast_rain = hourly["rain"][nearest_index]
            forecast_snow = hourly["snowfall"][nearest_index]

            if (
                forecast_wind is None
                or forecast_rain is None
                or forecast_snow is None
            ):
                raise WeatherError(
                    f"Incomplete weather data for forecast hour {hour_offset}."
                )

            hourly_forecast.append({
                "hour_offset": hour_offset,
                "forecast_time": forecast_time.isoformat(),
                "wind_mph": round(forecast_wind, 2),
                "rain_in_per_hour": round(forecast_rain, 4),
                "snow_in_per_hour": round(forecast_snow, 4),
            })

        if len(hourly_forecast) != 49:
            raise WeatherError(
                "Could not retrieve the complete 48-hour weather forecast."
            )

    except (KeyError, IndexError, ValueError) as exc:
        raise WeatherError(
            "Weather service returned incomplete forecast data."
        ) from exc

    return {
        "forecast_time": checkpoint_forecast_time.isoformat(),
        "requested_eta": arrival_time.isoformat(),
        "wind_mph": round(wind, 2),
        "rain_in_per_hour": round(rain, 4),
        "snow_in_per_hour": round(snowfall, 4),
        "hourly_forecast": hourly_forecast,
    }
