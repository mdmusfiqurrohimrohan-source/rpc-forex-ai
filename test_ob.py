from smc_engine import detect_order_block

data = []

# Historical candles
for i in range(40):
    price = 100 + (i % 3) * 0.1
    data.append({
        "open": price,
        "high": price + 0.2,
        "low": price - 0.2,
        "close": price + 0.05
    })

# Last bearish candle: potential Bullish OB
data.append({
    "open": 100.5,
    "high": 100.6,
    "low": 100.0,
    "close": 100.1
})

# Bullish displacement candle
data.append({
    "open": 100.1,
    "high": 102.0,
    "low": 100.0,
    "close": 101.9
})

print("Bullish Test:", detect_order_block(data))

# Bearish historical test
bearish_data = []

for i in range(40):
    price = 100 + (i % 3) * 0.1
    bearish_data.append({
        "open": price,
        "high": price + 0.2,
        "low": price - 0.2,
        "close": price + 0.05
    })

# Last bullish candle: potential Bearish OB
bearish_data.append({
    "open": 100.1,
    "high": 100.6,
    "low": 100.0,
    "close": 100.5
})

# Bearish displacement candle
bearish_data.append({
    "open": 100.5,
    "high": 100.6,
    "low": 98.0,
    "close": 98.1
})

print("Bearish Test:", detect_order_block(bearish_data))
