# Se corre desde la raíz: python auditoria/pronosticos/engranajes/3_pagina.py <carpeta de trabajo, con datos.json>
"""Arma <carpeta>/index.html con la plantilla, el motor y datos.json."""
import sys,re,json,os
P=sys.argv[1]; A=os.path.dirname(os.path.abspath(__file__)); t=open(A+'/plantilla.html',encoding='utf-8').read(); m=open(A+'/motor.js',encoding='utf-8').read(); m=m[:m.index("if(typeof module")]
d=json.load(open(P+'/datos.json')); 
for e in d['empresas']:
    for k in ('ref','un','nombre','rel','fx','s','afuera'): e.pop(k,None)
    for q in ('contable','ajustado'): (e['est'].get(q) or {}).pop('informados',None)
    for q in e['metodos']:
        for k in ('f','score'): q.pop(k,None)
t=re.sub(r'(?<=\d) %','\u00a0%',t).replace("+' %'","+'\u00a0%'").replace('} %','}\u00a0%') # nbsp: el número y el % no se separan
h=t.replace('/*DATOS*/',json.dumps(d,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')).replace('/*MOTOR*/',m)
open(P+'/index.html','w',encoding='utf-8').write(h); print(len(h))
