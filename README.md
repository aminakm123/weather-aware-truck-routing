# Weather-Aware Truck Routing

A full-stack web application that helps truck drivers identify safer routes by analyzing weather conditions, truck load weight, and estimated travel time.

## Overview

Weather-Aware Truck Routing generates alternative routes between a starting location and destination. It evaluates weather conditions along each route using estimated checkpoint arrival times and recommends the safest available option.

## Features

- **Multiple Route Options:** Generate up to three alternative routes using a routing API.
- **Weather Forecast:** Retrieve wind, rain, and snowfall information at route checkpoints.
- **Configurable Checkpoints:** Select weather sampling intervals of 10, 25, or 50 miles.
- **Load-Based Risk Analysis:** Evaluate weather risks based on truck load weight.
- **Route Recommendation:** Rank routes using severe-risk miles, high-risk miles, average risk, and travel time.
- **Interactive Map:** Display route alternatives, checkpoint markers, and weather risk levels.
- **Weather Heatmap:** Visualize weather risk along the route.
- **48-Hour Forecast Slider:** Explore changing weather conditions over the next 48 hours.

## Technology Stack

### Frontend
- React
- Vite
- JavaScript
- Leaflet
- React Leaflet
- Axios
- CSS

### Backend
- Python
- Django
- Django REST Framework
- Requests

### External APIs
- OpenRouteService – Geocoding and alternative route generation
- Open-Meteo – Weather forecasts

## Weather Risk Classification

| Condition | Low | Moderate | High | Severe | No Travel |
|---|---|---|---|---|---|
| Wind (mph) | <25 | 25–34 | 35–44 | 45–54 | ≥55 |
| Rain (in/hr) | <0.10 | 0.10–0.25 | 0.25–0.50 | 0.50–1.00 | >1.00 |
| Snow (in/hr) | <0.5 | 0.5–1.0 | 1.0–2.0 | 2.0–3.0 | >3.0 |

### Load-Based Rules

- Wind speed ≥55 mph results in No Travel for any load.
- Wind speed of 45–54 mph with a load above 30,000 lbs results in No Travel.
- Wind speed of 35–44 mph with a load above 40,000 lbs results in Severe risk.

## Route Recommendation Logic

The application prioritizes routes using the following order:

1. Fewest Severe-risk miles.
2. Fewest High-risk miles.
3. Lowest average risk score.
4. Shortest travel time.

Routes containing No Travel conditions are excluded from recommendation. If all available routes are unsafe, the application displays that no safe route is available.

## Project Structure

```text
weather-aware-truck-routing/
│
├── backend/
│   ├── config/
│   ├── routing/
│   │   ├── services/
│   │   │   ├── checkpoints.py
│   │   │   ├── directions.py
│   │   │   ├── geocoding.py
│   │   │   ├── recommendation.py
│   │   │   ├── risk.py
│   │   │   └── weather.py
│   │   ├── tests.py
│   │   ├── urls.py
│   │   └── views.py
│   ├── requirements.txt
│   └── manage.py
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── RouteMap.jsx
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
│
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.10 or later
- Node.js and npm
- OpenRouteService API key

### 1. Clone the repository

```bash
git clone https://github.com/aminakm123/weather-aware-truck-routing.git

cd weather-aware-truck-routing
```

### 2. Backend Setup

```bash
cd backend

python -m venv venv

source venv/bin/activate

pip install -r requirements.txt
```

Create a `.env` file inside the backend directory and configure your environment variables:

```env
SECRET_KEY=your_django_secret_key
DEBUG=True
OPENROUTESERVICE_API_KEY=your_openrouteservice_api_key
```

Ensure Django settings load these variables and that the API key is never committed to Git.

Run database migrations:

```bash
python manage.py migrate
```

Start the backend:

```bash
python manage.py runserver
```

Backend API:

```text
http://127.0.0.1:8000/api/routes/
```

### 3. Frontend Setup

Open another terminal:

```bash
cd frontend

npm install

npm run dev
```

Open the local frontend URL displayed by Vite, usually:

```text
http://localhost:5173
```

## API Endpoint

### Calculate Routes

**POST** `/api/routes/`

Example request:

```json
{
  "origin": "Kochi, Kerala",
  "destination": "Thrissur, Kerala",
  "departure_time": "2026-12-11T12:00:00+05:30",
  "load_weight": 25000,
  "checkpoint_interval_miles": 10
}
```

The API returns alternative routes, checkpoint weather data, risk classifications, route summaries, and the recommended route ID.

## Running Tests

From the backend directory:

```bash
python manage.py test routing
```

The test suite covers route recommendations, weather risk classification, checkpoint generation, and weather forecast handling.

## Security

- API keys and environment variables should remain outside version control.
- Configure production Django settings separately from local development settings.
- Set appropriate allowed hosts and CORS origins before deployment.

## Author

**Amina KM**

Full Stack Developer

## License

This project was developed as part of a Full Stack Developer technical assessment.
# weather-aware-truck-routing
