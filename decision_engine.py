
def analyze_decision(smc, ict, technical):
    engines = [
        ("SMC", smc, 0.40),
        ("ICT", ict, 0.35),
        ("TECHNICAL", technical, 0.25)
    ]

    buy_score = 0.0
    sell_score = 0.0
    active_signals = []
    reasons = []

    for name, result, weight in engines:
        signal = result.get("signal", "WAIT")
        confirmation = max(0, min(
            100, float(result.get("confirmation", 0))
        ))

        points = confirmation * weight

        if signal == "BUY":
            buy_score += points
            active_signals.append("BUY")
            reasons.append(f"{name} supports BUY")

        elif signal == "SELL":
            sell_score += points
            active_signals.append("SELL")
            reasons.append(f"{name} supports SELL")

    total_score = buy_score + sell_score
    difference = abs(buy_score - sell_score)

    directional_strength = round(difference)

    if buy_score > sell_score:
        candidate = "BUY"
        winning_score = buy_score
        opposing_score = sell_score
    elif sell_score > buy_score:
        candidate = "SELL"
        winning_score = sell_score
        opposing_score = buy_score
    else:
        candidate = "WAIT"
        winning_score = 0
        opposing_score = 0

    agreement = (
        len(active_signals) == 3
        and len(set(active_signals)) == 1
    )

    conflict = (
        "BUY" in active_signals
        and "SELL" in active_signals
    )

    confirmation = round(winning_score)

    if candidate != "WAIT" and conflict:
        confirmation = min(confirmation, 55)

    if candidate != "WAIT" and not agreement:
        confirmation = min(confirmation, 70)

    if (
        candidate == "WAIT"
        or confirmation < 55
        or directional_strength < 20
        or conflict
    ):
        final_signal = "WAIT"
    else:
        final_signal = candidate

    if final_signal == "BUY":
        strength = "BULLISH"
    elif final_signal == "SELL":
        strength = "BEARISH"
    else:
        strength = "NEUTRAL"

    if conflict:
        reasons.append("Engine disagreement detected")

    if not agreement:
        reasons.append("Full engine agreement missing")

    if final_signal == "WAIT":
        reasons.append("Trade conditions are not sufficiently aligned")

    return {
        "signal": final_signal,
        "candidate_signal": candidate,
        "confirmation": confirmation,
        "buy_score": round(buy_score, 2),
        "sell_score": round(sell_score, 2),
        "directional_strength": directional_strength,
        "market_strength": strength,
        "engine_agreement": agreement,
        "signal_conflict": conflict,
        "reasons": reasons
    }

