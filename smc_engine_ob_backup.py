def get_swing_points(data, left=2, right=2):
    swing_highs = []
    swing_lows = []

    for i in range(left, len(data) - right):
        high = data[i]["high"]
        low = data[i]["low"]

        if all(high > data[j]["high"] for j in range(i-left, i+right+1) if j != i):
            swing_highs.append((i, high))

        if all(low < data[j]["low"] for j in range(i-left, i+right+1) if j != i):
            swing_lows.append((i, low))

    return swing_highs, swing_lows




def detect_order_block(data, swing_high=None, swing_low=None, lookback=10):
    result = {
        "type": "NONE",
        "high": None,
        "low": None
    }

    if len(data) < 5:
        return result

    recent = data[-20:]
    average_range = sum(
        c["high"] - c["low"] for c in recent
    ) / len(recent)

    if average_range <= 0:
        return result

    last = data[-1]
    body = abs(last["close"] - last["open"])

    if body < average_range * 1.5:
        return result

    if (
        last["close"] > last["open"]
        and swing_high is not None
        and last["close"] > swing_high
    ):
        for i in range(len(data) - 2, max(-1, len(data) - lookback - 1), -1):
            candle = data[i]
            if candle["close"] < candle["open"]:
                return {
                    "type": "BULLISH ORDER BLOCK",
                    "high": candle["high"],
                    "low": candle["low"]
                }

    if (
        last["close"] < last["open"]
        and swing_low is not None
        and last["close"] < swing_low
    ):
        for i in range(len(data) - 2, max(-1, len(data) - lookback - 1), -1):
            candle = data[i]
            if candle["close"] > candle["open"]:
                return {
                    "type": "BEARISH ORDER BLOCK",
                    "high": candle["high"],
                    "low": candle["low"]
                }

    return result

def analyze_smc(candles):
    result = {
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
        "confirmation": 0,
        "structure": "UNKNOWN"
    }

    if not candles or len(candles) < 30:
        return result

    data = []

    try:
        for candle in candles:
            item = {
                "open": float(candle["open"]),
                "high": float(candle["high"]),
                "low": float(candle["low"]),
                "close": float(candle["close"])
            }

            if item["high"] < item["low"]:
                return result

            data.append(item)
    except (KeyError, TypeError, ValueError):
        return result

    swing_highs, swing_lows = get_swing_points(data)

    if len(swing_highs) < 2 or len(swing_lows) < 2:
        return result

    previous_high = swing_highs[-2][1]
    latest_high = swing_highs[-1][1]
    previous_low = swing_lows[-2][1]
    latest_low = swing_lows[-1][1]

    structure = "MIXED"
    trend = "RANGE"

    if latest_high > previous_high and latest_low > previous_low:
        structure = "HH-HL"
        trend = "BULLISH"

    elif latest_high < previous_high and latest_low < previous_low:
        structure = "LH-LL"
        trend = "BEARISH"

    last = data[-1]
    previous = data[-2]

    bos = "NONE"
    choch = "NONE"
    buy_score = 0
    sell_score = 0

    if last["close"] > latest_high and previous["close"] <= latest_high:
        if trend == "BEARISH":
            choch = "BULLISH CHoCH"
        else:
            bos = "BULLISH BOS"
        trend = "BULLISH"
        buy_score += 30

    elif last["close"] < latest_low and previous["close"] >= latest_low:
        if trend == "BULLISH":
            choch = "BEARISH CHoCH"
        else:
            bos = "BEARISH BOS"
        trend = "BEARISH"
        sell_score += 30

    # Liquidity Sweep
    liquidity = "NONE"

    if last["low"] < latest_low and last["close"] > latest_low:
        liquidity = "SELL SIDE LIQUIDITY SWEEP"
        buy_score += 20

    elif last["high"] > latest_high and last["close"] < latest_high:
        liquidity = "BUY SIDE LIQUIDITY SWEEP"
        sell_score += 20

    # Fair Value Gap
    fvg = "NONE"

    if data[-3]["high"] < last["low"]:
        fvg = "BULLISH FVG"
        buy_score += 15

    elif data[-3]["low"] > last["high"]:
        fvg = "BEARISH FVG"
        sell_score += 15

    # Order Block Detection
    order_block = detect_order_block(data, latest_high, latest_low)
    order_block_type = order_block["type"]
    order_block_high = order_block["high"]
    order_block_low = order_block["low"]

    if order_block_type == "BULLISH ORDER BLOCK":
        buy_score += 15
    elif order_block_type == "BEARISH ORDER BLOCK":
        sell_score += 15

    # Candle Momentum
    body = abs(last["close"] - last["open"])
    candle_range = last["high"] - last["low"]

    if candle_range > 0:
        strength = body / candle_range

        if last["close"] > last["open"] and strength >= 0.65:
            buy_score += 10

        elif last["close"] < last["open"] and strength >= 0.65:
            sell_score += 10

    confirmation = max(buy_score, sell_score)

    if buy_score >= 60 and buy_score > sell_score:
        signal = "BUY"
        risk = "MEDIUM RISK"
        reason = "Bullish structure and SMC confirmation detected."

    elif sell_score >= 60 and sell_score > buy_score:
        signal = "SELL"
        risk = "MEDIUM RISK"
        reason = "Bearish structure and SMC confirmation detected."

    else:
        signal = "WAIT"
        risk = "HIGH RISK"
        reason = "Insufficient SMC confirmation. Avoid entry."

    return {
        "signal": signal,
        "trend": trend,
        "risk": risk,
        "reason": reason,
        "bos": bos,
        "choch": choch,
        "fvg": fvg,
        "order_block": order_block_type,
        "order_block_high": order_block_high,
        "order_block_low": order_block_low,
        "liquidity": liquidity,
        "buy_score": buy_score,
        "sell_score": sell_score,
        "confirmation": confirmation,
        "structure": structure
    }
