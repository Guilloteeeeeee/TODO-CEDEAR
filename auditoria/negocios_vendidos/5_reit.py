import json,copy,sys,os; os.chdir('/home/claude/main_scr'); sys.path.insert(0,'.')
import pandas as pd, rescorar_cache as RC, statistics as st
from scoring.engine import score_dataframe
B=json.load(open('data/cache_datos.json'))['data']; C={r['ticker']:r for r in B}
PX={'O':{2021:71.59,2022:63.43,2023:57.42,2024:53.41,2025:56.37},'PLD':{2021:168.36,2022:112.73,2023:133.30,2024:105.70,2025:127.66},'WELL':{2021:85.77,2022:65.55,2023:90.17,2024:126.03,2025:185.61}}
import yfinance as yf
for t in PX:
    h=yf.Ticker(t).history(start='2021-12-01',end='2026-01-05',auto_adjust=False)['Close']; h.index=[str(i)[:10] for i in h.index]; PX[t]={y:round(float(h[h.index<=f'{y}-12-31'].iloc[-1]),2) for y in PX[t]}
print(PX)
A={'O':{'p_ffo':({2021:2.99,2022:4.04,2023:4.07,2024:4.01,2025:4.25},4.30),'p_affo':({2021:3.59,2022:3.92,2023:4.00,2024:4.19,2025:4.28},4.43)},
   'PLD':{'p_ffo':({2022:6.01,2024:6.08,2025:5.94},6.81),'p_affo':({2022:5.00,2024:4.64,2025:4.53},5.37)},
   'WELL':{'p_ffo':({2021:2.86,2022:3.18,2023:3.40,2024:3.82,2025:2.68},3.56)}}
E_=copy.deepcopy(A); E_['O']['p_ffo']=({2021:3.39,2022:4.06,2023:4.09,2024:4.12,2025:4.27},4.33); E_['PLD']['p_ffo']=({2021:4.15,2022:5.16,2023:5.61,2024:5.56,2025:5.81},6.17); E_['WELL']['p_ffo']=({2021:3.21,2022:3.35,2023:3.64,2024:4.32,2025:5.29},6.19)
def punt(m):
    rows=copy.deepcopy(B)
    for r in rows: r.update(m.get(r['ticker'],{}))
    return {r['ticker']:r for r in RC._limpiar(score_dataframe(pd.DataFrame(rows)).replace({float('nan'):None}).to_dict(orient='records')) if r['ticker'] in m}
for n,T in (('A: solo el precio corregido, mismo FFO',A),('B: precio corregido y FFO que publica la empresa',E_)):
    m={}
    for t,v in T.items():
        m[t]={}; txt=[]
        for k,(h,ttm) in v.items():
            q={y:round(PX[t][y]/f,2) for y,f in h.items()}; hoy=round(C[t]['precio_actual']/ttm,2); m[t][k+'_actual'],m[t][k+'_mediana']=hoy,round(st.median(q.values()),2); txt.append(f'{k}: hoy {hoy} mediana {m[t][k+"_mediana"]} {q}')
        m[t]['_']=txt
    R=punt({t:{a:b for a,b in x.items() if a!='_'} for t,x in m.items()})
    print('\n',n)
    for t in T: r=C[t]; print(' ',t,'app',r['score_total'],r['fair_value'],r['categoria'],'→',R[t]['score_total'],R[t]['fair_value'],R[t]['categoria']); [print('      ',x) for x in m[t]['_']]
