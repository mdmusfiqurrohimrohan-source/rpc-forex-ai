from math import sqrt


def ema(values, period):
    if len(values) < period:
        return None

    multiplier = 2 / (period + 1)
    result = sum(values[:period]) / period

    for value in values[period:]:
        result = (value - result) * multiplier + result

    return result


def sma(values, period):
    if len(values) < period:
        return None
    return sum(values[-period:]) / period


def rsi_wilder(values, period=14):
    if len(values) <= period:
        return None

    changes = [
        values[i] - values[i - 1]
        for i in range(1, len(values))
    ]

    gains = [max(x, 0) for x in changes]
    losses = [max(-x, 0) for x in changes]

    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    for i in range(period, len(changes)):
        avg_gain = (
            avg_gain * (period - 1) + gains[i]
        ) / period
        avg_loss = (
            avg_loss * (period - 1) + losses[i]
        ) / period

    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0

    rs = avg_gain / avg_loss
    return round(100 - (100 / (1 + rs)), 2)


def calculate_atr(candles, period=14):
    if len(candles) <= period:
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

    value = sum(true_ranges[:period]) / period

    for tr in true_ranges[period:]:
        value = (
            value * (period - 1) + tr
        ) / period

    return round(value, 8)


def calculate_macd(values):
    if len(values) < 35:
        return None

    fast = []
    slow = []

    multiplier_fast = 2 / 13
    multiplier_slow = 2 / 27

    fast_value = sum(values[:12]) / 12
    slow_value = sum(values[:26]) / 26

    macd_values = []

    for i, price in enumerate(values):
        if i >= 12:
            fast_value += (price - fast_value) * multiplier_fast

        if i >= 26:
            slow_value += (price - slow_value) * multiplier_slow

        if i >= 25:
            macd_values.append(fast_value - slow_value)

    if len(macd_values) < 9:
        return None

    signal = ema(macd_values, 9)
    macd_line = macd_values[-1]

    return {
        "macd": round(macd_line, 8),
        "signal": round(signal, 8),
        "histogram": round(macd_line - signal, 8),
        "trend": (
            "BULLISH" if macd_line > signal
            else "BEARISH" if macd_line < signal
            else "NEUTRAL"
        )
    }


def calculate_bollinger(values, period=20, deviations=2):
    if len(values) < period:
        return None

    middle = sma(values, period)
    variance = sum(
        (x - middle) ** 2 for x in values[-period:]
    ) / period

    standard_deviation = sqrt(variance)

    upper = middle + deviations * standard_deviation
    lower = middle - deviations * standard_deviation

    return {
        "upper": round(upper, 8),
        "middle": round(middle, 8),
        "lower": round(lower, 8),
        "bandwidth": round(
            (upper - lower) / middle * 100, 4
        ) if middle else None
    }


def calculate_stochastic(candles, period=14, smooth=3):
    if len(candles) < period + smooth - 1:
        return None

    k_values = []

    for i in range(len(candles) - smooth + 1, len(candles) + 1):
        window = candles[i - period:i]
        highest = max(c["high"] for c in window)
        lowest = min(c["low"] for c in window)
        close = window[-1]["close"]

        if highest == lowest:
            k_values.append(50.0)
        else:
            k_values.append(
                (close - lowest) / (highest - lowest) * 100
            )

    k = k_values[-1]
    d = sum(k_values) / len(k_values)

    return {
        "k": round(k, 2),
        "d": round(d, 2),
        "condition": (
            "OVERBOUGHT" if k >= 80
            else "OVERSOLD" if k <= 20
            else "NEUTRAL"
        )
    }


def calculate_adx(candles, period=14):
    if len(candles) <= period * 2:
        return None

    plus_dm = []
    minus_dm = []
    true_ranges = []

    for i in range(1, len(candles)):
        current = candles[i]
        previous = candles[i - 1]

        up_move = current["high"] - previous["high"]
        down_move = previous["low"] - current["low"]

        plus_dm.append(
            up_move if up_move > down_move and up_move > 0 else 0
        )
        minus_dm.append(
            down_move if down_move > up_move and down_move > 0 else 0
        )

        true_ranges.append(max(
            current["high"] - current["low"],
            abs(current["high"] - previous["close"]),
            abs(current["low"] - previous["close"])
        ))

    def wilder_smooth(values):
        current = sum(values[:period])
        output = []

        for value in values[period:]:
            current = current - current / period + value
            output.append(current)

        return output

    tr_smooth = wilder_smooth(true_ranges)
    plus_smooth = wilder_smooth(plus_dm)
    minus_smooth = wilder_smooth(minus_dm)

    dx_values = []

    for tr, plus, minus in zip(
        tr_smooth, plus_smooth, minus_smooth
    ):
        if tr <= 0:
            continue

        plus_di = 100 * plus / tr
        minus_di = 100 * minus / tr
        total = plus_di + minus_di

        dx_values.append(
            100 * abs(plus_di - minus_di) / total
            if total else 0
        )

    if len(dx_values) < period:
        return None

    adx = sum(dx_values[:period]) / period

    for value in dx_values[period:]:
        adx = (adx * (period - 1) + value) / period

    return {
        "adx": round(adx, 2),
        "strength": (
            "STRONG" if adx >= 25
            else "WEAK" if adx < 20
            else "MODERATE"
        )
    }


def calculate_vwap(candles):
    if not candles or any("volume" not in c for c in candles):
        return {
            "value": None,
            "status": "VOLUME DATA UNAVAILABLE"
        }

    total_volume = 0
    total_value = 0

    for c in candles:
        try:
            volume = float(c["volume"])
            typical = (
                c["high"] + c["low"] + c["close"]
            ) / 3

            if volume < 0:
                continue

            total_volume += volume
            total_value += typical * volume
        except (ValueError, TypeError, KeyError):
            continue

    if total_volume <= 0:
        return {
            "value": None,
            "status": "INVALID VOLUME"
        }

    return {
        "value": round(total_value / total_volume, 8),
        "status": "AVAILABLE"
    }


def calculate_fibonacci(candles, lookback=100):
    data = candles[-lookback:]

    if len(data) < 10:
        return None

    high = max(c["high"] for c in data)
    low = min(c["low"] for c in data)
    difference = high - low

    if difference <= 0:
        return None

    return {
        "swing_high": round(high, 8),
        "swing_low": round(low, 8),
        "levels": {
            "0.236": round(high - difference * 0.236, 8),
            "0.382": round(high - difference * 0.382, 8),
            "0.500": round(high - difference * 0.500, 8),
            "0.618": round(high - difference * 0.618, 8),
            "0.786": round(high - difference * 0.786, 8)
        }
    }


def calculate_pivots(candles):
    if len(candles) < 2:
        return None

    previous = candles[-2]
    high = previous["high"]
    low = previous["low"]
    close = previous["close"]

    pivot = (high + low + close) / 3

    return {
        "pivot": round(pivot, 8),
        "r1": round(2 * pivot - low, 8),
        "r2": round(pivot + high - low, 8),
        "s1": round(2 * pivot - high, 8),
        "s2": round(pivot - high + low, 8),
        "note": "Previous candle pivot; not session-based"
    }


def detect_rsi_divergence(candles, period=14):
    if len(candles) < period + 12:
        return "INSUFFICIENT DATA"

    data = candles[-(period + 12):]
    closes = [c["close"] for c in data]

    split = len(data) // 2
    first_rsi = rsi_wilder(closes[:split], period)
    second_rsi = rsi_wilder(closes[split - period:], period)

    if first_rsi is None or second_rsi is None:
        return "UNAVAILABLE"

    first_price = closes[split - 1]
    second_price = closes[-1]

    if second_price < first_price and second_rsi > first_rsi:
        return "POTENTIAL BULLISH DIVERGENCE"

    if second_price > first_price and second_rsi < first_rsi:
        return "POTENTIAL BEARISH DIVERGENCE"

    return "NONE"


def analyze_indicators(candles):
    data = []

    for c in candles or []:
        try:
            o = float(c["open"])
            h = float(c["high"])
            l = float(c["low"])
            close = float(c["close"])

            if min(o, h, l, close) <= 0:
                continue
            if h < max(o, close) or l > min(o, close):
                continue

            item = {
                "open": o, "high": h,
                "low": l, "close": close
            }

            if "volume" in c:
                item["volume"] = c["volume"]

            data.append(item)
        except (ValueError, TypeError, KeyError):
            continue

    if len(data) < 35:
        return {
            "status": "INSUFFICIENT DATA",
            "required": 35,
            "received": len(data)
        }

    closes = [c["close"] for c in data]
    latest = closes[-1]

    emas = {
        str(p): ema(closes, p)
        for p in (9, 20, 50, 200)
        if len(closes) >= p
    }

    smas = {
        str(p): sma(closes, p)
        for p in (20, 50, 200)
        if len(closes) >= p
    }

    rsi = rsi_wilder(closes)
    macd = calculate_macd(closes)
    atr = calculate_atr(data)
    adx = calculate_adx(data)

    result = {
        "status": "OK",
        "price": round(latest, 8),
        "ema": {k: round(v, 8) for k, v in emas.items()},
        "sma": {k: round(v, 8) for k, v in smas.items()},
        "rsi": rsi,
        "macd": macd,
        "atr": atr,
        "adx": adx,
        "bollinger": calculate_bollinger(closes),
        "stochastic": calculate_stochastic(data),
        "vwap": calculate_vwap(data),
        "fibonacci": calculate_fibonacci(data),
        "pivot": calculate_pivots(data),
        "rsi_divergence": detect_rsi_divergence(data)
    }

    result["trend_alignment"] = (
        "BULLISH" if (
            emas.get("20") is not None
            and emas.get("50") is not None
            and latest > emas["20"] > emas["50"]
        )
        else "BEARISH" if (
            emas.get("20") is not None
            and emas.get("50") is not None
            and latest < emas["20"] < emas["50"]
        )
        else "MIXED"
    )

    result["warnings"] = [
        "Indicators are analytical inputs, not guaranteed signals.",
        "VWAP requires real volume data.",
        "Divergence is preliminary and requires swing-point confirmation.",
        "Fibonacci uses the selected lookback high and low."
    ]

    return result
