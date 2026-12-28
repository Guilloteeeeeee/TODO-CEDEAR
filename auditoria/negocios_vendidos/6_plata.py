import sys; sys.path.insert(0,'.'); import final as F
C,med,cap=F.C,F.med,F.cap; per=lambda t:dict(C[t]['historia_anual']['per'])
# según adónde fue la plata. JCI: 5.000 netos, repartidos (recompra). OXY: 8.000 netos, a pagar deuda: valor entero ÷ (ganancia que quedó + interés neto que se ahorra)
r={}
a=per('JCI'); p=5.0/F.jci; r['JCI']={y:q*(1-(p if y in('2023','2024') else 0)) for y,q in a.items()}
for i in (.045,.06):
    a=per('OXY'); o={}
    for y,q in a.items():
        k=cap('OXY',y); g=k/q; o[y]=k/(g+(8.0*i*.79 if y in('2023','2024','2025') else 0))
    r[f'OXY interés {i:.1%}']=o
a=per('AIG'); r['AIG']={y:q*(1-F.P['AIG'].get(y,0)) for y,q in a.items()}
a=per('MMM'); s=.801*11.934/(.801*11.934+94.02*.55336); r['MMM solo lo repartido']={y:q*(1-(s if y=='2022' else 0)) for y,q in a.items()}
a=per('AEG'); r['AEG solo lo repartido (1.500 de 9.000)']={y:q*(1-(1.5/F.aeg if y=='2022' else 0)) for y,q in a.items()}
ev={'JCI':{'ev_ebitda_mediana':18.63},'MMM':{'ev_ebitda_mediana':13.2}}
for n,o in r.items():
    t=n.split()[0]; m={'per_mediana':round(med(list(o.values())),2),**ev.get(t,{})}; x=F.punt({t:m})[t]; print(n,{y:round(z,1) for y,z in sorted(o.items())},'mediana',C[t]['per_mediana'],'→',m['per_mediana'],'| puntaje',C[t]['score_total'],'→',x['score_total'],x['fair_value'],x['categoria'])
