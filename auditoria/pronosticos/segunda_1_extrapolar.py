"""¿Se puede llevar el pronóstico de ganancia y ventas a EBITDA, flujo libre y patrimonio? Con años pasados de 522 empresas de EE.UU. (SEC), suponiendo acertada la
ganancia. Uso: python auditoria/pronosticos/segunda_1_extrapolar.py CARPETA (la de auditoria/prueba_historica: sec2.json, listas.json y sic.json)."""
import json,sys,datetime as dt,numpy as np,pandas as pd,warnings; warnings.filterwarnings('ignore')
S=sys.argv[1]; D=json.load(open(S+'/sec2.json')); J=json.load(open(S+'/listas.json')); APP=set(J['app']); SIC=json.load(open(S+'/sic.json')); d=dt.date.fromisoformat
def anual(o):
    out={}
    for vs in (o or {}).values():
        m={}
        for s,e,v,f in vs:
            if s and not 350<=(d(e)-d(s)).days<=380: continue
            if e not in m or f<m[e][1]: m[e]=(v,f)
        for e,z in m.items(): out.setdefault(e,z[0])
    return out
R=[]
K=('ni','rev','op','da','ocf','capex','eq','div','rec','int','tax','pbt','as')
for t,o in D.items():
    A={k:anual(o.get(k)) for k in K}; F=sorted(A['ni']); sic=int((SIC.get(t) or {}).get('sic') or 0)
    H=[]
    for e in F:
        g=lambda k:A[k].get(e); r=dict(t=t,fin=e,app=t in APP,fina=6000<=sic<=6999,**{k:g(k) for k in K}); r['eb']=r['op']+r['da'] if None not in (r['op'],r['da']) else None; r['fcf']=r['ocf']-abs(r['capex']) if None not in (r['ocf'],r['capex']) else None
        H.append(r)
    for i in range(len(H)-1):
        a,b=H[i],H[i+1]
        if not 350<=(d(b['fin'])-d(a['fin'])).days<=380: continue
        z=dict(a); z.update({k+'1':b[k] for k in ('ni','rev','eb','fcf','eq','op')}); L=H[max(0,i-4):i+1]
        cc=[x['fcf']/x['ni'] for x in L if x['fcf'] is not None and x['ni'] and x['ni']>0]; mm=[x['fcf']/x['rev'] for x in L if x['fcf'] is not None and x['rev']]
        z['conv']=np.median(cc) if len(cc)>=3 else np.nan; z['mfcf']=np.median(mm) if len(mm)>=3 else np.nan
        R.append(z)
X=pd.DataFrame(R).rename(columns={'eq':'pat','eq1':'pat1'}); 
for c in X.columns:
    if c not in ('t','fin','app','fina'): X[c]=pd.to_numeric(X[c],errors='coerce')
X['tasa']=(X.tax/X.pbt).where((X.pbt>0)&(X.tax>=0)).clip(0,.35).fillna(.22); X['gv']=(X.rev1/X.rev).where((X.rev>0)&(X.rev1>0)); X['dni']=X.ni1-X.ni
print('años de empresa',len(X),'empresas',X.t.nunique())
def mide(nom,real,base,mods,Z):
    print(f'\n{nom}: {len(Z)} casos')
    c=np.log(real/base)
    for k,p in mods.items():
        ok=(real>0)&(base>0)&(p>0)&real.notna()&p.notna(); e=np.log(p/real)[ok].abs(); q=np.log(p/base)[ok]; r=c[ok]; m=(r.abs()>.05)&(q.abs()>.01)
        print(f'   {k:52} n {ok.sum():5} error típico {100*(np.exp(e.median())-1):5.1f}% | dentro de ±10 % {100*(e<.0953).mean():3.0f}% | acierta si sube o baja {100*(np.sign(q[m])==np.sign(r[m])).mean():3.0f}%')
N=X[~X.fina]
Z=N[(N.eb>0)&(N.eb1>0)&N.gv.notna()&N.dni.notna()]; da=Z.da; 
mide('EBITDA',Z.eb1,Z.eb,{'igual que el año anterior':Z.eb,'crece como las ventas':Z.eb*Z.gv,'suma el cambio de la ganancia (antes de impuestos)':Z.eb+Z.dni/(1-Z.tasa),'ganancia + depreciación que crece con las ventas':Z.op+Z.dni/(1-Z.tasa)+da*Z.gv,'promedio de ventas y ganancia':(Z.eb*Z.gv+Z.op+Z.dni/(1-Z.tasa)+da*Z.gv)/2,'mediana de los tres':pd.concat([Z.eb,Z.eb*Z.gv,Z.op+Z.dni/(1-Z.tasa)+da*Z.gv],axis=1).median(axis=1)},Z)
Z=N[(N.fcf>0)&(N.fcf1>0)&N.gv.notna()&N.dni.notna()]
mide('FLUJO LIBRE',Z.fcf1,Z.fcf,{'igual que el año anterior':Z.fcf,'crece como las ventas':Z.fcf*Z.gv,'suma el cambio de la ganancia':Z.fcf+Z.dni,'ganancia × lo que suele convertir en flujo (5 años)':Z.ni1*Z.conv,'ventas × su margen de flujo (5 años)':Z.rev1*Z.mfcf,'promedio de las tres últimas':(Z.fcf+Z.dni+Z.ni1*Z.conv+Z.rev1*Z.mfcf)/3,'promedio de cambio de ganancia y margen':(Z.fcf+Z.dni+Z.rev1*Z.mfcf)/2},Z)
Z=X[(X.pat>0)&(X.pat1>0)&X.ni1.notna()]; dv=Z['div'].abs().fillna(0); rc=Z.rec.abs().fillna(0)
mide('PATRIMONIO (todas)',Z.pat1,Z.pat,{'igual que el año anterior':Z.pat,'+ ganancia que viene':Z.pat+Z.ni1,'+ ganancia − dividendos':Z.pat+Z.ni1-dv,'+ ganancia − dividendos − recompras':Z.pat+Z.ni1-dv-rc},Z)
W=Z[Z.fina]; dv=W['div'].abs().fillna(0); rc=W.rec.abs().fillna(0)
mide('PATRIMONIO (bancos y financieras)',W.pat1,W.pat,{'igual que el año anterior':W.pat,'+ ganancia − dividendos':W.pat+W.ni1-dv,'+ ganancia − dividendos − recompras':W.pat+W.ni1-dv-rc},W)
