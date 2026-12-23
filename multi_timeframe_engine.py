from math import isfinite


TIMEFRAMES = ("1min", "5min", "15min", "30min", "1h", "4h")


def _number(value):
    try:
        result = float(value)
        return result if isfinite(result) else None
    except (TypeError, ValueError):
        return None


def _ema(values, period):
    if len(values) < period:
        return None

    result = sum(values[:period]) / period
    multiplier = 2 / (period + 1)

    for value in values[period:]:
        result = (value - result) * multiplier + result

    return result


def _analyze_timeframe(candles):
    if not isinstance(candles, (list, tuple)):
        return {"status": "INSUFFICIENT_DATA", "trend": "UNKNOWN"}

    closes = []
    highs = []
    lows = []

    for candle in candles:
        if not isinstance(candle, dict):
            continue

        o = _number(candle.get("open"))
        h = _number(candle.get("high"))
        l = _number(candle.get("low"))
        c = _number(candle.get("close"))

        if None in (o, h, l, c):
            continue

        if h < max(o, c, l) or l > min(o, c, h):
            continue

        closes.append(c)
        highs.append(h)
        lows.append(l)

    if len(closes) < 50:
        return {
            "status": "INSUFFICIENT_DATA",
            "trend": "UNKNOWN",
            "candles_available": len(closes),
            "required_candles": 50
        }

    ema20 = _ema(closes, 20)
    ema50 = _ema(closes, 50)

    if ema20 is None or ema50 is None:
        return {"status": "INSUFFICIENT_DATA", "trend": "UNKNOWN"}

    current = closes[-1]
    previous = closes[-6]
    # Use the previous 20 completed candles, excluding current candle.
    recent_high = max(highs[-21:-1])
    recent_low = min(lows[-21:-1])

    if current > ema20 > ema50 and current > previous:
        trend = "BULLISH"
    elif current < ema20 < ema50 and current < previous:
        trend = "BEARISH"
    else:
        trend = "SIDEWAYS"

    if current > recent_high:
        structure = "BULLISH_BREAKOUT"
    elif current < recent_low:
        structure = "BEARISH_BREAKDOWN"
    else:
        structure = "RANGE"

    return {
        "status": "OK",
        "trend": trend,
        "structure": structure,
        "close": current,
        "ema20": round(ema20, 8),
        "ema50": round(ema50, 8),
        "candles_available": len(closes)
    }


def analyze_multi_timeframe(timeframe_data):
    if not isinstance(timeframe_data, dict):
        return {
            "status": "INVALID_INPUT",
            "overall_trend": "UNKNOWN",
            "alignment": "INSUFFICIENT_DATA",
            "timeframes": {},
            "warnings": ["Timeframe data must be a dictionary."]
        }

    results = {}
    warnings = []
    trends = []

    for timeframe in TIMEFRAMES:
        candles = timeframe_data.get(timeframe)

        if candles is None:
            results[timeframe] = {
                "status": "MISSING_DATA",
                "trend": "UNKNOWN"
            }
            warnings.append(f"{timeframe}: data unavailable.")
            continue

        result = _analyze_timeframe(candles)
        results[timeframe] = result

        if result["status"] == "OK":
            trends.append(result["trend"])
        else:
            warnings.append(f"{timeframe}: insufficient valid candles.")

    bullish = trends.count("BULLISH")
    bearish = trends.count("BEARISH")
    sideways = trends.count("SIDEWAYS")
    total = len(trends)

    if total < 3:
        overall = "UNKNOWN"
        alignment = "INSUFFICIENT_DATA"
        confidence = 0
    elif bullish > bearish and bullish >= total * 0.6:
        overall = "BULLISH"
        alignment = "ALIGNED" if bullish == total else "PARTIAL"
        confidence = round(bullish / total * 100)
    elif bearish > bullish and bearish >= total * 0.6:
        overall = "BEARISH"
        alignment = "ALIGNED" if bearish == total else "PARTIAL"
        confidence = round(bearish / total * 100)
    else:
        overall = "MIXED"
        alignment = "CONFLICTING"
        confidence = round(max(bullish, bearish, sideways) / total * 100)

    return {
        "status": "OK" if total >= 3 else "INSUFFICIENT_DATA",
        "overall_trend": overall,
        "alignment": alignment,
        "trend_agreement_score": confidence,
        "timeframes_analyzed": total,
        "bullish_timeframes": bullish,
        "bearish_timeframes": bearish,
        "sideways_timeframes": sideways,
        "timeframes": results,
        "warnings": warnings,
        "signal_note": (
            "Multi-timeframe confluence only; not a trade signal "
            "or a win-probability estimate."
        )
    }


def analyze_timeframes(timeframe_data):
    return analyze_multi_timeframe(timeframe_data)
