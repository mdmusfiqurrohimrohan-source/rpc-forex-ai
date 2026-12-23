from math import isfinite


def _num(value):
    try:
        result = float(value)
        return result if isfinite(result) else None
    except (TypeError, ValueError):
        return None


def _clean(candles):
    result = []

    for index, candle in enumerate(candles or []):
        if not isinstance(candle, dict):
            continue

        values = {
            key: _num(candle.get(key))
            for key in ("open", "high", "low", "close")
        }

        if any(value is None for value in values.values()):
            continue

        o = values["open"]
        h = values["high"]
        l = values["low"]
        c = values["close"]

        if h < max(o, c, l) or l > min(o, c, h):
            continue

        result.append({
            "index": index,
            "open": o,
            "high": h,
            "low": l,
            "close": c,
            "volume": _num(candle.get("volume")),
            "time": candle.get(
                "datetime",
                candle.get("timestamp", candle.get("time"))
            )
        })

    return result


def _swings(data, left=2, right=2):
    highs = []
    lows = []

    for i in range(left, len(data) - right):
        high = data[i]["high"]
        low = data[i]["low"]

        if all(
            high > data[j]["high"]
            for j in range(i - left, i + right + 1)
            if j != i
        ):
            highs.append({
                "index": data[i]["index"],
                "price": high,
                "type": "SWING_HIGH",
                "confirmation": "CONFIRMED"
            })

        if all(
            low < data[j]["low"]
            for j in range(i - left, i + right + 1)
            if j != i
        ):
            lows.append({
                "index": data[i]["index"],
                "price": low,
                "type": "SWING_LOW",
                "confirmation": "CONFIRMED"
            })

    return highs, lows


def _levels(data, swings):
    atr_values = [
        data[i]["high"] - data[i]["low"]
        for i in range(max(0, len(data) - 14), len(data))
    ]

    atr = sum(atr_values) / len(atr_values) if atr_values else 0
    tolerance = max(atr * 0.20, 1e-10)

    zones = []

    for item in swings:
        match = None

        for zone in zones:
            if abs(zone["price"] - item["price"]) <= tolerance:
                match = zone
                break

        if match:
            match["touches"] += 1
            match["price"] = (
                match["price"] * (match["touches"] - 1)
                + item["price"]
            ) / match["touches"]
            match["end_index"] = item["index"]
        else:
            zones.append({
                "price": item["price"],
                "touches": 1,
                "start_index": item["index"],
                "end_index": item["index"]
            })

    return [
        {
            "type": (
                "SUPPORT" if item["price"] <= data[-1]["close"]
                else "RESISTANCE"
            ),
            "price": round(item["price"], 8),
            "touches": item["touches"],
            "start_index": item["start_index"],
            "end_index": item["end_index"],
            "confirmation": "CANDIDATE"
        }
        for item in zones
    ]


def _structure(data, highs, lows):
    events = []

    if not data:
        return events

    last_high = None
    last_low = None

    for swing in highs:
        if swing["index"] < data[-1]["index"]:
            last_high = swing

    for swing in lows:
        if swing["index"] < data[-1]["index"]:
            last_low = swing

    current = data[-1]

    if last_high and current["close"] > last_high["price"]:
        events.append({
            "type": "BULLISH_BOS",
            "level": last_high["price"],
            "index": current["index"],
            "confirmation": "CLOSE_BREAK_CANDIDATE"
        })

    elif last_low and current["close"] < last_low["price"]:
        events.append({
            "type": "BEARISH_BOS",
            "level": last_low["price"],
            "index": current["index"],
            "confirmation": "CLOSE_BREAK_CANDIDATE"
        })

    return events


def _fvg(data):
    zones = []

    for i in range(2, len(data)):
        first = data[i - 2]
        current = data[i]

        if current["low"] > first["high"]:
            zones.append({
                "type": "BULLISH_FVG",
                "top": round(current["low"], 8),
                "bottom": round(first["high"], 8),
                "index": current["index"],
                "confirmation": "CANDIDATE"
            })

        elif current["high"] < first["low"]:
            zones.append({
                "type": "BEARISH_FVG",
                "top": round(first["low"], 8),
                "bottom": round(current["high"], 8),
                "index": current["index"],
                "confirmation": "CANDIDATE"
            })

    return zones[-30:]


def _trendlines(highs, lows):
    lines = []

    for points, kind in (
        (highs, "RESISTANCE_TRENDLINE"),
        (lows, "SUPPORT_TRENDLINE")
    ):
        if len(points) >= 2:
            first = points[-2]
            last = points[-1]

            lines.append({
                "type": kind,
                "start": {
                    "index": first["index"],
                    "price": first["price"]
                },
                "end": {
                    "index": last["index"],
                    "price": last["price"]
                },
                "confirmation": "PROVISIONAL"
            })

    return lines


def build_visual_analysis(
    candles,
    trade_setup=None,
    patterns=None,
    max_candles=200
):
    if not isinstance(candles, (list, tuple)):
        candles = []

    data = _clean(candles)

    if max_candles and max_candles > 0:
        data = data[-max_candles:]

    if len(data) < 10:
        return {
            "status": "INSUFFICIENT_DATA",
            "candles": data,
            "overlays": {},
            "warnings": [
                "At least 10 valid candles are required."
            ]
        }

    highs, lows = _swings(data)
    zones = _levels(data, highs + lows)
    structure = _structure(data, highs, lows)
    gaps = _fvg(data)
    trendlines = _trendlines(highs, lows)

    setup = {}

    if isinstance(trade_setup, dict):
        for key in ("entry", "stop_loss", "take_profit",
                    "take_profit_1", "take_profit_2",
                    "take_profit_3"):
            value = _num(trade_setup.get(key))
            if value is not None:
                setup[key] = value

    pattern_list = (
        patterns if isinstance(patterns, list) else []
    )

    return {
        "status": "OK",
        "candles": data,
        "overlays": {
            "support_resistance": zones,
            "swing_highs": highs,
            "swing_lows": lows,
            "market_structure": structure,
            "fair_value_gaps": gaps,
            "trendlines": trendlines,
            "patterns": pattern_list,
            "trade_setup": setup
        },
        "metadata": {
            "valid_candles": len(data),
            "confirmed_swing_count": len(highs) + len(lows),
            "fvg_candidate_count": len(gaps),
            "price_source": "SUPPLIED_CANDLE_DATA"
        },
        "warnings": [
            "Overlays are analytical candidates, not guaranteed signals.",
            "Only swings confirmed by right-side candles are included.",
            "Order Blocks and Breaker Blocks require additional validation.",
            "Trade setup values are displayed only when supplied."
        ]
    }


def analyze_visual_data(candles, trade_setup=None, patterns=None):
    return build_visual_analysis(
        candles,
        trade_setup=trade_setup,
        patterns=patterns
    )
