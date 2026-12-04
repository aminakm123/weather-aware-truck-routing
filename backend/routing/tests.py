
from django.test import TestCase
from datetime import datetime, timezone, timedelta
from unittest.mock import patch, Mock

from .services.recommendation import recommend_best_route
from .services.checkpoints import generate_checkpoints
from .services.weather import get_checkpoint_weather, WeatherError
from .services.risk import (
    classify_wind,
    classify_rain,
    classify_snow,
    calculate_checkpoint_risk,
)


def make_route(route_id, segments, duration_seconds):
    checkpoints = []
    distance = 0

    for miles, risk in segments:
        distance += miles

        checkpoints.append({
            "distance_from_start_miles": distance,
            "overall_risk": risk,
        })

    return {
        "id": route_id,
        "distance_meters": distance * 1609.34,
        "duration_seconds": duration_seconds,
        "checkpoints": checkpoints,
    }


class RouteRecommendationTests(TestCase):

    def test_fewest_severe_miles(self):
        routes = [
            make_route(1, [(10, "severe"), (10, "low")], 1000),
            make_route(2, [(5, "severe"), (15, "low")], 1200),
        ]

        result = recommend_best_route(routes)

        self.assertEqual(result["recommended_route_id"], 2)

    def test_fewest_high_miles(self):
        routes = [
            make_route(1, [(10, "high"), (10, "low")], 1000),
            make_route(2, [(5, "high"), (15, "low")], 1200),
        ]

        result = recommend_best_route(routes)

        self.assertEqual(result["recommended_route_id"], 2)

    def test_lowest_average_risk(self):
        routes = [
            make_route(1, [(10, "moderate"), (10, "low")], 1000),
            make_route(2, [(20, "low")], 1200),
        ]

        result = recommend_best_route(routes)

        self.assertEqual(result["recommended_route_id"], 2)

    def test_shortest_travel_time(self):
        routes = [
            make_route(1, [(20, "low")], 1200),
            make_route(2, [(20, "low")], 900),
        ]

        result = recommend_best_route(routes)

        self.assertEqual(result["recommended_route_id"], 2)

    def test_route_with_no_travel_is_not_recommended(self):
        routes = [
            make_route(1, [(5, "no_travel"), (15, "low")], 900),
            make_route(2, [(20, "low")], 1200),
        ]

        result = recommend_best_route(routes)

        self.assertEqual(result["recommended_route_id"], 2)

    def test_no_recommendation_when_all_routes_are_unsafe(self):
        routes = [
            make_route(1, [(20, "no_travel")], 900),
            make_route(2, [(10, "no_travel"), (10, "low")], 1200),
        ]

        result = recommend_best_route(routes)

        self.assertIsNone(result["recommended_route_id"])


class WeatherRiskTests(TestCase):

    def test_wind_classification(self):
        test_cases = [
            (24, 25000, "low"),
            (25, 25000, "moderate"),
            (35, 25000, "high"),
            (45, 30000, "severe"),
            (45, 30001, "no_travel"),
            (35, 40000, "high"),
            (35, 40001, "severe"),
            (55, 25000, "no_travel"),
        ]

        for wind, load, expected in test_cases:
            with self.subTest(wind=wind, load=load):
                self.assertEqual(
                    classify_wind(wind, load),
                    expected,
                )

    def test_rain_classification(self):
        test_cases = [
            (0.09, "low"),
            (0.10, "moderate"),
            (0.25, "high"),
            (0.50, "severe"),
            (1.00, "severe"),
            (1.01, "no_travel"),
        ]

        for rain, expected in test_cases:
            with self.subTest(rain=rain):
                self.assertEqual(classify_rain(rain), expected)

    def test_snow_classification(self):
        test_cases = [
            (0.49, "low"),
            (0.50, "moderate"),
            (1.00, "high"),
            (2.00, "severe"),
            (3.00, "severe"),
            (3.01, "no_travel"),
        ]

        for snow, expected in test_cases:
            with self.subTest(snow=snow):
                self.assertEqual(classify_snow(snow), expected)

    def test_overall_risk_uses_highest_risk(self):
        weather = {
            "wind_mph": 20,
            "rain_in_per_hour": 0.60,
            "snow_in_per_hour": 0,
        }

        result = calculate_checkpoint_risk(weather, 25000)

        self.assertEqual(result["overall_risk"], "severe")

    def test_all_wind_risk_levels(self):
        test_cases = [
            (20, 25000, "low"),
            (30, 25000, "moderate"),
            (40, 25000, "high"),
            (50, 25000, "severe"),
            (55, 25000, "no_travel"),
        ]

        for wind, load, expected in test_cases:
            with self.subTest(wind=wind):
                result = calculate_checkpoint_risk(
                    {
                        "wind_mph": wind,
                        "rain_in_per_hour": 0,
                        "snow_in_per_hour": 0,
                    },
                    load,
                )

                self.assertEqual(result["overall_risk"], expected)


    def test_all_rain_risk_levels(self):
        test_cases = [
            (0.05, "low"),
            (0.15, "moderate"),
            (0.30, "high"),
            (0.60, "severe"),
            (1.10, "no_travel"),
        ]

        for rain, expected in test_cases:
            with self.subTest(rain=rain):
                result = calculate_checkpoint_risk(
                    {
                        "wind_mph": 10,
                        "rain_in_per_hour": rain,
                        "snow_in_per_hour": 0,
                    },
                    25000,
                )

                self.assertEqual(result["overall_risk"], expected)


class CheckpointGenerationTests(TestCase):

    def setUp(self):
        self.route = {
            "geometry": [
                (76.0, 10.0),
                (76.2, 10.0),
                (76.4, 10.0),
            ],
            "duration_seconds": 3600,
        }

        self.departure_time = datetime(
            2026, 12, 3, 6, 30, tzinfo=timezone.utc
        )

    def test_destination_is_included(self):
        checkpoints = generate_checkpoints(
            self.route,
            self.departure_time,
            interval_miles=10,
        )

        self.assertTrue(checkpoints[-1]["is_destination"])

    def test_checkpoint_distances_increase(self):
        checkpoints = generate_checkpoints(
            self.route,
            self.departure_time,
            interval_miles=10,
        )

        distances = [
            checkpoint["distance_from_start_miles"]
            for checkpoint in checkpoints
        ]

        self.assertEqual(distances, sorted(distances))

    def test_checkpoint_eta_increases(self):
        checkpoints = generate_checkpoints(
            self.route,
            self.departure_time,
            interval_miles=10,
        )

        etas = [
            datetime.fromisoformat(checkpoint["eta"])
            for checkpoint in checkpoints
        ]

        self.assertEqual(etas, sorted(etas))

    def test_invalid_interval_is_rejected(self):
        with self.assertRaises(ValueError):
            generate_checkpoints(
                self.route,
                self.departure_time,
                interval_miles=15,
            )

    def test_invalid_route_geometry_is_rejected(self):
        route = {
            "geometry": [(76.0, 10.0)],
            "duration_seconds": 3600,
        }

        with self.assertRaises(ValueError):
            generate_checkpoints(route, self.departure_time)


class WeatherServiceTests(TestCase):

    @patch("routing.services.weather.requests.get")
    def test_weather_is_selected_near_checkpoint_eta(self, mock_get):
        mock_response = Mock()
        mock_response.raise_for_status.return_value = None

        forecast_times = [
            (datetime(2026, 12, 3, 6, 0) + timedelta(hours=i)).isoformat()
            for i in range(49)
        ]

        mock_response.json.return_value = {
            "hourly": {
                "time": forecast_times,
                "wind_speed_10m": [10] + [20] * 48,
                "rain": [0.1] + [0.2] * 48,
                "snowfall": [0.3] + [0.4] * 48,
            }
        }

        mock_get.return_value = mock_response

        result = get_checkpoint_weather(
            10.0,
            76.0,
            "2026-12-03T06:40:00+00:00",
            forecast_start_time="2026-12-03T06:00:00+00:00",
        )

        self.assertEqual(result["wind_mph"], 20)
        self.assertEqual(result["rain_in_per_hour"], 0.2)
        self.assertEqual(result["snow_in_per_hour"], 0.4)
        self.assertEqual(
            result["forecast_time"],
            "2026-12-03T07:00:00+00:00",
        )

    def test_timezone_is_required(self):
        with self.assertRaises(WeatherError):
            get_checkpoint_weather(
                10.0,
                76.0,
                "2026-12-03T06:40:00",
            )

    @patch("routing.services.weather.requests.get")
    def test_missing_weather_data_raises_error(self, mock_get):
        mock_response = Mock()
        mock_response.raise_for_status.return_value = None
        mock_response.json.return_value = {
            "hourly": {
                "time": ["2026-12-03T07:00"],
                "wind_speed_10m": [None],
                "rain": [0.2],
                "snowfall": [0.4],
            }
        }

        mock_get.return_value = mock_response

        with self.assertRaises(WeatherError):
            get_checkpoint_weather(
                10.0,
                76.0,
                "2026-12-03T07:00:00+00:00",
            )

    @patch("routing.services.weather.requests.get")
    def test_hourly_forecast_is_returned(self, mock_get):
        mock_response = Mock()
        mock_response.raise_for_status.return_value = None

        forecast_times = [
            (datetime(2026, 12, 3, 6, 0) + timedelta(hours=i)).isoformat()
            for i in range(49)
        ]

        mock_response.json.return_value = {
            "hourly": {
                "time": forecast_times,
                "wind_speed_10m": [10] * 49,
                "rain": [0.1] * 49,
                "snowfall": [0] * 49,
            }
        }

        mock_get.return_value = mock_response

        result = get_checkpoint_weather(
            10.0,
            76.0,
            "2026-12-03T07:00:00+00:00",
            forecast_start_time="2026-12-03T06:00:00+00:00",
        )

        forecast = result["hourly_forecast"]

        self.assertEqual(len(forecast), 49)
        self.assertEqual(
            [item["hour_offset"] for item in forecast],
            list(range(49)),
        )
        self.assertEqual(forecast[0]["wind_mph"], 10)
        self.assertEqual(forecast[48]["hour_offset"], 48)

    @patch("routing.services.weather.requests.get")
    def test_forecast_hours_align_with_departure(self, mock_get):
        mock_response = Mock()
        mock_response.raise_for_status.return_value = None

        forecast_times = [
            (datetime(2026, 12, 3, 6, 0) + timedelta(hours=i)).isoformat()
            for i in range(49)
        ]

        mock_response.json.return_value = {
            "hourly": {
                "time": forecast_times,
                "wind_speed_10m": [10] * 49,
                "rain": [0.1] * 49,
                "snowfall": [0] * 49,
            }
        }

        mock_get.return_value = mock_response

        result = get_checkpoint_weather(
            10.0,
            76.0,
            "2026-12-03T07:00:00+00:00",
            forecast_start_time="2026-12-03T06:30:00+00:00",
        )

        forecast = result["hourly_forecast"]

        self.assertEqual(
            [item["hour_offset"] for item in forecast],
            list(range(49)),
        )
