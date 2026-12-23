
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


function formatAdvancedData(value) {
    if (value === undefined || value === null) {
        return "Not available";
    }

    try {
        const safeValue = JSON.stringify(value, (key, item) => {
            if (key === "valid_data") return undefined;

            if (Array.isArray(item) && item.length > 8) {
                return item.slice(0, 8).concat([
                    `... ${item.length - 8} more items`
                ]);
            }

            return item;
        }, 2);

        if (!safeValue) return "Not available";
        return safeValue.length > 6500
            ? safeValue.slice(0, 6500) + "\n... Output shortened"
            : safeValue;
    } catch (error) {
        return "Unable to display this analysis.";
    }
}

function renderAdvancedAnalysis(advanced) {
    const sections = [
        ["advSmcIct", advanced?.smc_ict],
        ["advIndicators", advanced?.indicators],
        ["advPatterns", advanced?.patterns],
        ["advDataQuality", advanced?.data_quality],
        ["advVolatility", advanced?.volatility]
    ];

    sections.forEach(([id, value]) => {
        const element = $(id);
        if (element) {
            element.textContent = formatAdvancedData(value);
        }
    });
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

        renderAdvancedAnalysis(data.advanced_analysis);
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

        // RPC FOREX AI - Advanced Trade Setup
        const setup = data.trade_setup;
        const decision = data.decision || {};

        if (setup && data.signal !== "WAIT") {
            setText("tradeDirection", setup.direction);
            setText("tradeEntry", setup.entry);
            setText("tradeSL", setup.stop_loss);
            setText("tradeTP1", setup.take_profit_1);
            setText("tradeTP2", setup.take_profit_2);
            setText("tradeTP3", setup.take_profit_3);
            setText("tradeRR", setup.risk_reward);
            setText("tradeSetupMessage", "Calculated setup. Levels are estimates, not guaranteed outcomes.");
        } else {
            setText("tradeDirection", "NO TRADE");
            setText("tradeEntry", "--");
            setText("tradeSL", "--");
            setText("tradeTP1", "--");
            setText("tradeTP2", "--");
            setText("tradeTP3", "--");
            setText("tradeRR", "--");
            setText("tradeSetupMessage", "No valid trade setup. Wait for stronger confirmation.");
        }

        // Smart Decision Intelligence
        setText("marketStrength", decision.market_strength);
        setText("directionalStrength", (decision.directional_strength ?? 0) + "%");
        setText("buyScore", decision.buy_score);
        setText("sellScore", decision.sell_score);
        setText("engineAgreement", decision.engine_agreement ? "YES" : "NO");
        setText("signalConflict", decision.signal_conflict ? "DETECTED" : "NONE");
        setText(
            "decisionReasons",
            Array.isArray(decision.reasons) && decision.reasons.length
                ? decision.reasons.join(" | ")
                : "No additional decision reasons."
        );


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

// RPC FOREX AI - Separate Dashboard Navigation
document.addEventListener("DOMContentLoaded", () => {
    const forexTab = $("forexTab");
    const binaryTab = $("binaryTab");
    const forexDashboard = document.querySelector("main");
    const binaryDashboard = $("binaryDashboard");

    if (!forexTab || !binaryTab || !forexDashboard || !binaryDashboard) {
        console.error("Dashboard navigation elements missing.");
        return;
    }

    forexTab.addEventListener("click", () => {
        forexDashboard.hidden = false;
        binaryDashboard.hidden = true;
        forexTab.classList.add("active");
        binaryTab.classList.remove("active");
    });

    binaryTab.addEventListener("click", () => {
        forexDashboard.hidden = true;
        binaryDashboard.hidden = false;
        binaryTab.classList.add("active");
        forexTab.classList.remove("active");
    });
});

// RPC BINARY AI - Independent Analysis Connection
document.addEventListener("DOMContentLoaded", () => {
    const button = $("binaryAnalyzeBtn");
    if (!button) return;

    button.addEventListener("click", async () => {
        const market = $("binaryMarket").value.trim().toUpperCase() || "EUR/USD";
        const timeframe = $("binaryTimeframe").value;
        const expiry = $("binaryExpiry").value;
        const signalElement = $("binarySignal");
        const messageElement = $("binaryMessage");

        button.disabled = true;
        button.textContent = "ANALYZING...";
        signalElement.textContent = "WAIT";
        messageElement.textContent = "Fetching market data and analyzing candles...";

        try {
            const params = new URLSearchParams({
                symbol: market,
                timeframe: timeframe,
                expiry: expiry
            });

            const response = await fetch(
                `/api/binary/analyze?${params.toString()}`
            );

            const data = await response.json();

            if (!response.ok || !data.success) {
                throw new Error(data.error || "Binary analysis unavailable");
            }

            const analysis = data.analysis || {};
            const patterns = Array.isArray(data.patterns) && data.patterns.length
                ? data.patterns.join(", ")
                : "No major pattern detected";

            const confirmations = Array.isArray(data.confirmations) && data.confirmations.length
                ? data.confirmations.join(", ")
                : "No additional confirmations";

            signalElement.textContent = data.signal || "WAIT";
            signalElement.className = "signal " + String(data.signal || "WAIT").toLowerCase();

            const putText = (id, value) => {
                const element = $(id);
                if (element) element.textContent = value ?? "--";
            };

            putText("binarySignal", data.signal || "WAIT");
            putText("binaryReason", data.reason || "--");
            putText("binConfirmation", `${data.confirmation ?? 0}/100`);
            putText("binEntryQuality", analysis.entry_quality);
            putText("binVolatility", analysis.volatility);
            putText("binTrendStrength", `${analysis.trend_strength ?? "--"}/100`);
            putText("binCallScore", data.buy_score ?? 0);
            putText("binPutScore", data.sell_score ?? 0);
            putText("binMarket", data.symbol);
            putText("binTimeframe", data.timeframe);
            putText("binExpiry", `${expiry} Minute(s)`);
            putText("binExpiryMomentum", analysis.expiry_momentum);
            putText("binExpiryCandles", analysis.expiry_candles_checked);
            putText(
                "binResolutionNotice",
                analysis.resolution_notice || "Selected expiry is aligned with the candle timeframe."
            );
            putText("binPrice", analysis.current_price);
            putText("binEma20", analysis.ema20);
            putText("binEma50", analysis.ema50);
            putText("binRsi", analysis.rsi);
            putText("binAtr", analysis.atr);
            putText("binAtrPercent", analysis.atr_percent == null ? "--" : `${analysis.atr_percent}%`);
            putText("binSupport", analysis.support);
            putText("binResistance", analysis.resistance);
            putText("binPatterns", patterns);
            putText("binConfirmations", confirmations);
            putText("binDataSource", data.data_source || "--");

            const signal = $("binarySignal");
            signal.className = "signal " + String(data.signal || "WAIT").toLowerCase();

            if (messageElement) messageElement.textContent = "";

        } catch (error) {
            signalElement.textContent = "WAIT";
            signalElement.className = "signal wait";
            messageElement.textContent = error.message;
        } finally {
            button.disabled = false;
            button.textContent = "START BINARY ANALYSIS";
        }
    });
});


// RPC_ADVANCED_TOOLS_INIT
(() => {
  const byId = id => document.getElementById(id);
  const output = byId("rpcToolsOutput");
  const show = value => {
    if (output) output.textContent = typeof value === "string" ? value : JSON.stringify(value, null, 2);
  };
  const selected = () => ({
    symbol: byId("symbolSelect")?.value || byId("marketSelect")?.value || "EUR/USD",
    timeframe: byId("timeframeSelect")?.value || "1min"
  });
  const run = async (url, download = false) => {
    show("Processing...");
    try {
      const response = await fetch(url);
      if (!response.ok) {
        let error = {};
        try { error = await response.json(); } catch (_) {}
        throw new Error(error.error || `Request failed (${response.status})`);
      }
      if (download) {
        const blob = await response.blob();
        const link = document.createElement("a");
        const objectUrl = URL.createObjectURL(blob);
        link.href = objectUrl;
        link.download = `${selected().symbol.replace("/", "-")}_chart.png`;
        document.body.appendChild(link);
        link.click();
        link.remove();
        URL.revokeObjectURL(objectUrl);
        show("Chart PNG export completed.");
      } else {
        const data = await response.json();
        show(data);
      }
    } catch (error) {
      show("Error: " + error.message);
    }
  };
  const params = selected();
  byId("rpcVisualBtn")?.addEventListener("click", () => {
    const p = selected();
    run(`/api/visual/analyze?symbol=${encodeURIComponent(p.symbol)}&timeframe=${encodeURIComponent(p.timeframe)}`);
  });
  byId("rpcExportBtn")?.addEventListener("click", () => {
    const p = selected();
    run(`/api/chart/export?symbol=${encodeURIComponent(p.symbol)}&timeframe=${encodeURIComponent(p.timeframe)}`, true);
  });
  byId("rpcForexBacktestBtn")?.addEventListener("click", () => {
    const p = selected();
    run(`/api/backtest?mode=forex&symbol=${encodeURIComponent(p.symbol)}&timeframe=${encodeURIComponent(p.timeframe)}`);
  });
  byId("rpcBinaryBacktestBtn")?.addEventListener("click", () => {
    const p = selected();
    run(`/api/backtest?mode=binary&symbol=${encodeURIComponent(p.symbol)}&timeframe=${encodeURIComponent(p.timeframe)}`);
  });
  byId("rpcScreenshotBtn")?.addEventListener("click", async () => {
    const file = byId("rpcScreenshotFile")?.files?.[0];
    const target = byId("rpcScreenshotOutput");
    if (!file) {
      if (target) target.textContent = "Please choose a screenshot first.";
      return;
    }
    const form = new FormData();
    form.append("screenshot", file);
    if (target) target.textContent = "Validating image...";
    try {
      const response = await fetch("/api/screenshot/analyze", {method: "POST", body: form});
      const data = await response.json();
      if (target) target.textContent = JSON.stringify(data, null, 2);
    } catch (error) {
      if (target) target.textContent = "Error: " + error.message;
    }
  });
})();
