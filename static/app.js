
const $ = (id) => document.getElementById(id);

function setText(id, value) {
    $(id).textContent = value ?? "--";
}

function setSignal(signal) {
    const element = $("signal");
    element.textContent = signal;
    element.className = "signal " + signal.toLowerCase();
}

async function checkStatus() {
    try {
        const response = await fetch("/api/status");
        const data = await response.json();

        $("connectionDot").style.background =
            data.status === "online" ? "#00e6a0" : "#ff536b";

        setText("connectionStatus", data.status);
    } catch (error) {
        $("connectionDot").style.background = "#ff536b";
        setText("connectionStatus", "Offline");
    }
}

async function startAnalysis() {
    const button = $("analyzeBtn");
    const symbol = $("symbol").value;
    const timeframe = $("timeframe").value;

    button.disabled = true;
    button.textContent = "ANALYZING...";
    setSignal("WAIT");
    setText("analysisMessage", "Collecting market data...");

    try {
        const url =
            `/api/analyze?symbol=${encodeURIComponent(symbol)}` +
            `&timeframe=${encodeURIComponent(timeframe)}`;

        const response = await fetch(url);
        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.error || "Analysis failed");
        }

        setSignal(data.signal);

        setText(
            "analysisMessage",
            `Analysis completed for ${data.symbol} (${data.timeframe}).`
        );

        setText("signalTime", new Date().toLocaleTimeString());
        setText("currentPrice", data.latest_price);
        setText("confirmationScore", data.confirmation + "%");

        setText("riskLevel", data.risk.risk);
        setText("riskScore", data.risk.risk_score + "/100");
        setText("riskLevelDetails", data.risk.risk);
        setText(
            "volatility",
            data.risk.volatility_percent + "%"
        );
        setText("riskReason", data.risk.reason);

        setText("smcTrend", data.smc.trend);
        setText("bos", data.smc.bos);
        setText("choch", data.smc.choch);
        setText("fvg", data.smc.fvg);
        setText("orderBlock", data.smc.order_block);

        const obElement = $("orderBlock");
        obElement.classList.remove("bullish-ob", "bearish-ob", "no-ob");

        if (data.smc.order_block === "BULLISH ORDER BLOCK") {
            obElement.classList.add("bullish-ob");
        } else if (data.smc.order_block === "BEARISH ORDER BLOCK") {
            obElement.classList.add("bearish-ob");
        } else {
            obElement.classList.add("no-ob");
        }
        setText("orderBlockHigh", data.smc.order_block_high ?? "--");
        setText("orderBlockLow", data.smc.order_block_low ?? "--");
        setText("orderBlockRetest", data.smc.order_block_retest ?? "--");
        setText("liquidity", data.smc.liquidity);

        setText("ictBias", data.ict.bias);
        setText("premiumDiscount", data.ict.premium_discount);
        setText("displacement", data.ict.displacement);
        setText("inducement", data.ict.inducement);
        setText("ictSignal", data.ict.signal);

        setText("technicalTrend", data.technical.trend);
        setText("rsi", data.technical.rsi);
        setText("ema20", data.technical.ema20);
        setText("ema50", data.technical.ema50);
        setText("technicalSignal", data.technical.signal);

        setText("candleCount", data.candles_count);
        setText("liveDataStatus", "Connected");

    } catch (error) {
        setSignal("WAIT");
        setText("analysisMessage", error.message);
        setText("liveDataStatus", "Connection failed");
    } finally {
        button.disabled = false;
        button.textContent = "START ANALYSIS";
    }
}

checkStatus();


// RPC FOREX AI - PWA Service Worker
if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
        navigator.serviceWorker.register("/sw.js", { scope: "/" })
            .catch((error) => {
                console.error("Service Worker registration failed:", error);
            });
    });
}
