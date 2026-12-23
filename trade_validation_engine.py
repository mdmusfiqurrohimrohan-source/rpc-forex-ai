from math import isfinite


def _number(value):
    try:
        result = float(value)
        return result if isfinite(result) else None
    except (TypeError, ValueError):
        return None


def _direction(value, market_type):
    value = str(value or "").strip().upper()

    if market_type == "FOREX":
        if value in ("BUY", "BULLISH", "LONG"):
            return "BUY"
        if value in ("SELL", "BEARISH", "SHORT"):
            return "SELL"

    if market_type == "BINARY":
        if value in ("CALL", "BUY", "BULLISH", "UP"):
            return "CALL"
        if value in ("PUT", "SELL", "BEARISH", "DOWN"):
            return "PUT"

    return "WAIT"


def _component_direction(component, market_type):
    if not isinstance(component, dict):
        return "WAIT"

    for key in ("decision", "signal", "trend", "direction", "overall_trend"):
        value = component.get(key)

        if value is not None:
            direction = _direction(value, market_type)

            if direction != "WAIT":
                return direction

    return "WAIT"


def _validate_common(
    signal,
    analyses,
    data_quality,
    multi_timeframe,
    risk,
    market_type
):
    warnings = []
    reasons = []
    evidence = {}
    score = 0

    proposed = _direction(signal, market_type)

    if proposed == "WAIT":
        reasons.append("No valid directional signal was supplied.")

    # Data quality gate
    quality_ok = True

    if isinstance(data_quality, dict):
        quality_status = str(
            data_quality.get("status", "UNKNOWN")
        ).upper()

        quality_ok = (
            data_quality.get("usable") is True
            and quality_status == "GOOD"
        )

        if not quality_ok:
            warnings.append("Market data quality is not confirmed.")
            reasons.append("Data quality gate failed.")
    else:
        quality_ok = False
        warnings.append("Data quality report was not supplied.")

    # Independent analysis agreement
    if not isinstance(analyses, dict):
        analyses = {}

    component_names = ("smc", "ict", "technical")
    agreements = 0
    disagreements = 0
    available = 0

    for name in component_names:
        direction = _component_direction(
            analyses.get(name), market_type
        )

        evidence[name] = direction

        if direction != "WAIT":
            available += 1

            if direction == proposed and proposed != "WAIT":
                agreements += 1
            else:
                disagreements += 1

    if available:
        score += round(40 * agreements / available)

    if available < 2:
        warnings.append(
            "At least two directional analysis components are preferred."
        )

    if disagreements:
        warnings.append(
            f"{disagreements} analysis component(s) disagree with the proposed signal."
        )

    # Multi-timeframe agreement
    mtf_direction = _component_direction(
        multi_timeframe, market_type
    )

    evidence["multi_timeframe"] = mtf_direction

    if mtf_direction != "WAIT" and proposed != "WAIT":
        if mtf_direction == proposed:
            score += 25
        else:
            warnings.append(
                "Multi-timeframe direction conflicts with the signal."
            )
    else:
        warnings.append("Directional multi-timeframe confirmation unavailable.")

    # Risk validation
    risk_ok = True

    if isinstance(risk, dict):
        risk_level = str(
            risk.get("risk_level", risk.get("level", "UNKNOWN"))
        ).upper()

        evidence["risk_level"] = risk_level

        if risk_level == "HIGH":
            risk_ok = False
            reasons.append("High risk level blocks validation.")
        elif risk_level not in ("LOW", "MEDIUM"):
            warnings.append("Risk level is not confirmed.")
            risk_ok = False
        else:
            score += 15

        rr = _number(
            risk.get("risk_reward_ratio", risk.get("rr_ratio"))
        )

        if rr is None:
            entry = _number(risk.get("entry"))
            stop = _number(
                risk.get("stop_loss", risk.get("sl"))
            )
            target = _number(
                risk.get("take_profit", risk.get("tp"))
            )

            if entry is not None and stop is not None and target is not None:
                risk_amount = abs(entry - stop)
                reward_amount = abs(target - entry)

                if risk_amount > 0:
                    rr = reward_amount / risk_amount

        if rr is not None:
            evidence["risk_reward_ratio"] = round(rr, 3)

            if rr < 1.0:
                risk_ok = False
                reasons.append("Risk/reward ratio is below 1:1.")
            else:
                score += 10
        else:
            warnings.append("Risk/reward ratio could not be verified.")
            risk_ok = False
    else:
        evidence["risk_level"] = "UNKNOWN"
        warnings.append("Risk report was not supplied.")
        risk_ok = False

    # Final validation gates
    if proposed == "WAIT":
        final_decision = "WAIT"
    elif not quality_ok:
        final_decision = "WAIT"
    elif not risk_ok:
        final_decision = "WAIT"
    elif disagreements:
        final_decision = "WAIT"
        reasons.append("Conflicting analysis prevents confirmation.")
    elif agreements < 2:
        final_decision = "WAIT"
        reasons.append("Insufficient independent directional agreement.")
    elif mtf_direction != proposed:
        final_decision = "WAIT"
        reasons.append("Multi-timeframe confirmation is missing or conflicting.")
    else:
        final_decision = proposed
        reasons.append("All mandatory validation gates passed.")

    return {
        "status": "VALIDATED" if final_decision != "WAIT" else "NOT_VALIDATED",
        "market_type": market_type,
        "proposed_signal": proposed,
        "validated_decision": final_decision,
        "signal_quality_score": min(100, max(0, score)),
        "score_note": (
            "Heuristic confluence score, not win probability."
        ),
        "evidence": evidence,
        "checks": {
            "data_quality_passed": quality_ok,
            "analysis_agreement_count": agreements,
            "analysis_disagreement_count": disagreements,
            "available_analysis_count": available,
            "multi_timeframe_confirmed": (
                mtf_direction == proposed and proposed != "WAIT"
            ),
            "risk_validation_passed": risk_ok
        },
        "reasons": reasons,
        "warnings": warnings
    }


def validate_forex_signal(
    signal,
    analyses=None,
    data_quality=None,
    multi_timeframe=None,
    risk=None
):
    return _validate_common(
        signal=signal,
        analyses=analyses,
        data_quality=data_quality,
        multi_timeframe=multi_timeframe,
        risk=risk,
        market_type="FOREX"
    )


def validate_binary_signal(
    signal,
    analyses=None,
    data_quality=None,
    multi_timeframe=None,
    risk=None,
    expiry_candles=None
):
    result = _validate_common(
        signal=signal,
        analyses=analyses,
        data_quality=data_quality,
        multi_timeframe=multi_timeframe,
        risk=risk,
        market_type="BINARY"
    )

    expiry = _number(expiry_candles)

    if expiry is None or expiry < 1 or not expiry.is_integer():
        result["validated_decision"] = "WAIT"
        result["status"] = "NOT_VALIDATED"
        result["reasons"].append(
            "A valid positive integer expiry is required for Binary."
        )
    else:
        result["expiry_candles"] = int(expiry)

    result["warnings"].append(
        "Binary validation also requires expiry-aware testing and genuine market data."
    )

    return result
