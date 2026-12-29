"""Pruebas de más: deuda que falta, cortes, crecimiento parejo, pronóstico simple propio, rendimiento dentro de cada fecha."""
import sys;sys.path.insert(0,'/home/claude/revision_ciega6')
from base import *
import warnings;warnings.filterwarnings('ignore')
A0=lee('con_pronostico_de_analistas.csv'); W=mascara(A0); k=(W>0).sum(1)>=2; X=A0[k].reset_index(drop=True); W=W[k]; o=maneras(X,W); o['Z']=o['T']; RR=etiq(o['R'])
E={m:etiq(o[m],C15 if m=='Z' else C58) for m in 'KMSTZ'}; E['K15'],E['M15']=etiq(o['K'],C15),etiq(o['M'],C15); BW=pesos_boot(X,2000,'doble'); u=lambda m,R=RR:(round(100*(m==R).mean(),1),round(100*(m*R==-1).mean(),1))
print('A. de las CARAS: era cara / era barata',{m:(round(100*(RR[e==-1]==-1).mean(),1),round(100*(RR[e==-1]==1).mean(),1)) for m,e in E.items()})
print('\nB. barrido de cortes (descuento = sobreprecio): acierto/graves/% razonable/barata lo era')
for p in(0,.05,.08,.10,.15,.20,.25,.30):
    c=(sig(1/(1+p)),sig(1/(1-p))); print(f'  {100*p:.0f}%',' '.join(f"{m} {u(etiq(o[m],c))[0]}/{u(etiq(o[m],c))[1]}/{100*(etiq(o[m],c)==0).mean():.0f}/{100*(RR[etiq(o[m],c)==1]==1).mean():.0f}" for m in 'KMST'))
print('  Z si el 15 % se toma como razón 1,15 y 0,85:',u(etiq(o['T'],(sig(.85),sig(1.15)))))
g=X[G].values; f0,e0=X[FL].values,X[EB].values; mv=lambda d:puntaje(X,W,g+d,f0+d,e0+d/.79)
print('\nC. crecimiento parejo para todas:',{x:u(etiq(mv(g*x))) for x in(0,.03,.06,.1,.15)})
print('\nD. deuda neta: ¿falta la deuda en algún trimestre?')
for n,F in(('analistas',A0),('largo',lee('largo_2013_2025.csv'))):
    F=F.sort_values(['ticker','fecha']).reset_index(drop=True); d=F.deuda_neta/F.valor_en_bolsa; a,b=d.groupby(F.ticker).shift(1),d.groupby(F.ticker).shift(-1); mov=((d-a).abs()>.08)&((d-b).abs()>.08)&(np.sign(d-a)==np.sign(d-b))
    print(' ',n,'salta más de 8 % del valor en bolsa y vuelve al trimestre siguiente:',int(mov.sum()),'filas de',len(F),'| empresas',F[mov].ticker.nunique(),F[mov].ticker.value_counts().head(12).to_dict())
    mm=F.groupby('ticker').deuda_neta.agg(['min','max']); 
L=lee('largo_2013_2025.csv')
for t in('CVX','DE','NUE','HD','KO','TMUS'): z=L[(L.ticker==t)&(L.anio>=2021)]; print('  ',t,[(str(a)[:7],round(b/1e9,1)) for a,b in zip(z.fecha,z.deuda_neta)][:10])
import json as js; D=js.load(open('/home/claude/revision_ciega6/balances_sec_8_empresas.json'))
import datetime as dt
for t in D:
    fs={z[1] for vs in D[t]['ltd'].values() for z in vs}; z=L[L.ticker==t]; falta=[str(e.date()) for e in z.ultimo_trimestre if str(e.date()) not in fs]; print('   sin deuda de largo plazo en la SEC ese cierre (el armado la toma como cero):',t,len(falta),'de',len(z),'usa EV/EBITDA:',P[z.sector.iloc[0]]['ev'] if len(z) else None,falta[-6:])
print('\nE. pronóstico simple propio, entrenado hacia adelante solo con el CSV largo (para ver si S es demasiado bueno)')
FIN=set(open('/home/claude/revision_ciega6/revisor.py').read().split("FIN='")[1].split("'")[0].split())
Y=L[~L.ticker.isin(FIN)&L.mediana_pe.notna()].reset_index(drop=True); cap=Y.valor_en_bolsa.values; F=np.column_stack([np.ones(len(Y)),Y[G]/cap,1/Y.mediana_pe,Y.rend_12m_previo.clip(-.9,1.5),Y.rend_12m_previo.clip(-.9,1.5)*(Y[G]/cap).clip(-.1,.2),Y[FL].fillna(Y[G])/cap]); F=np.clip(F,-1,1.5); yy=((Y[G+'_siguiente']-Y[G])/cap).values; pr_=np.full(len(Y),np.nan)
for y in range(2015,2026):
    tr=(Y.fecha<=pd.Timestamp(y,3,1)-pd.DateOffset(months=16)).values&np.isfinite(yy); te=(Y.anio==y).values
    if tr.sum()<200: continue
    b=np.linalg.lstsq(F[tr],np.clip(yy[tr],-.08,.08),rcond=None)[0]
    for _ in range(30): r=np.clip(yy[tr],-.3,.3)-F[tr]@b; w=1/np.maximum(abs(r),1e-3); b=np.linalg.lstsq(F[tr]*w[:,None]**.5,np.clip(yy[tr],-.3,.3)*w**.5,rcond=None)[0]
    pr_[te]=F[te]@b
v=np.isfinite(pr_)&np.isfinite(yy); s_=((Y.pronostico_estadistico_ganancia-Y[G])/cap).values
print('  error absoluto, %% del valor en bolsa, mediana/promedio recortado: K %.2f/%.2f · S %.2f/%.2f · el mío %.2f/%.2f · n %d'%tuple(x for p in(np.zeros(len(Y)),s_,pr_) for x in(100*np.median(abs(p-yy)[v]),100*np.clip(abs(p-yy)[v],0,.3).mean())) .__add__('') if False else ('  error absoluto, % del valor en bolsa (mediana/promedio recortado): '+' · '.join(f'{n} {100*np.median(abs(p-yy)[v]):.2f}/{100*np.clip(abs(p-yy)[v],0,.3).mean():.2f}' for n,p in(('K',np.zeros(len(Y))),('S',s_),('el mío',pr_)))+f' · n {v.sum()}'))
YY=X.merge(Y.assign(mio=pr_*cap)[['ticker','fecha','mio']],on=['ticker','fecha'],how='left').mio.values; ok=np.isfinite(YY); em=etiq(mv(np.where(ok,YY,0))); print('  en la muestra de analistas: el mío',tuple(round(100*z,1) for z in((em[ok]==RR[ok]).mean(),(em[ok]*RR[ok]==-1).mean())),'S movido como M',tuple(round(100*z,1) for z in((etiq(mv(X.pronostico_estadistico_ganancia.values-g))[ok]==RR[ok]).mean(),(etiq(mv(X.pronostico_estadistico_ganancia.values-g))[ok]*RR[ok]==-1).mean())),'K',tuple(round(100*z,1) for z in((E['K'][ok]==RR[ok]).mean(),(E['K'][ok]*RR[ok]==-1).mean())),'n',ok.sum())
print('\nF. rendimiento contra el promedio de la misma fecha (1 año y 3 años), baratas menos caras y margen doble')
for col in('rend_1a','rend_3a'):
    r=X[col]; ex=(r-r.groupby(X.fecha).transform('mean')).values*100; v=np.isfinite(ex); ex=np.where(v,ex,0)
    for m,e in E.items():
        a=media(ex,den=v&(e==1))-media(ex,den=v&(e==-1)); q=np.nanpercentile(media(ex,BW,v&(e==1))-media(ex,BW,v&(e==-1)),[2.5,97.5]); print(f'  {col} {m:4} baratas {media(ex,den=v&(e==1)):+.1f} caras {media(ex,den=v&(e==-1)):+.1f} dif {a:+.1f} [{q[0]:.1f}; {q[1]:.1f}]')
print('\nG. empresas con más graves de T y de K:',pd.Series(E['T']*RR==-1).groupby(X.ticker).sum().sort_values(ascending=False).head(12).to_dict())
c=X.cambio_esperado_analistas; print('H. topes del cambio de analistas:',int((c>=2).sum()),'en +200 % ·',int((c<=-.95).sum()),'en −95 %; de los +200 %, la ganancia real subió más de 100 % en',int(((X[G+"_siguiente"]/X[G]-1)[c>=2]>1).sum()))
