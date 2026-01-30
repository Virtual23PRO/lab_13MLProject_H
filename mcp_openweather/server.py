import os
import requests
from typing import Annotated, Optional
from fastmcp import FastMCP

mcp = FastMCP("OpenWeather MCP")

API_KEY = os.getenv("OPENWEATHER_API_KEY", "")

def _require_key():
    if not API_KEY:
        raise RuntimeError("Missing OPENWEATHER_API_KEY env var")

def geocode_city(city: str, country: Optional[str] = None) -> tuple[float, float, str]:
    _require_key()
    q = f"{city},{country}" if country else city
    url = "https://api.openweathermap.org/geo/1.0/direct"
    r = requests.get(url, params={"q": q, "limit": 1, "appid": API_KEY}, timeout=20)
    r.raise_for_status()
    data = r.json()
    if not data:
        raise ValueError(f"Could not geocode city={city} country={country}")
    lat = data[0]["lat"]
    lon = data[0]["lon"]
    name = data[0].get("name", city)
    return lat, lon, name

@mcp.tool(description="Daily weather forecast up to 16 days ahead for a given city")
def daily_forecast(
    city: Annotated[str, "City name, e.g. Warsaw"],
    country: Annotated[Optional[str], "Optional country name or code, e.g. PL"] = None,
    days: Annotated[int, "How many days (1-16)"] = 7,
) -> str:
    _require_key()
    days = max(1, min(16, days))
    lat, lon, name = geocode_city(city, country)

    url = "https://api.openweathermap.org/data/2.5/forecast/daily"
    r = requests.get(
        url,
        params={
            "lat": lat,
            "lon": lon,
            "cnt": days,
            "appid": API_KEY,
            "units": "metric",
        },
        timeout=20,
    )
    r.raise_for_status()
    payload = r.json()

    out_days = []
    for d in payload.get("list", []):
        out_days.append(
            {
                "dt": d.get("dt"),
                "temp_min": d.get("temp", {}).get("min"),
                "temp_max": d.get("temp", {}).get("max"),
                "humidity": d.get("humidity"),
                "wind_speed": d.get("speed"),
                "weather": (d.get("weather", [{}])[0].get("description")),
                "rain": d.get("rain", 0),
            }
        )

    return str(
        {
            "city": name,
            "lat": lat,
            "lon": lon,
            "days": out_days,
            "note": "daily_forecast (<=16 days)",
        }
    )

@mcp.tool(description="Monthly average weather statistics for a given city and month (beyond 16 days use-case)")
def monthly_average(
    city: Annotated[str, "City name, e.g. Warsaw"],
    year: Annotated[int, "Year, e.g. 2026"],
    month: Annotated[int, "Month 1-12"],
    country: Annotated[Optional[str], "Optional country name or code"] = None,
) -> str:
    _require_key()
    month = max(1, min(12, month))
    lat, lon, name = geocode_city(city, country)

    url = "https://api.openweathermap.org/data/3.0/onecall/month"
    r = requests.get(
        url,
        params={
            "lat": lat,
            "lon": lon,
            "month": month,
            "year": year,
            "appid": API_KEY,
            "units": "metric",
        },
        timeout=20,
    )
    r.raise_for_status()
    payload = r.json()

    return str(
        {
            "city": name,
            "month": month,
            "year": year,
            "summary": payload,
            "note": "monthly_average (>16 days)",
        }
    )

if __name__ == "__main__":
    mcp.run(transport="streamable-http", port=8001)
