from statistics import mean


def valid_candles(candles):
    result = []

    for c in candles or []:
        try:
            o = float(c["open"])
            h = float(c["high"])
            l = float(c["low"])
            cl = float(c["close"])

            if min(o, h, l, cl) <= 0:
                continue
            if h < max(o, cl) or l > min(o, cl):
                continue

            result.append({
                "open": o,
                "high": h,
                "low": l,
                "close": cl
            })
        except (KeyError, TypeError, ValueError):
            continue

    return result


def swing_points(data, left=2, right=2):
    highs, lows = [], []

    for i in range(left, len(data) - right):
        high = data[i]["high"]
        low = data[i]["low"]

        if high > max(
            data[j]["high"]
            for j in range(i-left, i+right+1)
            if j != i
        ):
            highs.append((i, high))

        if low < min(
            data[j]["low"]
            for j in range(i-left, i+right+1)
            if j != i
        ):
            lows.append((i, low))

    return highs, lows


def candle_patterns(data):
    if len(data) < 3:
        return []

    a, b, c = data[-3], data[-2], data[-1]
    patterns = []

    body = abs(c["close"] - c["open"])
    candle_range = max(c["high"] - c["low"], 1e-12)
    upper = c["high"] - max(c["open"], c["close"])
    lower = min(c["open"], c["close"]) - c["low"]

    if (
        b["close"] < b["open"]
        and c["close"] > c["open"]
        and c["open"] <= b["close"]
        and c["close"] >= b["open"]
    ):
        patterns.append("BULLISH ENGULFING")

    if (
        b["close"] > b["open"]
        and c["close"] < c["open"]
        and c["open"] >= b["close"]
        and c["close"] <= b["open"]
    ):
        patterns.append("BEARISH ENGULFING")

    if lower >= body * 2 and upper <= body * 0.7:
        patterns.append("HAMMER / LOWER WICK REJECTION")

    if upper >= body * 2 and lower <= body * 0.7:
        patterns.append("SHOOTING STAR / UPPER WICK REJECTION")

    if body / candle_range <= 0.1:
        patterns.append("DOJI")

    if (
        a["close"] < a["open"]
        and abs(b["close"] - b["open"]) < abs(a["close"] - a["open"]) * 0.5
        and c["close"] > c["open"]
        and c["close"] > (a["open"] + a["close"]) / 2
    ):
        patterns.append("MORNING STAR")

    if (
        a["close"] > a["open"]
        and abs(b["close"] - b["open"]) < abs(a["close"] - a["open"]) * 0.5
        and c["close"] < c["open"]
        and c["close"] < (a["open"] + a["close"]) / 2
    ):
        patterns.append("EVENING STAR")

    last_three = data[-3:]

    if all(x["close"] > x["open"] for x in last_three):
        if all(
            last_three[i]["close"] > last_three[i-1]["close"]
            for i in range(1, 3)
        ):
            patterns.append("THREE WHITE SOLDIERS CANDIDATE")

    if all(x["close"] < x["open"] for x in last_three):
        if all(
            last_three[i]["close"] < last_three[i-1]["close"]
            for i in range(1, 3)
        ):
            patterns.append("THREE BLACK CROWS CANDIDATE")

    return patterns


def near(a, b, tolerance):
    return abs(a - b) <= tolerance


def detect_double_triple(highs, lows, tolerance):
    patterns = []

    if len(highs) >= 2:
        h1, h2 = highs[-2][1], highs[-1][1]

        if near(h1, h2, tolerance):
            patterns.append("DOUBLE TOP CANDIDATE")

    if len(highs) >= 3:
        h1, h2, h3 = [x[1] for x in highs[-3:]]

        if near(h1, h2, tolerance) and near(h2, h3, tolerance):
            patterns.append("TRIPLE TOP CANDIDATE")

    if len(lows) >= 2:
        l1, l2 = lows[-2][1], lows[-1][1]

        if near(l1, l2, tolerance):
            patterns.append("DOUBLE BOTTOM CANDIDATE")

    if len(lows) >= 3:
        l1, l2, l3 = [x[1] for x in lows[-3:]]

        if near(l1, l2, tolerance) and near(l2, l3, tolerance):
            patterns.append("TRIPLE BOTTOM CANDIDATE")

    return patterns


def detect_head_shoulders(highs, lows, tolerance):
    patterns = []

    if len(highs) >= 3:
        left, head, right = highs[-3:]

        if (
            head[1] > left[1]
            and head[1] > right[1]
            and near(left[1], right[1], tolerance)
            and left[0] < head[0] < right[0]
        ):
            patterns.append("HEAD AND SHOULDERS CANDIDATE")

    if len(lows) >= 3:
        left, head, right = lows[-3:]

        if (
            head[1] < left[1]
            and head[1] < right[1]
            and near(left[1], right[1], tolerance)
            and left[0] < head[0] < right[0]
        ):
            patterns.append("INVERSE HEAD AND SHOULDERS CANDIDATE")

    return patterns


def detect_triangle_wedge(highs, lows, tolerance):
    patterns = []

    if len(highs) < 3 or len(lows) < 3:
        return patterns

    h = [x[1] for x in highs[-3:]]
    l = [x[1] for x in lows[-3:]]

    high_rising = h[-1] > h[0] + tolerance
    high_falling = h[-1] < h[0] - tolerance
    low_rising = l[-1] > l[0] + tolerance
    low_falling = l[-1] < l[0] - tolerance

    high_flat = max(h) - min(h) <= tolerance
    low_flat = max(l) - min(l) <= tolerance

    if high_flat and low_rising:
        patterns.append("ASCENDING TRIANGLE CANDIDATE")

    elif low_flat and high_falling:
        patterns.append("DESCENDING TRIANGLE CANDIDATE")

    elif high_falling and low_rising:
        patterns.append("SYMMETRICAL TRIANGLE CANDIDATE")

    elif high_rising and low_rising:
        patterns.append("RISING WEDGE CANDIDATE")

    elif high_falling and low_falling:
        patterns.append("FALLING WEDGE CANDIDATE")

    elif high_rising and low_falling:
        patterns.append("EXPANDING TRIANGLE CANDIDATE")

    return patterns


def detect_channels(highs, lows, tolerance):
    patterns = []

    if len(highs) < 3 or len(lows) < 3:
        return patterns

    high_slope = (
        highs[-1][1] - highs[-3][1]
    ) / max(1, highs[-1][0] - highs[-3][0])

    low_slope = (
        lows[-1][1] - lows[-3][1]
    ) / max(1, lows[-1][0] - lows[-3][0])

    if abs(high_slope - low_slope) <= tolerance / 10:
        if high_slope > 0:
            patterns.append("ASCENDING CHANNEL CANDIDATE")
        elif high_slope < 0:
            patterns.append("DESCENDING CHANNEL CANDIDATE")
        else:
            patterns.append("SIDEWAYS CHANNEL CANDIDATE")

    return patterns


def detect_flags(data, tolerance):
    patterns = []

    if len(data) < 20:
        return patterns

    impulse = data[-20:-8]
    consolidation = data[-8:]

    impulse_move = (
        impulse[-1]["close"] - impulse[0]["close"]
    )

    consolidation_high = max(c["high"] for c in consolidation)
    consolidation_low = min(c["low"] for c in consolidation)

    consolidation_range = consolidation_high - consolidation_low

    if abs(impulse_move) < tolerance * 4:
        return patterns

    if consolidation_range > abs(impulse_move) * 0.7:
        return patterns

    if impulse_move > 0:
        patterns.append("BULL FLAG / PENNANT CANDIDATE")
    else:
        patterns.append("BEAR FLAG / PENNANT CANDIDATE")

    return patterns


def analyze_patterns(candles):
    data = valid_candles(candles)

    result = {
        "status": "INSUFFICIENT DATA",
        "patterns": [],
        "candlestick_patterns": [],
        "breakout": "NOT CONFIRMED",
        "warnings": []
    }

    if len(data) < 30:
        result["warnings"].append("At least 30 valid candles required")
        return result

    highs, lows = swing_points(data)
    average_range = mean(
        c["high"] - c["low"] for c in data[-20:]
    )
    tolerance = max(
        average_range * 0.6,
        data[-1]["close"] * 0.0001
    )

    patterns = []

    patterns.extend(
        detect_double_triple(highs, lows, tolerance)
    )
    patterns.extend(
        detect_head_shoulders(highs, lows, tolerance)
    )
    patterns.extend(
        detect_triangle_wedge(highs, lows, tolerance)
    )
    patterns.extend(
        detect_channels(highs, lows, tolerance)
    )
    patterns.extend(detect_flags(data, tolerance))

    last = data[-1]
    previous = data[-2]

    if highs and last["close"] > highs[-1][1]:
        if last["close"] > previous["high"]:
            result["breakout"] = "POTENTIAL BULLISH BREAKOUT"

    if lows and last["close"] < lows[-1][1]:
        if last["close"] < previous["low"]:
            result["breakout"] = "POTENTIAL BEARISH BREAKOUT"

    if result["breakout"] != "NOT CONFIRMED":
        result["warnings"].append(
            "Breakout requires retest and volume/momentum validation"
        )

    if not patterns:
        result["warnings"].append(
            "No reliable chart pattern detected"
        )

    result["status"] = "OK"
    result["patterns"] = list(dict.fromkeys(patterns))
    result["candlestick_patterns"] = candle_patterns(data)
    result["swing_highs"] = [
        {"index": i, "price": round(p, 8)}
        for i, p in highs[-5:]
    ]
    result["swing_lows"] = [
        {"index": i, "price": round(p, 8)}
        for i, p in lows[-5:]
    ]
    result["warnings"].append(
        "Patterns are candidates, not confirmed trading signals."
    )

    return result
