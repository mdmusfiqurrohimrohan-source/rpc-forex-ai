from datetime import datetime, timezone
from math import isfinite


INTERVAL_SECONDS = {
    "1min": 60, "5min": 300, "15min": 900,
    "30min": 1800, "1h": 3600, "4h": 14400,
    "1day": 86400, "1week": 604800
}


def _number(value):
    try:
        result = float(value)
        return result if isfinite(result) else None
    except (TypeError, ValueError):
        return None


def _timestamp(candle):
    raw = None
    for key in ("datetime", "timestamp", "time", "date"):
        if candle.get(key) is not None:
            raw = candle[key]
            break

    if raw is None:
        return None

    if isinstance(raw, (int, float)):
        value = float(raw)
        if value > 100000000000:
            value /= 1000
        return value

    try:
        value = str(raw).strip().replace("Z", "+00:00")
        try:
            parsed = datetime.fromisoformat(value)
        except ValueError:
            parsed = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")

        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)

        return parsed.timestamp()
    except (ValueError, TypeError, OverflowError):
        return None


def validate_market_data(
    candles,
    interval=None,
    max_stale_seconds=None,
    now=None
):
    warnings = []
    errors = []
    valid = []
    invalid_indices = []
    timestamps = []

    if not isinstance(candles, (list, tuple)) or not candles:
        return {
            "status": "INVALID",
            "usable": False,
            "quality_score": 0,
            "total_candles": 0,
            "valid_candles": 0,
            "invalid_candles": 0,
            "duplicate_timestamps": 0,
            "missing_candles": 0,
            "checks": {},
            "warnings": [],
            "errors": ["No candle data received."]
        }

    for index, candle in enumerate(candles):
        if not isinstance(candle, dict):
            invalid_indices.append(index)
            continue

        values = {
            key: _number(candle.get(key))
            for key in ("open", "high", "low", "close")
        }

        if any(value is None for value in values.values()):
            invalid_indices.append(index)
            continue

        o, h, l, c = (
            values["open"], values["high"],
            values["low"], values["close"]
        )

        if h < max(o, c, l) or l > min(o, c, h):
            invalid_indices.append(index)
            continue

        clean = dict(candle)
        clean.update(values)

        volume = candle.get("volume")
        if volume is not None:
            volume_value = _number(volume)
            if volume_value is None or volume_value < 0:
                warnings.append(
                    f"Candle {index}: invalid volume."
                )
            else:
                clean["volume"] = volume_value

        valid.append(clean)
        timestamps.append(_timestamp(candle))

    if invalid_indices:
        errors.append(
            f"{len(invalid_indices)} candle(s) have invalid OHLC data."
        )

    timestamp_available = all(t is not None for t in timestamps) and bool(timestamps)
    duplicate_count = 0
    out_of_order = False
    missing_count = 0
    stale = False

    if timestamp_available:
        seen = set()
        for ts in timestamps:
            if ts in seen:
                duplicate_count += 1
            seen.add(ts)

        out_of_order = any(
            timestamps[i] < timestamps[i - 1]
            for i in range(1, len(timestamps))
        )

        if duplicate_count:
            warnings.append(
                f"{duplicate_count} duplicate timestamp(s) found."
            )

        if out_of_order:
            warnings.append("Candle timestamps are not chronological.")

        seconds = INTERVAL_SECONDS.get(str(interval).lower())
        if seconds:
            for i in range(1, len(timestamps)):
                difference = timestamps[i] - timestamps[i - 1]
                if difference > seconds * 1.5:
                    missing_count += max(
                        1, round(difference / seconds) - 1
                    )

            if missing_count:
                warnings.append(
                    f"Possible missing candles: {missing_count}."
                )

        if max_stale_seconds is not None:
            current_time = now
            if current_time is None:
                current_time = datetime.now(timezone.utc).timestamp()

            stale = current_time - timestamps[-1] > max_stale_seconds
            if stale:
                warnings.append("Latest candle data may be stale.")

    else:
        warnings.append(
            "Complete timestamps unavailable; gap and freshness checks skipped."
        )

    if not valid:
        errors.append("No valid candles remain after validation.")

    score = 100
    score -= min(60, len(invalid_indices) * 5)
    score -= min(20, duplicate_count * 5)
    score -= 15 if out_of_order else 0
    score -= min(20, missing_count * 2)
    score -= 15 if stale else 0
    score = max(0, score)

    usable = (
        len(valid) >= 20
        and not out_of_order
        and duplicate_count == 0
        and not stale
        and score >= 60
    )

    if not valid or score < 40:
        status = "INVALID"
    elif not usable:
        status = "WARNING"
    else:
        status = "GOOD"

    return {
        "status": status,
        "usable": usable,
        "quality_score": score,
        "total_candles": len(candles),
        "valid_candles": len(valid),
        "invalid_candles": len(invalid_indices),
        "invalid_indices": invalid_indices,
        "duplicate_timestamps": duplicate_count,
        "out_of_order": out_of_order,
        "missing_candles": missing_count,
        "stale": stale,
        "timestamps_available": timestamp_available,
        "checks": {
            "ohlc_integrity": len(invalid_indices) == 0,
            "chronological": not out_of_order,
            "unique_timestamps": duplicate_count == 0,
            "freshness": not stale,
            "sufficient_history": len(valid) >= 20
        },
        "warnings": warnings,
        "errors": errors,
        "valid_data": valid
    }


def get_data_quality(candles, interval=None):
    return validate_market_data(candles, interval=interval)
