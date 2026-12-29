"""28/12/2026. ¿Se puede anticipar la ganancia de los próximos 12 meses SIN analistas, y con eso acertar más la etiqueta? Cada pronóstico se entrena solo con lo que ya se sabía (16 meses antes o más).
Uso: python auditoria/prueba_historica/panel_2.py CARPETA_CICLO   (usa panel.pkl de panel_1.py; deja pron.pkl)
Maneras: app = lo de los últimos 12 meses (repetir la ganancia) · vuelta = vuelve hacia su margen habitual (Fama y French 2000) · precio = se mueve con lo que hizo la acción · lineal = todo junto, regresión de la mediana
         (Hou, van Dijk y Zhang 2012; Azevedo y otros 2020, sin analistas; con 4.000 casos sorteados por año, porque más tarda horas) · arboles = lo mismo con árboles (Cui y otros 2020) · los dos últimos incluyen la materia prima de hoy (Damodaran)"""
import sys,os; sys.dont_write_bytecode=True
sys.path[:0]=['auditoria/pronosticos','.']; C=os.path.abspath(sys.argv[1]); sys.argv=['x','/home/claude/datos_pruebas/trabajo']
import numpy as np,pandas as pd,warnings,datetime as dt; warnings.filterwarnings('ignore')
from justo_9_revisor import PESO
from sklearn.linear_model import QuantileRegressor
from sklearn.ensemble import HistGradientBoostingRegressor
X=pd.read_pickle(C+'/panel.pkl').sort_values(['t','f']).reset_index(drop=True)
# valor en bolsa con la unidad mal (acciones en miles, splits): afuera
X['lc']=np.log(X.cap); med=X.groupby('t').lc.transform(lambda s:s.rolling(7,center=True,min_periods=3).median()); malo=(abs(X.lc-med)>np.log(2.7))&(abs(X.m1.fillna(0))<.45); 
sh=X.cap/X.groupby('t').cap.transform('median'); print('afuera por valor en bolsa raro',int((malo|(X.cap<5e7)).sum()),'de',len(X)); X=X[~(malo|(X.cap<5e7))].reset_index(drop=True)
X=X[~X.g.isin(['Bancos','REITs','Seguros, brokers y gestoras'])].reset_index(drop=True)          # estas no se valoran con P/E, flujo libre y EBITDA
CIC={'Materiales Básicos','Energía','Semiconductores'}; X['cic']=X.g.isin(CIC); X['y']=X.f.map(lambda z:z.year); X['T']=pd.to_datetime(X.f)
A=X.act.clip(lower=1e7)
def hist(H,k): z=[h[k]/h['rev'] for h in H if h.get(k) is not None and h.get('rev') and h['rev']>0]; return np.mean(z) if len(z)>=3 else np.nan
Z=pd.DataFrame(index=X.index)
for k in('ni','fcf','eb'):
    Z[k]=X[k]/A; Z['n_'+k]=X.H.map(lambda H:hist(H,k))*X.rev/A-Z[k]; Z['d_'+k]=(X[k]-X[k+'_a'])/A; Z['q_'+k]=(X[k]-X[k+'_q'])/A
Z['rev']=X.rev/A; Z['cr']=(X.rev/X.rev_a-1).clip(-1,2); Z['crq']=(X.rev/X.rev_q-1).clip(-.5,.5); Z['gp']=X.gp/A; Z['val']=np.log(X.cap/A); Z['tam']=np.log(A); Z['m1']=X.m1.clip(-.5,.5); Z['m12']=X.m12.clip(-.9,2)
Z['bp']=X['eq']/A; Z['mp']=X.mpc.fillna(0).clip(-1,1); Z['mpni']=Z.mp*Z.rev; Z['m12rev']=Z.m12*Z.rev; Z['m1rev']=Z.m1*Z.rev
for g in sorted(X.g.unique()): Z['g_'+g]=(X.g==g)*1.
BASE=['ni','fcf','eb']
def cols(k,m):
    if m=='vuelta': return [k,'n_'+k]
    if m=='precio': return [k,'m12','m1','m12rev','m1rev']
    return [c for c in Z if c not in ('n_fcf','n_eb','n_ni','d_ni','d_fcf','d_eb','q_ni','q_fcf','q_eb')]+['n_ni','d_ni','q_ni']+(['n_'+k,'d_'+k,'q_'+k] if k!='ni' else [])
MAN=['vuelta','precio','lineal','arboles']; P={(m,k):np.full(len(X),np.nan) for m in MAN for k in BASE}
if __name__=='__main__':
    for y in range(2013,2026):
        T0=pd.Timestamp(y,3,1); tr0=(X['T']<=T0-pd.DateOffset(months=16)); te0=X.y==y
        for k in BASE:
            Y=((X[k+'1']-X[k])/A); o=X[k].notna()&Y.notna(); tr=(tr0&o).values; te=(te0&X[k].notna()).values
            lo,hi=np.nanpercentile(Y[tr],[1,99]); yy=Y[tr].clip(lo,hi)
            for m in MAN:
                c=cols(k,m); M=Z[c]; q1,q9=M[tr].quantile(.01),M[tr].quantile(.99); M=M.clip(q1,q9,axis=1)
                if m=='arboles': f=HistGradientBoostingRegressor(loss='absolute_error',max_iter=250,learning_rate=.04,max_leaf_nodes=16,min_samples_leaf=60,l2_regularization=5,random_state=0).fit(M[tr],yy); p=f.predict(M[te])
                else:
                    mu,sd=M[tr].median(),M[tr].std().replace(0,1); W=((M-mu)/sd).fillna(0); r=np.random.default_rng(y).permutation(int(tr.sum()))[:4000]; f=QuantileRegressor(quantile=.5,alpha=1e-4,solver='highs').fit(W[tr].iloc[r],yy.iloc[r]); p=f.predict(W[te])
                P[m,k][te]=X[k].values[te]+p*A.values[te]
        print(y,'entrenado con',int(tr0.sum()),flush=True)
    for (m,k),v in P.items(): X[f'p_{m}_{k}']=v
    X.drop(columns=['lc']).to_pickle(C+'/pron.pkl')
    d=X[(X.y>=2013)&X.ni1.notna()]; e=lambda c,d:(abs(d[c]-d.ni1)/d.cap)
    print('\nerror del pronóstico de la ganancia a 12 meses, % del valor en bolsa (mediana | promedio recortado)')
    for n,s in (('todas',d),('cíclicas',d[d.cic]),('resto',d[~d.cic]),('cíclicas 2015-16',d[d.cic&d['T'].between('2014-09-01','2015-12-31')]),('todas, 2019 (antes de la pandemia)',d[d['T'].between('2019-06-01','2020-03-01')]),('cíclicas 2019',d[d.cic&d['T'].between('2019-06-01','2020-03-01')])):
        b=e('ni',s); print(f'  {n:36} n {len(s):6}: app {100*b.median():.2f}|{100*b.clip(upper=.3).mean():.2f} · '+' · '.join(f"{m} {100*e(f'p_{m}_ni',s).median():.2f}|{100*e(f'p_{m}_ni',s).clip(upper=.3).mean():.2f}" for m in MAN))
