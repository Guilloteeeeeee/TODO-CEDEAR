"""Control de los datos contra los archivos trimestrales."""
import re
from revisor import *
pd.set_option('display.width', 230, 'display.max_columns', 40, 'display.max_rows', 300)
def adelantada_u(t, d, h): return adelantada(t, d, h, -1)
if __name__ == '__main__':
    F = []
    for i, c in enumerate(C):
        t = c['empresa']; a, b = fy4(t, c['ultimo_ejercicio']); e0 = f(c['ganancia_por_accion_12m_cuenta_analistas']); g = f(c['cambio_esperado_12m'])
        ue = pd.Timestamp(c['ultimo_ejercicio']); fc = pd.Timestamp(c['fecha_compra'])
        x, d = adelantada_u(t, ue-pd.Timedelta(days=5), ue+pd.Timedelta(days=100)); x0, d0 = adelantada_u(t, ue-pd.Timedelta(days=8), ue+pd.Timedelta(days=8)); x2, d2 = adelantada_u(t, fc-pd.Timedelta(days=80), fc+pd.Timedelta(days=5))
        p0, p1 = precio(t, c['fecha_compra']), precio(t, fc+pd.DateOffset(years=1)); V = f(c['valor_en_bolsa_compra'])
        F.append(dict(i=i, emp=t, anio=c['fecha_compra'][:4], e0=e0, fy=a, e1=f(c['ganancia_por_accion_real_12m_siguientes_cuenta_analistas']), fy1=b, fwd=e0*(1+g), fwd_q1=x, fwd_q0=x0, fwd_hoy=x2, d2=d2, g=g, gr=f(c['cambio_real_ejercicio_siguiente_cuenta_limpia']), limpia=f(c['ganancia_por_accion_limpia']),
                      r1=c['rendimiento_1a'], rp=p1/p0-1, acc=V/p0 if p0 else np.nan, epsg=f(c['ultimo']['ganancia'])/(V/p0) if p0 else np.nan))
    D = pd.DataFrame(F);
    n = lambda s: int(s.sum())
    print('e0 = suma FY en Yahoo (±1%)', n((D.e0/D.fy-1).abs() < .01), 'de', n(D.e0.notna() & D.fy.notna())); print(D[((D.e0/D.fy-1).abs() > .02)][['emp', 'anio', 'e0', 'fy', 'limpia']].to_string())
    print('e1 = FY+1 (±1%)', n((D.e1/D.fy1-1).abs() < .01), 'de', n(D.e1.notna() & D.fy1.notna())); 
    print('fwd = precio/FPE del primer trimestre posterior (±2%)', n((D.fwd/D.fwd_q1-1).abs() < .02), ' del cierre anual', n((D.fwd/D.fwd_q0-1).abs() < .02), ' del último antes de comprar', n((D.fwd/D.fwd_hoy-1).abs() < .02), 'de', n(D.fwd.notna()))
    r = (D.fwd/D[['fwd_q1']].min(axis=1)-1); print('no reproduce >5%:', n(r.abs() > .05)); print(D[r.abs() > .1][['emp', 'anio', 'e0', 'g', 'fwd', 'fwd_q0', 'fwd_q1', 'fwd_hoy', 'e1']].to_string())
    print('\nrendimiento 1a contra precios mensuales: dif mediana', (D.r1-D.rp).median(), n((D.r1-D.rp).abs() > .1)); print(D[((D.r1-D.rp) > .15) | ((D.r1-D.rp) < -.03)][['emp', 'anio', 'r1', 'rp']].to_string())
    print('\nGanancia (contable) por acción contra limpia: se alejan >25%', n((D.epsg/D.limpia-1).abs() > .25)); print('limpia contra cuenta analistas >25%', n((D.limpia/D.e0-1).abs() > .25))
    print('\nsospecha de cuentas mezcladas: esperaban +40% y ni e1 ni la limpia acompañan'); x = D[(D.g > .4)]; print(x[['emp', 'anio', 'e0', 'fwd', 'e1', 'limpia', 'g', 'gr']].round(2).to_string())
    x = D[(D.g < -.25)]; print(x[['emp', 'anio', 'e0', 'fwd', 'e1', 'limpia', 'g', 'gr']].round(2).to_string())
    print('\nvalor en bolsa: saltos >4 veces entre ejercicios seguidos o contra la compra')
    vis = set()
    for c in C:
        v = [(a['cierre'], f(a['valor_en_bolsa']), f(a['ganancia'])) for a in c['anios_anteriores']]
        for (d1, v1, _), (d2, v2, _) in zip(v, v[1:]):
            if (max(v1, v2)/max(min(v1, v2), 1) > 4) and (c['empresa'], d1) not in vis: vis.add((c['empresa'], d1)); print(c['empresa'], d1, f'{v1:.3g}', d2, f'{v2:.3g}')
