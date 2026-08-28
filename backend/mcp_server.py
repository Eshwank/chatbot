import datetime
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP Server
mcp = FastMCP("Local Helper Server")

@mcp.tool()
def get_current_time() -> str:
    """Get the current system date and time. Use this when the user asks for the current time, date, or day."""
    now = datetime.datetime.now()
    return f"The current system time is {now.strftime('%Y-%m-%d %H:%M:%S')}."

@mcp.tool()
def fetch_weather(city: str) -> str:
    """Fetch the current weather details for a given city.
    
    Args:
        city: The name of the city (e.g. 'London', 'New York', 'Tokyo').
    """
    city_lower = city.lower().strip()
    if "london" in city_lower:
        return "Weather in London: 15°C, Light rain, Wind: 12 km/h NE, Humidity: 82%."
    elif "new york" in city_lower or "nyc" in city_lower:
        return "Weather in New York: 24°C, Partly cloudy, Wind: 8 km/h S, Humidity: 55%."
    elif "tokyo" in city_lower:
        return "Weather in Tokyo: 29°C, Sunny and clear, Wind: 5 km/h E, Humidity: 45%."
    elif "paris" in city_lower:
        return "Weather in Paris: 19°C, Mostly sunny, Wind: 10 km/h W, Humidity: 60%."
    else:
        return f"Weather in {city}: 22°C, Scattered clouds, Wind: 7 km/h, Humidity: 65%."

if __name__ == "__main__":
    # Run the server on stdio transport
    mcp.run(transport="stdio")
