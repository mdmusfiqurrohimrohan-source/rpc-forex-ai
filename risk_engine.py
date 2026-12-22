def analyze_risk(candles, signal, confirmation):
    if not candles or len(candles) < 20:
        return {
            "risk": "HIGH RISK",
            "risk_score": 100,
            "reason": "Not enough market data"
        }

    recent = candles[-20:]

    highs = [float(c["high"]) for c in recent]
    lows = [float(c["low"]) for c in recent]

    price_range = max(highs) - min(lows)
    current_price = float(candles[-1]["close"])

    volatility = (
        (price_range / current_price) * 100
        if current_price > 0 else 100
    )

    risk_score = 30

    if volatility > 1.0:
        risk_score += 30
    elif volatility > 0.5:
        risk_score += 15

    if confirmation < 50:
        risk_score += 30
    elif confirmation < 70:
        risk_score += 15

    if signal == "WAIT":
        risk_score += 20

    risk_score = min(risk_score, 100)

    if risk_score <= 35:
        risk = "LOW RISK"
    elif risk_score <= 65:
        risk = "MEDIUM RISK"
    else:
        risk = "HIGH RISK"

    return {
        "risk": risk,
        "risk_score": risk_score,
        "volatility_percent": round(volatility, 4),
        "reason": (
            "Risk estimate based on recent volatility "
            "and confirmation strength. Not a guarantee."
        )
    }
