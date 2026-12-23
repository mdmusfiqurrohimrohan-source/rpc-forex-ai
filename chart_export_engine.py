import os
import math
import uuid

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle


def _num(value):
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError):
        return None


def _clean_candles(candles):
    cleaned = []

    if not isinstance(candles, list):
        return cleaned

    for candle in candles:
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

        if h < max(o, c) or l > min(o, c) or h < l:
            continue

        cleaned.append({
            **values,
            "timestamp": candle.get("datetime", candle.get("timestamp"))
        })

    return cleaned


def _draw_candles(ax, candles):
    for i, candle in enumerate(candles):
        o = candle["open"]
        h = candle["high"]
        l = candle["low"]
        c = candle["close"]

        bullish = c >= o
        color = "#16a34a" if bullish else "#dc2626"

        ax.plot(
            [i, i], [l, h],
            color=color,
            linewidth=1
        )

        body_bottom = min(o, c)
        body_height = abs(c - o)

        if body_height == 0:
            body_height = max((h - l) * 0.015, 0.0000001)

        ax.add_patch(Rectangle(
            (i - 0.30, body_bottom),
            0.60,
            body_height,
            facecolor=color,
            edgecolor=color,
            linewidth=0.8
        ))


def _draw_levels(ax, levels, label, color):
    if not isinstance(levels, list):
        return

    for level in levels:
        if isinstance(level, dict):
            price = _num(level.get("price", level.get("level")))
            name = str(level.get("type", label))
            low = _num(level.get("low"))
            high = _num(level.get("high"))

            if low is not None and high is not None and high >= low:
                ax.axhspan(
                    low, high,
                    color=color,
                    alpha=0.12
                )
        else:
            price = _num(level)
            name = label

        if price is not None:
            ax.axhline(
                price,
                color=color,
                linestyle="--",
                linewidth=0.9,
                alpha=0.85,
                label=name
            )


def _draw_zones(ax, zones, color, label):
    if not isinstance(zones, list):
        return

    for zone in zones:
        if not isinstance(zone, dict):
            continue

        low = _num(zone.get("low"))
        high = _num(zone.get("high"))

        if low is None or high is None or high < low:
            continue

        ax.axhspan(
            low, high,
            color=color,
            alpha=0.16
        )


def _draw_trade_setup(ax, setup):
    if not isinstance(setup, dict):
        return

    fields = (
        ("entry", "ENTRY", "#2563eb"),
        ("stop_loss", "STOP LOSS", "#dc2626"),
        ("take_profit", "TAKE PROFIT", "#16a34a"),
        ("tp1", "TP1", "#16a34a"),
        ("tp2", "TP2", "#16a34a"),
        ("tp3", "TP3", "#16a34a")
    )

    for key, label, color in fields:
        price = _num(setup.get(key))

        if price is not None:
            ax.axhline(
                price,
                color=color,
                linestyle="-.",
                linewidth=1.1,
                label=f"{label}: {price:g}"
            )


def export_chart(
    candles,
    output_dir="exports/charts",
    symbol="MARKET",
    timeframe="",
    analysis=None,
    max_candles=120,
    filename=None
):
    data = _clean_candles(candles)

    if len(data) < 2:
        return {
            "status": "ERROR",
            "error": "At least two valid candles are required."
        }

    if not isinstance(max_candles, int) or max_candles < 2:
        max_candles = 120

    data = data[-max_candles:]
    analysis = analysis if isinstance(analysis, dict) else {}

    os.makedirs(output_dir, exist_ok=True)

    if not filename:
        filename = f"chart_{uuid.uuid4().hex[:12]}.png"

    if (
        os.path.basename(filename) != filename
        or not filename.lower().endswith(".png")
    ):
        return {
            "status": "ERROR",
            "error": "Filename must be a simple PNG filename."
        }

    output_path = os.path.join(output_dir, filename)

    fig, ax = plt.subplots(figsize=(14, 7))

    try:
        _draw_candles(ax, data)

        _draw_levels(
            ax,
            analysis.get("support"),
            "SUPPORT",
            "#16a34a"
        )

        _draw_levels(
            ax,
            analysis.get("resistance"),
            "RESISTANCE",
            "#dc2626"
        )

        _draw_zones(
            ax,
            analysis.get("fvg"),
            "#eab308",
            "FVG"
        )

        _draw_zones(
            ax,
            analysis.get("order_blocks"),
            "#8b5cf6",
            "ORDER BLOCK"
        )

        _draw_trade_setup(
            ax,
            analysis.get("trade_setup", {})
        )

        signal = str(
            analysis.get("signal", "WAIT")
        ).upper()

        risk = str(
            analysis.get("risk_level", "UNKNOWN")
        ).upper()

        ax.set_title(
            f"{symbol} {timeframe} | {signal} | Risk: {risk}",
            fontsize=13,
            fontweight="bold"
        )

        ax.set_xlabel("Candle Index")
        ax.set_ylabel("Price")
        ax.grid(True, alpha=0.18)
        ax.set_xlim(-1, len(data))

        handles, labels = ax.get_legend_handles_labels()

        if handles:
            unique = dict(zip(labels, handles))
            ax.legend(
                unique.values(),
                unique.keys(),
                loc="best",
                fontsize=8
            )

        fig.tight_layout()
        fig.savefig(
            output_path,
            dpi=160,
            bbox_inches="tight",
            format="png"
        )

        return {
            "status": "SUCCESS",
            "filename": filename,
            "path": output_path,
            "format": "PNG",
            "candles_displayed": len(data),
            "signal": signal,
            "risk_level": risk
        }

    except Exception as exc:
        return {
            "status": "ERROR",
            "error": str(exc)
        }

    finally:
        plt.close(fig)
