from datetime import datetime, timezone, time
from zoneinfo import ZoneInfo


UTC = timezone.utc
LONDON = ZoneInfo("Europe/London")
NEW_YORK = ZoneInfo("America/New_York")
TOKYO = ZoneInfo("Asia/Tokyo")
DHAKA = ZoneInfo("Asia/Dhaka")


def _parse_time(value):
    if value is None:
        return datetime.now(UTC)

    if isinstance(value, (int, float)):
        if value > 100000000000:
            value /= 1000
        return datetime.fromtimestamp(value, UTC)

    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)

    if isinstance(value, str):
        parsed = datetime.fromisoformat(
            value.strip().replace("Z", "+00:00")
        )
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)
        return parsed.astimezone(UTC)

    raise ValueError("Unsupported datetime format.")


def _inside_window(local_time, start, end):
    return start <= local_time < end


def analyze_market_session(timestamp=None):
    try:
        current_utc = _parse_time(timestamp)
    except (ValueError, TypeError, OverflowError):
        return {
            "status": "INVALID_INPUT",
            "error": "Invalid timestamp."
        }

    london_now = current_utc.astimezone(LONDON)
    new_york_now = current_utc.astimezone(NEW_YORK)
    tokyo_now = current_utc.astimezone(TOKYO)
    dhaka_now = current_utc.astimezone(DHAKA)

    london_time = london_now.time().replace(tzinfo=None)
    new_york_time = new_york_now.time().replace(tzinfo=None)
    tokyo_time = tokyo_now.time().replace(tzinfo=None)

    # Approximate institutional session windows in local time.
    asian_open = _inside_window(
        tokyo_time, time(9, 0), time(18, 0)
    )

    london_open = _inside_window(
        london_time, time(8, 0), time(17, 0)
    )

    new_york_open = _inside_window(
        new_york_time, time(8, 0), time(17, 0)
    )

    sessions = []

    if asian_open:
        sessions.append("ASIAN")

    if london_open:
        sessions.append("LONDON")

    if new_york_open:
        sessions.append("NEW_YORK")

    overlap = london_open and new_york_open

    if overlap:
        sessions.append("LONDON_NEW_YORK_OVERLAP")

    # FX weekend closure is approximate and based on New York time.
    weekday = new_york_now.weekday()
    ny_clock = new_york_now.time().replace(tzinfo=None)

    weekend_closed = (
        weekday == 5
        or weekday == 6
        or (
            weekday == 4
            and ny_clock >= time(17, 0)
        )
        or (
            weekday == 6
            and ny_clock < time(17, 0)
        )
    )

    market_status = "CLOSED" if weekend_closed else "OPEN"

    if weekend_closed:
        current_condition = "WEEKEND_CLOSURE"
    elif overlap:
        current_condition = "HIGH_ACTIVITY_OVERLAP"
    elif london_open or new_york_open:
        current_condition = "MAJOR_SESSION_ACTIVE"
    elif asian_open:
        current_condition = "ASIAN_SESSION_ACTIVE"
    else:
        current_condition = "LOWER_ACTIVITY_PERIOD"

    return {
        "status": "OK",
        "timestamp_utc": current_utc.isoformat(),
        "market_status": market_status,
        "market_condition": current_condition,
        "active_sessions": sessions,
        "overlap_active": overlap,
        "clocks": {
            "UTC": current_utc.strftime("%Y-%m-%d %H:%M:%S"),
            "London": london_now.strftime("%Y-%m-%d %H:%M:%S %Z"),
            "New_York": new_york_now.strftime("%Y-%m-%d %H:%M:%S %Z"),
            "Tokyo": tokyo_now.strftime("%Y-%m-%d %H:%M:%S %Z"),
            "Dhaka": dhaka_now.strftime("%Y-%m-%d %H:%M:%S %Z")
        },
        "daylight_saving": {
            "London": bool(london_now.dst()),
            "New_York": bool(new_york_now.dst())
        },
        "session_windows_local": {
            "Asian_Tokyo": "09:00-18:00",
            "London": "08:00-17:00",
            "New_York": "08:00-17:00"
        },
        "warnings": [
            "Session windows are approximate, not official exchange hours.",
            "Market OPEN does not guarantee liquidity or tradability.",
            "Broker holidays and special closures are not included.",
            "Binary OTC availability is not determined by this engine."
        ]
    }


def get_market_session(timestamp=None):
    return analyze_market_session(timestamp)
