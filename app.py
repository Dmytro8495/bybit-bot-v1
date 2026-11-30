import streamlit as st
import pandas as pd
import json
from urllib.request import urlopen, Request

st.set_page_config(page_title='Market Lab V3', layout='wide')
st.title('Market Lab V3 — история рынка')
st.caption('Учебная статистика. Без торговых сигналов и ордеров. Источник: CoinGecko.')
coins={'BTC':'bitcoin','ETH':'ethereum','SOL':'solana','XRP':'ripple','BNB':'binancecoin','DOGE':'dogecoin','TRX':'tron','ADA':'cardano','AVAX':'avalanche-2','LINK':'chainlink'}
coin=st.selectbox('Актив', list(coins))
days=st.selectbox('Исторический период, дней',[30,90,365],index=1)
@st.cache_data(ttl=3600)
def history(coin_id, days):
    url=f'https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart?vs_currency=usd&days={days}'
    with urlopen(Request(url,headers={'Accept':'application/json','User-Agent':'MarketLabEducation/3'}),timeout=20) as r:
        data=json.load(r)
    frames=[]
    for key,label in [('prices','Цена USD'),('total_volumes','Объём за 24 часа USD')]:
        df=pd.DataFrame(data[key],columns=['Дата',label])
        df['Дата']=pd.to_datetime(df['Дата'],unit='ms',utc=True)
        frames.append(df.set_index('Дата'))
    return pd.concat(frames,axis=1).sort_index().resample('D').last().dropna().iloc[:-1]
try:
    df=history(coins[coin],days)
    if len(df)<2: raise ValueError('Недостаточно данных')
except Exception:
    st.warning('Исторические данные временно недоступны. Возможно, источник ограничил запросы. Попробуйте позже.')
    st.stop()
st.caption('Последний завершённый день UTC: '+str(df.index[-1].date()))
p=df['Цена USD']
a,b,c=st.columns(3)
a.metric('Средняя цена за период',f'${p.mean():,.4f}')
b.metric('Изменение за период',f'{(p.iloc[-1]/p.iloc[0]-1)*100:.2f}%')
c.metric('Дневная волатильность',f'{p.pct_change().std()*100:.2f}%')
st.subheader('Исторические цены')
st.line_chart(p)
st.subheader('Исторический объём за 24 часа')
st.bar_chart(df['Объём за 24 часа USD'])
st.dataframe(df.tail(30),use_container_width=True)
st.caption('Дневная волатильность — стандартное отклонение дневных процентных изменений. Данные не являются прогнозом.')
