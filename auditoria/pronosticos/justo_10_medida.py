# Se corre desde la raíz: python auditoria/pronosticos/justo_10_medida.py <carpeta de trabajo, con real/ (real_1_bajar.py y real_3_trimestres.py) y fv/MC.pkl (justo_2_metodo.py)>
"""La prueba bien medida. Corrige dos errores de justo_1 a justo_9, que encontraron una pregunta de Guille y un segundo revisor:
  (1) comparaban lo que esperan los analistas con NUESTRA ganancia; casi la mitad de las veces ellos cuentan otra (sin el pago en acciones, sin amortizaciones) y la suba salía inflada. Acá se compara con la que
      ellos mismos dicen que ganó la empresa y se aplica ese cambio a la nuestra;
  (2) el P/E adelantado de Stock Analysis cuenta desde el último trimestre INFORMADO: al cierre del ejercicio incluye el trimestre que cierra ese día y deja afuera el último del año que viene (nueve meses de
      cambio y no doce). Para el ejercicio siguiente entero va el del trimestre que sigue al cierre, que ya se conocía el día de la compra.
Deja <carpeta>/aciertos.json, que es lo que muestra la página «Engranajes de la valuación»."""
import sys,os,pickle,json; sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.path.insert(1,os.getcwd())
import justo_9_revisor as J
from justo_9_revisor import *
S=os.path.abspath(sys.argv[1]); YH=pickle.load(open(S+'/real/trimestres_yahoo.pkl','rb')); SA=json.load(open(S+'/real/trimestres_sa.json'))
OKS=[1.5,2,3,4,5,6,7,8,10,15,20,25,50]; genuino=lambda v:any(abs(v/k-1)<.01 or abs(v*k-1)<.01 for k in OKS)
CORTE=dt.date(2023,3,1); A_MANO={'HON':[(dt.date(2026,6,29),.5)]}; YA={('NVDA',dt.date(2024,6,10)):dt.date(2024,5,1),('WMT',dt.date(2024,2,26)):dt.date(2024,2,1)}      # informes que ya venían en acciones nuevas
def eventos(t):
    s=(YH.get(t) or {}).get('sp'); s=[(i.date(),float(v)) for i,v in s.items()] if s is not None else []
    return [x for x in s if genuino(x[1])]+A_MANO.get(t,[]),[x for x in s if not genuino(x[1])]
def informes(t):
    e=(YH.get(t) or {}).get('eps'); o={}
    if e is None: return []
    sp=[x for x in eventos(t)[0] if x[0]>=CORTE]
    for i,r in e.iterrows():
        a=r['Reported EPS']
        if a!=a: continue
        f=i.tz_convert('America/New_York').date(); k=1.0
        for q,v in sp:
            if q>f and not (YA.get((t,q)) and f>=YA[(t,q)]): k*=v
        o[f]=a/k
    return sorted(o.items())
Q,PX,TR={},{},{}
def suma(t,fin):
    if t not in Q: Q[t]=informes(t)
    v=[]
    for i in range(4):
        q=fin-dt.timedelta(days=91*i+(1 if i>1 else 0)); w=[x for x in Q[t] if q+dt.timedelta(days=5)<x[0]<=q+dt.timedelta(days=97)]
        if not w: return None
        v.append(w[0][1])
    return sum(v)
def precio(t,f):
    """precio de ese día en acciones de hoy: sin el descuento que Yahoo hace por las escisiones"""
    if t not in PX: p=(YH.get(t) or {}).get('px'); PX[t]=None if p is None else pd.Series(p.values,index=[i.date() for i in p.index]).dropna()
    p=PX[t]; q=p[p.index<=f] if p is not None else []
    if not len(q) or (f-q.index[-1]).days>7: return None
    k=float(q.iloc[-1])
    for d,v in eventos(t)[1]:
        if d>f: k*=v
    for d,v in A_MANO.get(t,[]):
        if d>f: k/=v
    return k
def trimestres(t):
    if t in TR: return TR[t]
    v=SA.get(t) or {}; o=[]
    for c,x in (v.get('Period Ending') or {}).items():
        f=J.RH.fecha(x); p=J.RH.num((v.get('Forward PE') or {}).get(c)); z=precio(t,f) if f else None
        if f and p and p>0 and z and str(c)!='Current': o.append((f,z/p))
    TR[t]=sorted(o); return TR[t]
def en(t,f,tol=16):
    w=[x for x in trimestres(t) if abs((x[0]-f).days)<=tol]; return min(w,key=lambda x:abs((x[0]-f).days)) if w else (None,None)
def compras():
    """las compras de la prueba con lo que esperaban, en la cuenta de ellos y para el ejercicio siguiente entero (g1)"""
    B=J.RH.base(); K={(t,y):(dt.date.fromisoformat(f),e) for t,y,f,e in zip(B.t,B.y,B.fin,B.eps)}; X=J.base(); r=[]
    for z in X.itertuples():
        fin,eps=K[z.t,z.y]; s=suma(z.t,fin); f1,p1=en(z.t,fin+dt.timedelta(days=91)); bien=f1 is not None and f1<=dt.date(int(z.y),6,30)+dt.timedelta(days=5)      # ya se conocía el día de la compra
        r.append((fin,eps,s,p1/s-1 if s and s>0 and p1 and bien else np.nan))
    X['fin'],X['eps'],X['S0'],X['g1']=zip(*r); return X
if __name__=='__main__':
    J.PESO.update({g:{k:w for k,w in v.items() if k!='peg'} for g,v in J.PESO.items()}); P=J.PESO; X=compras(); X=X[X.g1.notna()].reset_index(drop=True); FR=tuple(round(.05*i,2) for i in range(21))
    Z=np.array([J.nota(q,P[q.sec],fr=FR) for q in X.assign(esp=X.g1).itertuples()]); D=X.copy(); NC=[f'x{int(round(100*f))}' for f in FR]; D[['sh','tal']+NC+['sv','sva']]=Z
    v,h,va=L(D.sv),L(D.sh),L(D.sva); g=D.g1.values; gr=np.where(g<-.05,0,np.where(g<=.15,1,np.where(g<=.40,2,3))); C=dict(app='sh',x0='x0',x25='x25',x50='x50',x75='x75',x100='x100')
    def cuenta(m): z=D[m]; return dict(n=int(m.sum()),emp=int(z.t.nunique()),**{k:int((L(z[c])==v[m]).sum()) for k,c in C.items()},v=[int((v[m]==j).sum()) for j in (2,1,0)],esp=int(round(100*np.median(g[m]))),paso=int(round(100*z.paso.median())),r1=int(round(100*(1+z.r1.mean()))))
    T=np.ones(len(D),bool); sube=(h==0)&(g>.15); o=dict(total=cuenta(T),casillas={f'{a}{k}':cuenta((h==a)&(gr==k)) for a in range(3) for k in range(4)},esp={str(k):cuenta(gr==k) for k in range(4)},lado={str(a):cuenta(h==a) for a in range(3)},sector={s:cuenta((D.sec==s).values) for s in sorted(D.sec.unique())},tal=dict(tal=int((L(D.tal)==va).sum()),app=int((h==va).sum())))
    dif=lambda c,m=T,b='sh':[round(float(x),1) for x in marg(D[m],((L(D[c])==v)*1.-(L(D[b])==v)*1.)[m])]
    o['marg']={c:dif(c) for c in ('x0','x25','x50','x75','x100')}; o['marg_baja']={c:dif(c,gr==0) for c in ('x25','x100')}; o['toda_contra']={c:dif('x100',T,c) for c in ('x0','x25','x50','x75')}; o['caras_suben']=cuenta(sube)
    o['rescate']={c:[int(((h==0)&(L(D[c])>0)).sum()),int(((h==0)&(L(D[c])>0)&(v>0)).sum())] for c in ('x25','x50','x75','x100')}
    o['cambia']={c:[int((L(D[c])!=h).sum()),int(((L(D[c])!=h)&(L(D[c])==v)).sum()),int(((L(D[c])!=h)&(h==v)).sum())] for c in ('x0','x25','x50','x75','x100')}
    o['error']={c:round(float(np.abs(D[c]-D.sv).mean()),2) for c in C.values()}; o['siempre_cara']=round(100*float((v==0).mean()),1)
    q=np.quantile(D.sh[sube],[1/3,2/3]); s=D.sh.values; o['tercios']=[round(100*float((v[m]>0).mean())) for m in (sube&(s<q[0]),sube&(s>=q[0])&(s<q[1]),sube&(s>=q[1]))]; o['cortes']=[round(float(x),1) for x in q]
    o['curva']=[[int(c[1:]),round(100*float((L(D[c])==v).mean()),1)] for c in NC]; o['por_anio']={str(int(y)):cuenta((D.y==y).values) for y in sorted(D.y.unique())}
    # cuando la suba entera cambia la etiqueta: [veces, acertó la suya, acertó la app, ninguna] y qué era de verdad (baratas, razonables, caras)
    t=L(D.x100); o['mudanzas']={f'{a}{b}':dict(n=int(m.sum()),suya=int((m&(v==b)).sum()),app=int((m&(v==a)).sum()),v=[int((m&(v==j)).sum()) for j in (2,1,0)]) for a in range(3) for b in range(3) if a!=b for m in [(h==a)&(t==b)]}
    # cuánto erraron los analistas, con la cuenta de ellos: semiconductores y el resto
    s1=np.array([x if (x:=suma(q.t,q.fin+dt.timedelta(days=364))) is not None else np.nan for q in D.itertuples()]); e1=np.abs(s1/(D.S0.values.astype(float)*(1+g))-1); sm=(D.sec=='Semiconductores').values; o['error_analistas']={n:[int(np.isfinite(e1[m]).sum()),round(100*float(np.nanmedian(e1[m])),1)] for n,m in (('semis',sm),('resto',~sm))}
    json.dump(o,open(S+'/aciertos.json','w'),ensure_ascii=False)
    print('total',o['total'],'siempre cara',o['siempre_cara']); print('marg',o['marg'],'toda contra',o['toda_contra'],'baja',o['marg_baja']); print('tal cual en un año: suya',round(100*o['tal']['tal']/len(D),1),'app',round(100*o['tal']['app']/len(D),1)); print('rescate',o['rescate'],'cambia',o['cambia'],'error',o['error']); print('caras con suba >15',o['caras_suben'],o['tercios'],o['cortes']); print('cambios de etiqueta',o['mudanzas']); print('error de los analistas',o['error_analistas'])
    for a,n in ((0,'cara'),(1,'razonable'),(2,'barata')):
        for k,m in enumerate(('menos de −5','−5 a +15','+15 a +40','más de +40')): c=o['casillas'][f'{a}{k}']; print(f"  {n:9} {m:12} n {c['n']:4} app {100*c['app']/c['n']:.0f} toda {100*c['x100']/c['n']:.0f} un cuarto {100*c['x25']/c['n']:.0f} mitad {100*c['x50']/c['n']:.0f} | verdad {c['v']} esperaban {c['esp']} pasó {c['paso']}")
    for s,c in sorted(o['sector'].items(),key=lambda x:-x[1]['n']): print(f"  {s:30} n {c['n']:4} app {100*c['app']/c['n']:.0f} toda {100*c['x100']/c['n']:.0f} un cuarto {100*c['x25']/c['n']:.0f}")
