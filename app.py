import streamlit as st
import pandas as pd
import json
from urllib.request import urlopen, Request

st.set_page_config(page_title='Market Lab V7 Final', layout='wide')
theme=st.sidebar.radio('Оформление',['Светлое','Тёмное'])
if theme=='Тёмное':
    st.markdown("""<style>.stApp {background:#111827;color:#e5e7eb;} [data-testid=stMetricValue], [data-testid=stMetricLabel], h1,h2,h3, [data-testid=stWidgetLabel] p, [data-testid=stCaptionContainer] p {color:#e5e7eb !important;} .stButton button, .stDownloadButton button {background:#e5e7eb;color:#111827;} [data-testid=stSidebar] {background:#e5e7eb;} [data-testid=stSidebar] [data-testid=stWidgetLabel] p {color:#111827 !important;}</style>""",unsafe_allow_html=True)
section=st.sidebar.radio('Раздел',['История','Сравнение','Отчёт и календарь'])
st.title('Market Lab V7 Final — историческая аналитика')
st.caption('Источник: CoinGecko. Учебная статистика завершённых дней UTC. Без сигналов, прогнозов и ордеров.')
COINS={'BTC':'bitcoin','ETH':'ethereum','SOL':'solana','XRP':'ripple','BNB':'binancecoin','DOGE':'dogecoin','TRX':'tron','ADA':'cardano','AVAX':'avalanche-2','LINK':'chainlink'}
@st.cache_data(ttl=3600)
def history(cid):
    url=f'https://api.coingecko.com/api/v3/coins/{cid}/market_chart?vs_currency=usd&days=365'
    with urlopen(Request(url,headers={'Accept':'application/json','User-Agent':'MarketLabEducation/7'}),timeout=15) as r:
        data=json.load(r)
    frames=[]
    for key,label in [('prices','Цена USD'),('total_volumes','Объём 24ч USD')]:
        x=pd.DataFrame(data[key],columns=['Дата',label])
        x['Дата']=pd.to_datetime(x['Дата'],unit='ms',utc=True)
        frames.append(x.set_index('Дата').resample('D').last())
    df=pd.concat(frames,axis=1).sort_index()
    return df.loc[df.index < pd.Timestamp.now(tz='UTC').normalize()].dropna()

def indicators(df):
    x=df.copy(); p=x['Цена USD']
    for n in (20,50,200): x[f'EMA {n}']=p.ewm(span=n,adjust=False,min_periods=n).mean()
    d=p.diff(); g=d.clip(lower=0).ewm(alpha=1/14,adjust=False,min_periods=14).mean(); l=(-d.clip(upper=0)).ewm(alpha=1/14,adjust=False,min_periods=14).mean()
    x['RSI 14']=(100-100/(1+g/l.replace(0,float('nan')))).mask((l==0)&(g>0),100).mask((l==0)&(g==0),50)
    x['MACD']=p.ewm(span=12,adjust=False,min_periods=12).mean()-p.ewm(span=26,adjust=False,min_periods=26).mean()
    x['Линия MACD']=x['MACD'].ewm(span=9,adjust=False,min_periods=9).mean()
    return x

if st.button('Обновить данные'):
    history.clear()
    st.cache_data.clear()
coin=st.selectbox('Актив',list(COINS)); days=st.selectbox('Период, дней',[30,90,180,365],index=1)
try:
    full=history(COINS[coin]); df=indicators(full).tail(days)
    if len(df)<2: raise ValueError('Недостаточно данных')
except Exception:
    st.warning('Источник временно недоступен. Попробуйте позже.'); st.stop()
p=df['Цена USD']; st.caption(f'Данные: {df.index[0].date()} — {df.index[-1].date()} UTC. Наблюдений: {len(df)}')
import altair as alt
@st.cache_data(ttl=3600)
def candles(cid, period):
    url=f'https://api.coingecko.com/api/v3/coins/{cid}/ohlc?vs_currency=usd&days={period}'
    with urlopen(Request(url,headers={'Accept':'application/json','User-Agent':'MarketLabEducation/7'}),timeout=15) as r:
        data=json.load(r)
    x=pd.DataFrame(data,columns=['Дата','Open','High','Low','Close'])
    x['Дата']=pd.to_datetime(x['Дата'],unit='ms',utc=True)
    return x[x['Дата'] < pd.Timestamp.now(tz='UTC').normalize()]

if section=='История':
    a,b,c=st.columns(3); a.metric('Средняя цена',f'${p.mean():,.4f}'); b.metric('Изменение за период',f'{(p.iloc[-1]/p.iloc[0]-1)*100:.2f}%'); c.metric('Дневная волатильность',f'{p.pct_change().std()*100:.2f}%')
    a,b=st.columns(2); a.metric('Минимум дневных цен',f'${p.min():,.4f}'); b.metric('Максимум дневных цен',f'${p.max():,.4f}')
    st.subheader('Историческая просадка')
    drawdown=(p/p.cummax()-1)*100
    st.metric('Максимальная просадка за период',f'{drawdown.min():.2f}%')
    st.line_chart(drawdown.rename('Просадка %'))
    st.subheader('Исторические цены и EMA'); st.altair_chart(alt.Chart(df[['Цена USD','EMA 20','EMA 50','EMA 200']].reset_index().melt(id_vars='Дата',var_name='Ряд',value_name='USD')).mark_line().encode(x='Дата:T',y=alt.Y('USD:Q',scale=alt.Scale(zero=False)),color='Ряд:N',tooltip=['Дата:T','Ряд:N','USD:Q']).interactive(),use_container_width=True); st.caption('EMA рассчитаны по доступной годовой истории; начальные значения могут отсутствовать.')
    st.subheader('RSI 14'); st.altair_chart(alt.Chart(df.reset_index()).mark_line().encode(x='Дата:T',y=alt.Y('RSI 14:Q',scale=alt.Scale(domain=[0,100])),tooltip=['Дата:T','RSI 14:Q']).interactive(),use_container_width=True); st.subheader('MACD'); st.line_chart(df[['MACD','Линия MACD']]); st.subheader('Исторический объём за 24 часа'); st.bar_chart(df['Объём 24ч USD'])
    st.download_button('Скачать историю CSV',df.to_csv().encode('utf-8-sig'),f'{coin}_history.csv','text/csv')
    st.subheader('Исторические свечи OHLC')
    if st.checkbox('Загрузить свечной график'):
        import altair as alt
        try:
            x=candles(COINS[coin],days)
            if x.empty: raise ValueError()
            base=alt.Chart(x).encode(x='Дата:T',color=alt.condition('datum.Close >= datum.Open',alt.value('#16a34a'),alt.value('#dc2626')))
            chart=base.mark_rule().encode(y=alt.Y('Low:Q',scale=alt.Scale(zero=False)),y2='High:Q')+base.mark_bar(size=5).encode(y=alt.Y('Open:Q',scale=alt.Scale(zero=False)),y2='Close:Q',tooltip=['Дата:T','Open:Q','High:Q','Low:Q','Close:Q'])
            st.altair_chart(chart.interactive(),use_container_width=True)
            st.caption('Интервал свечей определяется источником CoinGecko и зависит от выбранного периода.')
        except Exception:
            st.warning('Свечи недоступны для этого периода или источник ограничил запросы.')

elif section=='Сравнение':
    st.subheader('Сравнение 10 активов'); st.caption('По запросу: до 10 загрузок. При ограничении API таблица может быть неполной. Сравнение нормировано к 100 на общей первой дате.')
    selected=st.multiselect('Активы для сравнения',list(COINS),default=['BTC','ETH','SOL'])
    if st.checkbox('Показать сравнительную таблицу и график'):
        series={}; failed=[]
        with st.spinner('Загрузка истории…'):
            for name in selected:
                cid=COINS[name]
                try:
                    s=history(cid)['Цена USD'].tail(days)
                    if len(s)<2: raise ValueError()
                    series[name]=s
                except Exception: failed.append(name)
        if failed: st.warning('Нет данных: '+', '.join(failed))
        if series:
            common=pd.concat(series,axis=1,join='inner').dropna()
            if len(common)>=2:
                table=pd.DataFrame({'Изменение %':(common.iloc[-1]/common.iloc[0]-1)*100,'Средняя цена USD':common.mean(),'Дневная волатильность %':common.pct_change().std()*100})
                st.caption(f'Общий период: {common.index[0].date()} — {common.index[-1].date()}')
                table['Максимальная просадка %']=(common/common.cummax()-1).min()*100
                st.dataframe(table.round(4)); st.altair_chart(alt.Chart((common/common.iloc[0]*100).rename_axis('Дата').reset_index().melt(id_vars='Дата',var_name='Актив',value_name='Индекс')).mark_line().encode(x='Дата:T',y=alt.Y('Индекс:Q',scale=alt.Scale(zero=False)),color='Актив:N',tooltip=['Дата:T','Актив:N','Индекс:Q']).interactive(),use_container_width=True)
                st.subheader('Корреляция дневных изменений')
                corr=common.pct_change().corr()
                st.dataframe(corr.round(2)); heat=corr.rename_axis('Актив 1').reset_index().melt(id_vars='Актив 1',var_name='Актив 2',value_name='Корреляция'); st.altair_chart(alt.Chart(heat).mark_rect().encode(x='Актив 1:N',y='Актив 2:N',color=alt.Color('Корреляция:Q',scale=alt.Scale(domain=[-1,1],scheme='redblue')),tooltip=['Актив 1:N','Актив 2:N','Корреляция:Q']),use_container_width=True)
                st.caption('Корреляция от −1 до +1 описывает совместное изменение исторических цен, не причинность.')
                st.bar_chart(table['Дневная волатильность %'])
                st.download_button('Скачать корреляцию CSV',corr.to_csv().encode('utf-8-sig'),'correlation.csv','text/csv')
                st.download_button('Скачать сравнение CSV',table.to_csv().encode('utf-8-sig'),'comparison.csv','text/csv')
            else: st.info('Недостаточно общих дат для сравнения.')

else:
    st.subheader('Календарь дневных изменений')
    calendar=p.pct_change().mul(100).rename('Изменение %').dropna().to_frame()
    calendar['Месяц']=calendar.index.strftime('%Y-%m')
    calendar['День']=calendar.index.day
    st.dataframe(calendar.pivot(index='Месяц',columns='День',values='Изменение %').round(2))
    report=f"Market Lab V7 Final — {coin}\nПериод: {p.index[0].date()} — {p.index[-1].date()} UTC\nСредняя цена USD: {p.mean():.4f}\nИзменение за период: {(p.iloc[-1]/p.iloc[0]-1)*100:.2f}%\nДневная волатильность: {p.pct_change().std()*100:.2f}%\nМаксимальная просадка: {(p/p.cummax()-1).min()*100:.2f}%\nИсточник: CoinGecko. Историческая статистика, не прогноз."
    st.text(report)
    st.download_button('Скачать отчёт TXT',report.encode('utf-8'),f'{coin}_report.txt')
    st.download_button('Скачать историю CSV',df.to_csv().encode('utf-8-sig'),f'{coin}_history.csv','text/csv')
st.caption('Волатильность — стандартное отклонение дневных изменений. Индикаторы описывают прошлые данные, а не будущую доходность.')
