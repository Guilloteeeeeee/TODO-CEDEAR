import json,copy,sys,os; os.chdir('/home/claude/main_scr'); sys.path.insert(0,'.')
import pandas as pd, yfinance as yf, rescorar_cache as RC
from scoring.engine import score_dataframe
B=json.load(open('data/cache_datos.json'))['data']; C={r['ticker']:r for r in B}
L=json.load(open('data/limpieza_sa.json'))['datos']
med=lambda v:(lambda s:(s[len(s)//2]+s[(len(s)-1)//2])/2)(sorted(v))
def punt(m):      # m = {ticker: {campo: valor}}
    rows=copy.deepcopy(B)
    for r in rows: r.update(m.get(r['ticker'],{}))
    return {r['ticker']:r for r in RC._limpiar(score_dataframe(pd.DataFrame(rows)).replace({float('nan'):None}).to_dict(orient='records')) if r['ticker'] in m}
def px(t,f):
    h=yf.Ticker(t).history(start=str(pd.Timestamp(f)-pd.Timedelta(days=7))[:10],end=str(pd.Timestamp(f)+pd.Timedelta(days=1))[:10],auto_adjust=False)['Close']; return float(h.iloc[-1])
cap=lambda t,y:[v for k,v in L[t]['cap'].items() if k.startswith(y)][0]/1e9
jci=px('JCI','2024-07-22')*672e6/1e9; oxy=px('OXY','2025-10-01')*985e6/1e9; aeg=px('AGN.AS','2022-10-26')*2050e6/1e9
print('valor en bolsa el día anterior al anuncio: JCI',round(jci,1),'OXY',round(oxy,1),'AEG (EUR)',round(aeg,1))
p=dict(MMM=11.934/(11.934+94.02*.55336),JNJ=45.17/(45.17+164.53*2.4073),JCI=6.7/jci,OXY=9.7/oxy,AEG=4.9/aeg)
P={'JCI':{'2023':p['JCI'],'2024':p['JCI']},'OXY':{y:p['OXY'] for y in ('2023','2024','2025')},'AIG':{'2022':.777*.64756*20.06/cap('AIG','2022'),'2023':.522*.62255*21.66/cap('AIG','2023')},'MMM':{'2022':p['MMM']},'JNJ':{'2022':p['JNJ']},'AEG':{'2022':p['AEG']}}
# EV/EBITDA: {ticker: {año: (EBITDA que usa la app en miles de millones, valor de la empresa vendida (con su deuda neta), su depreciación si estaba sumada)}}
EV={'MMM':{'2022':(None,11.934+8.303-.996,.578)},'JCI':{'2023':(3.162,8.1,0),'2024':(3.232,8.1,0)},'JNJ':{'2022':(27.983,45.17+8.436-1.231,.641)}}
ev_mmm=cap('MMM','2022')+12.284+.048; EV['MMM']['2022']=(ev_mmm/15.393,)+EV['MMM']['2022'][1:]
def armar(k=1.0,solo_pe=False):
    m={}
    for t,v in P.items():
        a={y:q*(1-k*v.get(y,0)) for y,q in C[t]['historia_anual']['per'].items()}; m[t]={'per_mediana':round(med(list(a.values())),2)}; m[t]['_a']=a
        if t in EV and not solo_pe:
            e=dict(C[t]['historia_anual']['ev_ebitda'])
            for y,(eb,vv,da) in EV[t].items(): e[y]=(e[y]*eb-k*vv)/(eb-da)
            m[t]['ev_ebitda_mediana']=round(med(list(e.values())),2); m[t]['_e']=e
    return m
f=lambda m:{t:{c:v for c,v in x.items() if c[0]!='_'} for t,x in m.items()}
if __name__=='__main__':
    m=armar(); R=punt(f(m)); S=punt(f(armar(solo_pe=True)))
    print({t:{y:f'{x:.0%}' for y,x in v.items()} for t,v in P.items()})
    for t in P: 
        r=C[t]; print(t,'P/E',r['per_mediana'],'→',m[t]['per_mediana'],{y:round(z,1) for y,z in sorted(m[t]['_a'].items())},'| EV',r.get('ev_ebitda_mediana') if t in EV else '','→',m[t].get('ev_ebitda_mediana'),{y:round(z,1) for y,z in sorted(m[t].get('_e',{}).items())},'\n     app',r['score_total'],r['fair_value'],r['categoria'],'| solo P/E',S[t]['score_total'],'| los dos',R[t]['score_total'],R[t]['fair_value'],R[t]['categoria'])
    for k in (.75,1.25): x=punt(f(armar(k))); print('valor de lo vendido ×',k,{t:(x[t]['score_total'],x[t]['categoria']==R[t]['categoria']) for t in P})
