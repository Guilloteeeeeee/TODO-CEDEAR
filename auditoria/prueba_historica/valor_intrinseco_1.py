# ¿Comprar por debajo del valor intrínseco sirve? (pregunta de Guille, 25/12/2026)
# 1) valor «con el diario del lunes»: lo que la empresa ganó de verdad después, contra el precio que se pagó
# 2) valor calculado solo con lo que se sabía ese día (descuento de flujos simple y comparación con pares del mismo negocio)
import sys,math
S=sys.argv[1]; sys.argv=['x',S]
src=open(S+'/bt/bt.py').read(); pre=src.split("X=pd.DataFrame(rows)")[0]
# se guarda más información de cada caso
pre=pre.replace("w['ey']=u['ni']/cap;","w['cap']=cap; w['acc']=s; w['fin']=L[-1]; w['ni']=u['ni']; w['fcf']=u['fcf']; w['eq']=u['eq']; w['rev']=u['rev']; w['as_']=u['as_']; w['op']=u['op']; w['nd']=u['nd']; w['gp']=u['gp']; w['hni']=[(z['ni'],z['fcf'],z['op'],z['rev'],z['eq'],z['as_']) for z in H]; w['ey']=u['ni']/cap;")
exec(pre)
X=pd.DataFrame(rows)
# ganancia de los años que vinieron después (primera presentación)
FUT={}
for t,o in D.items():
    A=anual(o['ni']); FUT[t]={int(e[:4]):v for e,(v,f) in A.items()}
    F=anual(o['ocf']); C=anual(o['capex']); FUT[t+'|f']={int(e[:4]):F[e][0]-abs(C[e][0]) for e in F if e in C}
def fut(r,n):
    y=int(r.fin[:4]); return FUT[r.t].get(y+n)
for n in(3,5): X[f'ni{n}']=[fut(r,n) for r in X.itertuples()]
X.to_pickle(S+'/bt/x2.pkl'); print(len(X),X.t.nunique())
