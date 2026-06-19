# mindmesh/core/statistics.py
"""
MindMesh Quantitative Statistics Utility Module (Phase 13)
Pure-Python implementation of mean, standard deviation, moving average, volatility, and RSI.
"""

import math

def _validate(data):
    if not data:
        raise ValueError("Input data list cannot be empty.")
    for x in data:
        if not isinstance(x, (int, float)):
            raise ValueError("Input data list must contain only numeric values.")

def mean(data: list[float]) -> float:
    _validate(data)
    return sum(data) / len(data)

def stdev(data: list[float]) -> float:
    _validate(data)
    if len(data) < 2:
        return 0.0
    m = mean(data)
    variance = sum((x - m) ** 2 for x in data) / (len(data) - 1)
    return math.sqrt(variance)

def moving_average(data: list[float], window: int) -> list[float]:
    _validate(data)
    if window <= 0:
        raise ValueError("Window size must be greater than zero.")
    if len(data) < window:
        return [mean(data)]
    res = []
    for i in range(len(data) - window + 1):
        res.append(sum(data[i:i+window]) / window)
    return res

def volatility(data: list[float]) -> float:
    _validate(data)
    if len(data) < 2:
        return 0.0
    # Standard deviation of percentage returns: (data[i] - data[i-1]) / data[i-1]
    returns = []
    for i in range(1, len(data)):
        if data[i-1] == 0:
            returns.append(0.0)
        else:
            returns.append((data[i] - data[i-1]) / data[i-1])
    return stdev(returns)

def rsi(data: list[float], period: int = 14) -> float:
    _validate(data)
    if period <= 0:
        raise ValueError("RSI period must be greater than zero.")
    if len(data) < period:
        return 50.0
        
    gains = []
    losses = []
    for i in range(1, len(data)):
        diff = data[i] - data[i-1]
        if diff > 0:
            gains.append(diff)
            losses.append(0.0)
        else:
            gains.append(0.0)
            losses.append(abs(diff))
            
    # Calculate average gains/losses using moving average over period
    avg_gain = mean(gains[-period:]) if gains else 0.0
    avg_loss = mean(losses[-period:]) if losses else 0.0
    
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100.0 - (100.0 / (1.0 + rs))
