# Se corre desde la raíz: python auditoria/pronosticos/justo_4_medicion.py <carpeta de trabajo, con real/ (lo que baja real_1_bajar.py) y fv/ (salidas)>
"""Con las mediciones corregidas: cuál deja a la empresa del mismo lado que su P/E adelantado verdadero (Stock Analysis) contra la historia de ese P/E adelantado."""
import json,sys,math,statistics as st,random
sys.path.insert(0,'.')
import calcular_adelantados as CA
from data import adelantado as AD, adr, limpieza as LI, paquetes_yahoo as PY
L=CA._leer; cache=L('cache_datos.json')['data']; est=L('estimaciones_analistas.json')['datos']; paq=PY.cargar()[0]; sa=L('limpieza_sa.json')['datos']; cif=L('cifras_empresa.json')['empresas']; ind=CA.lo_que_crece_su_industria(); mon=L('historico','monedas.json')
F=[]
for r in cache:
    t=r['ticker']
    if r.get('valor_especial') is True: continue
    x=sa.get(t) or {}; e=(paq.get(t) or {}).get('estados') or {}
    m=AD.Empresa(r,e,AD.ganancia_limpia(e,x,cif.get(t),t not in LI.NO_LIMPIAR),est.get(t),x.get('pea'),adr.relacion(t),lambda z:CA.usd_de(z,mon),ind.get(t,.85),AD.ffo_esperado(t),x)
    q=(r.get('detalle') or {}).get('per') or {}
    if m.n<3 or q.get('referencia')!='propia' or not q.get('actual') or not q.get('mediana'): continue
    v,d=m.verdadero(),m.tres_mediciones()
    if not v or len(d)<3: continue
    base=math.log(q['mediana']/q['actual']/(1+m.suele('per',m.o))); g=lambda z:base+math.log(1+max(min(z,2),-.95)); s=sorted(d.values()); f=m.ganancia(cruda=True)
    F.append((t,math.log(v[1]/v[0]),{'la historia sola':math.log(q['mediana']/q['actual']),**{k:g(z) for k,z in d.items()},'la del medio':g(s[1]),'promedio de las tres':g(sum(s)/3),'la que queda (del medio, con los controles)':g(f) if f is not None else None},d,f))
L1=lambda x:(lambda p:2 if p>=58 else 1 if p>=42 else 0)(100/(1+math.exp(-4*(math.exp(x)-1))))
def mide(F,n):
    Z=[(c[n],v) for _,v,c,*_ in F if c[n] is not None]; e=[abs(a-b) for a,b in Z]
    return f"{len(Z):4} mismo lado {100*sum(L1(a)==L1(b) for a,b in Z)/len(Z):.0f} | diferencia típica {100*(math.exp(st.median(e))-1):.1f}% | promedio {100*(math.exp(sum(e)/len(e))-1):.1f}% | más de 30 % {100*sum(z>.262 for z in e)/len(e):.0f}"
print('empresas',len(F)); [print(f"  {n:46}",mide(F,n)) for n in F[0][2]]
sin=[z for z in F if z[4] is None]; con=[z for z in F if z[4] is not None]; print('no coinciden (sin medición):',len(sin),[(z[0],{k:round(100*q) for k,q in z[3].items()}) for z in sin]); print('en esas, la del medio',mide(sin,'la del medio') if sin else '','| la historia sola',mide(sin,'la historia sola') if sin else ''); print('en las que quedan: '); [print(f"  {n:46}",mide(con,n)) for n in F[0][2]]
rng=random.Random(4); N=len(con); ok={n:[L1(c[n])==L1(v) for _,v,c,*_ in con] for n in con[0][2]}; er={n:[abs(c[n]-v) for _,v,c,*_ in con] for n in con[0][2]}; K='la que queda (del medio, con los controles)'
for n in ok:
    if n==K: continue
    d=[]; e=[]
    for _ in range(3000): i=[rng.randrange(N) for _ in range(N)]; d.append(100*sum(ok[K][j]-ok[n][j] for j in i)/N); e.append(100*(math.exp(st.median([er[K][j] for j in i]))-math.exp(st.median([er[n][j] for j in i]))))
    d.sort(); e.sort(); print(f"  la que queda contra {n:28} lado {sum(d)/3000:+.1f} ({d[75]:+.1f} a {d[-75]:+.1f}) | diferencia típica {sum(e)/3000:+.1f} ({e[75]:+.1f} a {e[-75]:+.1f})")
