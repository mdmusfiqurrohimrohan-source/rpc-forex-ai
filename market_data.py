import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("TWELVE_DATA_API_KEY")
BASE_URL = "https://api.twelvedata.com/time_series"


def get_market_data(symbol="EUR/USD", interval="1min", outputsize=200, exclude_latest=False):
    if not API_KEY:
        return {
            "success": False,
            "error": "API key not configured",
            "candles": []
        }

    params = {
        "symbol": symbol,
        "interval": interval,
        "outputsize": outputsize,
        "apikey": API_KEY,
        "format": "JSON"
    }

    try:
        response = requests.get(
            BASE_URL,
            params=params,
            timeout=20
        )
        response.raise_for_status()
        result = response.json()

        if "values" not in result:
            return {
                "success": False,
                "error": result.get("message", "Market data unavailable"),
                "candles": []
            }

        candles = []

        for item in reversed(result["values"]):
            candles.append({
                "datetime": item["datetime"],
                "open": float(item["open"]),
                "high": float(item["high"]),
                "low": float(item["low"]),
                "close": float(item["close"])
            })

        if exclude_latest and candles:
            candles.pop()

        return {
            "success": True,
            "symbol": symbol,
            "interval": interval,
            "candles": candles
        }

    except requests.RequestException as error:
        return {
            "success": False,
            "error": str(error),
            "candles": []
        }

    except (ValueError, KeyError, TypeError) as error:
        return {
            "success": False,
            "error": str(error),
            "candles": []
        }
