# Se corre desde la raíz: python auditoria/pronosticos/engranajes/2_armar.py <carpeta de trabajo, con engranajes.json, aciertos.json (de justo_10_medida.py), hoy.json (de justo_12_hoy.py) y control_publicacion/sa.json en la raíz>
"""Junta engranajes + aciertos + pesos en el JSON que usa la página, y completa los años que la app no guarda (rendimiento total, P/FFO, P/AFFO y EV/Ventas) con la misma página de Stock Analysis."""
import json,sys,os,statistics as st,re
S=sys.argv[1]; sys.path.insert(0,'.')
from config.sectors import SECTOR_CONFIG
from control_antes_de_publicar import num
G=json.load(open(S+'/engranajes.json')); A=json.load(open(S+'/aciertos.json')); sa=json.load(open('control_publicacion/sa.json')); C={r['ticker']:r for r in json.load(open('data/cache_datos.json'))['data']}
FILA={'rend_total':'Total Shareholder Return','p_ffo':'Price/FFO Ratio','p_affo':'Price/AFFO Ratio','ev_ventas':'EV/Sales Ratio'}; mal=[]
E=[]
for t,d in G.items():
    ms=[]
    for x in d['metodos']:
        an=x['anios']
        if not an and x['m'] in FILA:
            q=sa[t]['rat'][FILA[x['m']]]; an={k[3:]:num(q[k]) for k in q if str(k).startswith('FY') and num(q[k]) is not None}
            if x['m']=='rend_total': an={k:round(v/100 if abs(v)>=0.3 or '%' in str(q['FY '+k]) and abs(v)>1e-9 and abs(v)>=.02 else v,4) for k,v in an.items()}
            med=st.median(sorted(an.values()))
            if abs(med/x['mediana']-1)>.02: mal.append((t,x['m'],med,x['mediana'],an))
        elif not x['ok'] and x['ref']=='propia': mal.append((t,x['m'],x['med_rehecha'],x['mediana']))
        y={k:x[k] for k in ('m','nom','peso','actual','mediana','score','ref','f','eb','parte','caja','pat','sale') if x.get(k) is not None}; y['anios']={str(k):an[k] for k in sorted(an,key=str)}; ms.append(y)
    e=d['est']; o={k:d[k] for k in ('t','nombre','grupo','px','fv','s','n','bajaron','dy','esc','porventas','g','gv','ffo','med','pe','eps_pe','gan','tx','lam','sin_div','un','ref','fx','rel','ventas_ev') if d.get(k) is not None}
    o['est']={k:e.get(k) for k in ('contable','ajustado','cierre','h90','proximo','ventas','moneda','desde')}; o['ganaria']=d['ganaria']; o['metodos']=ms; o['afuera']=[m for m,_ in d.get('afuera',[])]; E.append(o)
print('medianas que no cierran:',mal)
EJ={'KLAC':'KLA','LIN':'Linde','C':'Citi','MA':'Mastercard','BABA':'Alibaba','GOOGL':'Alphabet (Google)','VZ':'Verizon','CAT':'Caterpillar','MSFT':'Microsoft','SHOP':'Shopify','AAPL':'Apple','HAL':'Halliburton','O':'Realty Income','PFE':'Pfizer','TGT':'Target','TRV':'Travelers','NEE':'NextEra','NKE':'Nike','INTC':'Intel','GPRK':'GeoPark','RBLX':'Roblox'}
for o in E: o['corto']=EJ[o['t']]
H=json.load(open(S+'/hoy.json')); hoy=dict(n=len(H['empresas']),sin=len(H['sin']),estimado=sum(m=='valor estimado' for m in H['sin'].values()),lado={p:H['cambian'][p]['lado'] for p in ('0.0','0.1','0.25','0.5','0.75','1.0')},cuales=H['cambian']['1.0']['cuales'])
json.dump(dict(hoy=hoy,empresas=E,aciertos=A,pesos={k:v['metrics'] for k,v in SECTOR_CONFIG.items()}),open(S+'/datos.json','w'),ensure_ascii=False,separators=(',',':'))
print(os.path.getsize(S+'/datos.json'))
for o in E:
    for m in o['metodos']:
        if m['m'] in FILA: print(o['t'],m['nom'],m['actual'],m['mediana'],m['anios'])
