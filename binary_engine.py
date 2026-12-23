def candle_parts(candle):
    o = float(candle["open"])
    h = float(candle["high"])
    l = float(candle["low"])
    c = float(candle["close"])

    body = abs(c - o)
    upper = h - max(o, c)
    lower = min(o, c) - l
    span = max(h - l, 0.00000001)

    return {
        "open": o,
        "high": h,
        "low": l,
        "close": c,
        "body": body,
        "upper": upper,
        "lower": lower,
        "range": span,
        "bullish": c > o,
        "bearish": c < o
    }


def detect_patterns(candles):
    if len(candles) < 30:
        return []

    a = candle_parts(candles[-3])
    b = candle_parts(candles[-2])
    c = candle_parts(candles[-1])

    patterns = []

    # Bullish Engulfing
    if (
        b["bearish"] and c["bullish"]
        and c["open"] <= b["close"]
        and c["close"] >= b["open"]
    ):
        patterns.append("BULLISH ENGULFING")

    # Bearish Engulfing
    if (
        b["bullish"] and c["bearish"]
        and c["open"] >= b["close"]
        and c["close"] <= b["open"]
    ):
        patterns.append("BEARISH ENGULFING")

    # Hammer
    if (
        c["lower"] >= c["body"] * 2
        and c["upper"] <= c["body"] * 0.5
        and c["close"] > c["low"] + c["range"] * 0.6
    ):
        patterns.append("HAMMER")

    # Shooting Star
    if (
        c["upper"] >= c["body"] * 2
        and c["lower"] <= c["body"] * 0.5
        and c["close"] < c["low"] + c["range"] * 0.4
    ):
        patterns.append("SHOOTING STAR")

    # Doji
    if c["body"] / c["range"] <= 0.10:
        patterns.append("DOJI")

    # Morning Star
    if (
        a["bearish"] and c["bullish"]
        and c["close"] > (a["open"] + a["close"]) / 2
        and b["body"] < a["body"] * 0.5
    ):
        patterns.append("MORNING STAR")

    # Evening Star
    if (
        a["bullish"] and c["bearish"]
        and c["close"] < (a["open"] + a["close"]) / 2
        and b["body"] < a["body"] * 0.5
    ):
        patterns.append("EVENING STAR")

    recent = [candle_parts(x) for x in candles[-3:]]

    if all(x["bullish"] for x in recent):
        patterns.append("THREE WHITE SOLDIERS")

    if all(x["bearish"] for x in recent):
        patterns.append("THREE BLACK CROWS")

    return patterns


def calculate_rsi(closes, period=14):
    changes = [
        closes[i] - closes[i - 1]
        for i in range(1, len(closes))
    ]

    gains = [max(x, 0) for x in changes]
    losses = [max(-x, 0) for x in changes]

    avg_gain = sum(gains[-period:]) / period
    avg_loss = sum(losses[-period:]) / period

    if avg_loss == 0:
        return 100 if avg_gain > 0 else 50

    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))



def calculate_atr(candles, period=14):
    if len(candles) < period + 1:
        return 0.0

    true_ranges = []
    for i in range(1, len(candles)):
        high = float(candles[i]["high"])
        low = float(candles[i]["low"])
        previous_close = float(candles[i - 1]["close"])

        true_ranges.append(max(
            high - low,
            abs(high - previous_close),
            abs(low - previous_close)
        ))

    recent = true_ranges[-period:]
    return sum(recent) / len(recent)


def calculate_trend_strength(ema_fast, ema_slow, atr):
    if atr <= 0:
        return 0.0

    ema_atr_ratio = abs(ema_fast - ema_slow) / atr
    return round(min(100.0, ema_atr_ratio * 25), 2)


def classify_volatility(atr, price):
    if price <= 0:
        return "UNKNOWN", 0.0

    atr_percent = (atr / price) * 100

    if atr_percent < 0.02:
        level = "LOW"
    elif atr_percent < 0.08:
        level = "MEDIUM"
    else:
        level = "HIGH"

    return level, atr_percent


def analyze_binary(candles, expiry=1, timeframe='1min'):
    if not candles or len(candles) < 50:
        return {
            "signal": "WAIT",
            "confirmation": 0,
            "reason": "At least 50 candles required",
            "patterns": [],
            "analysis": {}
        }

    closes = [float(x["close"]) for x in candles]
    latest = candle_parts(candles[-1])

    def calculate_ema(values, period):
        multiplier = 2 / (period + 1)
        ema = sum(values[:period]) / period

        for value in values[period:]:
            ema = (value - ema) * multiplier + ema

        return ema

    ema_fast = calculate_ema(closes, 20)
    ema_slow = calculate_ema(closes, 50)
    rsi = calculate_rsi(closes)

    patterns = detect_patterns(candles)

    support = min(float(x["low"]) for x in candles[-30:])
    resistance = max(float(x["high"]) for x in candles[-30:])

    price = latest["close"]
    price_range = max(resistance - support, 0.00000001)

    atr = calculate_atr(candles)
    trend_strength = calculate_trend_strength(ema_fast, ema_slow, atr)
    volatility_level, atr_percent = classify_volatility(atr, price)

    buy_score = 0
    sell_score = 0
    confirmations = []

    # Trend confirmation
    if ema_fast > ema_slow:
        buy_score += 20
        confirmations.append("BULLISH TREND")
    elif ema_fast < ema_slow:
        sell_score += 20
        confirmations.append("BEARISH TREND")

    # RSI confirmation
    if 50 < rsi < 70:
        buy_score += 15
        confirmations.append("BULLISH RSI")
    elif 30 < rsi < 50:
        sell_score += 15
        confirmations.append("BEARISH RSI")

    # Candle momentum
    if latest["bullish"]:
        buy_score += 10
        confirmations.append("BULLISH CANDLE")
    elif latest["bearish"]:
        sell_score += 10
        confirmations.append("BEARISH CANDLE")

    # Candlestick patterns
    bullish_patterns = {
        "BULLISH ENGULFING",
        "HAMMER",
        "MORNING STAR",
        "THREE WHITE SOLDIERS"
    }

    bearish_patterns = {
        "BEARISH ENGULFING",
        "SHOOTING STAR",
        "EVENING STAR",
        "THREE BLACK CROWS"
    }

    for pattern in patterns:
        if pattern in bullish_patterns:
            buy_score += 15
        elif pattern in bearish_patterns:
            sell_score += 15

    # Support and resistance proximity
    support_distance = abs(price - support) / price_range
    resistance_distance = abs(resistance - price) / price_range

    if support_distance < 0.12:
        buy_score += 10
        confirmations.append("NEAR SUPPORT")

    if resistance_distance < 0.12:
        sell_score += 10
        confirmations.append("NEAR RESISTANCE")

    # Expiry-aware candle momentum confirmation
    timeframe_minutes = {"1min": 1, "5min": 5, "15min": 15}.get(timeframe, 1)
    expiry_candles = max(1, (int(expiry) + timeframe_minutes - 1) // timeframe_minutes)
    expiry_window = candles[-expiry_candles:]
    expiry_bullish = sum(1 for x in expiry_window if float(x["close"]) > float(x["open"]))
    expiry_bearish = sum(1 for x in expiry_window if float(x["close"]) < float(x["open"]))
    expiry_total = len(expiry_window)

    expiry_momentum = "MIXED"
    if expiry_bullish > expiry_bearish and expiry_bullish / expiry_total >= 0.6:
        buy_score += 10
        expiry_momentum = "BULLISH"
        confirmations.append("EXPIRY MOMENTUM BULLISH")
    elif expiry_bearish > expiry_bullish and expiry_bearish / expiry_total >= 0.6:
        sell_score += 10
        expiry_momentum = "BEARISH"
        confirmations.append("EXPIRY MOMENTUM BEARISH")

    resolution_mismatch = expiry < timeframe_minutes
    resolution_notice = None
    if resolution_mismatch:
        resolution_notice = (
            f"WAIT: Expiry ({expiry}m) is shorter than candle timeframe "
            f"({timeframe_minutes}m). Use a smaller timeframe for valid confirmation."
        )

    difference = abs(buy_score - sell_score)

    if buy_score > sell_score:
        candidate = "CALL"
        winning_score = buy_score
    elif sell_score > buy_score:
        candidate = "PUT"
        winning_score = sell_score
    else:
        candidate = "WAIT"
        winning_score = 0

    confirmation = min(100, winning_score)

    entry_quality = "POOR"

    if confirmation >= 65 and difference >= 30 and trend_strength >= 4:
        entry_quality = "GOOD"
    elif confirmation >= 50 and difference >= 20 and trend_strength >= 2:
        entry_quality = "FAIR"

    filter_reasons = []

    if volatility_level == "HIGH":
        filter_reasons.append("HIGH VOLATILITY FILTER")
    if trend_strength < 2:
        filter_reasons.append("WEAK TREND FILTER")
    if atr <= 0:
        filter_reasons.append("ATR UNAVAILABLE")
    if resolution_mismatch:
        filter_reasons.append("EXPIRY/TIMEFRAME MISMATCH")

    if (
        candidate == "WAIT"
        or difference < 20
        or confirmation < 50
        or volatility_level == "HIGH"
        or trend_strength < 2
        or atr <= 0
        or resolution_mismatch
    ):
        signal = "WAIT"
    else:
        signal = candidate

    reasons = []

    if signal == "WAIT":
        reasons.append("Insufficient or conflicting confirmations")
    else:
        reasons.append(f"{signal} directional conditions detected")

    if "DOJI" in patterns:
        reasons.append("Doji detected: market indecision")

    reasons.extend(filter_reasons)

    return {
        "signal": signal,
        "candidate_signal": candidate,
        "confirmation": confirmation,
        "buy_score": buy_score,
        "sell_score": sell_score,
        "patterns": patterns,
        "confirmations": confirmations,
        "reason": "; ".join(reasons),
        "analysis": {
            "ema20": round(ema_fast, 6),
            "ema50": round(ema_slow, 6),
            "rsi": round(rsi, 2),
            "support": round(support, 6),
            "resistance": round(resistance, 6),
            "current_price": round(price, 6),
            "atr": round(atr, 8),
            "atr_percent": round(atr_percent, 4),
            "volatility": volatility_level,
            "trend_strength": round(trend_strength, 2),
            "entry_quality": entry_quality,
            "expiry_minutes": int(expiry),
            "expiry_candles_checked": expiry_total,
            "expiry_momentum": expiry_momentum,
            "resolution_notice": resolution_notice
        }
    }
