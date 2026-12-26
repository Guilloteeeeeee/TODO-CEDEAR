import json,sys,datetime as dt
import pandas as pd,numpy as np
S=sys.argv[1];V=json.load(open(S+'/dv/v4.json'));D=json.load(open(S+'/dv/sec.json')); d=dt.date.fromisoformat
def an(o):
    out={}
    for vs in (o or {}).values():
        m={}
        for s,e,v,f in vs:
            if s and 350<=(d(e)-d(s)).days<=380 and (e not in m or f<m[e][1]): m[e]=(v,f)
        for e,z in m.items(): out.setdefault(int(e[:4]) if e[5:7]>'02' else int(e[:4])-1,z[0])
    return out
B=json.load(open(S+'/bt/sec.json')); X=[]
for t,x in V.items():
    o=D.get(t); h=((x['v4'].get('historial') or {}).get('estados') or {})
    if not o or not h: continue
    dv,oc,cx,op,it,ni=[an(o.get(k)) for k in('div','ocf','capex','op','int','ni')]; b=B.get(t) or {}; da,ltd,ca=[an({k:[(s or (e[:4]+'-01-01' if False else None),e,v,f) for s,e,v,f in vs] for k,vs in (b.get(q) or {}).items()}) if q=='da' else {} for q in('da','ltd','cash')]
    for y in range(2015,2025):
        if y not in dv or not dv[y] or dv[y]<=0 or str(y+1) not in h: continue
        f=oc[y]-abs(cx[y]) if y in oc and y in cx else None
        X.append(dict(t=t,y=y,fcf=(999 if f<=0 else 100*dv[y]/f) if f is not None else None,cob=op[y]/abs(it[y]) if y in op and it.get(y) else None,eps=(999 if ni[y]<=0 else 100*dv[y]/ni[y]) if y in ni else None,corte=any(h.get(str(y+k))=='recorte' for k in(1,2)),previo=any(h.get(str(y-k))=='recorte' for k in(0,1,2,3)),suba=h.get(str(y))=='suba',caida=(ni[y]<.8*ni[y-1]) if y in ni and ni.get(y-1,0)>0 else None))
X=pd.DataFrame(X); print(len(X),X.t.nunique(),'recorte en los 2 años siguientes: %.1f%%'%(100*X.corte.mean()),'empresas que recortaron',X[X.corte].t.nunique())
for c,b in(('fcf',[-1,40,70,100,998,1000]),('eps',[-1,40,65,100,998,1000]),('cob',[-1e9,1.5,5,10,1e9])):
    g=X.dropna(subset=[c]).groupby(pd.cut(X[c],b),observed=True).corte; print('\n',c); print(pd.DataFrame({'casos':g.size(),'recortó %':(100*g.mean()).round(1)}).to_string())
for c in('previo','suba','caida'): print(c,(X.groupby(c).corte.agg(['size','mean'])).round(3).to_dict())
Z=X.dropna(subset=['fcf','cob','eps']); Z=Z.assign(p=(Z.fcf>70).astype(int)+(Z.cob<5).astype(int)+(Z.eps>65).astype(int)+(~Z.suba).astype(int)); g=Z.groupby('p').corte; print('\nseñales de peligro juntas'); print(pd.DataFrame({'casos':g.size(),'recortó %':(100*g.mean()).round(1)}).to_string())
print('sin 2020:',(100*X[~X.y.isin([2018,2019])].corte.mean()).round(1)); Q=Z[~Z.y.isin([2018,2019])].groupby('p').corte; print((100*Q.mean()).round(1).to_dict(),Q.size().to_dict())
