"""Revisor independiente (ciego) — P, Q y R.

DEFINICIÓN PREVIA (escrita antes de calcular cualquier acierto o rendimiento de P, Q y R)
  «Conviene cambiar» para un inversor particular si:
   1. PRINCIPAL: las que llama baratas rinden después más que las que llama caras (1 y 3 años), más que con la otra
      manera, en la mayoría de los años, y la diferencia ENTRE maneras queda fuera del margen de error.
   2. DAÑO: entre las que llama baratas hay menos casos que pierden mucho (más de 20 puntos contra el promedio) y menos
      a las que la ganancia se les cae de verdad.
   3. SECUNDARIA: acierto de etiqueta y errores graves. Es una medida que favorece a P por construcción (la «verdad»
      usa la misma cuenta y la ganancia futura), así que sola no alcanza para decir «conviene».
   4. El resultado tiene que caerse con pronósticos sorteados y mantenerse con otras vueltas razonables de la cuenta.
  Margen: se sortean empresas enteras (con todas sus compras); además se muestra año por año, porque con 4 fechas
  no hay forma honesta de achicar la duda del año.
Uso: python3 revisor.py   (lee solo los json de esta carpeta)
"""
import json, os, re, warnings
import numpy as np, pandas as pd
warnings.filterwarnings('ignore')
AQUI = os.path.dirname(os.path.abspath(__file__))
lee = lambda n: json.load(open(os.path.join(AQUI, n)))
C, W, Y, S = lee('compras.json'), lee('pesos_por_sector.json'), lee('yahoo_trimestres.json'), lee('stockanalysis_trimestres.json')
CICL = {'Materiales Básicos', 'Energía', 'Semiconductores'}
TASA = .09
BAR, RAZ, CAR = 1, 0, -1
rng = np.random.default_rng(20261228)

def puntos(r): return 100/(1+np.exp(-4*(np.clip(r, -5, 20)-1)))
def etiqueta(p): return np.nan if p is None or np.isnan(p) else (BAR if p >= 58 else CAR if p < 42 else RAZ)
def f(x): return np.nan if x is None else float(x)

def medianas(c):
    """mediana de cada múltiplo en los ejercicios anteriores; solo múltiplos positivos; mínimo 3 años"""
    h = {'pe': [], 'pf': [], 'ev': [], 'pb': []}
    for a in c['anios_anteriores']:
        v = f(a['valor_en_bolsa'])
        for k, campo in (('pe', 'ganancia'), ('pf', 'flujo_libre'), ('pb', 'patrimonio')):
            x = f(a[campo])
            if x > 0 and v > 0: h[k].append(v/x)
        x, n = f(a['ebitda']), f(a['deuda_neta'])
        if x > 0 and v+n > 0: h['ev'].append((v+n)/x)
    return {k: (np.median(v) if len(v) >= 3 else np.nan) for k, v in h.items()}

def puntaje(c, M, g=0., tasa=0., dividendo=False, base=1., g_ev=None, g_pf=None, base_ev=None, perdida='cara', ev_modo='ev', reales=None):
    """g = cambio aplicado a los resultados; base = factor para poner al día los 12 meses.
       tasa/dividendo: precio de dentro de un año + dividendo, traído a hoy.
       reales: {'pe':ganancia,'pf':flujo,'ev':ebitda} usar estos resultados en lugar de último × (1+g)."""
    V = f(c['valor_en_bolsa_compra']); u = c['ultimo']; nd = f(u['deuda_neta'])
    D = 0. if (not dividendo or u['dividendos'] is None) else f(u['dividendos'])
    g_ev = g if g_ev is None else g_ev; g_pf = g if g_pf is None else g_pf
    base_ev = base if base_ev is None else base_ev
    tot = peso = 0.
    for k, w in W[c['sector']].items():
        if k == 'dy' or np.isnan(M[k]): continue          # no hay dividendos de años anteriores: sin mediana
        x0 = f(u[{'pe': 'ganancia', 'pf': 'flujo_libre', 'ev': 'ebitda', 'pb': 'patrimonio'}[k]])
        if np.isnan(x0) or x0 <= 0: continue               # múltiplo de hoy sin sentido: su peso se reparte
        x1 = x0 if k == 'pb' else x0*(base*(1+g) if k == 'pe' else base*(1+g_pf) if k == 'pf' else base_ev*(1+g_ev))
        if reales is not None and k != 'pb':
            x1 = reales.get(k, np.nan)
            if np.isnan(x1): continue
        if x1 <= 0:
            if perdida == 'fuera': continue
            r = 0.
        elif k == 'ev':
            if V+nd <= 0: continue
            eq = (x1*M[k]-nd+D)/(1+tasa)
            r = (eq+nd)/(V+nd) if ev_modo == 'ev' else eq/V
        else:
            r = (x1*M[k]+D)/(1+tasa)/V
        tot += w*puntos(r); peso += w
    return tot/peso if peso else np.nan

def limita(p, q):  # R
    return RAZ if p*q == -1 else p

# ---------- trimestres publicados: 12 meses al día de la compra y 12 siguientes ----------
def por_split(t, fecha):
    """cuántas acciones de hoy salieron de una acción de esa fecha"""
    k = 1.
    for x in Y[t].get('splits') or []:
        d, r = (x[0], x[1]) if isinstance(x, (list, tuple)) else (x.get('fecha'), x.get('razon') or x.get('split') or x.get('valor'))
        r = float(r); q = r if r >= 1 else 1/r
        if str(d)[:10] > fecha and (abs(q-round(q)) < .005 and round(q) > 1 or q == 1.5): k *= r   # los demás no son splits sino negocios separados
    return k

def trimestral(t, fecha):
    inf = sorted([(i['fecha'], i['Reported EPS']/por_split(t, i['fecha'])) for i in Y[t]['informes'] if i['Reported EPS'] is not None])
    antes = [e for d, e in inf if d <= fecha]; desp = [e for d, e in inf if d > fecha]
    fa = [d for d, e in inf if d <= fecha]
    a = np.nan
    if len(antes) >= 4:
        dias = (pd.Timestamp(fa[-1])-pd.Timestamp(fa[-4])).days
        if 240 <= dias <= 310 and (pd.Timestamp(fecha)-pd.Timestamp(fa[-1])).days < 130: a = sum(antes[-4:])
    fd = [d for d, e in inf if d > fecha]
    b = np.nan
    if len(desp) >= 4 and 240 <= (pd.Timestamp(fd[3])-pd.Timestamp(fd[0])).days <= 310: b = sum(desp[:4])
    return a, b

def fy4(t, fin):
    """suma de los cuatro trimestres del ejercicio que cerró en 'fin', y de los cuatro siguientes"""
    inf = sorted([(pd.Timestamp(i['fecha']), i['Reported EPS']/por_split(t, i['fecha'])) for i in Y[t]['informes'] if i['Reported EPS'] is not None])
    k = [j for j, (d, e) in enumerate(inf) if 5 <= (d-pd.Timestamp(fin)).days <= 100]
    if not k or k[0] < 3: return np.nan, np.nan
    j = k[0]; return sum(e for _, e in inf[j-3:j+1]), (sum(e for _, e in inf[j+1:j+5]) if len(inf) >= j+5 else np.nan)

def precio(t, fecha):
    f0 = pd.Timestamp(fecha); m = [(abs((pd.Timestamp(d)-f0).days), p) for d, p in (Y[t].get('precios_mensuales') or [])]
    m = min(m) if m else (999, np.nan); return m[1] if m[0] <= 20 else np.nan

def columnas(t):
    s, o = S[t], []
    for q, p in s.get('Period Ending', {}).items():
        m = re.search(r'([A-Z][a-z]{2} \d+, \d{4})$', p)
        if q == 'Current' or not m: continue
        x = re.sub(r'[^0-9.\-]', '', str(s.get('Forward PE', {}).get(q) or ''))
        o.append((pd.Timestamp(m.group(1)), float(x) if x not in ('', '-') else np.nan))
    return sorted(o)

def adelantada(t, desde, hasta, cual=0):
    """ganancia por acción esperada = precio ÷ P/E adelantado de Stock Analysis (cual: 0 el primer cierre trimestral del rango, -1 el último)"""
    c = [(d, v) for d, v in columnas(t) if desde <= d <= hasta]
    if not c: return np.nan, None
    d, v = c[cual]; return (precio(t, d)/v if v == v and v > 0 else np.nan), d

def armar():
    filas = []
    sig = {(c['empresa'], c['fecha_compra'][:4]): c for c in C}
    for i, c in enumerate(C):
        M = medianas(c); g = f(c['cambio_esperado_12m']); gr = f(c['cambio_real_ejercicio_siguiente_cuenta_limpia'])
        e0 = f(c['ganancia_por_accion_12m_cuenta_analistas']); e1 = f(c['ganancia_por_accion_real_12m_siguientes_cuenta_analistas'])
        ra = e1/e0-1
        d = dict(i=i, emp=c['empresa'], anio=c['fecha_compra'][:4], sector=c['sector'], cicl=c['sector'] in CICL, g=g, gr=gr, ra=ra,
                 r1=c['rendimiento_1a'], r3=f(c['rendimiento_3a']), sp1=c['sp500_1a'], sp3=f(c['sp500_3a']), pi1=c['promedio_igual_1a'], pi3=f(c['promedio_igual_3a']))
        q = puntaje(c, M); d['pQ'] = q
        if not np.isnan(g):
            d['pP'] = puntaje(c, M, g, TASA, True)
            d['pP_sin9'] = puntaje(c, M, g)
            d['pP_eq'] = puntaje(c, M, g, TASA, True, ev_modo='eq')
            d['pP_evmitad'] = puntaje(c, M, g, TASA, True, g_ev=g/2)
            d['pP_solope'] = puntaje(c, M, g, TASA, True, g_ev=0., g_pf=0.)
            d['pP_baja'] = puntaje(c, M, min(g, 0), TASA, True)
        d['pV'] = puntaje(c, M, gr, TASA, True)            # «verdad» propuesta: cambio real, cuenta limpia
        d['pV_fuera'] = puntaje(c, M, gr, TASA, True, perdida='fuera')
        d['pV_sin9'] = puntaje(c, M, gr)
        if not np.isnan(ra): d['pVa'] = puntaje(c, M, ra, TASA, True)
        # verdad con las cifras propias del ejercicio siguiente (de la fila de la compra del año que viene)
        s = sig.get((c['empresa'], str(int(d['anio'])+1)))
        if s and 330 <= (pd.Timestamp(s['ultimo_ejercicio'])-pd.Timestamp(c['ultimo_ejercicio'])).days <= 400:
            R = {'pe': f(s['ultimo']['ganancia']), 'pf': f(s['ultimo']['flujo_libre']), 'ev': f(s['ultimo']['ebitda'])}
            d['pVp'] = puntaje(c, M, 0, TASA, True, reales=R)
            d['pVp_sin9'] = puntaje(c, M, reales=R)
            for k, n in (('pf', 'flujo_libre'), ('ev', 'ebitda'), ('pe', 'ganancia')):
                x0 = f(c['ultimo'][n]); d['c_'+k] = R[k]/x0-1 if x0 > 0 else np.nan
        # Q al día: 12 meses de verdad publicados al 30 de junio, en la cuenta de los analistas
        a, b = trimestral(c['empresa'], c['fecha_compra']); d['ltm'] = a; d['e0'] = e0; d['sig4'] = b
        fy, fy1 = fy4(c['empresa'], c['ultimo_ejercicio']); d['fy'] = fy
        ue, fc = pd.Timestamp(c['ultimo_ejercicio']), pd.Timestamp(c['fecha_compra'])
        x1, d1 = adelantada(c['empresa'], ue+pd.Timedelta(days=20), ue+pd.Timedelta(days=110)); x2, d2 = adelantada(c['empresa'], fc-pd.Timedelta(days=95), fc+pd.Timedelta(days=5), -1)
        if g == g and x1 == x1 and x2 == x2:
            gh = (1+g)*x2/x1-1; d['g_hoy'] = gh; d['d_hoy'] = str(d2)[:10]        # lo esperado al último cierre trimestral antes de comprar, sobre el mismo ejercicio
            d['pPh'] = puntaje(c, M, gh, TASA, True)
        if a == a and fy > 0:
            k = a/fy; d['k_ltm'] = k
            d['pQl'] = puntaje(c, M, base=max(k, -1))
            if b == b: d['pVl'] = puntaje(c, M, b/fy-1, TASA, True); d['g_l'] = b/a-1 if a > 0 else np.nan     # verdad: los 4 trimestres publicados después de comprar
        filas.append(d)
    T = pd.DataFrame(filas)
    for k in [c for c in T if c.startswith('p') and c[1:2] in 'PQV']: T['L'+k[1:]] = [etiqueta(x) for x in T[k]]
    T['LR'] = [limita(p, q) if p == p and q == q else np.nan for p, q in zip(T.LP, T.LQ)]
    return T

def boot(T, fn, n=2000, seed=1):
    """sortea empresas enteras"""
    r = np.random.default_rng(seed); gr = [x.values for _, x in T.reset_index(drop=True).groupby('emp').groups.items()]
    U = T.reset_index(drop=True); out = []
    for _ in range(n):
        idx = np.concatenate([gr[j] for j in r.integers(0, len(gr), len(gr))]); out.append(fn(U.iloc[idx]))
    return np.nanpercentile(out, [2.5, 97.5], axis=0)

ac = lambda T, m, v='LV': (T[m] == T[v]).mean()*100
gv = lambda T, m, v='LV': (T[m]*T[v] == -1).mean()*100
def tabla_acierto(T, ms, v='LV'):
    T = T.dropna(subset=ms+[v]); o = {}
    for m in ms:
        o[m] = {'n': len(T), 'acierto': ac(T, m, v), 'graves': gv(T, m, v), **{a: ac(x, m, v) for a, x in T.groupby('anio')}, **{'g'+a: gv(x, m, v) for a, x in T.groupby('anio')}}
    return pd.DataFrame(o).T.round(1)

def spread(T, m, r):
    """promedio de los años de (baratas − caras)"""
    d = [x.loc[x[m] == 1, r].mean()-x.loc[x[m] == -1, r].mean() for _, x in T.groupby('anio')]
    return np.nanmean(d)*100

if __name__ == '__main__':
    pd.set_option('display.width', 220, 'display.max_columns', 40, 'display.max_rows', 200)
    T = armar()
    B = T.dropna(subset=['LP', 'LQ', 'LR', 'LV']).copy()
    print('compras', len(T), 'comparables', len(B), 'empresas', B.emp.nunique())
    print('\nETIQUETAS %'); print(pd.DataFrame({m: B[m].value_counts(normalize=True)*100 for m in ['LP', 'LQ', 'LR', 'LV', 'LVp']}).round(1))
    print('P distinto de Q', (B.LP != B.LQ).mean(), 'cara<->barata', (B.LP*B.LQ == -1).sum())
    for v, t in (('LV', 'verdad propuesta (cambio real de la ganancia limpia, a todos los múltiplos)'), ('LVa', 'cambio real, cuenta de analistas'), ('LVp', 'cifras propias del ejercicio siguiente: ganancia, flujo, EBITDA'),
                 ('LV_fuera', 'verdad sin múltiplos en pérdida'), ('LVl', '4 trimestres publicados después de la compra')):
        ms = ['LP', 'LQ', 'LR']; print('\nACIERTO contra', t); print(tabla_acierto(B, ms, v))
        X = B.dropna(subset=[v])
        for a, b in (('LP', 'LQ'), ('LR', 'LQ'), ('LR', 'LP')):
            lo = boot(X, lambda z: [ac(z, a, v)-ac(z, b, v), gv(z, a, v)-gv(z, b, v)], 1000)
            an = [ac(x, a, v)-ac(x, b, v) for _, x in X.groupby('anio')]
            print(f'  {a}-{b}: acierto {ac(X,a,v)-ac(X,b,v):+.1f} [{lo[0][0]:.1f};{lo[1][0]:.1f}] por año {np.round(an,1)}  graves {gv(X,a,v)-gv(X,b,v):+.1f} [{lo[0][1]:.1f};{lo[1][1]:.1f}]')

    # ---------------- rendimientos ----------------
    B['LK'] = [etiqueta(puntaje(C[i], medianas(C[i]), B.groupby('anio').g.median()[C[i]['fecha_compra'][:4]], TASA, True)) for i in B.i]   # mismo cambio (mediana del año) para todas
    print('\nRENDIMIENTO posterior por etiqueta (promedio simple, %; ref = S&P 500 / promedio igual)')
    for r, sp, pi in (('r1', 'sp1', 'pi1'), ('r3', 'sp3', 'pi3')):
        X0 = B.dropna(subset=[r])
        for m in ['LP', 'LQ', 'LR', 'LK', 'LV']:
            fila = []
            for a, x in X0.groupby('anio'):
                g_ = x.groupby(m)[r].mean()*100; md = x.groupby(m)[r].median()*100; n_ = x.groupby(m)[r].size()
                fila.append(f"{a}: B {g_.get(1):.0f} R {g_.get(0):.0f} C {g_.get(-1):.0f} (med B {md.get(1):.0f} C {md.get(-1):.0f}; n {n_.get(1)}/{n_.get(-1)}; sp {x[sp].iloc[0]*100:.0f} pi {x[pi].iloc[0]*100:.0f} todas {x[r].mean()*100:.0f})")
            lo = boot(X0, lambda z: spread(z, m, r), 1000)
            print(r, m, 'B−C', round(spread(X0, m, r), 1), 'IC empresas', lo.round(1), '\n   ', '\n    '.join(fila))
        for a, b in (('LP', 'LQ'), ('LR', 'LQ'), ('LR', 'LP')):
            lo = boot(X0, lambda z: spread(z, a, r)-spread(z, b, r), 1000)
            an = [spread(x, a, r)-spread(x, b, r) for _, x in X0.groupby('anio')]
            print(f'  dif (B−C) {a}-{b} {r}: {spread(X0,a,r)-spread(X0,b,r):+.1f} [{lo[0]:.1f};{lo[1]:.1f}] por año {np.round(an,1)}')
        Z = X0.copy(); Z['rec'] = Z.groupby('anio')[r].transform(lambda s: s.clip(s.quantile(.02), s.quantile(.98)))
        print('  recortando 2% de extremos, B−C:', {m: [round(spread(x, m, 'rec'), 1) for _, x in Z.groupby('anio')]+[round(spread(Z, m, 'rec'), 1)] for m in ['LP', 'LQ', 'LR', 'LV']})
        print('  correlación de orden puntaje–rendimiento por año:', {m: [round(x[m].corr(x[r], 'spearman'), 2) for _, x in X0.groupby('anio')] for m in ['pP', 'pQ', 'pV']})
    # baratas contra el promedio de todas las comparables, daño
    B['ex'] = B.r1-B.groupby('anio').r1.transform('mean')
    print('\nDAÑO entre las baratas (1 año): % que rinde 20 puntos menos que el promedio | pierde >20% | ganancia limpia cayó >10%')
    for m in ['LP', 'LQ', 'LR']:
        x = B[B[m] == 1]; print(m, len(x), round((x.ex < -.2).mean()*100, 1), round((x.r1 < -.2).mean()*100, 1), round((x.gr < -.1).mean()*100, 1), 'exceso medio', round(x.ex.mean()*100, 1), 'baten S&P', round((x.r1 > x.sp1).mean()*100, 1))
    print('todas', round((B.ex < -.2).mean()*100, 1), round((B.r1 < -.2).mean()*100, 1), round((B.gr < -.1).mean()*100, 1), 'baten S&P', round((B.r1 > B.sp1).mean()*100, 1))
    print('\nLAS QUE CAMBIAN de etiqueta entre Q y P: cuántas, acierto de cada una, exceso a 1 año')
    print(B[B.LP != B.LQ].assign(de=B.LQ, a=B.LP).groupby(['de', 'a']).apply(lambda x: pd.Series(dict(n=len(x), acP=ac(x, 'LP'), acQ=ac(x, 'LQ'), ex1=x.ex.mean()*100, exmed=x.ex.median()*100, r3=(x.r3-x.pi3).mean()*100, n3=x.r3.notna().sum()))).round(1))

    # ---------------- grupos ----------------
    print('\nGRUPOS')
    gr = {'cíclicas': B.cicl, 'resto': ~B.cicl, 'esperan ≥+20%': B.g >= .2, 'esperan ≤−10%': B.g <= -.1, 'esperan ≤−20%': B.g <= -.2, 'en el medio': (B.g > -.1) & (B.g < .2),
          'cayó de verdad >10%': B.gr < -.1, 'cayó de verdad >25%': B.gr < -.25, 'subió o quedó': B.gr >= -.1,
          'cayó >10% y no lo esperaban': (B.gr < -.1) & (B.g > -.05), 'cayó >10% y lo esperaban': (B.gr < -.1) & (B.g <= -.05)}
    for k, s in gr.items():
        x = B[s]; print(f'{k:30s} n {len(x):4d}', ' '.join(f'{m[1]}: {ac(x,m):.0f}/{gv(x,m):.0f}' for m in ['LP', 'LQ', 'LR']),
                        '| dif P−Q', round(ac(x, 'LP')-ac(x, 'LQ'), 1), boot(x, lambda z: ac(z, 'LP')-ac(z, 'LQ'), 600).round(1),
                        '| % llamadas baratas', ' '.join(f'{m[1]} {(x[m]==1).mean()*100:.0f}' for m in ['LP', 'LQ', 'LR', 'LV']),
                        '| exceso medio 1a', round(x.ex.mean()*100, 1),
                        '| B−C 1a', ' '.join(f'{m[1]} {spread(x,m,"r1"):.0f}' for m in ['LP', 'LQ', 'LR']), '| por año dif', [round(ac(z, 'LP')-ac(z, 'LQ')) for _, z in x.groupby('anio')])
    print('esperado mediano cuando cayó >10%', B[B.gr < -.1].g.median(), ' cayó >25%', B[B.gr < -.25].g.median(), 'proporción que cayó >10% por año', B.groupby('anio').gr.apply(lambda s: (s < -.1).mean()).round(3).to_dict())

    # ---------------- controles ----------------
    print('\nCONTROLES')
    Ms = {i: medianas(C[i]) for i in B.i}; base = ac(B, 'LQ')
    def con_g(gs): return np.array([etiqueta(puntaje(C[i], Ms[i], x, TASA, True)) for i, x in zip(B.i, gs)])
    ps, gsv, sp1 = [], [], []
    for k in range(200):
        gs = B.groupby('anio').g.transform(lambda s: rng.permutation(s.values)); l = con_g(gs)
        ps.append((l == B.LV).mean()*100); gsv.append((l*B.LV == -1).mean()*100); Z = B.assign(LS=l); sp1.append(spread(Z, 'LS', 'r1'))
    print(f'sorteado: acierto {np.mean(ps):.1f} [{np.percentile(ps,2.5):.1f};{np.percentile(ps,97.5):.1f}] graves {np.mean(gsv):.1f}; B−C 1a {np.mean(sp1):.1f} [{np.percentile(sp1,2.5):.1f};{np.percentile(sp1,97.5):.1f}] | Q {base:.1f} P {ac(B,"LP"):.1f}')
    print('mismo cambio para todas (mediana del año):', round(ac(B, 'LK'), 1), 'graves', round(gv(B, 'LK'), 1))
    X = B.dropna(subset=['ra']); print('con lo que ganó de verdad (cuenta analistas):', round(ac(X, 'LVa'), 1), 'graves', round(gv(X, 'LVa'), 1), ' P ahí', round(ac(X, 'LP'), 1), 'Q', round(ac(X, 'LQ'), 1), 'n', len(X))

    print('\nOTRAS VUELTAS DE P (acierto/graves contra LV y contra cifras propias)')
    for m in ['LP', 'LP_sin9', 'LP_eq', 'LP_evmitad', 'LP_solope', 'LP_baja', 'LQ', 'LK']:
        x = B.dropna(subset=['LVp', m]); y = B.dropna(subset=[m])
        print(f'{m:12s} {ac(y,m):.1f}/{gv(y,m):.1f}   sin 9%: {ac(y,m,"LV_sin9"):.1f}/{gv(y,m,"LV_sin9"):.1f}   propias {ac(x,m,"LVp"):.1f}/{gv(x,m,"LVp"):.1f}  propias sin 9% {ac(x,m,"LVp_sin9"):.1f}/{gv(x,m,"LVp_sin9"):.1f}  B−C 1a {spread(y,m,"r1"):.1f}')

    # ---------------- la misma carrera, con lo publicado al 30 de junio ----------------
    X = B.dropna(subset=['LQl', 'LPh']).copy(); X['LRh'] = [limita(p, q) for p, q in zip(X.LPh, X.LQl)]
    print('\nCON LO PUBLICADO AL 30 DE JUNIO. n', len(X), '| 12 meses al día ÷ ejercicio: mediana', X.k_ltm.median().round(3), '| se aparta >10%:', ((X.k_ltm-1).abs() > .1).mean().round(3), '>25%:', ((X.k_ltm-1).abs() > .25).mean().round(3), ' ya en pérdida', (X.k_ltm <= 0).sum())
    print('  P = pronóstico de ~marzo; Ph = del último cierre trimestral antes de comprar; Q = ejercicio cerrado; Ql = 12 meses publicados; Rh = Ph frenado por Ql')
    for v in ('LV', 'LVp', 'LVl'):
        x = X.dropna(subset=[v]); print(v, len(x), {m: (round(float(ac(x, m, v)), 1), round(float(gv(x, m, v)), 1)) for m in ['LP', 'LQ', 'LR', 'LPh', 'LQl', 'LRh']})
        for a, b in (('LP', 'LQl'), ('LPh', 'LQl'), ('LQl', 'LQ')):
            q = boot(x, lambda z: [ac(z, a, v)-ac(z, b, v), gv(z, a, v)-gv(z, b, v)], 600)
            print(f'   {a}-{b} acierto {ac(x,a,v)-ac(x,b,v):+.1f}', q[:, 0].round(1), [round(ac(z, a, v)-ac(z, b, v), 1) for _, z in x.groupby('anio')], f' graves {gv(x,a,v)-gv(x,b,v):+.1f}', q[:, 1].round(1))
        for nom, sel in (('cíclicas', x.cicl), ('resto', ~x.cicl)): print('   ', nom, sel.sum(), {m: (round(float(ac(x[sel], m, v)), 1), round(float(gv(x[sel], m, v)), 1)) for m in ['LP', 'LQ', 'LPh', 'LQl', 'LRh']})
    for r in ('r1', 'r3'):
        Z = X.dropna(subset=[r]); print('B−C', r, {m: (round(float(spread(Z, m, r)), 1), [round(float(spread(x, m, r))) for _, x in Z.groupby('anio')]) for m in ['LP', 'LQ', 'LR', 'LPh', 'LQl', 'LRh']})
        for a, b in (('LP', 'LQl'), ('LPh', 'LQl')): print('   dif', a, b, round(spread(Z, a, r)-spread(Z, b, r), 1), boot(Z, lambda z: spread(z, a, r)-spread(z, b, r), 600).round(1))

    # ---------------- sensibilidad a errores de datos ----------------
    print('\nSIN COMPRAS DUDOSAS')
    B['e_l'] = [C[i]['ganancia_por_accion_limpia'] for i in B.i]; B['ea'] = [C[i]['ganancia_por_accion_12m_cuenta_analistas'] for i in B.i]
    mez = (B.emp.isin(['YELP', 'ETSY']) | ((B.emp == 'TMUS') & (B.anio == '2023')) | ((B.emp == 'CHD') & (B.anio == '2023')))
    for n_, sel in (('sin cuentas mezcladas (YELP, ETSY, TMUS y CHD 2023)', ~mez), ('ganancia limpia y de analistas a menos de 10%', (B.ea/B.e_l-1).abs() < .1), ('sin MU, WDC, STX', ~B.emp.isin(['MU', 'WDC', 'STX'])), ('sin semiconductores', B.sector != 'Semiconductores')):
        x = B[sel]; x3 = x.dropna(subset=['r3']); print(n_, len(x), {m: (round(float(ac(x, m)), 1), round(float(gv(x, m)), 1)) for m in ['LP', 'LQ', 'LR']}, 'B−C 1a', {m: (round(float(spread(x, m, 'r1')), 1), [round(float(spread(z, m, 'r1'))) for _, z in x.groupby('anio')]) for m in ['LP', 'LQ', 'LR']}, '3a', {m: round(float(spread(x3, m, 'r3')), 1) for m in ['LP', 'LQ', 'LR']})
    # regresión simple: ¿qué múltiplo se mueve con la ganancia?
    for k in ('pe', 'pf', 'ev'):
        x = B.dropna(subset=['c_'+k]); print('cambio real propio de', k, 'n', len(x), 'corr con esperado', round(x['c_'+k].corr(x.g, 'spearman'), 2), 'con cambio real de ganancia', round(x['c_'+k].corr(x.gr, 'spearman'), 2),
             'mediana de c/gr si |gr|>20%', round((x['c_'+k]/x.gr)[x.gr.abs() > .2].median(), 2))

    # ---------------- caídas de verdad y margen por año ----------------
    X['ex'] = X.r1-X.groupby('anio').r1.transform('mean')
    print('\nCAÍDAS, con lo publicado al 30 de junio (acierto/graves; % que cada una llama barata; exceso 1a de las que llama baratas)')
    for k, sel in {'cayó >10%': X.gr < -.1, 'cayó >25%': X.gr < -.25, 'cayó >10%, no esperado': (X.gr < -.1) & (X.g_hoy > -.05), 'cayó >10%, esperado': (X.gr < -.1) & (X.g_hoy <= -.05),
                   'esperaban >+10% y cayó >10%': (X.gr < -.1) & (X.g_hoy > .1), 'cíclicas que cayeron >10%': (X.gr < -.1) & X.cicl, 'subió >10%': X.gr > .1}.items():
        x = X[sel]; print(f'{k:30s} n {len(x):3d}', {m[1:]: (round(float(ac(x, m))), round(float(gv(x, m))), round(float((x[m] == 1).mean()*100)), round(float(x.ex[x[m] == 1].mean()*100))) for m in ['LP', 'LQ', 'LR', 'LPh', 'LQl', 'LRh']})
    print('margen usando solo los 4 años como datos (t con 3 grados):')
    for U, a, b, nom in ((B, 'LP', 'LQ', 'acierto'), (B, 'LR', 'LQ', 'acierto'), (X, 'LPh', 'LQl', 'acierto'), (B, 'LP', 'LQ', 'B−C 1a'), (X, 'LPh', 'LQl', 'B−C 1a'), (B, 'LR', 'LQ', 'B−C 1a')):
        z = np.array([(ac(x, a)-ac(x, b)) if nom == 'acierto' else spread(x, a, 'r1')-spread(x, b, 'r1') for _, x in U.groupby('anio')]); e = z.std(ddof=1)/2*3.182
        print('  ', nom, a, b, z.round(1), f'{z.mean():+.1f} [{z.mean()-e:.1f};{z.mean()+e:.1f}]')
    print('B contra S&P y contra promedio igual (1a, puntos):', {m: {a: (round((x.r1[x[m] == 1].mean()-x.sp1.iloc[0])*100), round((x.r1[x[m] == 1].mean()-x.pi1.iloc[0])*100)) for a, x in B.groupby('anio')} for m in ['LP', 'LQ', 'LR']})
    print('muestra contra promedio igual del índice (1a):', {a: round((x.r1.mean()-x.pi1.iloc[0])*100, 1) for a, x in B.groupby('anio')})
    print('esperado − real (mediana):', (X.g-X.gr).median().round(3), 'cíclicas', (X.g-X.gr)[X.cicl].median().round(3))
    print('LAS 29 QUE R FRENA'); print(B[B.LP*B.LQ == -1][['emp', 'anio', 'g', 'gr', 'LQ', 'LP', 'LV', 'r1', 'r3']].round(2).to_string())
    print('\nA MANO')
    for t, a in (('LIN', '2022'), ('NUE', '2023'), ('MU', '2023'), ('YELP', '2022'), ('STX', '2025')):
        x = X[(X.emp == t) & (X.anio == a)]
        if len(x): x = x.iloc[0]; c = C[x.i]; print(t, a, {k: round(float(v), 2) for k, v in Ms[x.i].items()}, 'hoy', {k: round(c['valor_en_bolsa_compra']/f(c['ultimo'][n]), 2) for k, n in (('pe', 'ganancia'), ('pf', 'flujo_libre'))}, {k: (round(float(x[k]), 3)) for k in ['e0', 'fy', 'ltm', 'k_ltm', 'g', 'g_hoy', 'gr', 'pQ', 'pQl', 'pP', 'pPh', 'pV', 'r1']}, x.d_hoy)
    print('\nEXTRAS')
    lag = pd.Series({i: (pd.Timestamp(C[i]['fecha_compra'])-pd.Timestamp(C[i]['ultimo_ejercicio'])).days for i in B.i}); print('ejercicio cerrado hace >270 días:', (lag > 270).sum(), ' >=300:', (lag >= 300).sum(), 'de', len(lag))
    print('la etiqueta de Q cambia al ponerlo al día:', round((X.LQ != X.LQl).mean()*100, 1), '%; de cara a barata o al revés:', int((X.LQ*X.LQl == -1).sum()), '| frenadas por R al día:', int((X.LPh*X.LQl == -1).sum()))
    z = B[~((B.emp == 'STX') & (B.anio == '2025'))]; print('B−C 1a P−Q sin STX 2025:', round(spread(z, 'LP', 'r1')-spread(z, 'LQ', 'r1'), 1), boot(z, lambda q: spread(q, 'LP', 'r1')-spread(q, 'LQ', 'r1'), 600).round(1))
    print('29 frenadas: aciertan P, Q, R', [(x_ == B.LV)[B.LP*B.LQ == -1].sum() for x_ in (B.LP, B.LQ, B.LR)])
    dif = []
    for i in B.i:
        c = C[i]; ult = [a for a in c['anios_anteriores'] if a['cierre'] == c['ultimo_ejercicio']]
        p0, p1 = precio(c['empresa'], c['ultimo_ejercicio']), precio(c['empresa'], c['fecha_compra'])
        if ult and p0 == p0 and p1 == p1: dif.append((c['empresa'], c['fecha_compra'][:4], (c['valor_en_bolsa_compra']/ult[0]['valor_en_bolsa'])/(p1/p0)-1))
    q = pd.DataFrame(dif, columns=['e', 'a', 'd']); print('valor en bolsa compra/cierre contra precio: mediana', q.d.median().round(3), ' >15%:', (q.d.abs() > .15).sum(), 'de', len(q)); print(q[q.d.abs() > .15].sort_values('d').round(2).to_string(index=False))
