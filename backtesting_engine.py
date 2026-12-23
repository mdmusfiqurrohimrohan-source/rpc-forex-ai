from math import isfinite


def _valid_data(candles):
    result = []

    for c in candles or []:
        try:
            item = {
                "open": float(c["open"]),
                "high": float(c["high"]),
                "low": float(c["low"]),
                "close": float(c["close"])
            }

            if min(item.values()) <= 0:
                continue

            if (
                item["high"] < max(item["open"], item["close"])
                or item["low"] > min(item["open"], item["close"])
                or item["high"] < item["low"]
            ):
                continue

            result.append(item)

        except (KeyError, ValueError, TypeError):
            continue

    return result


def _max_drawdown(equity_curve):
    if not equity_curve:
        return 0.0

    peak = equity_curve[0]
    maximum = 0.0

    for value in equity_curve:
        peak = max(peak, value)

        if peak > 0:
            drawdown = (peak - value) / peak * 100
            maximum = max(maximum, drawdown)

    return round(maximum, 2)


def _streaks(results):
    max_wins = max_losses = 0
    wins = losses = 0

    for result in results:
        if result == "WIN":
            wins += 1
            losses = 0
        elif result == "LOSS":
            losses += 1
            wins = 0
        else:
            wins = losses = 0

        max_wins = max(max_wins, wins)
        max_losses = max(max_losses, losses)

    return {
        "max_consecutive_wins": max_wins,
        "max_consecutive_losses": max_losses
    }


def _summary(trades, initial_balance, final_balance, equity):
    wins = sum(t["result"] == "WIN" for t in trades)
    losses = sum(t["result"] == "LOSS" for t in trades)
    draws = sum(t["result"] == "DRAW" for t in trades)

    decisive = wins + losses

    gross_profit = sum(
        max(t["pnl"], 0) for t in trades
    )
    gross_loss = abs(sum(
        min(t["pnl"], 0) for t in trades
    ))

    profit_factor = (
        round(gross_profit / gross_loss, 3)
        if gross_loss > 0
        else None if gross_profit == 0 else "INF"
    )

    total_return = (
        (final_balance - initial_balance)
        / initial_balance * 100
        if initial_balance > 0 else 0
    )

    results = [t["result"] for t in trades]

    return {
        "total_trades": len(trades),
        "wins": wins,
        "losses": losses,
        "draws": draws,
        "win_rate": round(
            wins / decisive * 100, 2
        ) if decisive else 0,
        "gross_profit": round(gross_profit, 4),
        "gross_loss": round(gross_loss, 4),
        "net_profit": round(
            final_balance - initial_balance, 4
        ),
        "total_return_percent": round(total_return, 2),
        "profit_factor": profit_factor,
        "max_drawdown_percent": _max_drawdown(equity),
        **_streaks(results),
        "final_balance": round(final_balance, 4)
    }


def backtest_forex(
    candles,
    signal_function,
    initial_balance=1000,
    risk_percent=1,
    reward_risk=2,
    spread_cost=0
):
    data = _valid_data(candles)

    if len(data) < 50:
        return {
            "status": "INSUFFICIENT DATA",
            "required": 50,
            "received": len(data)
        }

    if (
        initial_balance <= 0
        or not 0 < risk_percent <= 5
        or reward_risk <= 0
        or spread_cost < 0
    ):
        return {"status": "INVALID PARAMETERS"}

    balance = float(initial_balance)
    equity = [balance]
    trades = []

    # Signal is calculated only from candles available before entry.
    for i in range(30, len(data) - 1):
        history = data[:i + 1]
        entry = data[i + 1]["open"]

        try:
            signal = signal_function(history)
        except Exception:
            continue

        if signal not in ("BUY", "SELL"):
            continue

        atr_values = [
            max(
                history[j]["high"] - history[j]["low"],
                abs(history[j]["high"] - history[j-1]["close"]),
                abs(history[j]["low"] - history[j-1]["close"])
            )
            for j in range(max(1, len(history)-14), len(history))
        ]

        if not atr_values:
            continue

        stop_distance = sum(atr_values) / len(atr_values) * 1.5

        if stop_distance <= 0:
            continue

        risk_amount = balance * risk_percent / 100
        units = risk_amount / stop_distance

        if signal == "BUY":
            stop = entry - stop_distance
            target = entry + stop_distance * reward_risk
        else:
            stop = entry + stop_distance
            target = entry - stop_distance * reward_risk

        exit_price = None
        outcome = "OPEN"
        exit_index = None

        # One-bar-at-a-time forward simulation.
        for j in range(i + 1, len(data)):
            candle = data[j]

            if signal == "BUY":
                stop_hit = candle["low"] <= stop
                target_hit = candle["high"] >= target
            else:
                stop_hit = candle["high"] >= stop
                target_hit = candle["low"] <= target

            # Conservative: if both hit within one candle, assume stop first.
            if stop_hit:
                exit_price = stop
                outcome = "LOSS"
                exit_index = j
                break

            if target_hit:
                exit_price = target
                outcome = "WIN"
                exit_index = j
                break

        if exit_price is None:
            continue

        price_change = (
            exit_price - entry
            if signal == "BUY"
            else entry - exit_price
        )

        pnl = units * price_change - spread_cost

        if pnl > 0:
            outcome = "WIN"
        elif pnl < 0:
            outcome = "LOSS"
        else:
            outcome = "DRAW"

        balance += pnl
        equity.append(balance)

        trades.append({
            "signal": signal,
            "entry_index": i + 1,
            "exit_index": exit_index,
            "entry": round(entry, 8),
            "exit": round(exit_price, 8),
            "result": outcome,
            "pnl": round(pnl, 4)
        })

        if balance <= 0:
            break

    return {
        "status": "COMPLETED",
        "mode": "FOREX",
        "metrics": _summary(
            trades, initial_balance, balance, equity
        ),
        "trades": trades,
        "warnings": [
            "Signals use only historical candles available at entry.",
            "If SL and TP are both touched in one candle, SL is assumed first.",
            "Spread cost is a simplified fixed cash amount per trade.",
            "Commission, swaps, slippage and broker execution are not fully modeled.",
            "This is a research simulation, not a live performance guarantee."
        ]
    }


def backtest_binary(
    candles,
    signal_function,
    expiry_candles=1,
    initial_balance=1000,
    stake_percent=1,
    payout=0.80
):
    data = _valid_data(candles)

    if len(data) < 50:
        return {
            "status": "INSUFFICIENT DATA",
            "required": 50,
            "received": len(data)
        }

    if (
        expiry_candles < 1
        or expiry_candles > 100
        or initial_balance <= 0
        or not 0 < stake_percent <= 5
        or not 0 < payout <= 1
    ):
        return {"status": "INVALID PARAMETERS"}

    balance = float(initial_balance)
    equity = [balance]
    trades = []

    for i in range(30, len(data) - expiry_candles):
        history = data[:i + 1]

        try:
            signal = signal_function(history)
        except Exception:
            continue

        if signal not in ("CALL", "PUT"):
            continue

        # Entry at next candle open; exit after requested candle horizon.
        entry_index = i + 1
        exit_index = entry_index + expiry_candles - 1

        entry = data[entry_index]["open"]
        exit_price = data[exit_index]["close"]

        if signal == "CALL":
            outcome = (
                "WIN" if exit_price > entry
                else "LOSS" if exit_price < entry
                else "DRAW"
            )
        else:
            outcome = (
                "WIN" if exit_price < entry
                else "LOSS" if exit_price > entry
                else "DRAW"
            )

        stake = balance * stake_percent / 100

        pnl = (
            stake * payout if outcome == "WIN"
            else -stake if outcome == "LOSS"
            else 0
        )

        balance += pnl
        equity.append(balance)

        trades.append({
            "signal": signal,
            "entry_index": entry_index,
            "exit_index": exit_index,
            "entry": round(entry, 8),
            "exit": round(exit_price, 8),
            "result": outcome,
            "pnl": round(pnl, 4)
        })

        if balance <= 0:
            break

    return {
        "status": "COMPLETED",
        "mode": "BINARY",
        "expiry_candles": expiry_candles,
        "metrics": _summary(
            trades, initial_balance, balance, equity
        ),
        "trades": trades,
        "warnings": [
            "Signals use historical candles available before entry.",
            "Entry uses next candle open; expiry uses future candle close.",
            "Payout is assumed constant and may differ from the broker.",
            "Broker timing, OTC pricing and execution differences are not modeled.",
            "Use chronological out-of-sample and walk-forward testing before evaluating a strategy."
        ]
    }
