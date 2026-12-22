def analyze_technical(candles):
    if not candles or len(candles) < 30:
        return {
            "trend": "UNKNOWN",
            "rsi": 50,
            "ema20": 0,
            "ema50": 0,
            "signal": "WAIT",
            "confirmation": 0,
            "reason": "Not enough candle data"
        }

    closes = [float(c["close"]) for c in candles]

    def calculate_ema(values, period):
        multiplier = 2 / (period + 1)
        ema = sum(values[:period]) / period

        for price in values[period:]:
            ema = (price * multiplier) + (ema * (1 - multiplier))

        return ema

    def calculate_rsi(values, period=14):
        changes = [
            values[i] - values[i - 1]
            for i in range(1, len(values))
        ]

        gains = [max(change, 0) for change in changes[-period:]]
        losses = [max(-change, 0) for change in changes[-period:]]

        avg_gain = sum(gains) / period
        avg_loss = sum(losses) / period

        if avg_loss == 0:
            return 100 if avg_gain > 0 else 50

        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))

    ema20 = calculate_ema(closes, 20)
    ema50 = calculate_ema(closes, 50) if len(closes) >= 50 else None
    rsi = calculate_rsi(closes)

    trend = "RANGE"
    signal = "WAIT"
    confirmation = 0

    if ema50 is not None:
        if closes[-1] > ema20 > ema50:
            trend = "BULLISH"
            confirmation += 30

        elif closes[-1] < ema20 < ema50:
            trend = "BEARISH"
            confirmation += 30

    if trend == "BULLISH" and 50 < rsi < 70:
        signal = "BUY"
        confirmation += 30

    elif trend == "BEARISH" and 30 < rsi < 50:
        signal = "SELL"
        confirmation += 30

    if confirmation < 50:
        signal = "WAIT"

    return {
        "trend": trend,
        "rsi": round(rsi, 2),
        "ema20": round(ema20, 6),
        "ema50": round(ema50, 6) if ema50 is not None else None,
        "signal": signal,
        "confirmation": confirmation,
        "reason": "Technical indicators analyzed; confirmation is not a guarantee."
    }
