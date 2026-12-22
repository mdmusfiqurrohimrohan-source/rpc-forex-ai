def analyze_ict(candles):
    if not candles or len(candles) < 30:
        return {
            "bias": "UNKNOWN",
            "premium_discount": "UNKNOWN",
            "displacement": "NONE",
            "inducement": "UNKNOWN",
            "signal": "WAIT",
            "confirmation": 0,
            "reason": "Not enough candle data"
        }

    data = []

    for candle in candles:
        data.append({
            "open": float(candle["open"]),
            "high": float(candle["high"]),
            "low": float(candle["low"]),
            "close": float(candle["close"])
        })

    recent = data[-30:]
    last = data[-1]

    range_high = max(c["high"] for c in recent)
    range_low = min(c["low"] for c in recent)
    midpoint = (range_high + range_low) / 2

    premium_discount = (
        "PREMIUM" if last["close"] > midpoint else "DISCOUNT"
    )

    displacement = "NONE"
    confirmation = 0

    candle_range = last["high"] - last["low"]
    body = abs(last["close"] - last["open"])

    if candle_range > 0:
        strength = body / candle_range

        if strength >= 0.70 and last["close"] > last["open"]:
            displacement = "BULLISH DISPLACEMENT"
            confirmation += 25

        elif strength >= 0.70 and last["close"] < last["open"]:
            displacement = "BEARISH DISPLACEMENT"
            confirmation += 25

    inducement = "NOT CONFIRMED"

    previous_high = max(c["high"] for c in recent[:-1])
    previous_low = min(c["low"] for c in recent[:-1])

    if last["low"] < previous_low and last["close"] > previous_low:
        inducement = "SELL SIDE LIQUIDITY TAKEN"
        confirmation += 20

    elif last["high"] > previous_high and last["close"] < previous_high:
        inducement = "BUY SIDE LIQUIDITY TAKEN"
        confirmation += 20

    bias = "RANGE"

    if displacement == "BULLISH DISPLACEMENT":
        bias = "BULLISH"

    elif displacement == "BEARISH DISPLACEMENT":
        bias = "BEARISH"

    signal = "WAIT"

    if bias == "BULLISH" and premium_discount == "DISCOUNT":
        signal = "BUY"
        confirmation += 20

    elif bias == "BEARISH" and premium_discount == "PREMIUM":
        signal = "SELL"
        confirmation += 20

    if confirmation < 50:
        signal = "WAIT"

    return {
        "bias": bias,
        "premium_discount": premium_discount,
        "displacement": displacement,
        "inducement": inducement,
        "signal": signal,
        "confirmation": min(confirmation, 100),
        "reason": "ICT conditions analyzed; further confirmation may be needed."
    }
