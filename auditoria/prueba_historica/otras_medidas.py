# Medidas y cuadros que comparten los scripts otras_4 a otras_7 (calidad con números, tercios, cartera pareja)
import pandas as pd,numpy as np,warnings; warnings.filterwarnings('ignore')
def cargar():
    X=pd.read_pickle('x.pkl').rename(columns={'eq':'pat','caja':'efectivo'}); X=X[~(X.cap>100*X.as_)].copy()
    X['fin_']=(X.sic.between(6000,6999))|X.sec.isin(['Bancos','Seguros, brokers y gestoras','REITs'])
    X['m']=np.where(X.app,'A','B')
    def cal(r):
        h=r.H; mo=[z['op']/z['rev'] for z in h if z['op'] is not None and z['rev']]; est=-np.std(mo) if len(mo)>=3 else np.nan
        rv=[z['rev'] for z in h if z['rev']]; cr=(rv[-1]/rv[0])**(1/(len(rv)-1))-1 if len(rv)>=3 and rv[0]>0 and rv[-1]>0 else np.nan
        return pd.Series(dict(q_roa=r.op/r.as_ if pd.notna(r.op) and r.as_ else np.nan,q_caja=(r.fcf/r.ni if pd.notna(r.fcf) and r.ni>0 else np.nan),q_est=est,q_deu=-(r.nd/r.op) if pd.notna(r.op) and r.op>0 else np.nan,q_cr=cr))
    Q=X.apply(cal,axis=1); X=pd.concat([X,Q],axis=1); assert X.columns.is_unique; K=['q_roa','q_caja','q_est','q_deu','q_cr']
    rk=lambda c:X.groupby(['m','y'])[c].rank(pct=True)
    X['cal']=pd.concat([rk(c) for c in K],axis=1).mean(axis=1,skipna=True); X.loc[X[K].notna().sum(axis=1)<3,'cal']=np.nan
    X['cq']=X.groupby(['m','y'])['cal'].rank(pct=True)
    for n in(1,3,5): X[f'x{n}']=(1+X[f'r{n}'])/(1+X[f'spy{n}'])-1
    return X
def an(v,n): return ((1+v)**(1/n)-1)*100
def linea(X,m,n,nom,base=None,ult=2021):
    """una fila: lo típico (mediana), la cartera pareja (promedio), años que gana contra comprar todas, % que pierde plata, % que le gana al S&P 500"""
    T=X if base is None else X[base]; T=T[(T.y<=ult)].dropna(subset=[f'r{n}']); W=T[m.reindex(T.index).fillna(False)]
    if not len(W): return None
    car=W.groupby('y')[f'r{n}'].mean(); tod=T.groupby('y')[f'r{n}'].mean().reindex(car.index); mw=W.groupby('y')[f'r{n}'].median(); mt=T.groupby('y')[f'r{n}'].median().reindex(car.index)
    return dict(grupo=nom,casos=len(W),por_anio=round(len(W)/len(car),1),tipica=round(an(W[f'r{n}'].median(),n),1),tipica_todas=round(an(T[f'r{n}'].median(),n),1),gana_tip=f'{int((mw>mt).sum())}/{len(car)}',
      cartera=round(an(car,n).mean(),1),cartera_todas=round(an(tod,n).mean(),1),gana_car=f'{int((car>tod).sum())}/{len(car)}',pierde=round(100*(W[f'r{n}']<0).mean()),pierde_t=round(100*(T[f'r{n}']<0).mean()),spy=round(100*(W[f'x{n}']>0).mean()),spy_t=round(100*(T[f'x{n}']>0).mean()))
def tabla(X,G,n,base=None,ult=2021):
    F=[linea(X,m,n,nom,base,ult) for nom,m in G]; print(pd.DataFrame([f for f in F if f]).to_string(index=False))
def tercios(X,c,n,ult=2021,k=3,minimo=30):
    W=X[X.y<=ult].dropna(subset=[c,f'r{n}']).copy(); W=W[W.groupby('y')[c].transform('size')>=minimo]; W['q']=W.groupby('y')[c].transform(lambda v:pd.qcut(v.rank(method='first'),k,labels=False))
    m=W.groupby(['y','q'])[f'r{n}'].median().unstack(); p=W.groupby(['y','q'])[f'r{n}'].mean().unstack()
    r=[g[c].corr(g[f'r{n}'],method='spearman') for y,g in W.groupby('y')]
    return dict(arriba=round(an(W[W.q==k-1][f'r{n}'].median(),n),1),medio=round(an(W[W.q==k//2][f'r{n}'].median(),n),1),abajo=round(an(W[W.q==0][f'r{n}'].median(),n),1),gana=f'{int((m[k-1]>m[0]).sum())}/{len(m)}',
      cart_arriba=round(an(p[k-1],n).mean(),1),cart_abajo=round(an(p[0],n).mean(),1),gana_cart=f'{int((p[k-1]>p[0]).sum())}/{len(p)}',corr=round(np.mean(r),3),corr_pos=f'{sum(x>0 for x in r)}/{len(r)}',casos=len(W))
