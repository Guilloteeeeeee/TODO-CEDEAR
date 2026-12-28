# Se corre desde la raíz: python auditoria/pronosticos/real_3_trimestres.py <carpeta de trabajo, con fv/MC.pkl (salida de justo_2_metodo.py)>. Tarda media hora y se puede cortar y seguir.
"""Lo que faltaba para medir bien a los analistas (27/12/2026, a partir de la pregunta de Guille: «y si no la miden igual, ¿no podemos extrapolarlo?»):
  - Stock Analysis publica el P/E adelantado de cada TRIMESTRE de los últimos 5 años (…/financials/ratios/?p=quarterly): qué esperaban en cada fecha.
  - Yahoo guarda la ganancia que informó cada empresa, trimestre por trimestre y EN LA CUENTA DE LOS ANALISTAS (query1, v1/finance/visualization, hasta mediados de 2025).
Deja real/trimestres_sa.json y real/trimestres_yahoo.pkl."""
import json,os,sys,time
sys.path.insert(0,os.getcwd()); S=os.path.abspath(sys.argv[1])
import pandas as pd
from data import stockanalysis as SA, limpieza as L
X=pd.read_pickle(S+'/fv/MC.pkl'); T=sorted(set(zip(X.t,X.app.astype(bool)))); F=S+'/real/trimestres_sa.json'
D=json.load(open(F)) if os.path.exists(F) else {}
for i,(t,app) in enumerate(T):
    if D.get(t,{}).get('Forward PE'): continue
    s=SA._simbolo(t) if app else t.lower().replace('-','.')
    try:
        h=SA._fetch_html(f'https://stockanalysis.com/stocks/{s}/financials/ratios/?p=quarterly',None); W=L._tablas(h) if h else {}; D[t]=W
    except Exception as e: D[t]={'error':str(e)[:100]}
    time.sleep(SA.REQUEST_DELAY)
    if i%20==0: json.dump(D,open(F,'w')); print(i,len(T),t,len(D[t].get('Forward PE',{})),flush=True)
json.dump(D,open(F,'w')); print('Stock Analysis:',sum('Forward PE' in v for v in D.values()),'de',len(T))

import warnings,pickle; warnings.filterwarnings('ignore')
import yfinance as yf
T=sorted(set(X.t)); F=S+'/real/trimestres_yahoo.pkl'
D=pickle.load(open(F,'rb')) if os.path.exists(F) else {}
for i,t in enumerate(T):
    d=D.setdefault(t,{})
    k=yf.Ticker(t)
    if 'eps' not in d:
        for z in range(3):
            try: d['eps']=k._get_earnings_dates_using_screener(limit=60)[['EPS Estimate','Reported EPS']]; break
            except Exception as e: err=f'{type(e).__name__} {str(e)[:80]}'; time.sleep(2+4*z)
        else: d['eps_error']=err
    if 'px' not in d:
        for z in range(3):
            try:
                h=k.history(start='2020-06-01',auto_adjust=False,actions=True); assert len(h)>100; d['px']=h['Close']; s=h['Stock Splits']; d['sp']=s[s!=0]; break
            except Exception as e: err=f'{type(e).__name__} {str(e)[:80]}'; time.sleep(2+4*z)
        else: d['px_error']=err
    time.sleep(.35)
    if i%25==0: pickle.dump(D,open(F,'wb')); print(i,len(T),t,len(d.get('eps',[])),len(d.get('px',[])),d.get('eps_error'),d.get('px_error'),flush=True)
pickle.dump(D,open(F,'wb')); print('listo',sum('eps' in v for v in D.values()),sum('px' in v for v in D.values()),'de',len(T))
