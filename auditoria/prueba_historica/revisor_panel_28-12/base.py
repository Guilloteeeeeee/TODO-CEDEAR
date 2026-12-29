"""Piezas comunes del revisor: puntaje, etiquetas, pronósticos, remuestreo por empresa y por año."""
import json,numpy as np,pandas as pd
P=json.load(open('/home/claude/revision_ciega6/pesos_por_sector.json'))
def lee(n):
    X=pd.read_csv(f'/home/claude/revision_ciega6/{n}',parse_dates=['fecha','ultimo_trimestre']); X['anio']=X.fecha.dt.year; X['ciclica']=X.ciclica.astype(bool)
    return X
G,FL,EB='ganancia_12m','flujo_libre_12m','ebitda_12m'
sig=lambda r:100/(1+np.exp(-4*(r-1)))
def razones(X,g,f,e):
    c=X.valor_en_bolsa.values; ev=c+X.deuda_neta.values
    return np.column_stack([X.mediana_pe.values*g/c, X.mediana_pf.values*f/c, X.mediana_ev.values*e/ev])
def mascara(X,pide_verdad=True):
    """múltiplos que entran: calculables con los 12 meses publicados"""
    r=razones(X,X[G].values,X[FL].values,X[EB].values); ev=X.valor_en_bolsa.values+X.deuda_neta.values
    ok=(r>=.1)&(r<=10)&np.isfinite(r); ok[:,2]&=ev>0
    if pide_verdad: ok&=np.isfinite(np.column_stack([X[k+'_siguiente'].values for k in(G,FL,EB)]))
    w=np.array([[P[s]['pe'],P[s]['pf'],P[s]['ev']] for s in X.sector]); return np.where(ok,w,0.)
def puntaje(X,W,g,f,e):
    r=np.clip(razones(X,g,f,e),.05,10); s=sig(r); s=np.where(W>0,s,0.); return (s*W).sum(1)/W.sum(1)
def maneras(X,W,analistas=True):
    g,f,e=(X[k].values.astype(float) for k in(G,FL,EB)); o={}
    o['K']=puntaje(X,W,g,f,e)
    mv=lambda d:puntaje(X,W,g+d,f+d,e+d/.79)
    ps=X.pronostico_estadistico_ganancia.values
    o['S']=puntaje(X,W,ps,X.pronostico_estadistico_flujo.values,X.pronostico_estadistico_ebitda.values)
    if analistas:
        dm=g*X.cambio_esperado_analistas.values; o['M']=mv(dm); o['T']=mv((dm+ps-g)/2)
    o['R']=puntaje(X,W,*(X[k+'_siguiente'].values for k in(G,FL,EB)))
    return o
C58=(42.,58.); C15=(sig(1/1.15),sig(1/.85))
def etiq(p,c=C58): return np.where(p>=c[1],1,np.where(p<c[0],-1,0))
def pesos_boot(X,B=2000,modo='doble',sem=1,anio='anio'):
    """pesos de remuestreo: por empresa, por año o los dos a la vez (producto)"""
    r=np.random.default_rng(sem); n=len(X); W=np.ones((B,n))
    for col,va in(('ticker',modo in('empresa','doble')),(anio,modo in('anio','doble'))):
        if va:
            cod,u=pd.factorize(X[col]); m=len(u); W*=r.multinomial(m,np.ones(m)/m,size=B)[:,cod]
    return W
def media(z,W=None,den=None):
    z=np.asarray(z,float); den=np.ones(len(z)) if den is None else np.asarray(den,float)
    if W is None: return z@den/den.sum()
    return (W@(z*den))/(W@den)
