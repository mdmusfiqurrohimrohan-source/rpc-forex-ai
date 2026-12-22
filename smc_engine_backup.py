
def get_swing_points(data, left=2, right=2):
    swing_highs = []
    swing_lows = []

    for i in range(left, len(data) - right):
        high = data[i]["high"]
        low = data[i]["low"]

        if all(
            high > data[j]["high"]
            for j in range(i - left, i + right + 1)
            if j != i
        ):
            swing_highs.append((i, high))

        if all(
            low < data[j]["low"]
            for j in range(i - left, i + right + 1)
            if j != i
        ):
            swing_lows.append((i, low))

    return swing_highs, swing_lows


def analyze_smc(candles):

    if not candles or len(candles) < 30:
        return {
            "signal": "WAIT",
            "trend": "UNKNOWN",
            "risk": "HIGH RISK",
            "reason": "Not enough candle data",
            "bos": "NONE",
            "choch": "NONE",
            "fvg": "NONE",
            "order_block": "NONE",
            "liquidity": "NONE",
            "buy_score": 0,
            "sell_score": 0,
            "confirmation": 0
        }

    data = []

    for candle in candles:
        data.append({
            "open": float(candle["open"]),
            "high": float(candle["high"]),
            "low": float(candle["low"]),
            "close": float(candle["close"])
        })

    last = data[-1]

    swing_highs, swing_lows = get_swing_points(data)

    trend = "RANGE"
    bos = "NONE"
    choch = "NONE"
    fvg = "NONE"
    order_block = "NONE"
    liquidity = "NONE"

    score_buy = 0
    score_sell = 0

    # Market Structure

    if len(swing_highs) >= 2 and len(swing_lows) >= 2:

        high1 = swing_highs[-2][1]
        high2 = swing_highs[-1][1]

        low1 = swing_lows[-2][1]
        low2 = swing_lows[-1][1]

        if high2 > high1 and low2 > low1:
            trend = "BULLISH"

        elif high2 < high1 and low2 < low1:
            trend = "BEARISH"

    # BOS and CHoCH

    if swing_highs and last["close"] > swing_highs[-1][1]:

        if trend == "BEARISH":
            choch = "BULLISH CHoCH"
            score_buy += 25
        else:
            bos = "BULLISH BOS"
            score_buy += 25

        trend = "BULLISH"

    elif swing_lows and last["close"] < swing_lows[-1][1]:

        if trend == "BULLISH":
            choch = "BEARISH CHoCH"
            score_sell += 25
        else:
            bos = "BEARISH BOS"
            score_sell += 25

        trend = "BEARISH"

    # Liquidity Sweep

    if swing_lows:
        previous_low = swing_lows[-1][1]

        if last["low"] < previous_low and last["close"] > previous_low:
            liquidity = "SELL SIDE LIQUIDITY SWEEP"
            score_buy += 20

    if swing_highs:
        previous_high = swing_highs[-1][1]

        if last["high"] > previous_high and last["close"] < previous_high:
            liquidity = "BUY SIDE LIQUIDITY SWEEP"
            score_sell += 20

    # Fair Value Gap

    first = data[-3]
    third = data[-1]

    if first["high"] < third["low"]:
        fvg = "BULLISH FVG"
        score_buy += 15

    elif first["low"] > third["high"]:
        fvg = "BEARISH FVG"
        score_sell += 15

    # Order Block

    if trend == "BULLISH":

        for i in range(len(data) - 2, max(-1, len(data) - 12), -1):
            candle = data[i]

            if candle["close"] < candle["open"]:
                order_block = "BULLISH ORDER BLOCK"
                score_buy += 15
                break

    elif trend == "BEARISH":

        for i in range(len(data) - 2, max(-1, len(data) - 12), -1):
            candle = data[i]

            if candle["close"] > candle["open"]:
                order_block = "BEARISH ORDER BLOCK"
                score_sell += 15
                break

    # Candle Momentum

    body = abs(last["close"] - last["open"])
    candle_range = last["high"] - last["low"]

    if candle_range > 0:

        strength = body / candle_range

        if last["close"] > last["open"] and strength >= 0.65:
            score_buy += 10

        elif last["close"] < last["open"] and strength >= 0.65:
            score_sell += 10

    # Final Signal

    confirmation = max(score_buy, score_sell)

    if score_buy >= 60 and score_buy > score_sell:
        signal = "BUY"
        risk = "MEDIUM RISK"

    elif score_sell >= 60 and score_sell > score_buy:
        signal = "SELL"
        risk = "MEDIUM RISK"

    else:
        signal = "WAIT"
        risk = "HIGH RISK"

    if signal == "WAIT":
        reason = "Insufficient SMC confirmation. Avoid entry."

    elif signal == "BUY":
        reason = "Bullish SMC conditions detected. Check entry confirmation."

    else:
        reason = "Bearish SMC conditions detected. Check entry confirmation."

    return {
        "signal": signal,
        "trend": trend,
        "risk": risk,
        "reason": reason,
        "bos": bos,
        "choch": choch,
        "fvg": fvg,
        "order_block": order_block,
        "liquidity": liquidity,
        "buy_score": score_buy,
        "sell_score": score_sell,
        "confirmation": confirmation
    }
