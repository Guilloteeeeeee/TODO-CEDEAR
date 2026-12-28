# Se corre desde la raíz: python auditoria/pronosticos/justo_8_pesos.py <carpeta de trabajo, con real/ (lo que baja real_1_bajar.py) y fv/ (salidas de justo_2_metodo.py)>
"""La prueba de justo_2 con el peso que tiene cada múltiplo en su sector (y el P/Book y el dividendo donde el sector los usa), y con distintas partes de la suba.
La de justo_2 le daba el mismo peso a los tres múltiplos: por eso la mitad de la suba parecía mejor que la app (62 contra 59). Con los pesos de cada sector empata."""
import sys,os
S=sys.argv[1]
src=open('auditoria/pronosticos/justo_2_metodo.py',encoding='utf-8').read(); src=src[:src.rindex("if __name__=='__main__'")]
exec(compile(src,'m','exec'))
from config.sectors import SECTOR_CONFIG
import json
def grupo_sic(s,r):
    s=int(s)
    if s in (3674,): return 'Semiconductores'
    if s in (7370,7371,7372,7373): 
        pe=r.cap/r.ni if r.ni and r.ni>0 else None; ok=sum(1 for z in r.H if z['ni'] and z['ni']>0)>=3
        return 'Software maduro' if pe and pe<40 and ok else 'Software de alto crecimiento'
    if s in (7374,7320,7389) : return 'Pagos y datos'
    if 3570<=s<=3579 or 3660<=s<=3679 or s in (5045,5065,3823,3825,3829,3812,3600): return 'Hardware y servicios TI'
    if 2833<=s<=2836 or 3841<=s<=3851 or s in (5047,5122,5912,3826) or 8000<=s<=8099: return 'Salud'
    if s in (1311,1381,1389,1221,2911,4922,4610,3533,1382): return 'Energía'
    if 4900<=s<=4949: return 'Utilities'
    if s in (4812,4813): return 'Telecomunicaciones'
    if 4830<=s<=4899 or s in (7311,7812,2711): return 'Comunicación'
    if s==5812: return 'Consumo Discrecional'
    if 5200<=s<=5990 and s!=5411: return 'Minoristas'
    if 2000<=s<=2111 or s in (2840,2842,2844,5411): return 'Consumo Básico'
    if 1000<=s<=1090 or s in (1400,2600,2800,2810,2820,2821,2851,2860,2870,3310,3312,3317,3411,3221,3290,2650,5051): return 'Materiales Básicos'
    if s in (3711,3714,2300,2320,2510,3021,3100,3630,3942,3944,3873,7011,7990,1531,3089,3420,7200,5500,5010,5013,3790,8200,3651,3840): return 'Consumo Discrecional'
    return 'Industrial'
divs={(r.t,r.app,r.fin):(abs(r['div']) if r['div']==r['div'] else 0) for _,r in Y.iterrows()}
RZ={}
def metodos(r,g,R=.09):
    if not (g==g and r.paso==r.paso) or not (r.eps and r.eps>0): return None
    h=r.H; u=h[-1]; t=r.t_ if r.t_==r.t_ else .22; g=max(min(g,2.0),-.95); dn=u['ni']*g; kk=(r.cap+u['nd'])/r.cap; kk=kk if .2<=kk<=5 else 1; o={}; RZ.clear()
    dv=abs(r['div']) if r['div']==r['div'] else 0; rec=abs(r.rec) if r.rec==r.rec else 0; dy=min(max(dv/r.cap,0),.12)
    for m,k,n in (('per','pe','ni'),('p_fcf','pf','fcf'),('ev_ebitda','ev','eb'),('p_b','pb','eq')):
        ad=lambda z:(z['nd'] if k=='ev' else 0); tope=100 if k in ('ev','pb') else 500
        x=[(z['cap']+ad(z))/z[n] for z in h if z[n] and z[n]>0 and 0<(z['cap']+ad(z))/z[n]<tope]
        if len(x)<3 or not u[n] or u[n]<=0: continue
        mm=(r.cap+ad(u))/u[n]; q=np.median(x)/mm
        if not (mm>0 and .1<q<10): continue
        f=1+g if k=='pe' else min(max(1+dn/(1-t)/u['eb'],.4),2.5) if k=='ev' else min(max(1+dn/u['fcf'],.4),2.5) if k=='pf' else min(max(1+(u['ni']*(1+g)-dv-rec)/u['eq'],.7),1.6)
        f=max(f,.05)
        nx=sig_h.get((r.t,r.app,r.fin))
        real=1+r.paso if k=='pe' else (r.eb1/r.eb_ if r.eb_ and r.eb_>0 and r.eb1==r.eb1 else np.nan) if k=='ev' else (r.fcf1/r.fcf_ if r.fcf_ and r.fcf_>0 and r.fcf1==r.fcf1 else np.nan) if k=='pf' else (nx['eq']/u['eq'] if nx and nx.get('eq') and nx['eq']>0 else np.nan)
        if not real==real: continue
        real=min(max(real,.02),4); z=kk if k=='ev' else 1; mu=lambda w:1+((1+z*(q*w-1)+dy)/(1+R)-1)/z
        e,v=mu(f),mu(real); usa=e if e<q else q+.5*(e-q); o[m]=(sig(q),sig(q*f),sig(e),sig(usa),sig(v)); RZ[m]=(q,q*f,e,v)
    # dividendo: rendimiento de hoy ÷ el habitual, no se adelanta
    y=[divs.get((r.t,r.app,z['fin']),0)/z['cap'] for z in h if z.get('cap')]; y=[a for a in y if a>0]
    if dy>0 and len(y)>=3: a=sig(dy/np.median(y)); o['dividend_yield']=(a,a,a,a,a); RZ['dividend_yield']=(dy/np.median(y),)*4
    return o
sig_h={}
for (t,a),z in Y.groupby(['t','app']):
    z=z.sort_values('y'); L=list(z.itertuples())
    for i in range(len(L)-1): sig_h[(t,a,L[i].fin)]=L[i+1].H[-1]
PA=(0,.25,.5,.75,1)
F=[]
for _,r in W[W.esp.notna()].iterrows():
    o=metodos(r,r.esp)
    if not o or sum(1 for m in ('per','p_fcf','ev_ebitda') if m in o)<2: continue
    g=r.sec if r.app and isinstance(r.sec,str) else grupo_sic(r.sic,r)
    z=dict(RZ)
    P=SECTOR_CONFIG[g]['metrics']; d=dict(t=r.t,app=r.app,y=r.y,g=r.esp,paso=r.paso,r1=r.r1,sec=g)
    for nom,ws in (('i',{m:1 for m in ('per','p_fcf','ev_ebitda') if m in o}),('p',{m:P[m] for m in P if m in o})):
        w=sum(ws.values())
        if w<=0: d=None; break
        d[nom+'h']=sum(ws[m]*o[m][0] for m in ws)/w; d[nom+'v']=sum(ws[m]*o[m][4] for m in ws)/w
        for p in PA:
            una=lambda m:z[m][2] if z[m][2]<z[m][0] else z[m][0]+p*(z[m][2]-z[m][0])
            d[f'{nom}{p}']=sum(ws[m]*sig(una(m)) for m in ws)/w      # baja entera, p de la suba
    if d: F.append(d)
Z=pd.DataFrame(F); print(len(Z))
def ac(z,c,n): return 100*(lado(z[c])==lado(z[n+'v'])).mean()
def ic(z,c,n,b=None,k=3000):
    rng=np.random.default_rng(5); v=lado(z[n+'v']); x=(lado(z[c])==v)*1.-(lado(z[b or n+'h'])==v)*1.; G=pd.DataFrame(dict(t=z.t.values,x=x)).groupby('t').x.agg(['sum','size']).values
    r=np.array([(lambda q:100*q[0]/q[1])(G[rng.integers(0,len(G),len(G))].sum(0)) for _ in range(k)]); return f"{r.mean():+.1f} ({np.percentile(r,2.5):+.1f} a {np.percentile(r,97.5):+.1f})"
for n,t in (('i','mismo peso'),('p','peso de cada sector')):
    print('\n',t,'| app hoy',round(ac(Z,n+'h',n),1))
    for p in PA: print(f"    la baja entera y {int(100*p):3} % de la suba: {ac(Z,f'{n}{p}',n):.1f}  contra hoy {ic(Z,f'{n}{p}',n)}   | al revés {100*(abs(lado(Z[f'{n}{p}'])-lado(Z[n+'v']))==2).mean():.1f} (hoy {100*(abs(lado(Z[n+'h'])-lado(Z[n+'v']))==2).mean():.1f})")
    print('    por año, hoy / solo la baja / mitad / toda',{int(y):[round(ac(z,c,n)) for c in (n+'h',n+'0',n+'0.5',n+'1')] for y,z in Z.groupby('y')})
gr=np.where(Z.g<-.05,0,np.where(Z.g<=.15,1,np.where(Z.g<=.40,2,3))); G=['esperaban que baje más de 5 %','−5 a +15','+15 a +40','más de +40']
for n,t in (('i','mismo peso'),('p','peso de cada sector')):
    print('\n',t)
    for k in range(4): z=Z[gr==k]; print(f"    {G[k]:32} n {len(z):3} hoy {ac(z,n+'h',n):.0f} | solo la baja {ac(z,n+'0',n):.0f} | 25 % {ac(z,n+'0.25',n):.0f} | mitad {ac(z,n+'0.5',n):.0f} | 75 % {ac(z,n+'0.75',n):.0f} | toda {ac(z,n+'1',n):.0f}   mitad contra hoy {ic(z,n+'0.5',n)}")
