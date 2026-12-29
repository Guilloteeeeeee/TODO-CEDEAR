"""Revisor independiente. Usa base.py (puntaje y remuestreo) y sec8.py (balances). Salida: salida.txt"""
import sys;sys.path.insert(0,'/home/claude/revision_ciega6')
from base import *
from scipy.stats import spearmanr
sp=lambda a,b:spearmanr(a,b).statistic
B=2000; pr=print
def q(v,B0,d=1): lo,hi=np.nanpercentile(B0,[2.5,97.5]); return f'{v:.{d}f} [{lo:.{d}f}; {hi:.{d}f}]'
pr('=== 1. QUÉ MEDIRÍA (escrito antes de mirar): error del pronóstico; acierto y graves contra lo que vino, con los MISMOS cortes y a igual cantidad de baratas; qué era cada «barata»; medidas sin cortes (error en puntos, orden); verdad a 1 y a 3 años; rendimiento; sorteo y respuesta conocida ===')
A0=lee('con_pronostico_de_analistas.csv'); W=mascara(A0); k=(W>0).sum(1)>=2; X=A0[k].reset_index(drop=True); W=W[k]; o=maneras(X,W); o['Z']=o['T']
pr(f'analistas: {len(A0)} filas; con 2+ múltiplos y verdad {len(X)}, empresas {X.ticker.nunique()}, años {X.groupby("anio").size().to_dict()}')
MAN=['K','M','S','T','Z']; corte=lambda m:C15 if m=='Z' else C58
RR=etiq(o['R']); E={m:etiq(o[m],corte(m)) for m in MAN}
BW={md:pesos_boot(X,B,md) for md in('empresa','anio','doble')}
def met(e,R):
    b=e==1; c=e==-1; u=np.ones(len(e))
    return dict(acierta=(e==R,u),graves=(e*R==-1,u),bar_era=(R==1,b),bar_cara=(R==-1,b),car_era=(R==-1,c),car_barata=(R==1,c))
def tabla(E,R,BWs,tit,cols=('acierta','graves','bar_era','bar_cara')):
    pr('\n--',tit,'n',len(R))
    for m,e in E.items():
        z=met(e,R); pr(f'  {m:4} dice b/r/c {100*(e==1).mean():.1f}/{100*(e==0).mean():.1f}/{100*(e==-1).mean():.1f} | '+' | '.join(f'{c} {q(100*media(*[z[c][0]],den=z[c][1]),100*media(z[c][0],BWs,z[c][1]))}' for c in cols))
def pares(E,R,BWs,ps,cols=('acierta','graves','bar_era','bar_cara')):
    for a,b in ps:
        za,zb=met(E[a],R),met(E[b],R); pr(f'  {a}-{b}: '+' | '.join(f'{c} {q(100*(media(za[c][0],den=za[c][1])-media(zb[c][0],den=zb[c][1])),100*(media(za[c][0],BWs,za[c][1])-media(zb[c][0],BWs,zb[c][1])))}' for c in cols))
pr('\n=== 2 y 3. ACIERTO, GRAVES, QUÉ ERAN LAS BARATAS ===')
pr('verdad b/r/c',[round(100*(RR==z).mean(),1) for z in(1,0,-1)])
for md in BW: tabla(E,RR,BW[md],f'1 año, margen agrupado por {md}')
PS=[('M','K'),('S','K'),('T','K'),('Z','K'),('T','M'),('T','S'),('M','S'),('Z','T')]
for md in BW: pr('diferencias, margen por',md); pares(E,RR,BW[md],PS)
pr('\npor año (acierta / graves)')
for y,g in X.groupby('anio'): i=g.index; pr(' ',y,len(i),' '.join(f'{m} {100*(E[m][i]==RR[i]).mean():.1f}/{100*(E[m][i]*RR[i]==-1).mean():.1f}' for m in MAN))
pr('por año, de las baratas (era barata / era cara)')
for y,g in X.groupby('anio'): i=g.index; pr(' ',y,' '.join(f'{m} {100*(RR[i][E[m][i]==1]==1).mean():.0f}/{100*(RR[i][E[m][i]==1]==-1).mean():.0f}' for m in MAN))
pr('\n=== 8. ¿LA MEDIDA FAVORECE A ALGUNA? ===')
E15={m+'15':etiq(o[m],C15) for m in 'KMST'}; tabla(E15,RR,BW['doble'],'todas con el corte de 15 % (verdad con 58/42)'); pares(E15,RR,BW['doble'],[('T15','K15'),('T15','M15'),('T15','S15'),('M15','K15'),('S15','K15')])
R15=etiq(o['R'],C15); tabla({**E,**E15},R15,BW['doble'],'verdad también con 15 %')
nb,nc=(E['Z']==1).sum(),(E['Z']==-1).sum(); nT,cT=(E['T']==1).sum(),(E['T']==-1).sum()
def igual(p,b,c): r=pd.Series(p).rank(method='first').values; return np.where(r>len(p)-b,1,np.where(r<=c,-1,0))
for n0,b,c in(('como Z',nb,nc),('como T',nT,cT)):
    I={m:igual(o[m],b,c) for m in 'KMST'}; tabla(I,RR,BW['doble'],f'igual cantidad de baratas y caras {n0} ({b} y {c})',('acierta','graves','bar_era','bar_cara')); pares(I,RR,BW['doble'],[('M','K'),('S','K'),('T','K'),('T','M'),('T','S')])
pr('siempre «razonable»: acierta %.1f, graves 0,0; al azar con las proporciones de Z: acierta %.1f graves %.1f; con las de T: %.1f / %.1f'%((100*(RR==0).mean(),)+tuple(100*x for n in 'ZT' for x in (sum((E[n]==z).mean()*(RR==z).mean() for z in(1,0,-1)),(E[n]==1).mean()*(RR==-1).mean()+(E[n]==-1).mean()*(RR==1).mean()))))
def kap(e,R,p=2):
    O=np.array([[((e==i)&(R==j)).mean() for j in(-1,0,1)] for i in(-1,0,1)]); D=np.array([[abs(i-j)**p for j in range(3)] for i in range(3)]); return 1-(D*O).sum()/(D*np.outer(O.sum(1),O.sum(0))).sum()
pr('sin cortes: error medio en puntos | orden (Spearman) | kappa ponderado')
for m in MAN: d=abs(o[m]-o['R']); pr(f'  {m} {q(d.mean(),media(d,BW["doble"]))} | {sp(o[m],o["R"]):.3f} | {kap(E[m],RR):.3f}')
for a,b in(('M','K'),('S','K'),('T','M'),('T','S')): d=abs(o[a]-o['R'])-abs(o[b]-o['R']); pr(f'  error {a}-{b} {q(d.mean(),media(d,BW["doble"]),2)}')
pr('graves sobre lo que NO llama razonable:',{m:round(100*(E[m]*RR==-1).sum()/(E[m]!=0).sum(),1) for m in MAN},{m:round(100*(e*RR==-1).sum()/(e!=0).sum(),1) for m,e in E15.items()})
pr('\n=== 4. CÍCLICAS Y RESTO ===')
for n0,mk in(('cíclicas',X.ciclica.values),('resto',~X.ciclica.values)):
    i=np.where(mk)[0]; Y=X.iloc[i].reset_index(drop=True); bw=pesos_boot(Y,B,'doble'); Ei={m:E[m][i] for m in MAN}; Ei.update({m:E15[m][i] for m in('K15','M15','S15')}); tabla(Ei,RR[i],bw,f'{n0} ({Y.ticker.nunique()} empresas)'); pares(Ei,RR[i],bw,[('M','K'),('S','K'),('T','K'),('T','M'),('T','S'),('Z','M15')])
pr('\n=== 5. CAÍDAS QUE NADIE ESPERABA ===')
g=X[G].values; ga=X[G+'_siguiente'].values; c=X.cambio_esperado_analistas.values; s=X.pronostico_estadistico_ganancia.values/g-1; r=ga/g-1; t=(c+s)/2
for n0,mk in(('cayó 20 %+ y ni analistas ni estadística esperaban una baja de más de 5 %',(r<-.2)&(c>-.05)&(s>-.05)),('cayó 20 %+ (todas)',r<-.2),('cayó 20 %+ y algún pronóstico lo veía',(r<-.2)&~((c>-.05)&(s>-.05))),('quedó 20 %+ abajo del pronóstico de T',ga<g*(1+t)-.2*abs(g*(1+t))),('no cayó 20 %',r>=-.2)):
    i=np.where(mk)[0]; Y=X.iloc[i].reset_index(drop=True); bw=pesos_boot(Y,B,'doble'); tabla({**{m:E[m][i] for m in MAN},'K15':E15['K15'][i],'M15':E15['M15'][i]},RR[i],bw,n0+f' ({100*mk.mean():.1f} % de las filas)')
pr('  analistas esperan baja >5 %%: bajó %.0f%% de %d; esperan suba >5 %%: subió %.0f%% de %d; estadístico baja >5 %%: %.0f%% de %d; suba: %.0f%% de %d'%(100*(r[c<-.05]<0).mean(),(c<-.05).sum(),100*(r[c>.05]>0).mean(),(c>.05).sum(),100*(r[s<-.05]<0).mean(),(s<-.05).sum(),100*(r[s>.05]>0).mean(),(s>.05).sum()))
pr('\n=== VERDAD A TRES AÑOS ===')
def tres(X,W):
    m=X[[G+'_siguiente','ganancia_12m_a_2_anios','ganancia_12m_a_3_anios']].mean(axis=1,skipna=False).values; d=m-X[G].values
    return puntaje(X,W,m,X[FL].values+d,X[EB].values+d/.79),np.isfinite(m)
p3,ok3=tres(X,W); i=np.where(ok3)[0]; Y=X.iloc[i].reset_index(drop=True); R3=etiq(p3[i]); bw=pesos_boot(Y,B,'doble'); bE=pesos_boot(Y,B,'empresa')
pr('filas',len(i),Y.groupby('anio').size().to_dict(),'verdad b/r/c',[round(100*(R3==z).mean(),1) for z in(1,0,-1)])
E3={**{m:E[m][i] for m in MAN},**{m:e[i] for m,e in E15.items()}}
tabla(E3,R3,bw,'3 años (flujo y EBITDA movidos como en M)'); tabla({m:E3[m] for m in MAN},R3,bE,'3 años, margen solo por empresa'); pares(E3,R3,bw,[('M','K'),('S','K'),('T','K'),('T','M'),('T','S'),('Z','K15'),('Z','S15')])
tabla({m:E3[m] for m in MAN},RR[i],bw,'las mismas filas a 1 año')
pr('  la verdad a 1 año contra la verdad a 3: coinciden %.1f, opuestas %.1f'%(100*(RR[i]==R3).mean(),100*(RR[i]*R3==-1).mean()))
Wp=np.where(np.arange(3)==0,1.,0.)*(W>0); ip=np.where((Wp.sum(1)>0)&ok3)[0]; m3=X[[G+'_siguiente','ganancia_12m_a_2_anios','ganancia_12m_a_3_anios']].mean(axis=1).values
def solo(gn): return sig(np.clip(X.mediana_pe.values*gn/X.valor_en_bolsa.values,.05,10))
Pp={'K':solo(g),'M':solo(g*(1+c)),'S':solo(g*(1+s)),'T':solo(g*(1+t))}; Yp=X.iloc[ip].reset_index(drop=True); bp=pesos_boot(Yp,B,'doble')
tabla({**{m:etiq(v[ip]) for m,v in Pp.items()},'Z':etiq(Pp['T'][ip],C15)},etiq(solo(m3)[ip]),bp,'3 años, solo P/E'); tabla({**{m:etiq(v[ip]) for m,v in Pp.items()},'Z':etiq(Pp['T'][ip],C15)},etiq(solo(ga)[ip]),bp,'mismas filas, solo P/E a 1 año')
pr('\n=== 6. RENDIMIENTO ===')
def rend(X,E,col,sp5,BWd,tit):
    ex=(X[col]-X[sp5]).values*100; v=np.isfinite(ex); ex=np.where(v,ex,0.); pr('--',tit,'filas',v.sum(),'| todas, contra el S&P:',q(media(ex,den=v),media(ex,BWd,v)))
    for m,e in E.items():
        a=[media(ex,den=v&(e==z)) for z in(1,0,-1)]; d=media(ex,BWd,v&(e==1))-media(ex,BWd,v&(e==-1)); pr(f'  {m:4} baratas {a[0]:+.1f} razonables {a[1]:+.1f} caras {a[2]:+.1f} | baratas-caras {q(a[0]-a[2],d)} | baratas-todas {q(a[0]-media(ex,den=v),media(ex,BWd,v&(e==1))-media(ex,BWd,v))}')
Q5={}
for m in 'KMST':
    pc=X.assign(p=o[m]).groupby('fecha').p.rank(pct=True).values; Q5[m+'q']=np.where(pc>.8,1,np.where(pc<=.2,-1,0))
rend(X,{**E,**Q5,'VERD':RR},'rend_1a','sp500_1a',BW['doble'],'1 año (q = quintos dentro de cada fecha; VERD = sabiendo lo que ganó después)'); rend(X,{**E,**Q5,'VERD':RR},'rend_3a','sp500_3a',BW['doble'],'3 años, puntos acumulados')
pr('  baratas-caras a 1 año, por año de compra:',{int(y):{m:round(float((X.rend_1a[(X.anio==y)&(E[m]==1)].mean()-X.rend_1a[(X.anio==y)&(E[m]==-1)].mean())*100),1) for m in MAN} for y in sorted(X.anio.unique())})
pr('\n=== 7. CONTROLES ===')
rng=np.random.default_rng(7); f0,e0=X[FL].values,X[EB].values; mv=lambda d:puntaje(X,W,g+d,f0+d,e0+d/.79)
idx=[v for v in X.groupby('fecha').indices.values()]; res={n:[] for n in('M','S','T','Z')}
sf=(X.pronostico_estadistico_flujo.values-f0)/X.valor_en_bolsa.values; se=(X.pronostico_estadistico_ebitda.values-e0)/X.valor_en_bolsa.values
cap=X.valor_en_bolsa.values; dm,ds=g*c/cap,g*s/cap
for _ in range(200):
    pm=np.arange(len(X))
    for v in idx: pm[v]=rng.permutation(v)
    cs=c[pm]; ss=s[pm]; a=np.clip(ss,-3,3)
    L_={'M':etiq(mv(g*cs)),'S':etiq(mv(g*a)),'T':etiq(mv(g*(cs+a)/2)),'Z':etiq(mv(g*(cs+a)/2),C15)}
    for n,e in L_.items(): res[n].append((100*(e==RR).mean(),100*(e*RR==-1).mean(),100*(RR[e==1]==1).mean()))
pr('sorteo del cambio pronosticado entre empresas de la misma fecha, 200 vueltas (acierta, graves, barata lo era; promedio y máximo del acierto):')
for n,v in res.items(): v=np.array(v); pr(f'  {n}: {v.mean(0).round(1)} máx acierto {v[:,0].max():.1f} mín graves {v[:,1].min():.1f} · de verdad {100*(E[n]==RR).mean():.1f} / {100*(E[n]*RR==-1).mean():.1f}')
pr('  K15 (sin pronóstico, corte de Z): %.1f / %.1f'%(100*(E15['K15']==RR).mean(),100*(E15['K15']*RR==-1).mean()))
for fr in(1,.75,.5,.25): d=(ga-g)*fr; e=etiq(puntaje(X,W,g+d,f0+(X[FL+'_siguiente'].values-f0)*fr if fr<1 else X[FL+'_siguiente'].values,e0+(X[EB+'_siguiente'].values-e0)*fr if fr<1 else X[EB+'_siguiente'].values)) if False else None
def frac(fr): h=lambda a,b:np.where(np.isfinite(b),a+(b-a)*fr,a); return puntaje(X,W,h(g,ga),h(f0,X[FL+'_siguiente'].values),h(e0,X[EB+'_siguiente'].values))
pr('  con una parte de lo que pasó de verdad:',{fr:(round(100*(etiq(frac(fr))==RR).mean(),1),round(100*(etiq(frac(fr))*RR==-1).mean(),1)) for fr in(0,.25,.5,.75,1)})
e=etiq(mv(ga-g)); pr('  ganancia verdadera, y flujo y EBITDA movidos como en M: acierta %.1f graves %.1f'%(100*(e==RR).mean(),100*(e*RR==-1).mean()))
pr('\n=== 8b. LIMPIEZAS: qué cambia ===')
no=abs((ga-g)-.79*(X[EB+'_siguiente'].values-e0))/cap; d_=(X.fecha-X.ultimo_trimestre).dt.days.values
for n0,mk in(('sin los topes de +200 % / -60 % de los analistas',abs(c)<2),('sin ganancia movida por algo ajeno al EBITDA (>2 % del valor en bolsa)',~(no>.02)),('solo esas (extraordinarios)',no>.02),('sin balances de más de 120 días',d_<=120),('sin 2021',X.anio.values>2021),('los 3 múltiplos',(W>0).sum(1)==3)):
    pr(f'  {n0}: n {mk.sum()} · '+' '.join(f'{m} {100*(E[m][mk]==RR[mk]).mean():.1f}/{100*(E[m][mk]*RR[mk]==-1).mean():.1f}' for m in MAN))
una=X.sort_values('fecha').groupby(['ticker','anio']).head(1).index.values; pr('  una sola fila por empresa y año: n',len(una),' '.join(f'{m} {100*(E[m][una]==RR[una]).mean():.1f}/{100*(E[m][una]*RR[una]==-1).mean():.1f}' for m in MAN))
pr('\n=== LARGO 2013-2025, K y S ===')
L0=lee('largo_2013_2025.csv'); FIN='ACGL AFL AIZ ALL AMG AMP AMT AON BEN BFH BXP CBSH CCI CFR CINF CME COF CPT DHC DLR DOC EQIX ESS FITB FLG FNF FRT GL GNW HBAN HIG HST IRM IVT IVZ JEF KEY KIM L LAZ MKL MTB NDAQ NTRS PDM PGR PSA RF RGA RJF RYN SBAC SEIC SLG SPG STT TFC TROW UNM VNO VTR WRB WTW WY'.split()
wl=mascara(L0); kl=((wl>0).sum(1)>=2)&L0.pronostico_estadistico_ganancia.notna().values; LX=L0[kl].reset_index(drop=True); wl=wl[kl]
for n0,mk in(('todas',np.ones(len(LX),bool)),('sin bancos, aseguradoras, gestoras ni REIT mal rotulados «Industrial»',~LX.ticker.isin(FIN).values),('esos solos',LX.ticker.isin(FIN).values),('cíclicas',LX.ciclica.values),('resto sin financieras',~LX.ciclica.values&~LX.ticker.isin(FIN).values)):
    Y=LX[mk].reset_index(drop=True); w=wl[mk]; ol=maneras(Y,w,False); R=etiq(ol['R']); bw=pesos_boot(Y,1000,'doble'); El={'K':etiq(ol['K']),'S':etiq(ol['S']),'K15':etiq(ol['K'],C15),'S15':etiq(ol['S'],C15)}
    tabla(El,R,bw,f'{n0} ({Y.ticker.nunique()} empresas)'); pares(El,R,bw,[('S','K'),('S15','K15')])
    if n0.startswith('sin'):
        pr('  por año S-K acierto:',{int(y):round(100*((El['S'][g_.index]==R[g_.index]).mean()-(El['K'][g_.index]==R[g_.index]).mean()),1) for y,g_ in Y.groupby('anio')})
        pr('  por año S-K graves:',{int(y):round(100*((El['S'][g_.index]*R[g_.index]==-1).mean()-(El['K'][g_.index]*R[g_.index]==-1).mean()),1) for y,g_ in Y.groupby('anio')})
        p3l,okl=tres(Y,w); j=np.where(okl)[0]; Yj=Y.iloc[j].reset_index(drop=True); bj=pesos_boot(Yj,1000,'doble'); tabla({m:e[j] for m,e in El.items()},etiq(p3l[j]),bj,'verdad a 3 años'); pares({m:e[j] for m,e in El.items()},etiq(p3l[j]),bj,[('S','K'),('S15','K15')])
        rend(Y,{**El,'VERD':R},'rend_1a','sp500_1a',bw,'1 año'); rend(Y,{**El,'VERD':R},'rend_3a','sp500_3a',bw,'3 años')
        pr('  baratas-caras a 1 año, por año:',{int(y):{m:round(float((Y.rend_1a[(Y.anio==y)&(El[m]==1)].mean()-Y.rend_1a[(Y.anio==y)&(El[m]==-1)].mean())*100),1) for m in('K','S')} for y in sorted(Y.anio.unique())})
pr('\nempresas que siguen en el último año, de las 365 que había en marzo de 2013:',len(set(L0[L0.fecha=='2013-03-31'].ticker)&set(L0[L0.anio==2025].ticker)),'| filas sin rendimiento a 1 año',int(L0.rend_1a.isna().sum()),'| sin ganancia siguiente',int(L0[G+'_siguiente'].isna().sum()))
pr('\n=== 9. TRES CASOS A MANO ===')
import sec8,datetime as dt
for tk,f in(('CVX','2022-12-31'),('JNJ','2023-12-31'),('NUE','2022-09-30')):
    i=X.index[(X.ticker==tk)&(X.fecha==f)][0]; x=X.loc[i]; D=sec8.D[tk]; e=x.ultimo_trimestre.date(); ff=dt.date.fromisoformat(f); s1=min({dt.date.fromisoformat(z[1]) for vs in D['ni'].values() for z in vs if z[0]},key=lambda z:abs((z-e).days-365))
    hoy=sec8.primero(D['ni'],e,ff); sg=sec8.primero(D['ni'],s1,dt.date(2100,1,1)); of=lambda c,H,k:sec8.primero(D[k],c,H)[0]
    pr(f"\n{tk} al {f}; último trimestre {e}; valor en bolsa {x.valor_en_bolsa/1e9:.1f} mil M; mediana P/E {x.mediana_pe:.2f}, P/FCF {x.mediana_pf:.2f}, EV/EBITDA {x.mediana_ev:.2f}; múltiplos que entran {[n for n,w_ in zip(('P/E','P/FCF','EV/EBITDA'),W[i]) if w_>0]} pesos {W[i][W[i]>0]}")
    pr(f"  ganancia 12 m: SEC {hoy[0]/1e9:.3f} (presentado {hoy[1]}) CSV {x[G]/1e9:.3f} | flujo libre: SEC {(of(e,ff,'ocf')-abs(of(e,ff,'capex')))/1e9:.3f} CSV {x[FL]/1e9:.3f}")
    pr(f"  lo que vino ({s1}): SEC {sg[0]/1e9:.3f} (presentado {sg[1]}) CSV {x[G+'_siguiente']/1e9:.3f} | esperado: M {g[i]*(1+c[i])/1e9:.2f} S {g[i]*(1+s[i])/1e9:.2f} T {g[i]*(1+t[i])/1e9:.2f}")
    nom={1:'barata',0:'razonable',-1:'cara'}; pr('  '+' '.join(f'{m} {o[m][i]:.0f} {nom[E[m][i]]}' for m in MAN)+f' | verdad {o["R"][i]:.0f} {nom[RR[i]]}'+(f' | a 3 años {p3[i]:.0f}' if ok3[i] else ''))
