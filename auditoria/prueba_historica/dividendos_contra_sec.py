import json,sys,datetime as dt,collections
sys.path.insert(0,'.')
from control_antes_de_publicar import ttm_sec
S=sys.argv[1]; V=json.load(open(S+'/dv/v4.json'));D=json.load(open(S+'/dv/sec.json'));SSD=json.load(open('data/referencias/ssd_2026-11-21.json'))['scores']
R={r['ticker']:r for r in json.load(open('data/cache_datos.json'))['data']}; d=dt.date.fromisoformat
FP=json.load(open('data/financieras_propias.json')); FP=set((FP.get('datos') or FP))
A=collections.defaultdict(list)
def tt(o,k,fin=None):
    # prueba cada etiqueta por separado, la más nueva
    z=ttm_sec(o.get(k) or {}); return z
for t,x in V.items():
    o=D.get(t); v={z['clave']:z for z in x['v4'].get('variables') or []}
    if not o or (R[t].get('moneda_estados') or 'USD')!='USD' or not o.get('ocf'): continue
    dv,oc,cx,op,it=[tt(o,k) for k in('div','ocf','capex','op','int')]
    ok=lambda z:z and (dt.date(2026,12,22)-d(z[0])).days<200
    if ok(dv) and ok(oc) and ok(cx) and 'fcf_payout' in v and v['fcf_payout'].get('valor') is not None:
        f=oc[1]-cx[1]; A['fcf_payout'].append((t,v['fcf_payout']['valor'],100*dv[1]/f if f>0 else None,v['fcf_payout']['pts'],v['fcf_payout']['max']))
    if ok(op) and ok(it) and it[1] and 'cobertura' in v and v['cobertura'].get('valor') is not None and t not in FP: A['cobertura'].append((t,v['cobertura']['valor'],op[1]/abs(it[1]),v['cobertura']['pts'],v['cobertura']['max']))
    if o.get('rev') and 'ventas' in v and v['ventas'].get('valor') is not None:
        an=ttm_sec(o['rev']); 
        if an:
            e=sorted(an[2]); 
            if len(e)>=4 and an[2][e[-4]]>0: A['ventas'].append((t,v['ventas']['valor'],100*((an[2][e[-1]]/an[2][e[-4]])**(1/3)-1),v['ventas']['pts'],v['ventas']['max']))
for k,l in A.items():
    if k=='ventas': mal=[z for z in l if abs(z[1]-z[2])>3]
    else: mal=[z for z in l if z[2] is None or abs(z[1]/z[2]-1)>.15 and abs(z[1]-z[2])>(3 if k!='cobertura' else .5)]
    print('\n',k,'comparables',len(l),'coinciden',len(l)-len(mal)); 
    for z in sorted(mal,key=lambda z:-abs(z[1]-(z[2] or 0))): print('  ',z[0],round(z[1],1),'SEC',z[2] and round(z[2],1),f'{z[3]}/{z[4]}','score',V[z[0]]['v4']['score'])
# historial de recortes contra la SEC
print('\nRECORTES'); n=0
import bisect
SP=json.load(open('data/historico/splits.json'))
for t,x in V.items():
    o=D.get(t)
    if not o or not o.get('dps') or not x.get('historial'): continue
    m={}
    for vs in o['dps'].values():
        for s,e,v,f in vs:
            if s and 350<=(d(e)-d(s)).days<=380 and (e[:4] not in m or f>m[e[:4]][1]): m[e[:4]]=(v,f)   # última presentación (ya con splits)
    H=x['historial']; pag={y:(H['pagado'].get(y) or 0) for y in H['pagado']}
    ys=[y for y in sorted(m) if '2015'<=y<='2025' and y in pag]
    if len(ys)<4: continue
    n+=1; r=[]
    for a,b in zip(ys,ys[1:]):
        if int(b)-int(a)!=1 or not m[a][0]: continue
        q=m[b][0]/m[a][0]; p=pag[b]/pag[a] if pag[a] else None
        if (q<.95)!=(p is not None and p<.95): r.append((b,round(q,2),p and round(p,2)))
    if r: print('  ',t,r,'corte app',x['v4']['historial'].get('ultimo_corte') if x['v4'].get('historial') else None,'score',x['v4']['score'])
print('controladas',n)
from calibrar_dividendo import _cat_n,_cat_ssd_n
L=[(t,x['v4']['score'],SSD[t]) for t,x in V.items() if isinstance(SSD.get(t),(int,float)) and x['v4'].get('score') is not None]
g=[(abs(_cat_n(a)-_cat_ssd_n(b)),t,a,b) for t,a,b in L]
print('\nSSD',len(L),'misma',sum(z[0]==0 for z in g),'a una',sum(z[0]==1 for z in g),'dos o más',sum(z[0]>1 for z in g),'dif media',round(sum(a-b for t,a,b in L)/len(L),1)); print([z[1:] for z in sorted(g,reverse=True) if z[0]>1])
