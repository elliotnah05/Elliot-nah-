import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# Top 50 S&P 500 components by market cap — large cap, no penny stocks
SP500_TICKERS = [
    "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "AVGO", "LLY", "JPM",
    "V", "TSLA", "UNH", "XOM", "MA", "COST", "HD", "PG", "WMT", "JNJ",
    "MRK", "CRM", "BAC", "ABBV", "ORCL", "CVX", "KO", "AMD", "NFLX", "PEP",
    "ADBE", "TMO", "ACN", "MCD", "CSCO", "TXN", "WFC", "NKE", "NEE",
    "AMGN", "PM", "HON", "LOW", "GE", "CAT", "SPGI", "RTX", "IBM", "QCOM",
    "INTU", "AMAT",
]

# STI and major SGX blue chips
STI_TICKERS = [
    "D05.SI", "O39.SI", "U11.SI", "Z74.SI", "9CI.SI", "C38U.SI", "A17U.SI",
    "G13.SI", "S58.SI", "C6L.SI", "BN4.SI", "F34.SI", "Y92.SI", "S68.SI",
    "M44U.SI", "ME8U.SI", "N2IU.SI", "C09.SI", "U96.SI", "BS6.SI",
]

CLAUDE_MODEL = "claude-sonnet-4-6"
US_PICKS = 3
SG_PICKS = 3
HISTORY_DAYS = 120
MIN_MARKET_CAP = 5_000_000_000  # $5B minimum — no penny stocks
