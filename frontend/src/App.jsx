
import { useState } from 'react'
import axios from 'axios'
import './App.css'
import RouteMap from './RouteMap'

const API_URL = 'http://127.0.0.1:8000/api/routes/'

function App() {
  const [formData, setFormData] = useState({
    origin: '',
    destination: '',
    departure_time: '',
    load_weight: '',
    checkpoint_interval_miles: '10',
  })

  const [routes, setRoutes] = useState([])
  const [recommendedRouteId, setRecommendedRouteId] = useState(null)
  const [selectedForecastHour, setSelectedForecastHour] = useState(0)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  function handleChange(event) {
    const { name, value } = event.target

    setFormData({
      ...formData,
      [name]: value,
    })
  }

  
async function handleSubmit(event) {
  event.preventDefault()

  setLoading(true)
  setError('')
  setRoutes([])

  if (!formData.departure_time) {
    setError('Please select a departure date and time.')
    setLoading(false)
    return
  }

  try {
    const requestData = {
      ...formData,
      departure_time: new Date(formData.departure_time).toISOString(),
      load_weight: Number(formData.load_weight),
      checkpoint_interval_miles: Number(
        formData.checkpoint_interval_miles
      ),
    }

    const response = await axios.post(API_URL, requestData)

    setRoutes(response.data.routes)
    setRecommendedRouteId(response.data.recommended_route_id)
    setSelectedForecastHour(0)

  } catch (err) {
    if (err.response) {
      setError(err.response.data.error || 'Unable to calculate routes.')
    } else {
      setError('Could not connect to the server. Please try again.')
    }
  } finally {
    setLoading(false)
  }
}


  return (
    <main className="app-container">
      <header className="app-header">
        <h1>Weather-Aware Truck Routing</h1>
        <p>Find safer routes with weather risk analysis.</p>
      </header>

      <section className="route-form-section">
        <h2>Plan Your Route</h2>

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label htmlFor="origin">Origin</label>
            <input
              id="origin"
              name="origin"
              type="text"
              placeholder="Enter starting location"
              value={formData.origin}
              onChange={handleChange}
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="destination">Destination</label>
            <input
              id="destination"
              name="destination"
              type="text"
              placeholder="Enter destination"
              value={formData.destination}
              onChange={handleChange}
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="departure_time">Departure Date & Time</label>
            <input
              id="departure_time"
              name="departure_time"
              type="datetime-local"
              value={formData.departure_time}
              onChange={handleChange}
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="load_weight">Load Weight (lbs)</label>
            <input
              id="load_weight"
              name="load_weight"
              type="number"
              min="1"
              step="any"
              placeholder="Enter load weight"
              value={formData.load_weight}
              onChange={handleChange}
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="checkpoint_interval_miles">
              Weather Checkpoint Interval
            </label>
            <select
              id="checkpoint_interval_miles"
              name="checkpoint_interval_miles"
              value={formData.checkpoint_interval_miles}
              onChange={handleChange}
            >
              <option value="10">Every 10 miles</option>
              <option value="25">Every 25 miles</option>
              <option value="50">Every 50 miles</option>
            </select>
          </div>

          <button type="submit" className="submit-button" disabled={loading}>
            {loading ? 'Calculating Routes...' : 'Find Safe Routes'}
          </button>
        </form>

        {error && <p className="error-message">{error}</p>}
      </section>

      {routes.length > 0 && (
        <section className="results-section">
          <h2>Route Options</h2>

          {recommendedRouteId !== null ? (
            <div className="recommendation-message">
              <h3>Recommended Route: {recommendedRouteId}</h3>
              <p>
                This route offers the best balance of weather risk
                and travel time among the available safe routes.
              </p>
            </div>
          ) : (
            <div className="error-message">
              <h3>No Safe Route Available</h3>
              <p>
                All available routes contain No Travel weather
                conditions. Consider changing your departure time.
              </p>
            </div>
          )}

          <div className="forecast-control">
  <label htmlFor="forecast-hour">
    Weather Forecast: {selectedForecastHour} hours after departure
  </label>

  <input
    id="forecast-hour"
    type="range"
    min="0"
    max="48"
    step="1"
    value={selectedForecastHour}
    onChange={(event) =>
      setSelectedForecastHour(Number(event.target.value))
    }
  />

  <div className="forecast-range">
    <span>Departure (0h)</span>
    <span>48 hours</span>
  </div>
</div>

<RouteMap
  routes={routes}
  recommendedRouteId={recommendedRouteId}
  selectedForecastHour={selectedForecastHour}
/>

          {routes.map((route) => (
            <article className="route-card" key={route.id}>
              <h3>
                Route {route.id}
                {route.id === recommendedRouteId && ' - Recommended'}
              </h3>

              <p>Distance: {route.total_miles} miles</p>
              <p>Severe risk: {route.severe_miles} miles</p>
              <p>High risk: {route.high_miles} miles</p>
              <p>No travel: {route.no_travel_miles} miles</p>
              <p>Average risk: {route.average_risk}</p>
              <p>
                Travel time: {Math.round(route.duration_seconds / 60)} minutes
              </p>
            </article>
          ))}
        </section>
      )}
    </main>
  )
}

export default App
