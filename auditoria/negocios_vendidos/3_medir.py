import numpy as np,pandas as pd,yfinance as yf,datetime as dt
X=pd.read_pickle('casos.pkl'); X=X[~(X.m.isin(['HLT'])|((X.m=='JCI')))].copy()
sp=yf.Ticker('SPY').history(start='2011-01-01',auto_adjust=False)['Close']; sp.index=[i.date() for i in sp.index]; px=lambda f:float(sp[[i<=f for i in sp.index]].iloc[-1])
D=dt.date.fromisoformat
X['w']=[px(D(d))/px(D(e)) for d,e in zip(X.d,X.e)]
X=X[X.s>=.05].copy(); 
met=dict(A=X.cap,Bd=X.cap-X.V,Bp=X.cap*(1-X.s),Bi=X.cap-X.V/X.w)
ok=(X.cont>0)&(X.tot>0)
C=X.cap*X.cont/X.tot
def res(n,e,m=None):
    e=e if m is None else e[m]; e=e[np.isfinite(e)]; print(f"  {n:34} n {len(e):3} se pasa, mediana {100*(np.exp(np.median(e))-1):+5.0f}% | error típico (mediana absoluta) {100*(np.exp(np.median(np.abs(e)))-1):4.0f}% | media abs {np.mean(np.abs(e)):.2f}")
    return e
def bloque(tit,T,sel):
    print(tit)
    for n,k in (('A sin tocar (hoy en la app)','A'),('B resta dólares del día de la separación','Bd'),('B resta la proporción','Bp'),('B dólares llevados con el mercado','Bi')):
        res(n,np.log(np.where(met[k]>0,met[k],np.nan)/T),sel)
    res('C con la ganancia de todo',np.log(np.where(ok,C,np.nan)/T),sel&ok)
    print('   … mismas empresas que C:'); 
    for n,k in (('A','A'),('B dólares','Bd'),('B proporción','Bp')): res(n,np.log(np.where(met[k]>0,met[k],np.nan)/T),sel&ok)
T2=X.Cd/X.w
for a in (0,1): bloque(f'\nRESPUESTA CONOCIDA 1: lo que el mercado pagó por lo que quedó, el día que quedó solo. Ejercicio {"último" if a==0 else "anteúltimo"} antes de separarse',T2,(X.atras==a))
# respuesta conocida 2: P/E puro de los dos cierres siguientes
p=[]
for q in X.post:
    v=[c/1e9/(n/1e9) for f,c,n in q if c and n>0 and 0<c/n<150]; p.append(np.median(v) if v else np.nan)
X['puro']=p; s=(X.cont>0)&(X.cap/X.cont<150)&(X.cap/X.cont>0)
bloque('\nRESPUESTA CONOCIDA 2: el P/E de los dos cierres siguientes, ya sola',X.puro*X.cont,s)
rng=np.random.default_rng(3); e0=[]
for _ in range(500):
    h=rng.permutation(X.m.unique()); mp=dict(zip(X.m.unique(),h)); sh=X.groupby('m').s.first(); z=np.array([sh[mp[m]] for m in X.m]); e0.append(np.mean(np.abs(np.log(X.cap*(1-z)/T2))))
print('\nPLACEBO: con la proporción de otra empresa, error medio',round(np.mean(e0),3),'entre',round(np.min(e0),3),'y',round(np.max(e0),3),'| con la propia',round(np.mean(np.abs(np.log(X.cap*(1-X.s)/T2))),3),'| sin tocar',round(np.mean(np.abs(np.log(X.cap/T2))),3))
print(X.m.nunique(),'empresas',len(X),'ejercicios; valor de lo separado: mediana',round(X.groupby(['m','h']).s.first().median(),2))
