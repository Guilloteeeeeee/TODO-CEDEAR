"""28/12/2026. Las cíclicas: ¿acierta más el múltiplo de hoy con la ganancia de hoy (la app) o con una ganancia normalizada, como piden los libros?
Uso: python auditoria/prueba_historica/ciclicas_1.py CARPETA   (la misma de otras_1 a otras_3: usa x.pkl, compras del 30 de junio de 2012 a 2025, con lo que se sabía ese día)
Maneras (todas contra la mediana propia de hasta 5 ejercicios, con los pesos de cada sector):
  hoy      P/E, P/flujo libre y EV/EBITDA, como la app
  ventas   precio ÷ ventas y EV ÷ ventas. Es normalizar con el margen promedio: si el margen es el mismo todos los años, se cancela (CFA y Damodaran: promediar márgenes y aplicarlos a las ventas de hoy)
  libros   precio ÷ patrimonio. Es normalizar con el ROE promedio (la otra receta del CFA)
  normal   P/E de hoy con la ganancia normal (margen promedio × ventas de hoy) contra el P/E mediano informado
  mitad    mitad hoy, mitad ventas
  freno    como hoy, pero si el resultado operativo es 2 veces o más su promedio y sale «barata», queda en razonable"""
import sys,os; sys.dont_write_bytecode=True
sys.path[:0]=['auditoria/pronosticos','.']; C=os.path.abspath(sys.argv[1]); sys.argv=['x','/home/claude/datos_pruebas/trabajo']
import numpy as np,pandas as pd,warnings; warnings.filterwarnings('ignore')
from justo_9_revisor import GRUPO,por_sic,PESO
X=pd.read_pickle(C+'/x.pkl'); X=X.sort_values(['t','y']).reset_index(drop=True)
X['g']=[s if a and isinstance(s,str) else GRUPO.get(t) or por_sic(q) for t,a,s,q in zip(X.t,X.app,X.sec,X.sic)]
CIC={'Materiales Básicos','Energía','Semiconductores'}; AMPLIO={3711,3713,3714,3715,4512,4513,1531,3312,3531,3523,2421,2611,2621,4412}
X['cic']=X.g.isin(CIC); X['amp']=X.cic|X.sic.isin(AMPLIO)
sig=lambda r:100/(1+np.exp(-4*(r-1)))
def punt(r):
    H=r.H; o={}; w=PESO.get(r.g) or {'pe':.45,'pf':.25,'ev':.3}; w={k:w.get(k,0) for k in('pe','pf','ev')}
    if sum(w.values())==0: w={'pe':.45,'pf':.25,'ev':.3}
    def q(num,cap,tope=500,ev=False):
        add=lambda z,k:(z['nd'] if k else 0)
        h=[(z['cap']+add(z,ev))/z[num] for z in H if z.get(num) and z[num]>0 and 0<(z['cap']+add(z,ev))/z[num]<tope]
        n=getattr(r,num); a=(cap+(r.nd if ev else 0))/n if n and n>0 else None
        if len(h)<3 or not a or a<=0: return None
        x=float(np.median(h))/a; return x if .1<x<10 else None
    A={'pe':q('ni',r.cap),'pf':q('fcf',r.cap),'ev':q('eb',r.cap,100,True)}; W=sum(w[k] for k in A if A[k]); 
    if sum(1 for k in A if A[k])<2 or not W: return None
    o['hoy']=sum(w[k]*sig(A[k]) for k in A if A[k])/W
    ps,es,pb=q('rev',r.cap),q('rev',r.cap,100,True),q('eq',r.cap,200)
    if not ps or not es or not pb: return None
    o['ventas']=(w['pe']+w['pf'])*sig(ps)+w['ev']*sig(es); o['ventas']/=sum(w.values()); o['libros']=sig(pb)
    m=[z['ni']/z['rev'] for z in H if z.get('rev') and z['rev']>0 and z.get('ni') is not None]; mn=np.mean(m) if len(m)>=3 else None
    h=[z['cap']/z['ni'] for z in H if z['ni'] and z['ni']>0 and z['cap']/z['ni']<500]
    x=float(np.median(h))/(r.cap/(mn*r.rev)) if mn and mn>0 and r.rev and len(h)>=3 else None; o['normal']=sig(x) if x and .1<x<10 else (5. if mn is not None and mn<=0 else np.nan)
    o['mitad']=(o['hoy']+o['ventas'])/2
    op=[z['op'] for z in H if z.get('op') is not None]; k=r.op/np.mean(op) if r.op and len(op)>=3 and np.mean(op)>0 else (9. if r.op and r.op>0 and len(op)>=3 else np.nan); o['pico']=k
    o['freno']=min(o['hoy'],57.9) if k==k and k>=2 else o['hoy']
    return o
P=[punt(r) for r in X.itertuples()]; ok=[p is not None for p in P]; D=X[ok].reset_index(drop=True).join(pd.DataFrame([p for p in P if p]))
N={(t,y):n for t,y,n in zip(X.t,X.y,X.ni)}; fut=lambda t,y,a,b:[N[t,y+i] for i in range(a,b+1) if N.get((t,y+i)) is not None and N[t,y+i]==N[t,y+i]]
D['f3']=[np.mean(z) if len(z:=fut(t,y,1,3))==3 else np.nan for t,y in zip(D.t,D.y)]; D['camb']=D.f3/D.ni.where(D.ni>0)
MED={}                                                                                      # la verdad: el mismo P/E mediano, con lo que ganó de verdad en promedio en los 3 ejercicios siguientes
D['pem']=[np.median(h) if len(h:=[z['cap']/z['ni'] for z in H if z['ni'] and z['ni']>0 and z['cap']/z['ni']<500])>=3 else np.nan for H in D.H]
D['verdad']=[np.nan if not (f==f and p==p) else (sig(min(max(p/(c/f),.02),10)) if f>0 else 2.) for f,p,c in zip(D.f3,D.pem,D.cap)]
L=lambda s:np.where(np.asarray(s,float)>=58,2,np.where(np.asarray(s,float)>=42,1,0)); MAN=['hoy','ventas','libros','normal','mitad','freno']
def resumen(d,n):
    print(f'\n##### {n}: {len(d)} compras, {d.t.nunique()} empresas, {d.y.min()}-{d.y.max()}')
    v=d[d.verdad.notna()]; vv=L(v.verdad); print('  con los 3 años siguientes completos',len(v),'| de verdad baratas/razonables/caras',[int((vv==k).sum()) for k in(2,1,0)])
    for m in MAN:
        e=v[m].notna(); l=L(v[m][e]); w=vv[e.values]; yy=v.y[e].values; b=l==2; c=l==0; h=L(v.hoy[e])
        dif=[100*((l==w)[yy==y].mean()-(h==w)[yy==y].mean()) for y in sorted(set(yy)) if (yy==y).sum()>=15]
        t=np.std(dif,ddof=1)/len(dif)**.5*2.2 if len(dif)>2 else np.nan; cam=v.camb[e].values
        print(f"  {m:7} acierta {100*(l==w).mean():5.1f} | al revés {100*(abs(l-w)==2).mean():5.1f} | contra hoy por año {np.mean(dif):+5.1f} ± {t:4.1f} ({sum(x>0 for x in dif)}/{len(dif)}) | baratas {b.sum():4}: la ganancia cayó 30 % o más en {100*np.nanmean((cam[b]<.7)[~np.isnan(cam[b])]) if b.any() else np.nan:4.0f} % | caras {c.sum():4}: {100*np.nanmean((cam[c]<.7)[~np.isnan(cam[c])]) if c.any() else np.nan:4.0f} %")
def rinde(d,n,h='r3'):
    d=d[d[h].notna()].copy(); a=3 if h=='r3' else 5; d['x']=((1+d[h])**(1/a)-1)*100; d['x']-=d.groupby('y').x.transform('median'); print(f'  rendimiento por año a {a} años contra la compra típica del mismo grupo y año · {n}: {len(d)}')
    for m in MAN:
        e=d[d[m].notna()]; l=L(e[m]); z=[(e.x[(l==2)&(e.y==y)].mean()-e.x[(l==0)&(e.y==y)].mean()) for y in sorted(e.y.unique()) if ((l==2)&(e.y==y)).sum()>=4 and ((l==0)&(e.y==y)).sum()>=4]
        print(f"    {m:7} baratas {e.x[l==2].median():+5.1f} (n {(l==2).sum()}) · razonables {e.x[l==1].median():+5.1f} · caras {e.x[l==0].median():+5.1f} (n {(l==0).sum()}) | baratas − caras por año {np.mean(z):+5.1f} ± {np.std(z,ddof=1)/len(z)**.5*2.2:4.1f}, gana {sum(q>0 for q in z)}/{len(z)}")
if __name__=='__main__':
    D.to_pickle(C+'/ciclicas.pkl')
    for n,m in (('CÍCLICAS (materiales, energía, semiconductores)',D.cic),('CÍCLICAS EN SENTIDO AMPLIO (+ autos, aerolíneas, casas, acero, maquinaria)',D.amp),('EL RESTO',~D.amp)):
        resumen(D[m],n); rinde(D[m],n); rinde(D[m],n,'r5')
    d=D[D.cic&D.verdad.notna()]; p=d.pico>=2; b=L(d.hoy)==2
    print('\ncíclicas baratas (hoy) que ganan 2 veces o más su promedio:',int((p&b).sum()),'de',int(b.sum()),'| la ganancia cayó 30 % o más después:',round(100*(d.camb[p&b]<.7).mean()),'% contra',round(100*(d.camb[~p&b]<.7).mean()),'% en las otras baratas')
    for g in sorted(CIC): z=d[d.g==g]; print(g,len(z),{m:round(100*(L(z[m][z[m].notna()])==L(z.verdad[z[m].notna()])).mean(),1) for m in MAN})
