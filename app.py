import streamlit as st
import pandas as pd
import random

st.set_page_config(page_title='Market Lab V2', layout='wide')
st.title('Market Lab V2')
st.warning('Искусственные учебные данные. Не реальные котировки и не торговые рекомендации.')
assets = ['BTC','ETH','SOL','XRP','BNB','DOGE','TRX','ADA','AVAX','LINK']
periods = {'15 минут':'15min','1 час':'h','4 часа':'4h','1 день':'D'}
a = st.selectbox('Учебный актив', assets)
p = st.selectbox('Учебный период', list(periods), index=1)

def sample(asset, period):
    rng = random.Random(assets.index(asset)*100 + list(periods).index(period))
    rows = []
    c = 100.0
    for _ in range(260):
        o = c
        c = max(1, o*(1+rng.gauss(0,0.012)))
        rows.append((o,max(o,c)*(1+rng.random()*0.008),min(o,c)*(1-rng.random()*0.008),c,rng.randint(100,2000)))
    d = pd.DataFrame(rows,columns=['open','high','low','close','volume'])
    d['time'] = pd.date_range('2025-01-01',periods=len(d),freq=periods[period])
    for n in (50,200):
        d[f'EMA {n}'] = d.close.ewm(span=n,adjust=False).mean()
    delta = d.close.diff()
    g = delta.clip(lower=0).ewm(alpha=1/14,adjust=False,min_periods=14).mean()
    l = (-delta.clip(upper=0)).ewm(alpha=1/14,adjust=False,min_periods=14).mean()
    d['RSI'] = (100*g/(g+l)).mask((g+l)==0,50)
    d['MACD'] = d.close.ewm(span=12,adjust=False).mean()-d.close.ewm(span=26,adjust=False).mean()
    d['Signal'] = d.MACD.ewm(span=9,adjust=False).mean()
    return d

d = sample(a,p)
last = d.iloc[-1]
c1,c2,c3 = st.columns(3)
c1.metric('Учебная цена',f'{last.close:.2f} усл. ед.')
c2.metric('Изменение за период',f'{(last.close/d.close.iloc[-2]-1)*100:.2f}%')
c3.metric('RSI 14',f'{last.RSI:.1f}')
st.subheader('Японские свечи')
# Vega-Lite is supported directly by Streamlit, no extra dependency.
v = d.tail(60).copy()
v['direction'] = v.apply(lambda r: 'Рост' if r.close >= r.open else 'Снижение',axis=1)
color = {'field':'direction','type':'nominal','scale':{'domain':['Рост','Снижение'],'range':['#169873','#d65353']},'legend':None}
x = {'field':'time','type':'temporal','title':'Учебное время'}
st.vega_lite_chart(v, {'height':320,'layer':[{'mark':'rule','encoding':{'x':x,'y':{'field':'low','type':'quantitative','scale':{'zero':False},'title':'Условная цена'},'y2':{'field':'high'},'color':color}},{'mark':{'type':'bar','size':6},'encoding':{'x':x,'y':{'field':'open','type':'quantitative','scale':{'zero':False}},'y2':{'field':'close'},'color':color}}]},use_container_width=True)
st.subheader('Цена и EMA')
st.line_chart(d.set_index('time')[['close','EMA 50','EMA 200']])
st.subheader('RSI 14')
st.line_chart(d.set_index('time')['RSI'])
st.subheader('MACD и сигнальная линия индикатора')
st.line_chart(d.set_index('time')[['MACD','Signal']])
st.subheader('Учебные объёмы')
st.bar_chart(d.tail(60).set_index('time')['volume'])
st.subheader('Сравнение 10 учебных активов')
rows=[]
for asset in assets:
    s=sample(asset,p)
    rows.append({'Актив':asset,'Условная цена':round(s.close.iloc[-1],2),'Изменение, %':round((s.close.iloc[-1]/s.close.iloc[-2]-1)*100,2),'RSI':round(s.RSI.iloc[-1],1),'Волатильность, %':round(s.close.pct_change().std()*100,2)})
st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True)
st.caption('Все ряды сгенерированы программой. Названия активов служат только метками учебных примеров. Волатильность — стандартное отклонение изменений за один выбранный период.')
