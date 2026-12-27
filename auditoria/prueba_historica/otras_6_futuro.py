# Cuánto hay que acertar: la ganancia que tuvo 5 años después, con y sin error de pronóstico
# Uso (desde la carpeta de la app): python auditoria/prueba_historica/otras_6_futuro.py CARPETA   (CARPETA = donde se guardan los datos; ver LEEME.md)
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); RAIZ=os.path.abspath(os.getcwd()); os.chdir(sys.argv[1])
# ¿Cuánto hay que acertar? El valor «con el diario del lunes» (la ganancia que tuvo 5 años después) y qué pasa si el pronóstico tiene error
from otras_medidas import *
import json,datetime as dt
X=pd.read_pickle('x3.pkl'); D=json.load(open('sec2.json')); d=dt.date.fromisoformat
FUT={}
for t,o in D.items():
    out={}
    for vs in (o.get('ni') or {}).values():
        m={}
        for s,e,v,f in vs:
            if s and not 350<=(d(e)-d(s)).days<=380: continue
            if e not in m or f<m[e][1]: m[e]=(v,f)
        for e,z in m.items(): out.setdefault(int(e[:4]) if int(e[5:7])>1 else int(e[:4])-1,z[0])
    FUT[t]=out
def ej(e): return int(e[:4]) if int(e[5:7])>1 else int(e[:4])-1
X['ni5']=[FUT[r.t].get(ej(r.fin)+5) for r in X.itertuples()]; X['ni5']=X.ni5.astype(float)
X['V5']=X.ni5/X.cap
for nom,W in (('A = app',X[X.app]),('B = otras',X[~X.app])): print(nom,'diario del lunes',tercios(W,'V5',5))
# crecimiento que tuvo de verdad y qué lo anticipaba
X['crec']=np.where((X.ni5>0)&(X.E>0),np.log(X.ni5/X.E)/5,np.nan)
for nom,W in (('A',X[X.app]),('B',X[~X.app])):
    W=W[W.y<=2021]; print(nom,'correlación (rangos, por año) del crecimiento futuro de la ganancia con:',{c:round(np.mean([g[c].corr(g.crec,method='spearman') for y,g in W.dropna(subset=[c,'crec']).groupby('y')]),2) for c in ('cal','q_cr','q_roa','EP','F3','GPA','score','roic')})
# pronóstico con error: ganancia futura verdadera x exp(ruido); el ruido es el error típico del pronóstico a 5 años
rng=np.random.default_rng(7); W0=X[(X.ni5>0)&(X.y<=2021)].dropna(subset=['r5']).copy()
for err in (0,.2,.4,.6,.8,1.0):
    r=[]
    for k in range(40 if err else 1):
        W0['V']=W0.V5*np.exp(rng.normal(0,err,len(W0))); a=tercios(W0[W0.app],'V',5); b=tercios(W0[~W0.app],'V',5); r.append((a['arriba'],a['abajo'],b['arriba'],b['abajo'],W0.V.rank().corr(W0.V5.rank())))
    m=np.mean(r,axis=0); print(f'error típico del pronóstico ±{100*(np.exp(err)-1):.0f}%: A {m[0]:.1f} vs {m[1]:.1f} | B {m[2]:.1f} vs {m[3]:.1f}')
# error real de proyectar con la ganancia normal + el crecimiento de la fórmula F2/F3
W0['g']=(0.5*W0.q_cr+0.5*.05).clip(0,.15); Z=W0[(W0.E>0)&W0.g.notna()]; e=np.log(Z.ni5/(Z.E*(1+Z.g)**5)); print('error real de mi cuenta a 5 años: típico (desvío)',round(e.std(),2),'mediana',round(e.median(),2),'dentro de ±30 %:',round(100*(e.abs()<np.log(1.3)).mean()),'%; dentro del doble o la mitad:',round(100*(e.abs()<np.log(2)).mean()),'%')
X.to_pickle('x4.pkl')
