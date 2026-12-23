from statistics import median


def _valid_candles(candles):
    cleaned = []
    for c in candles or []:
        try:
            o = float(c["open"])
            h = float(c["high"])
            l = float(c["low"])
            cl = float(c["close"])

            if min(o, h, l, cl) <= 0:
                continue
            if h < max(o, cl) or l > min(o, cl) or h < l:
                continue

            cleaned.append({
                "open": o, "high": h,
                "low": l, "close": cl,
                "datetime": c.get("datetime")
            })
        except (KeyError, TypeError, ValueError):
            continue
    return cleaned


def _atr(candles, period=14):
    if len(candles) < 2:
        return 0.0

    values = []
    for i in range(1, len(candles)):
        c = candles[i]
        prev = candles[i - 1]["close"]
        values.append(max(
            c["high"] - c["low"],
            abs(c["high"] - prev),
            abs(c["low"] - prev)
        ))
    return median(values[-period:]) if values else 0.0


def _cluster_levels(values, tolerance):
    levels = []
    for value in values:
        matched = None
        for level in levels:
            if abs(value - level["price"]) <= tolerance:
                matched = level
                break

        if matched is None:
            levels.append({"values": [value], "price": value})
        else:
            matched["values"].append(value)
            matched["price"] = sum(matched["values"]) / len(matched["values"])

    return levels


def detect_support_resistance(candles, lookback=100):
    data = _valid_candles(candles)[-lookback:]

    if len(data) < 20:
        return {
            "support": [],
            "resistance": [],
            "status": "INSUFFICIENT DATA"
        }

    atr = _atr(data)
    tolerance = max(atr * 0.25, data[-1]["close"] * 0.0001)

    lows, highs = [], []

    for i in range(2, len(data) - 2):
        if data[i]["low"] < min(
            data[j]["low"] for j in range(i - 2, i + 3) if j != i
        ):
            lows.append((i, data[i]["low"]))

        if data[i]["high"] > max(
            data[j]["high"] for j in range(i - 2, i + 3) if j != i
        ):
            highs.append((i, data[i]["high"]))

    def build_zones(points, zone_type):
        clusters = _cluster_levels(
            [p[1] for p in points], tolerance
        )
        zones = []

        for cluster in clusters:
            price = cluster["price"]
            touches = len(cluster["values"])

            zones.append({
                "type": zone_type,
                "low": round(price - tolerance, 8),
                "high": round(price + tolerance, 8),
                "price": round(price, 8),
                "touches": touches,
                "strength": min(100, touches * 20),
                "confirmed": touches >= 2
            })

        return sorted(
            zones,
            key=lambda z: z["strength"],
            reverse=True
        )[:8]

    return {
        "support": build_zones(lows, "SUPPORT"),
        "resistance": build_zones(highs, "RESISTANCE"),
        "atr": round(atr, 8),
        "tolerance": round(tolerance, 8),
        "status": "OK"
    }


def analyze_market_structure(candles):
    data = _valid_candles(candles)

    result = {
        "status": "INSUFFICIENT DATA",
        "trend": "UNKNOWN",
        "market_condition": "UNKNOWN",
        "support_resistance": {},
        "breakout": "NONE",
        "trap": "NONE",
        "liquidity_sweep": "NONE",
        "structure": "NONE",
        "signal_filter": "WAIT",
        "warnings": []
    }

    if len(data) < 30:
        result["warnings"].append("At least 30 valid candles required")
        return result

    levels = detect_support_resistance(data)
    result["support_resistance"] = levels

    atr = levels.get("atr", 0)
    latest = data[-1]
    previous = data[-2]
    price = latest["close"]

    if atr <= 0:
        result["warnings"].append("ATR unavailable")
        return result

    recent = data[-20:]
    recent_high = max(c["high"] for c in recent)
    recent_low = min(c["low"] for c in recent)

    width = recent_high - recent_low
    result["market_condition"] = (
        "RANGE" if width < atr * 8 else "VOLATILE/TRENDING"
    )

    ups = sum(
        data[i]["close"] > data[i - 1]["close"]
        for i in range(-5, 0)
    )
    downs = sum(
        data[i]["close"] < data[i - 1]["close"]
        for i in range(-5, 0)
    )

    if ups >= 4:
        result["trend"] = "BULLISH"
    elif downs >= 4:
        result["trend"] = "BEARISH"
    else:
        result["trend"] = "SIDEWAYS"

    support = [
        z for z in levels["support"]
        if z["price"] < price
    ]
    resistance = [
        z for z in levels["resistance"]
        if z["price"] > price
    ]

    nearest_support = max(
        support, key=lambda z: z["price"], default=None
    )
    nearest_resistance = min(
        resistance, key=lambda z: z["price"], default=None
    )

    body = abs(latest["close"] - latest["open"])
    upper_wick = latest["high"] - max(
        latest["open"], latest["close"]
    )
    lower_wick = min(
        latest["open"], latest["close"]
    ) - latest["low"]

    # Breakout and failed-breakout validation
    if latest["close"] > previous["high"] and body >= atr * 0.35:
        result["breakout"] = "BULLISH CLOSE BREAKOUT"
    elif latest["close"] < previous["low"] and body >= atr * 0.35:
        result["breakout"] = "BEARISH CLOSE BREAKOUT"

    if (
        latest["high"] > previous["high"]
        and latest["close"] < previous["high"]
    ):
        result["trap"] = "POTENTIAL BULL TRAP"

    if (
        latest["low"] < previous["low"]
        and latest["close"] > previous["low"]
    ):
        result["trap"] = "POTENTIAL BEAR TRAP"

    # Liquidity sweep: wick beyond a recent extreme, close back inside
    prior_high = max(c["high"] for c in data[-21:-1])
    prior_low = min(c["low"] for c in data[-21:-1])

    if latest["high"] > prior_high and latest["close"] < prior_high:
        result["liquidity_sweep"] = "BUY-SIDE LIQUIDITY SWEPT"
    elif latest["low"] < prior_low and latest["close"] > prior_low:
        result["liquidity_sweep"] = "SELL-SIDE LIQUIDITY SWEPT"

    # Support/resistance rejection
    if nearest_support:
        if (
            latest["low"] <= nearest_support["high"]
            and latest["close"] > nearest_support["high"]
            and lower_wick > body
        ):
            result["support_rejection"] = "BULLISH REJECTION"

    if nearest_resistance:
        if (
            latest["high"] >= nearest_resistance["low"]
            and latest["close"] < nearest_resistance["low"]
            and upper_wick > body
        ):
            result["resistance_rejection"] = "BEARISH REJECTION"

    # Basic swing structure
    swing_highs = []
    swing_lows = []

    for i in range(2, len(data) - 2):
        if data[i]["high"] > max(
            data[j]["high"] for j in range(i - 2, i + 3) if j != i
        ):
            swing_highs.append(data[i]["high"])

        if data[i]["low"] < min(
            data[j]["low"] for j in range(i - 2, i + 3) if j != i
        ):
            swing_lows.append(data[i]["low"])

    if len(swing_highs) >= 2 and len(swing_lows) >= 2:
        higher_high = swing_highs[-1] > swing_highs[-2]
        higher_low = swing_lows[-1] > swing_lows[-2]
        lower_high = swing_highs[-1] < swing_highs[-2]
        lower_low = swing_lows[-1] < swing_lows[-2]

        if higher_high and higher_low:
            result["structure"] = "HH + HL"
        elif lower_high and lower_low:
            result["structure"] = "LH + LL"
        else:
            result["structure"] = "MIXED STRUCTURE"

    # Conservative filter: no trade decision from structure alone
    if result["trap"] != "NONE":
        result["warnings"].append("Possible trap: wait for confirmation")

    if result["breakout"] != "NONE":
        result["warnings"].append("Breakout needs retest validation")

    if result["liquidity_sweep"] != "NONE":
        result["warnings"].append("Liquidity sweep detected")

    result["status"] = "OK"
    return result
