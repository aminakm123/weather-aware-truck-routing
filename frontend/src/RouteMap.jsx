
import { Fragment, useEffect } from 'react'
import {
  MapContainer,
  TileLayer,
  Polyline,
  Marker,
  Popup,
  Circle,
  useMap,
} from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

const routeColors = ['#2563eb', '#f97316', '#7c3aed']

const riskColors = {
  low: '#16a34a',
  moderate: '#eab308',
  high: '#f97316',
  severe: '#dc2626',
  no_travel: '#7f1d1d',
}

function getRouteColor(route, index, recommendedRouteId) {
  if (route.id === recommendedRouteId) {
    return '#16a34a'
  }

  return routeColors[index % routeColors.length]
}

function createCheckpointIcon(risk) {
  return L.divIcon({
    className: 'checkpoint-marker',
    html: `<div style="
      background: ${riskColors[risk] || '#64748b'};
      width: 14px;
      height: 14px;
      border: 2px solid white;
      border-radius: 50%;
      box-shadow: 0 1px 4px #555;
    "></div>`,
    iconSize: [14, 14],
    iconAnchor: [7, 7],
  })
}


function WeatherHeatmap({ routes, selectedForecastHour }) {
  return (
    <>
      {routes.map((route) =>
        route.checkpoints.map((checkpoint, index) => {
          const forecast = checkpoint.hourly_forecast?.find(
            (item) => item.hour_offset === selectedForecastHour
          )

          if (!forecast) {
            return null
          }

          const color = riskColors[forecast.overall_risk] || '#64748b'

          return (
            <Circle
              key={`${route.id}-heat-${index}`}
              center={[
                checkpoint.latitude,
                checkpoint.longitude,
              ]}
              radius={8000}
              pathOptions={{
                color,
                fillColor: color,
                fillOpacity: 0.35,
                opacity: 0.5,
                weight: 1,
              }}
            />
          )
        })
      )}
    </>
  )
}

function FitRoutes({ routes }) {
  const map = useMap()

  useEffect(() => {
    const positions = routes.flatMap((route) =>
      route.geometry.map(([longitude, latitude]) => [
        latitude,
        longitude,
      ])
    )

    if (positions.length > 0) {
      map.fitBounds(positions, {
        padding: [30, 30],
      })
    }
  }, [map, routes])

  return null
}

function RouteMap({
  routes,
  recommendedRouteId,
  selectedForecastHour,
}) {
  const firstRoute = routes[0]

  if (!firstRoute) {
    return null
  }

  const center = [
    firstRoute.geometry[0][1],
    firstRoute.geometry[0][0],
  ]

  return (
    <div>
      <MapContainer
        center={center}
        zoom={9}
        scrollWheelZoom={true}
        style={{ height: '500px', width: '100%' }}
      >
        <TileLayer
          attribution='&copy; OpenStreetMap contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <FitRoutes routes={routes} />

        <WeatherHeatmap
          routes={routes}
          selectedForecastHour={selectedForecastHour}
        />

        {routes.map((route, index) => {
          const positions = route.geometry.map(
            ([longitude, latitude]) => [latitude, longitude]
          )

          const routeColor = getRouteColor(
            route,
            index,
            recommendedRouteId
          )

          return (
            <Fragment key={route.id}>
              <Polyline
                positions={positions}
                pathOptions={{
                  color: routeColor,
                  weight: route.id === recommendedRouteId ? 6 : 4,
                  opacity: route.id === recommendedRouteId ? 1 : 0.7,
                }}
              />

              {route.checkpoints.map((checkpoint, checkpointIndex) => {
                const forecast = checkpoint.hourly_forecast?.find(
                  (item) => item.hour_offset === selectedForecastHour
                )                

                const risk = forecast?.overall_risk

                return (
                  <Marker
                    key={`${route.id}-${checkpointIndex}`}
                    position={[
                      checkpoint.latitude,
                      checkpoint.longitude,
                    ]}
                    icon={createCheckpointIcon(risk)}
                  >
                    <Popup>
                      <strong>Route {route.id}</strong>

                      <p>
                        Distance: {checkpoint.distance_from_start_miles} miles
                      </p>

                      {forecast ? (
                        <>
                          <p>
                            Forecast: {new Date(
                              forecast.forecast_time
                            ).toLocaleString()}
                          </p>
                          <p>Wind: {forecast.wind_mph} mph</p>
                          <p>Rain: {forecast.rain_in_per_hour} in/hr</p>
                          <p>Snow: {forecast.snow_in_per_hour} in/hr</p>
                          <p>
                            Risk: {forecast.overall_risk.replace('_', ' ')}
                          </p>
                        </>
                      ) : (
                        <p>Weather forecast unavailable for this hour.</p>
                      )}
                    </Popup>
                  </Marker>
                )
              })}
            </Fragment>
          )
        })}
      </MapContainer>

      <div style={{
        display: 'flex',
        flexWrap: 'wrap',
        gap: '16px',
        padding: '12px',
        background: '#ffffff',
        border: '1px solid #e2e8f0',
        fontSize: '13px',
      }}>
        <strong>Route Legend:</strong>

        {routes.map((route, index) => (
          <span key={route.id}>
            <span style={{
              display: 'inline-block',
              width: '22px',
              height: '4px',
              background: getRouteColor(
                route,
                index,
                recommendedRouteId
              ),
              verticalAlign: 'middle',
              marginRight: '5px',
            }} />
            Route {route.id}
            {route.id === recommendedRouteId && ' (Recommended)'}
          </span>
        ))}

        <strong>Weather Risk:</strong>

        {Object.entries(riskColors).map(([risk, color]) => (
          <span key={risk}>
            <span style={{
              display: 'inline-block',
              width: '12px',
              height: '12px',
              borderRadius: '50%',
              background: color,
              marginRight: '5px',
              verticalAlign: 'middle',
            }} />
            {risk.replace('_', ' ')}
          </span>
        ))}
      </div>
    </div>
  )
}

export default RouteMap
