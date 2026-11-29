import streamlit as st
import pandas as pd
import ccxt

st.set_page_config(page_title="Bybit Bot V1", page_icon="📊", layout="wide")
st.title("Bybit Bot V1")
st.caption("Public market data • Signal scanner only • No API keys • No real orders")

PAIRS = ["BTC/USDT","ETH/USDT","SOL/USDT","XRP/USDT","BNB/USDT",
         "DOGE/USDT","TRX/USDT","ADA/USDT","AVAX/USDT","LINK/USDT"]

@st.cache_resource
def get_exchange():
    return ccxt.bybit({"enableRateLimit": True, "timeout": 20000})

def get_candles(ex, pair, tf):
    raw = ex.fetch_ohlcv(pair, timeframe=tf, limit=250)
    df = pd.DataFrame(raw, columns=["time","open","high","low","close","volume"])
    df["time"] = pd.to_datetime(df["time"], unit="ms", utc=True)
    return df.set_index("time")

def add_indicators(df):
    x = df.copy()
    c = x.close
    x["ema50"] = c.ewm(span=50, adjust=False).mean()
    x["ema200"] = c.ewm(span=200, adjust=False).mean()
    delta = c.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    rs = gain / loss.replace(0, float("nan"))
    x["rsi"] = 100 - 100/(1+rs)
    m = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    x["macd"] = m
    x["macd_signal"] = m.ewm(span=9, adjust=False).mean()
    x["vol_avg"] = x.volume.rolling(20).mean()
    return x

def analyze(ex, pair):
    a = add_indicators(get_candles(ex, pair, "15m")).iloc[:-1]
    b = add_indicators(get_candles(ex, pair, "1h")).iloc[:-1]
    c = add_indicators(get_candles(ex, pair, "4h")).iloc[:-1]
    if min(len(a),len(b),len(c)) < 205:
        return {"Pair":pair,"Signal":"WAIT","RSI":None,"Reason":"Insufficient history"}
    x,h,m = a.iloc[-1],b.iloc[-1],c.iloc[-1]
    vol_ok = pd.notna(x.vol_avg) and x.volume >= x.vol_avg
    up = h.ema50 > h.ema200 and m.ema50 > m.ema200
    down = h.ema50 < h.ema200 and m.ema50 < m.ema200
    if up and 50 <= x.rsi <= 68 and x.macd > x.macd_signal and vol_ok:
        sig, reason = "SPOT LONG WATCH", "Trend, momentum and volume agree"
    elif down and 32 <= x.rsi <= 50 and x.macd < x.macd_signal and vol_ok:
        sig, reason = "FUTURES SHORT WATCH", "Downtrend, momentum and volume agree"
    else:
        sig, reason = "WAIT", "Conditions not aligned"
    return {"Pair":pair,"Signal":sig,"RSI":round(float(x.rsi),1),
            "Price":float(x.close),"Reason":reason}

with st.sidebar:
    st.metric("Reference balance", "$100")
    st.write("Spot reference: $70")
    st.write("Futures reference: $30")
    st.warning("Analysis only. No trades are placed.")

if st.button("Scan 10 Bybit pairs", type="primary"):
    ex = get_exchange()
    results, errors = [], []
    progress = st.progress(0)
    for i,pair in enumerate(PAIRS):
        try:
            results.append(analyze(ex,pair))
        except Exception as err:
            errors.append(f"{pair}: {err}")
        progress.progress((i+1)/len(PAIRS))
    if results:
        st.subheader("Market signals")
        st.dataframe(pd.DataFrame(results), use_container_width=True, hide_index=True)
    if errors:
        with st.expander("Data errors"):
            for err in errors:
                st.write(err)
else:
    st.info("Tap the button to retrieve public Bybit market data.")

st.caption("Uses completed 15m candles with 1h/4h EMA trend filters, RSI 14, MACD and relative volume. The fixed watchlist is a starter list, not a live top-10 market-cap ranking.")
st.warning("Signals are not financial advice or guaranteed predictions. This starter version does not simulate a complete portfolio, open positions, or execute real orders.")
