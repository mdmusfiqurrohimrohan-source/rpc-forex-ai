from statistics import mean


def clean_data(candles):
    data = []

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

            item = {
                "open": o, "high": h,
                "low": l, "close": cl
            }

            if c.get("datetime"):
                item["datetime"] = c["datetime"]

            data.append(item)
        except (KeyError, TypeError, ValueError):
            continue

    return data


def find_swings(data, left=2, right=2):
    highs, lows = [], []

    for i in range(left, len(data) - right):
        if data[i]["high"] > max(
            data[j]["high"]
            for j in range(i-left, i+right+1)
            if j != i
        ):
            highs.append((i, data[i]["high"]))

        if data[i]["low"] < min(
            data[j]["low"]
            for j in range(i-left, i+right+1)
            if j != i
        ):
            lows.append((i, data[i]["low"]))

    return highs, lows


def find_fvg(data):
    bullish, bearish = [], []

    for i in range(2, len(data)):
        first = data[i-2]
        third = data[i]

        # Bullish FVG: price may fill the zone from its upper edge.
        if third["low"] > first["high"]:
            zone_low = first["high"]
            zone_high = third["low"]
            zone_size = zone_high - zone_low

            future_lows = [
                c["low"] for c in data[i+1:]
            ]

            deepest_price = min(future_lows) if future_lows else zone_high
            fill_percent = max(
                0.0,
                min(100.0, (zone_high - deepest_price) / zone_size * 100)
            ) if zone_size > 0 else 0.0

            filled = deepest_price <= zone_low

            bullish.append({
                "type": "BULLISH FVG",
                "low": zone_low,
                "high": zone_high,
                "index": i,
                "filled": filled,
                "fill_percent": round(fill_percent, 2),
                "fill_status": (
                    "FULLY_FILLED" if filled
                    else "PARTIALLY_FILLED" if fill_percent > 0
                    else "UNTOUCHED"
                )
            })

        # Bearish FVG: price may fill the zone from its lower edge.
        if third["high"] < first["low"]:
            zone_low = third["high"]
            zone_high = first["low"]
            zone_size = zone_high - zone_low

            future_highs = [
                c["high"] for c in data[i+1:]
            ]

            deepest_price = max(future_highs) if future_highs else zone_low
            fill_percent = max(
                0.0,
                min(100.0, (deepest_price - zone_low) / zone_size * 100)
            ) if zone_size > 0 else 0.0

            filled = deepest_price >= zone_high

            bearish.append({
                "type": "BEARISH FVG",
                "low": zone_low,
                "high": zone_high,
                "index": i,
                "filled": filled,
                "fill_percent": round(fill_percent, 2),
                "fill_status": (
                    "FULLY_FILLED" if filled
                    else "PARTIALLY_FILLED" if fill_percent > 0
                    else "UNTOUCHED"
                )
            })

    return bullish, bearish


def find_order_blocks(data, swings, swing_right=2):
    highs, lows = swings
    bullish, bearish = [], []

    for i in range(2, len(data) - 1):
        c = data[i]

        # Use only candles available BEFORE this displacement candle.
        prior_ranges = [
            x["high"] - x["low"]
            for x in data[max(0, i - 30):i]
            if x["high"] > x["low"]
        ]

        if len(prior_ranges) < 10:
            continue

        average_range = mean(prior_ranges)
        body = abs(c["close"] - c["open"])
        candle_range = c["high"] - c["low"]

        if candle_range <= 0 or average_range <= 0:
            continue

        displacement = (
            body >= average_range * 1.2
            and body / candle_range >= 0.60
        )

        if not displacement:
            continue

        # A swing is usable only after its right-side candles confirm it.
        confirmed_highs = [
            (idx, level)
            for idx, level in highs
            if idx + swing_right <= i
        ]

        confirmed_lows = [
            (idx, level)
            for idx, level in lows
            if idx + swing_right <= i
        ]

        # Bullish displacement breaking a confirmed prior swing high.
        if c["close"] > c["open"]:
            broken = any(
                c["close"] > level
                for idx, level in confirmed_highs
            )

            if broken:
                for j in range(i - 1, max(-1, i - 6), -1):
                    previous = data[j]

                    if previous["close"] < previous["open"]:
                        bullish.append({
                            "type": "BULLISH ORDER BLOCK",
                            "high": previous["high"],
                            "low": previous["low"],
                            "index": j,
                            "displacement_index": i,
                            "mitigated": any(
                                x["low"] <= previous["high"]
                                and x["high"] >= previous["low"]
                                for x in data[i + 1:]
                            )
                        })
                        break

        # Bearish displacement breaking a confirmed prior swing low.
        if c["close"] < c["open"]:
            broken = any(
                c["close"] < level
                for idx, level in confirmed_lows
            )

            if broken:
                for j in range(i - 1, max(-1, i - 6), -1):
                    previous = data[j]

                    if previous["close"] > previous["open"]:
                        bearish.append({
                            "type": "BEARISH ORDER BLOCK",
                            "high": previous["high"],
                            "low": previous["low"],
                            "index": j,
                            "displacement_index": i,
                            "mitigated": any(
                                x["high"] >= previous["low"]
                                and x["low"] <= previous["high"]
                                for x in data[i + 1:]
                            )
                        })
                        break

    return bullish, bearish


def find_liquidity(highs, lows, tolerance):
    equal_highs = []
    equal_lows = []

    for i in range(1, len(highs)):
        if abs(highs[i][1] - highs[i-1][1]) <= tolerance:
            equal_highs.append({
                "level": round(
                    (highs[i][1] + highs[i-1][1]) / 2, 8
                ),
                "type": "BUY-SIDE LIQUIDITY"
            })

    for i in range(1, len(lows)):
        if abs(lows[i][1] - lows[i-1][1]) <= tolerance:
            equal_lows.append({
                "level": round(
                    (lows[i][1] + lows[i-1][1]) / 2, 8
                ),
                "type": "SELL-SIDE LIQUIDITY"
            })

    return equal_highs, equal_lows


def analyze_market_structure(candles):
    data = clean_data(candles)

    result = {
        "status": "INSUFFICIENT DATA",
        "trend": "UNKNOWN",
        "structure": "UNKNOWN",
        "bos": "NONE",
        "choch": "NONE",
        "mss": "NONE",
        "fvg": {"bullish": [], "bearish": []},
        "order_blocks": {"bullish": [], "bearish": []},
        "liquidity": {
            "equal_highs": [],
            "equal_lows": []
        },
        "liquidity_sweep": "NONE",
        "liquidity_sweep_details": {
            "status": "NOT_DETECTED",
            "side": None,
            "level": None,
            "wick_ratio": 0.0,
            "strength": "NONE"
        },
        "warnings": []
    }

    if len(data) < 40:
        result["warnings"].append("At least 40 valid candles required")
        return result

    highs, lows = find_swings(data)

    if len(highs) < 2 or len(lows) < 2:
        result["warnings"].append("Not enough confirmed swing points")
        return result

    price = data[-1]["close"]
    previous = data[-2]
    atr_values = [
        c["high"] - c["low"] for c in data[-20:]
    ]
    atr_estimate = mean(atr_values)
    tolerance = max(atr_estimate * 0.15, price * 0.0001)

    h1, h2 = highs[-2][1], highs[-1][1]
    l1, l2 = lows[-2][1], lows[-1][1]

    if h2 > h1 and l2 > l1:
        result["trend"] = "BULLISH"
        result["structure"] = "HH + HL"
    elif h2 < h1 and l2 < l1:
        result["trend"] = "BEARISH"
        result["structure"] = "LH + LL"
    else:
        result["trend"] = "SIDEWAYS"
        result["structure"] = "MIXED"

    last_swing_high = highs[-1][1]
    last_swing_low = lows[-1][1]

    if price > last_swing_high:
        result["bos"] = "BULLISH BOS"
        if result["trend"] == "BEARISH":
            result["choch"] = "BULLISH CHOCH"
            result["mss"] = "POTENTIAL BULLISH MSS"

    elif price < last_swing_low:
        result["bos"] = "BEARISH BOS"
        if result["trend"] == "BULLISH":
            result["choch"] = "BEARISH CHOCH"
            result["mss"] = "POTENTIAL BEARISH MSS"

    bullish_fvg, bearish_fvg = find_fvg(data)
    result["fvg"] = {
        "bullish": bullish_fvg[-10:],
        "bearish": bearish_fvg[-10:]
    }

    bullish_ob, bearish_ob = find_order_blocks(
        data, (highs, lows)
    )

    result["order_blocks"] = {
        "bullish": bullish_ob[-10:],
        "bearish": bearish_ob[-10:]
    }

    equal_highs, equal_lows = find_liquidity(
        highs, lows, tolerance
    )

    result["liquidity"] = {
        "equal_highs": equal_highs[-10:],
        "equal_lows": equal_lows[-10:]
    }

    # Liquidity sweep: prioritize equal highs/lows and confirmed swing pools.
    latest = data[-1]
    candle_range = latest["high"] - latest["low"]

    buy_levels = [x["level"] for x in equal_highs]
    sell_levels = [x["level"] for x in equal_lows]

    buy_levels.extend(x[1] for x in highs[-5:])
    sell_levels.extend(x[1] for x in lows[-5:])

    buy_candidates = [
        level for level in set(buy_levels)
        if latest["high"] > level and latest["close"] < level
    ]

    sell_candidates = [
        level for level in set(sell_levels)
        if latest["low"] < level and latest["close"] > level
    ]

    sweep = None

    if candle_range > 0 and buy_candidates:
        level = min(buy_candidates, key=lambda x: abs(latest["close"] - x))
        wick = latest["high"] - max(latest["open"], latest["close"])
        wick_ratio = max(0.0, min(1.0, wick / candle_range))

        sweep = {
            "status": "DETECTED",
            "side": "BUY-SIDE",
            "level": round(level, 8),
            "wick_ratio": round(wick_ratio, 4),
            "strength": (
                "STRONG" if wick_ratio >= 0.50
                else "MODERATE" if wick_ratio >= 0.25
                else "WEAK"
            )
        }

    elif candle_range > 0 and sell_candidates:
        level = min(sell_candidates, key=lambda x: abs(latest["close"] - x))
        wick = min(latest["open"], latest["close"]) - latest["low"]
        wick_ratio = max(0.0, min(1.0, wick / candle_range))

        sweep = {
            "status": "DETECTED",
            "side": "SELL-SIDE",
            "level": round(level, 8),
            "wick_ratio": round(wick_ratio, 4),
            "strength": (
                "STRONG" if wick_ratio >= 0.50
                else "MODERATE" if wick_ratio >= 0.25
                else "WEAK"
            )
        }

    if sweep:
        result["liquidity_sweep"] = sweep["side"] + " SWEEP"
        result["liquidity_sweep_details"] = sweep

    # Premium / discount using recent dealing range
    range_high = max(c["high"] for c in data[-50:])
    range_low = min(c["low"] for c in data[-50:])
    equilibrium = (range_high + range_low) / 2

    result["dealing_range"] = {
        "high": round(range_high, 8),
        "low": round(range_low, 8),
        "equilibrium": round(equilibrium, 8),
        "zone": (
            "PREMIUM" if price > equilibrium
            else "DISCOUNT" if price < equilibrium
            else "EQUILIBRIUM"
        )
    }

    # OTE zone: retracement levels of the recent swing
    swing_range = range_high - range_low

    if swing_range > 0:
        result["ote"] = {
            "bullish": {
                "low": round(
                    range_high - swing_range * 0.79, 8
                ),
                "high": round(
                    range_high - swing_range * 0.62, 8
                )
            },
            "bearish": {
                "low": round(
                    range_low + swing_range * 0.62, 8
                ),
                "high": round(
                    range_low + swing_range * 0.79, 8
                )
            }
        }

    # Inducement candidate: local liquidity level near a recent swing
    result["inducement"] = (
        "POTENTIAL INDUCEMENT"
        if equal_highs or equal_lows
        else "NOT DETECTED"
    )

    # Displacement of the latest candle
    body = abs(latest["close"] - latest["open"])
    candle_range = latest["high"] - latest["low"]

    result["displacement"] = (
        "BULLISH DISPLACEMENT"
        if latest["close"] > latest["open"]
        and candle_range > 0
        and body / candle_range >= 0.70
        else "BEARISH DISPLACEMENT"
        if latest["close"] < latest["open"]
        and candle_range > 0
        and body / candle_range >= 0.70
        else "NONE"
    )

    # Breaker / mitigation candidates from previously invalidated OBs
    result["breaker_blocks"] = []
    result["mitigation_blocks"] = []

    for ob in bullish_ob:
        if ob["mitigated"] and price < ob["low"]:
            result["breaker_blocks"].append({
                "type": "BULLISH OB FAILED - BEARISH BREAKER CANDIDATE",
                "high": ob["high"],
                "low": ob["low"]
            })

        elif ob["mitigated"]:
            result["mitigation_blocks"].append(ob)

    for ob in bearish_ob:
        if ob["mitigated"] and price > ob["high"]:
            result["breaker_blocks"].append({
                "type": "BEARISH OB FAILED - BULLISH BREAKER CANDIDATE",
                "high": ob["high"],
                "low": ob["low"]
            })

        elif ob["mitigated"]:
            result["mitigation_blocks"].append(ob)

    result["warnings"].extend([
        "Structure labels use confirmed historical swings.",
        "BOS and CHOCH need close-based retest validation.",
        "FVG and order blocks are candidates, not guaranteed zones.",
        "Previous day/week levels require daily/weekly candle data.",
        "Kill zones require reliable timestamps and timezone settings.",
        "OTE and dealing range use the selected candle lookback."
    ])

    result["status"] = "OK"
    return result
