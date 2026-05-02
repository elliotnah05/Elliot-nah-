import time
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import requests
import yfinance as yf

from config import (
    HISTORY_DAYS,
    MIN_MARKET_CAP,
    SG_PICKS,
    SP500_TICKERS,
    STI_TICKERS,
    US_PICKS,
)


# ── Technical indicators ──────────────────────────────────────────────────────

def _rsi(prices: pd.Series, period: int = 14) -> float:
    delta = prices.diff().dropna()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    val = rsi.iloc[-1]
    return round(float(val), 1) if pd.notna(val) else 50.0


def _macd(prices: pd.Series) -> dict:
    ema12 = prices.ewm(span=12, adjust=False).mean()
    ema26 = prices.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    signal = macd.ewm(span=9, adjust=False).mean()
    hist = macd - signal
    return {
        "macd": round(float(macd.iloc[-1]), 4),
        "signal": round(float(signal.iloc[-1]), 4),
        "histogram": round(float(hist.iloc[-1]), 4),
        "bullish_cross": bool(
            macd.iloc[-1] > signal.iloc[-1] and macd.iloc[-2] <= signal.iloc[-2]
        ),
        "above_signal": bool(macd.iloc[-1] > signal.iloc[-1]),
    }


def _bollinger(prices: pd.Series, period: int = 20) -> dict:
    sma = prices.rolling(period).mean()
    std = prices.rolling(period).std()
    upper = sma + 2 * std
    lower = sma - 2 * std
    curr = prices.iloc[-1]
    bw = upper.iloc[-1] - lower.iloc[-1]
    pct_b = (curr - lower.iloc[-1]) / bw if bw != 0 else 0.5
    return {
        "upper": round(float(upper.iloc[-1]), 2),
        "middle": round(float(sma.iloc[-1]), 2),
        "lower": round(float(lower.iloc[-1]), 2),
        "pct_b": round(float(pct_b), 3),
    }


def _technical_score(prices: pd.Series, volumes: pd.Series) -> dict:
    if len(prices) < 50:
        return {"score": 0, "indicators": {}}

    curr = float(prices.iloc[-1])
    sma50 = float(prices.rolling(50).mean().iloc[-1])
    sma200_raw = prices.rolling(200).mean().iloc[-1] if len(prices) >= 200 else None
    sma200 = float(sma200_raw) if sma200_raw is not None and pd.notna(sma200_raw) else None
    rsi = _rsi(prices)
    macd = _macd(prices)
    bb = _bollinger(prices)

    lookback = min(252, len(prices))
    w52_low = float(prices.rolling(lookback).min().iloc[-1])
    w52_high = float(prices.rolling(lookback).max().iloc[-1])

    avg_vol = float(volumes.rolling(20).mean().iloc[-1]) if len(volumes) >= 20 else float(volumes.mean())
    vol_ratio = float(volumes.iloc[-1]) / avg_vol if avg_vol > 0 else 1.0

    score = 0

    # RSI — prefer not overbought
    if 30 <= rsi <= 50:
        score += 3
    elif 50 < rsi <= 60:
        score += 2
    elif rsi < 30:
        score += 2  # oversold bounce potential
    elif 60 < rsi <= 70:
        score += 1

    # MACD momentum
    if macd["bullish_cross"]:
        score += 3
    elif macd["above_signal"]:
        score += 1

    # Trend alignment
    if curr > sma50:
        score += 2
    if sma200 is not None and curr > sma200:
        score += 2

    # Volume confirmation
    if vol_ratio > 1.2:
        score += 1

    # Bollinger — near lower band signals value entry
    if bb["pct_b"] < 0.3:
        score += 2
    elif bb["pct_b"] < 0.5:
        score += 1

    # Near 52-week low = potential accumulation zone
    pct_from_low = (curr - w52_low) / w52_low if w52_low > 0 else 0
    if pct_from_low < 0.15:
        score += 2

    return {
        "score": score,
        "indicators": {
            "rsi": rsi,
            "macd": macd,
            "sma50": round(sma50, 2),
            "sma200": round(sma200, 2) if sma200 is not None else None,
            "bollinger": bb,
            "volume_ratio": round(vol_ratio, 2),
            "current_price": round(curr, 2),
            "week52_high": round(w52_high, 2),
            "week52_low": round(w52_low, 2),
        },
    }


# ── Fundamental scoring ───────────────────────────────────────────────────────

def _fundamental_score(info: dict) -> dict:
    pe = info.get("trailingPE") or info.get("forwardPE")
    pb = info.get("priceToBook")
    eps_g = info.get("earningsGrowth")
    rev_g = info.get("revenueGrowth")
    de = info.get("debtToEquity")
    roe = info.get("returnOnEquity")

    score = 0

    if pe and 5 < pe <= 20:
        score += 3
    elif pe and 20 < pe <= 35:
        score += 2
    elif pe and 35 < pe <= 50:
        score += 1

    if pb and 0 < pb <= 3:
        score += 2
    elif pb and 3 < pb <= 6:
        score += 1

    if eps_g and eps_g > 0.15:
        score += 3
    elif eps_g and eps_g > 0:
        score += 1

    if rev_g and rev_g > 0.10:
        score += 2
    elif rev_g and rev_g > 0:
        score += 1

    # yfinance reports D/E as a percentage (e.g. 150 = 1.5x)
    if de is not None and de < 50:
        score += 2
    elif de is not None and de < 150:
        score += 1

    if roe and roe > 0.20:
        score += 2
    elif roe and roe > 0.10:
        score += 1

    return {
        "score": score,
        "metrics": {
            "name": info.get("longName") or info.get("shortName", ""),
            "sector": info.get("sector", ""),
            "market_cap_b": round(info.get("marketCap", 0) / 1e9, 1),
            "pe": round(pe, 1) if pe else None,
            "pb": round(pb, 2) if pb else None,
            "eps_growth_pct": round(eps_g * 100, 1) if eps_g else None,
            "revenue_growth_pct": round(rev_g * 100, 1) if rev_g else None,
            "debt_to_equity": round(de, 1) if de is not None else None,
            "roe_pct": round(roe * 100, 1) if roe else None,
            "div_yield_pct": round((info.get("dividendYield") or 0) * 100, 2),
            "current_price": info.get("currentPrice") or info.get("regularMarketPrice"),
            "analyst_target": info.get("targetMeanPrice"),
        },
    }


# ── Market indices & sentiment ────────────────────────────────────────────────

def fetch_market_indices() -> dict:
    symbols = {
        "sp500": "^GSPC",
        "nasdaq": "^IXIC",
        "dow": "^DJI",
        "sti": "^STI",
        "vix": "^VIX",
        "sp500_futures": "ES=F",
        "nasdaq_futures": "NQ=F",
    }
    result = {}
    for name, sym in symbols.items():
        try:
            hist = yf.Ticker(sym).history(period="5d")
            if len(hist) >= 2:
                prev = float(hist["Close"].iloc[-2])
                last = float(hist["Close"].iloc[-1])
                chg = (last - prev) / prev * 100
                result[name] = {"price": round(last, 2), "change_pct": round(chg, 2)}
            elif len(hist) == 1:
                result[name] = {"price": round(float(hist["Close"].iloc[-1]), 2), "change_pct": 0.0}
            else:
                result[name] = {"price": 0, "change_pct": 0.0}
        except Exception as e:
            print(f"  Index fetch failed for {sym}: {e}")
            result[name] = {"price": 0, "change_pct": 0.0}
    return result


def fetch_fear_greed() -> dict:
    try:
        url = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        if r.status_code == 200:
            fg = r.json().get("fear_and_greed", {})
            return {
                "score": round(float(fg.get("score", 50))),
                "rating": fg.get("rating", "Neutral"),
            }
    except Exception:
        pass
    return {"score": 50, "rating": "Neutral"}


# ── Stock screener ────────────────────────────────────────────────────────────

def _batch_download(tickers: list, days: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    end = datetime.now()
    start = end - timedelta(days=days)
    try:
        if len(tickers) == 1:
            raw = yf.download(tickers[0], start=start, end=end, auto_adjust=True, progress=False)
            return (
                raw[["Close"]].rename(columns={"Close": tickers[0]}),
                raw[["Volume"]].rename(columns={"Volume": tickers[0]}),
            )
        raw = yf.download(tickers, start=start, end=end, auto_adjust=True, progress=False, threads=True)
        return raw["Close"], raw["Volume"]
    except Exception as e:
        print(f"  Batch download failed: {e}")
        return pd.DataFrame(), pd.DataFrame()


def screen_tickers(tickers: list, label: str, n_picks: int) -> list:
    print(f"Screening {label} ({len(tickers)} tickers)...")
    close_df, vol_df = _batch_download(tickers, HISTORY_DAYS)

    if close_df.empty:
        return []

    # Pass 1 — technical scoring on price history (fast, no extra API calls)
    tech_results = []
    for ticker in tickers:
        try:
            prices = (
                close_df[ticker].dropna()
                if ticker in close_df.columns
                else pd.Series(dtype=float)
            )
            volumes = (
                vol_df[ticker].dropna()
                if ticker in vol_df.columns
                else pd.Series(dtype=float)
            )
            if len(prices) < 50:
                continue
            tech = _technical_score(prices, volumes)
            if tech["score"] > 0:
                tech_results.append({"ticker": ticker, "technical": tech})
        except Exception as e:
            print(f"  Tech score error {ticker}: {e}")

    tech_results.sort(key=lambda x: x["technical"]["score"], reverse=True)
    candidates = tech_results[: n_picks * 4]

    # Pass 2 — fundamental data for shortlisted candidates only
    final = []
    for c in candidates:
        ticker = c["ticker"]
        try:
            info = yf.Ticker(ticker).info
            if not info or (info.get("marketCap") or 0) < MIN_MARKET_CAP:
                continue
            fund = _fundamental_score(info)
            final.append(
                {
                    "ticker": ticker,
                    "technical": c["technical"],
                    "fundamental": fund,
                    "combined_score": c["technical"]["score"] + fund["score"],
                }
            )
            time.sleep(0.3)  # gentle rate limiting
        except Exception as e:
            print(f"  Fundamental error {ticker}: {e}")

    final.sort(key=lambda x: x["combined_score"], reverse=True)
    return final[:n_picks]


# ── Public entry point ────────────────────────────────────────────────────────

def get_all_market_data() -> dict:
    print("Fetching market indices...")
    indices = fetch_market_indices()

    print("Fetching Fear & Greed index...")
    fear_greed = fetch_fear_greed()

    us_picks = screen_tickers(SP500_TICKERS, "US S&P 500", US_PICKS)
    sg_picks = screen_tickers(STI_TICKERS, "SG STI", SG_PICKS)

    return {
        "date": datetime.now().strftime("%A, %d %B %Y"),
        "indices": indices,
        "fear_greed": fear_greed,
        "us_picks": us_picks,
        "sg_picks": sg_picks,
    }
