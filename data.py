from pathlib import Path
import pandas as pd
import yfinance as yf

CACHE_DIR = Path(__file__).parent / ".cache"
CACHE_DIR.mkdir(exist_ok=True)

# yfinance no soporta 4h directamente; se descarga 1h y se resamplea.
_RESAMPLE_MAP = {"4h": "1h"}


def _resample_to_4h(df: pd.DataFrame) -> pd.DataFrame:
    df = df.resample("4h", closed="left", label="left").agg({
        "Open":   "first",
        "High":   "max",
        "Low":    "min",
        "Close":  "last",
        "Volume": "sum",
    }).dropna()
    return df


def load(ticker: str, start: str, end: str, interval: str = "1d") -> pd.DataFrame:
    download_interval = _RESAMPLE_MAP.get(interval, interval)
    cache_file = CACHE_DIR / f"{ticker}_{start}_{end}_{interval}.pkl"

    if cache_file.exists():
        return pd.read_pickle(cache_file)

    df = yf.download(
        ticker, start=start, end=end,
        interval=download_interval,
        auto_adjust=True, progress=False,
    )
    if df.empty:
        raise ValueError(f"No data returned for {ticker}")

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df = df[["Open", "High", "Low", "Close", "Volume"]].dropna()

    if interval == "4h":
        df = _resample_to_4h(df)

    df.to_pickle(cache_file)
    return df
