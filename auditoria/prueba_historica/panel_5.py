"""28/12/2026. Los analistas justo antes de dos golpes, con lo que se había publicado ESE día por industria: el derrumbe del petróleo (2015) y la pandemia (2020), empresa por empresa.
Uso: python auditoria/prueba_historica/panel_5.py CARPETA_CICLO   (después de panel_4.py)
Fuentes: 2015, cambio esperado de la ganancia por sector el 1/10/2014 y el 1/1/2015 (Thomson Reuters, en B. Gilmartin, Investing.com, 20/1/2015).
         2020, FactSet Earnings Insight del 20/12/2019: S&P 500 +9,6; Energía +21,4 (refinación 47, servicios 26, integradas 19, transporte 13, perforación −66); Industriales +14,8 (aeroespacial y defensa 49, materiales
         para edificios 16, construcción 15, maquinaria −1); Materiales +13,4 (metales y minería 50, cemento y piedra 19, química 13, envases −2). Los otros ocho sectores: no se leen los números; van con el del índice.
La verdad: lo que ganó, el flujo libre y el EBITDA de verdad del año calendario siguiente."""
import sys,os; sys.dont_write_bytecode=True
sys.path[:0]=['auditoria/pronosticos','auditoria/prueba_historica','.']; C=os.path.abspath(sys.argv[1])
import numpy as np,pandas as pd,datetime as dt,io,contextlib
with contextlib.redirect_stdout(io.StringIO()): import panel_4 as P
from panel_3 import L,BASE
Z=P.P3.X.rename(columns={'g':'sector'}).copy(); PAN=pd.read_pickle(C+'/panel.pkl')
SAL={(t,e):(a,b,c) for t,e,a,b,c in zip(PAN.t,PAN.e,PAN.ni,PAN.fcf,PAN.eb)}
def anio(t,e):
    for d in range(0,36):
        for s in(1,-1):
            x=SAL.get((t,e+dt.timedelta(days=s*d)))
            if x: return x
S14={'Consumo Discrecional':18,'Minoristas':18,'Consumo Básico':9,'Energía':6.9,'Salud':11.6,'Industrial':11.5,'Materiales Básicos':19.1,'Semiconductores':12.5,'Hardware y servicios TI':12.5,'Software maduro':12.5,'Software de alto crecimiento':12.5,'SOFT':12.5,'Pagos y datos':12.5,'Comunicación':18,'Telecomunicaciones':6.5,'Utilities':2.8}
S15={'Consumo Discrecional':16.9,'Minoristas':16.9,'Consumo Básico':6.6,'Energía':-23.3,'Salud':10.5,'Industrial':9.7,'Materiales Básicos':14.7,'Semiconductores':11.3,'Hardware y servicios TI':11.3,'Software maduro':11.3,'Software de alto crecimiento':11.3,'SOFT':11.3,'Pagos y datos':11.3,'Comunicación':16.9,'Telecomunicaciones':4.9,'Utilities':2.5}
def g19(sec,sic,resto=9.6):
    if sic in(2911,): return 19.                  # integradas; las refinadoras puras, abajo
    if sic==1381: return -66.
    if sic in(1389,3533): return 26.
    if 4600<=sic<=4699 or 4922<=sic<=4924: return 13. if sec=='Energía' else resto
    if sec=='Energía': return 21.4
    if sic in(3720,3721,3724,3728,3760,3761,3812): return 49.
    if 1000<=sic<=1099 or 3310<=sic<=3399: return 50.
    if 1400<=sic<=1499 or 3240<=sic<=3299: return 19.
    if 2600<=sic<=2699 or sic in(3411,3221): return -2.
    if 2800<=sic<=2829 or 2850<=sic<=2899: return 13.
    if sec=='Materiales Básicos': return 13.4
    if 3510<=sic<=3569: return -1.
    if 1600<=sic<=1799: return 15.
    return 14.8 if sec=='Industrial' else resto
REF={'VLO','MPC','PSX','DINO','PBF','DK','HFC'}
def corre(n,f,e0,e1,G):
    d=Z[(Z.f==f)&(Z.ni>0)].reset_index(drop=True); v=[anio(t,e1) for t in d.t]; d['V']=[x is not None for x in v]; d=d[d.V].reset_index(drop=True); v=[x for x in v if x]
    d['esp']=np.array(G(d),float)/100; b=[anio(t,e0) for t in d.t]; V=pd.DataFrame(v,columns=list(BASE)); d['v']=P.nota(d,{k:V[k] for k in BASE}); gm=(d.p_arboles_ni/d.ni-1).clip(-.95,2)
    M=dict(app=d.s_app,analistas=P.nota(d,P.cambio(d,d.esp)),modelo=d.s_arboles,juntos=P.nota(d,P.cambio(d,(d.esp+gm)/2)),verdad=d.v); D=pd.DataFrame(M); ok=D.notna().all(axis=1); d,D=d[ok].reset_index(drop=True),D[ok].reset_index(drop=True); t=L(D.verdad)
    real=V.ni[ok.values].values/d.ni.values-1
    def pr(m,q):
        o=[]
        for k in('app','analistas','modelo','juntos'):
            l=L(D[k][m]); w=t[m]; o.append(f"{k} {100*(l==w).mean():.0f} (al revés {100*(abs(l-w)==2).mean():.0f}; llamó baratas {(l==2).sum()}, lo eran {100*(w[l==2]==2).mean() if (l==2).any() else 0:.0f} %)")
        print(f'   {q}, {m.sum()} empresas; esperaban {100*np.median(d.esp[m]):+.0f} %, pasó {100*np.median(real[m]):+.0f} % (mediana); el error típico: repetir {100*np.median(abs(V.ni[ok.values].values[m]-d.ni.values[m])/d.cap.values[m]):.1f} · analistas {100*np.median(abs(V.ni[ok.values].values[m]-(d.ni*(1+d.esp)).values[m])/d.cap.values[m]):.1f} · modelo {100*np.median(abs(V.ni[ok.values].values[m]-d.p_arboles_ni.values[m])/d.cap.values[m]):.1f} % del valor en bolsa\n      '+' · '.join(o))
    print(n); T=np.ones(len(d),bool); c=d.cic.values; pr(T,'todas'); pr(c,'cíclicas'); pr(~c,'el resto')
    a=(L(D.analistas)==t)*1.-(L(D.app)==t)*1.; rng=np.random.default_rng(2); print('      analistas − app, todas:',round(100*a.mean(),1),[round(x,1) for x in np.percentile([100*a[rng.integers(0,len(a),len(a))].mean() for _ in range(3000)],[2.5,97.5])]); return d,D
corre('A) 30/9/2014, antes del derrumbe del petróleo (año 2015)',dt.date(2014,9,30),dt.date(2014,12,31),dt.date(2015,12,31),lambda d:[S14.get(s,12.4) for s in d.sector])
corre('B) 31/12/2014, con el petróleo ya en caída (año 2015)',dt.date(2014,12,31),dt.date(2014,12,31),dt.date(2015,12,31),lambda d:[S15.get(s,8.1) for s in d.sector])
for r in(9.6,3.,13.): corre(f'C) 31/12/2019, antes de la pandemia (año 2020); los sectores sin número, con {r}',dt.date(2019,12,31),dt.date(2019,12,31),dt.date(2020,12,31),lambda d:[47. if t in REF else g19(s,q,r) for t,s,q in zip(d.t,d.sector,d.sic)])
# cuánto se pierde por no tener el pronóstico de cada empresa: 2021-2025 con el de cada una y con la mediana de su sector ese día
X=pd.read_pickle(C+'/con_analistas.pkl'); X=X[X.v1.notna()].reset_index(drop=True); s=P.nota(X,P.cambio(X,X.groupby(['f','sector']).g.transform('median'))); t=L(X.v1); print('\ncalibración 2021-2025: app',round(100*(L(X.s_app)==t).mean(),1),'| con el pronóstico de cada empresa',round(100*(L(X.s_analistas)==t).mean(),1),'| con la mediana de su sector',round(100*(L(s)==t).mean(),1))
