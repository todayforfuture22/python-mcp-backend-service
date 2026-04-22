from __future__ import annotations

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Weather Server", json_response=True)

WEATHER_DATA = {
    "London": {"city": "London", "temperature_c": 13, "condition": "Cloudy", "rain_probability": 65},
    "Paris": {"city": "Paris", "temperature_c": 17, "condition": "Partly cloudy", "rain_probability": 20},
    "New York": {"city": "New York", "temperature_c": 19, "condition": "Sunny", "rain_probability": 5},
}


@mcp.tool()
def get_weather(city: str) -> dict:
    """Retrieve current weather for a city."""
    return WEATHER_DATA.get(
        city,
        {"city": city, "temperature_c": 15, "condition": "Unknown", "rain_probability": 30},
    )


if __name__ == "__main__":
    mcp.run()
