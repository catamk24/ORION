
import requests


GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


def get_weather(city):
    """Obține vremea actuală și prognoza zilnică și orară pentru o localitate."""
    city = city.strip()

    if not city:
        return None

    location_response = requests.get(
        GEOCODING_URL,
        params={
            "name": city,
            "count": 1,
            "language": "ro",
            "format": "json",
        },
        timeout=(5, 15),
    )
    location_response.raise_for_status()

    locations = location_response.json().get("results", [])

    if not locations:
        return None

    location = locations[0]

    forecast_response = requests.get(
        FORECAST_URL,
        params={
            "latitude": location["latitude"],
            "longitude": location["longitude"],
            "current": (
                "temperature_2m,"
                "apparent_temperature,"
                "relative_humidity_2m,"
                "precipitation,"
                "weather_code,"
                "wind_speed_10m"
            ),
            "hourly": (
                "temperature_2m,"
                "apparent_temperature,"
                "relative_humidity_2m,"
                "precipitation,"
                "precipitation_probability,"
                "weather_code,"
                "wind_speed_10m"
            ),
            "daily": (
                "temperature_2m_max,"
                "temperature_2m_min,"
                "precipitation_probability_max,"
                "precipitation_sum,"
                "weather_code"
            ),
            "forecast_days": 7,
            "timezone": location.get("timezone", "auto"),
        },
        timeout=(5, 15),
    )
    forecast_response.raise_for_status()

    return {
        "location": location["name"],
        "country": location.get("country", ""),
        "timezone": location.get("timezone", "auto"),
        "forecast": forecast_response.json(),
    }
