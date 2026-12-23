from math import isfinite


def _num(value):
    try:
        result = float(value)
        return result if isfinite(result) else None
    except (TypeError, ValueError):
        return None


def _valid_candles(candles):
    result = []

    if not isinstance(candles, list):
        return result

    for candle in candles:
        if not isinstance(candle, dict):
            continue

        high = _num(candle.get("high"))
        low = _num(candle.get("low"))
        close = _num(candle.get("close"))
        open_price = _num(candle.get("open"))

        if None in (high, low, close, open_price):
            continue

        if high < low or high < max(open_price, close):
            continue

        if low > min(open_price, close):
            continue

        result.append({
            "high": high,
            "low": low,
            "close": close,
            "open": open_price
        })

    return result


def _atr(candles, period=14):
    if len(candles) < period + 1:
        return None

    true_ranges = []

    for i in range(1, len(candles)):
        current = candles[i]
        previous_close = candles[i - 1]["close"]

        tr = max(
            current["high"] - current["low"],
            abs(current["high"] - previous_close),
            abs(current["low"] - previous_close)
        )

        true_ranges.append(tr)

    if len(true_ranges) < period:
        return None

    return sum(true_ranges[-period:]) / period


def analyze_volatility(candles, period=14):
    data = _valid_candles(candles)
    warnings = []

    if period < 2:
        period = 14

    if len(data) < period + 20:
        return {
            "status": "INSUFFICIENT_DATA",
            "volatility": "UNKNOWN",
            "atr": None,
            "atr_percent": None,
            "volatility_ratio": None,
            "market_condition": "UNKNOWN",
            "entry_warning": True,
            "reasons": [
                "At least period + 20 valid candles are required."
            ],
            "warnings": warnings
        }

    atr = _atr(data, period)

    if atr is None:
        return {
            "status": "ERROR",
            "volatility": "UNKNOWN",
            "atr": None,
            "entry_warning": True,
            "reasons": ["ATR calculation failed."],
            "warnings": warnings
        }

    current_price = data[-1]["close"]

    if current_price <= 0:
        return {
            "status": "ERROR",
            "volatility": "UNKNOWN",
            "atr": round(atr, 8),
            "entry_warning": True,
            "reasons": ["Invalid current market price."],
            "warnings": warnings
        }

    atr_percent = (atr / current_price) * 100

    historical_atrs = []

    for end in range(period + 1, len(data) + 1):
        value = _atr(data[:end], period)

        if value is not None:
            historical_atrs.append(value)

    baseline = (
        sum(historical_atrs[:-1]) / len(historical_atrs[:-1])
        if len(historical_atrs) > 1
        else None
    )

    ratio = (
        atr / baseline
        if baseline is not None and baseline > 0
        else None
    )

    if ratio is None:
        volatility = "UNKNOWN"
        warnings.append("Historical volatility baseline unavailable.")
    elif ratio < 0.65:
        volatility = "LOW"
    elif ratio <= 1.50:
        volatility = "NORMAL"
    elif ratio <= 2.00:
        volatility = "HIGH"
    else:
        volatility = "EXTREME"

    recent_ranges = [
        candle["high"] - candle["low"]
        for candle in data[-5:]
    ]

    average_range = (
        sum(recent_ranges) / len(recent_ranges)
        if recent_ranges else 0
    )

    range_ratio = (
        average_range / atr
        if atr > 0 else None
    )

    if volatility == "LOW":
        condition = "QUIET"
    elif volatility == "NORMAL":
        condition = "NORMAL"
    elif volatility in ("HIGH", "EXTREME"):
        condition = "VOLATILE"
    else:
        condition = "UNKNOWN"

    reasons = []

    if volatility == "LOW":
        reasons.append("Market volatility is below its recent baseline.")
    elif volatility == "NORMAL":
        reasons.append("Market volatility is within its recent baseline.")
    elif volatility == "HIGH":
        reasons.append("Market volatility is elevated.")
    elif volatility == "EXTREME":
        reasons.append("Market volatility is unusually elevated.")
    else:
        reasons.append("Volatility could not be classified.")

    if range_ratio is not None and range_ratio > 2:
        warnings.append("Recent candle ranges are unusually large.")

    entry_warning = (
        volatility in ("HIGH", "EXTREME", "UNKNOWN")
        or (range_ratio is not None and range_ratio > 2)
    )

    return {
        "status": "OK",
        "volatility": volatility,
        "atr": round(atr, 8),
        "atr_percent": round(atr_percent, 5),
        "volatility_ratio": (
            round(ratio, 3) if ratio is not None else None
        ),
        "recent_range_ratio": (
            round(range_ratio, 3)
            if range_ratio is not None else None
        ),
        "market_condition": condition,
        "entry_warning": entry_warning,
        "reasons": reasons,
        "warnings": warnings,
        "note": (
            "Volatility classification is relative to recent candles, "
            "not a prediction of future price movement."
        )
    }


def analyze_forex_volatility(candles, period=14):
    result = analyze_volatility(candles, period)
    result["market_type"] = "FOREX"
    return result


def analyze_binary_volatility(candles, period=14):
    result = analyze_volatility(candles, period)
    result["market_type"] = "BINARY"

    result["binary_entry_suitable"] = (
        result.get("status") == "OK"
        and result.get("volatility") == "NORMAL"
        and not result.get("entry_warning", True)
    )

    result["note"] = (
        "Normal volatility does not guarantee a successful Binary trade. "
        "Expiry, payout, spread and signal confirmation must also be checked."
    )

    return result
