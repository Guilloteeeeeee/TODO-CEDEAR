# Se corre desde la raíz: python auditoria/pronosticos/justo_5_comparar.py <carpeta de trabajo, con real/ (lo que baja real_1_bajar.py) y fv/ (salidas)>
"""La comparación de las 348 con data/precio_justo.py (método por método)."""
import json,sys,collections,statistics as st
S=sys.argv[1]; sys.path.insert(0,'.')
import calcular_adelantados as CA
from data import adelantado as AD, adr, limpieza as LI, paquetes_yahoo as PY, precio_justo as PJ
from scoring.engine import get_categoria_label,nombre_corto
if len(sys.argv)>2: PJ.PIDE=float(sys.argv[2])
L=CA._leer; cache=L('cache_datos.json')['data']; est=L('estimaciones_analistas.json')['datos']; paq=PY.cargar()[0]; sa=L('limpieza_sa.json')['datos']; cif=L('cifras_empresa.json')['empresas']; ind=CA.lo_que_crece_su_industria(); mon=L('historico','monedas.json')
cat=lambda s: nombre_corto(get_categoria_label(s)[0]); lado=lambda s:'Barata' if s>=58 else 'Razonable' if s>=42 else 'Cara'
T=[]; mal=[]; malfv=[]; baj=[]
for r in cache:
    t,s,fv,px=r['ticker'],r['score_total'],r['fair_value'],r['precio_actual']; f=dict(t=t,nombre=r['nombre'],sector=r['sector'],px=px,fv=fv,s=s,cat=r['categoria'],tipo='analistas',nota='')
    if r.get('valor_especial') is True: T.append(dict(f,tipo='valor estimado',s1=s,fv1=fv,s5=s,fv5=fv)); continue
    x=sa.get(t) or {}; e=(paq.get(t) or {}).get('estados') or {}
    emp=AD.Empresa(r,e,AD.ganancia_limpia(e,x,cif.get(t),t not in LI.NO_LIMPIAR),est.get(t),x.get('pea'),adr.relacion(t),lambda m:CA.usd_de(m,mon),ind.get(t,.85),AD.ffo_esperado(t),x)
    f['n']=emp.n
    if emp.n<AD.MIN_ANALISTAS: T.append(dict(f,tipo='sin pronóstico',nota='menos de 3 analistas')); continue
    c={m:q[0] for m,q in emp.crecimientos(cruda=True).items()}; b=emp.lo_bajaron() and r.get('por_ventas') is not True; o=PJ.valuar(r,c,1.0); p=PJ.valuar(r,c,0.0 if b else PJ.PARTE)
    d=emp.tres_mediciones(); pc=lambda v:f"{100*v:+.0f} %".replace('-','−')
    if not o:
        if t=='IP': n='separó DS Smith el 07/12/2026: el pronóstico de 2026 todavía la suma y la empresa da el de 2027 a fines de enero'
        elif t in AD.OTRA_EMPRESA: n='en 2027 deja de sumar a Healthineers: el pronóstico compara dos empresas distintas'
        elif not d: n='su negocio pierde plata o gana muy poco para lo que vale: no hay una ganancia sobre la cual medir'
        elif sorted(d.values())[len(d)//2]>AD.BASE_CASI_CERO and len(d)!=2: n=f'hoy gana casi cero: el pronóstico multiplica esa ganancia por {1+sorted(d.values())[len(d)//2]:.0f}'
        elif emp.sin_testigo(): n=f'un solo cálculo y muy grande ({pc(next(iter(d.values())))}), sin nada que lo confirme'
        else: n='las mediciones se contradicen: '+', '.join(pc(v) for v in sorted(d.values()))
        T.append(dict(f,tipo='sin pronóstico',nota=n)); continue
    if o['metodos']:
        w=sum(z['peso'] for z in o['metodos'].values()); h=sum(r['detalle'][m]['score']*z['peso'] for m,z in o['metodos'].items())/w; hv=sum(z['historia']*z['peso'] for z in o['metodos'].values())/w
        if abs(h-s)>.11: mal.append((t,round(h,1),s))
        if abs(hv/fv-1)>.005: malfv.append((t,round(hv,2),fv))
    f['pide']=9-100*PJ._dividendo(r,px); z=[q for q in emp.lo_que_ganaria() if q is not None]; f['nadie']=bool(emp.pe() and z and min(z)>px/emp.pe())
    g=emp.ganancia(cruda=True); g=None if r.get('por_ventas') is True or not ((r['detalle'].get('per') or {}).get('estado')=='ok') else g
    if b:
        baj.append((t,None if g is None else round(100*g))); f['nota']='en 90 días bajaron su pronóstico más de 10 %: no se le cuenta ninguna suba'
    T.append(dict(f,g=g,gv=emp.ventas(),bajaron=b,s1=o['score'],fv1=o['fair_value'],un=o['en_un_anio'],s5=p['score'],fv5=p['fair_value'],crece=c,parte=o['parte'],med={k:round(v,4) for k,v in emp.tres_mediciones().items()},met1=o['metodos'],met5=p['metodos']))
json.dump(T,open(S+'/fv/tabla3.json','w'),ensure_ascii=False); print('puntaje de hoy que no sale igual:',mal,'| Fair Value de hoy que no sale igual:',malfv)
con=[x for x in T if x['tipo']=='analistas']; print(collections.Counter(x['tipo'] for x in T),'con pronóstico',len(con),'| analistas: 5 o más',sum(x['n']>=5 for x in con),'3 o 4',[(x['t'],x['n']) for x in con if x['n']<5]); print('lo bajaron',len(baj),baj)
for n,k in (('hoy','s'),('todo lo que esperan','s1'),('propuesta','s5')): print(f"  {n:20}",dict(collections.Counter(lado(x[k]) for x in con)))
for n,k in (('todo lo que esperan','s1'),('propuesta','s5')):
    m=collections.defaultdict(list); [m[lado(x['s']),lado(x[k])].append(x['t']) for x in con if lado(x['s'])!=lado(x[k])]; print(n,'cambian de categoría',sum(cat(x['s'])!=cat(x[k]) for x in con),'| de lado',sum(map(len,m.values()))); [print('    ',a,'→',b,len(v),sorted(v)) for (a,b),v in sorted(m.items())]
for k,n in (('fv','hoy'),('un','en un año'),('fv1','justo hoy con todo lo que esperan'),('fv5','propuesta')): d=[x[k]/x['px']-1 for x in con]; print(f"{n:34} mediana {100*st.median(d):+.0f}% | 10 % o más barata {sum(z>=.1 for z in d)}, 10 % o más cara {sum(z<=-.1 for z in d)}")
for k,f in (('s','fv'),('s1','fv1'),('s5','fv5')): print(k,'color y Fair Value al revés:',[x['t'] for x in con if (x[k]>=58 and x[f]<x['px']) or (x[k]<42 and x[f]>x['px'])],'| razonable con Fair Value a más de 12 %',[(x['t'],round(100*(x[f]/x['px']-1))) for x in con if 42<=x[k]<58 and abs(x[f]/x['px']-1)>.12])
