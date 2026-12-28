# Se corre desde la raíz: python auditoria/pronosticos/justo_6_planilla.py <carpeta de trabajo, con fv/tabla3.json (justo_5), hoy.json (justo_12), aciertos.json (justo_10) y, si está, gf.json (lo que trae Guille de GuruFocus)>
"""La planilla comparativa: las que cambian, todas, GuruFocus con cada escenario, una calculadora con fórmulas vivas, la prueba bien medida y las cuentas método por método."""
import json,sys,math,os
S=sys.argv[1]; sys.path.insert(0,'.')
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.utils import get_column_letter as L
from scoring.engine import nombre_corto,get_categoria_label
from data import precio_justo as PJ, valor_ventas as VV
T=json.load(open(S+'/fv/tabla3.json')); C={r['ticker']:r for r in json.load(open('data/cache_datos.json'))['data']}; H=json.load(open(S+'/hoy.json')); A=json.load(open(S+'/aciertos.json')); G=json.load(open(S+'/gf.json')) if os.path.exists(S+'/gf.json') else {}
cat=lambda s: nombre_corto(get_categoria_label(s)[0]); lado=lambda s:'Barata' if s>=58 else 'Razonable' if s>=42 else 'Cara'
VER,AMA,ROJ,GRI,CEL=[PatternFill('solid',fgColor=c) for c in ('D9F0DF','FFF3CC','FBDADA','F3F3F3','E3F0FC')]; NEG=Font(bold=True)
col=lambda c: VER if 'infra' in c.lower() else ROJ if 'sobre' in c.lower() else AMA
ORD=['Cara → Barata','Cara → Razonable','Razonable → Barata','Barata → Razonable','Razonable → Cara','Barata → Cara']
for x in T:
    a,b=lado(x['s']),lado(x['s5']) if x.get('s5') is not None else None
    x['cambia']='Ya va con lo que esperan' if x['tipo']=='valor estimado' else 'Queda contra su historia' if x['tipo']=='sin pronóstico' else f'{a} → {b}' if a!=b else 'Cambia el grado' if cat(x['s'])!=cat(x['s5']) else 'Igual'
    r=C[x['t']]; n=x.get('nota') or ''
    if x['tipo']=='valor estimado': n='pierde plata: su valor estimado ya se hace con lo que esperan'
    elif x['tipo']=='analistas' and not n:
        c=x.get('crece') or {}; m=x.get('med') or {}; p=lambda f:f'{100*(f-1):+.0f} %'.replace('-','−'); usa=set(r.get('fair_value_detalle') or {})
        if r.get('por_ventas') is True: n=f"pierde plata: va por sus ventas, con el tope de la app (esperan que vendan {p(c['ev_ventas'])})"
        elif usa & {'p_ffo','p_affo'}: n=f"es un REIT: va por su FFO (esperan {p(c.get('p_ffo') or c.get('p_affo'))})"
        elif x.get('g') is None and c: n='hoy no usa P/E; lo que crecería se deduce de la ganancia que esperan: '+' y '.join({'ev_ebitda':'su EBITDA','p_fcf':'su caja','p_b':'su patrimonio'}[k]+(', más de +100 % (con el tope de la cuenta)' if v>=2.49 else f', {p(v)}') for k,v in c.items() if k in('ev_ebitda','p_fcf','p_b'))
        elif x.get('g') is not None and x['g']>.005 and x['s5']<x['s']-.05:
            cu=[{'ev_ebitda':'su EBITDA','p_fcf':'su caja','p_b':'su patrimonio','per':'su ganancia'}[k] for k,v in c.items() if 100*(v-1)<x['pide'] and k in('ev_ebitda','p_fcf','p_b','per')]
            n='esperan que gane más, pero menos de lo que se le pide por año (9 %, contando el dividendo)' if 100*x['g']<x['pide'] or not cu else 'esperan que gane más, pero '+' y '.join(cu)+(' crecerían' if len(cu)>1 else ' crecería')+' menos de lo que se le pide por año (9 %, contando el dividendo)'
        elif x.get('g') is not None and x['g']<-.005 and x['nadie']: n='con la misma vara de los analistas, ganaría menos que en los últimos 12 meses'
        elif len(m)==1 and abs(next(iter(m.values())))>.6: n='un solo cálculo de su ganancia, confirmado por las ventas que esperan o por una segunda fuente'
    x['nota']=n
N5=['Significativamente sobrevalorada','Moderadamente sobrevalorada','Razonablemente valuada','Moderadamente infravalorada','Significativamente infravalorada']
CAB=['Ticker','Empresa','Qué cambia','Precio','Fair Value de hoy','Fair Value con tu propuesta','Hoy, contra el precio','Tu propuesta, contra el precio','Hoy dice','Tu propuesta diría','Cuánto más esperan que gane en 12 meses','Tu cuenta: precio dentro de un año','Solo con la baja diría','Con un cuarto de la suba diría','Con la mitad diría','Con tres cuartos diría','GF Value (GuruFocus)','GuruFocus, con nuestras categorías','Analistas','Sector','Aclaración']
wb=Workbook()
def con(t,p,r):
    d=H['empresas'].get(t); return cat(d['partes'][p][0] if d else r['s'])
def hoja(nom,filas,primera=False):
    ws=wb.active if primera else wb.create_sheet(); ws.title=nom; ws.append(CAB)
    for i,x in enumerate(filas,2):
        an=x['tipo']=='analistas'; g=G.get(x['t']) or {}; esp=x.get('g') if x.get('g') is not None else (H['empresas'].get(x['t']) or {}).get('g')
        ws.append([x['t'],x['nombre'],x['cambia'],round(x['px'],2),round(x['fv'],2),round(x['fv5'] if x.get('fv5') else x['fv'],2),f'=E{i}/D{i}-1',f'=F{i}/D{i}-1',cat(x['s']),cat(x['s5'] if x.get('s5') is not None else x['s']),
                   round(esp,3) if an and esp is not None else None,round(x['un'],2) if an else None]+[con(x['t'],p,x) if an else None for p in ('0.0','0.25','0.5','0.75')]+[g.get('gf'),N5[g['cat']] if g.get('gf') else None,x.get('n') if an else None,x['sector'],x['nota'] or None])
        for c in 'DEFLQ': ws[f'{c}{i}'].number_format='#,##0.00'
        for c in 'GHK': ws[f'{c}{i}'].number_format='+0%;-0%;0%'
        for c in 'IJMNOPR':
            if ws[f'{c}{i}'].value: ws[f'{c}{i}'].fill=col(ws[f'{c}{i}'].value)
        for j in range(1,21): ws.cell(i,j).alignment=Alignment(vertical='center')
        ws[f'U{i}'].alignment=Alignment(wrap_text=True,vertical='center')
    for j in range(1,len(CAB)+1): c=ws.cell(1,j); c.fill=GRI; c.font=NEG; c.alignment=Alignment(wrap_text=True,vertical='center')
    for c,a in zip('ABCDEFGHIJKLMNOPQRSTU',(9,30,20,10,11,12,10,12,30,30,14,13,30,30,30,30,12,30,10,22,60)): ws.column_dimensions[c].width=a
    ws.freeze_panes='B2'
camb=sorted([x for x in T if x['cambia'] in ORD],key=lambda x:(ORD.index(x['cambia']),-abs((x['fv5'])/x['fv']-1)))
hoja('Las que cambian',camb,True); hoja('Todas',sorted(T,key=lambda x:x['t'])); NT=len(T)+1
# ------------------------------------------------------------------------------------------------ GuruFocus contra cada escenario
if G:
    w=wb.create_sheet('GuruFocus'); cinco=lambda s:4 if s>=70 else 3 if s>=58 else 2 if s>=42 else 1 if s>=30 else 0; tres=lambda k:2 if k>=3 else 1 if k==2 else 0; X={x['t']:x for x in T}
    F=[(t,g,X[t]) for t,g in G.items() if t in X]; usa=[f for f in F if f[1].get('gf')]
    pt=lambda t,x,p: x['s'] if p=='app' or t not in H['empresas'] else H['empresas'][t]['partes'][p][0]
    ESC=[('App hoy','app'),('Solo la baja','0.0'),('Un cuarto de la suba','0.25'),('La mitad','0.5'),('Tres cuartos','0.75'),('Toda: tu propuesta','1.0')]
    w['A1']=f'Concordancia con GuruFocus: {len(usa)} empresas con GF Value, de las {len(G)} que trae tu planilla'; w['A1'].font=Font(bold=True,size=13)
    w['A2']='El GF Value se pasó a nuestras cinco categorías con los cortes de GuruFocus, que se miden sobre el GF Value: si el precio está a menos de 10 % es razonable; de 10 a 30 %, moderada; más de 30 %, significativa. Las «posible trampa de valor» van con su GF Value; las que no tienen dato quedan afuera.'+(f' Faltan {150-len(G)} de las 150.' if len(G)<150 else '')
    for j,v in enumerate(('Escenario','La misma categoría de cinco','De cada 100','A un paso o menos','De cada 100','Del mismo lado (barata, razonable o cara)','De cada 100','Al revés (barata por cara)'),1): c=w.cell(4,j,v); c.fill=GRI; c.font=NEG; c.alignment=Alignment(wrap_text=True,vertical='center')
    for i,(n,p) in enumerate(ESC,5):
        a=[(cinco(pt(t,x,p)),g['cat']) for t,g,x in usa]; k=len(a); q=[sum(u==v for u,v in a),sum(abs(u-v)<=1 for u,v in a),sum(tres(u)==tres(v) for u,v in a)]; w.append([n,q[0],q[0]/k,q[1],q[1]/k,q[2],q[2]/k,sum(abs(tres(u)-tres(v))==2 for u,v in a)])
        for c in 'CEG': w[f'{c}{i}'].number_format='0%'
    w['A12']='Con tan pocas empresas, una diferencia de una a tres es azar. Y GuruFocus también estima: coincidir con ellos no es acertar.'
    f0=14
    for j,v in enumerate(['Ticker','Empresa','Precio','GF Value','GuruFocus, con nuestras categorías']+[n for n,_ in ESC]+['Fair Value de la app','Fair Value con tu propuesta','GF Value contra el precio','Lo que dice GuruFocus'],1): c=w.cell(f0,j,v); c.fill=GRI; c.font=NEG; c.alignment=Alignment(wrap_text=True,vertical='center')
    for i,(t,g,x) in enumerate(sorted(F,key=lambda f:f[1].get('gf') is None),f0+1):
        v=[t,x['nombre'],round(x['px'],2),g.get('gf') or 'sin dato',N5[g['cat']] if g.get('gf') else None]+[cat(pt(t,x,p)) if g.get('gf') else None for _,p in ESC]+[round(x['fv'],2),round(x['fv5'] if x.get('fv5') else x['fv'],2),f'=D{i}/C{i}-1' if g.get('gf') else None,g.get('etiqueta')]
        for j,z in enumerate(v,1): w.cell(i,j,z)
        for c in 'CDLM': w[f'{c}{i}'].number_format='#,##0.00'
        w[f'N{i}'].number_format='+0%;-0%;0%'
        for c in 'EFGHIJK':
            if w[f'{c}{i}'].value: w[f'{c}{i}'].fill=col(w[f'{c}{i}'].value)
    for c,a in zip('ABCDEFGHIJKLMNO',(24,32,14,16,31,31,31,31,31,31,31,14,14,14,40)): w.column_dimensions[c].width=a
# ------------------------------------------------------------------------------------------------ las cuentas, método por método
NOM={'per':'P/E','ev_ebitda':'EV/EBITDA','p_fcf':'P/FCF','p_b':'P/Book','p_ffo':'P/FFO','p_affo':'P/AFFO','ev_ventas':'EV/Ventas','peg':'PEG','rend_total':'Rendimiento total','dividend_yield':'Rendimiento por dividendo'}
Q=[]; LIM=(VV._razon(VV.TOPE[0]),VV._razon(VV.TOPE[1]))
for x in sorted(T,key=lambda x:x['t']):
    r=C[x['t']]; px=r['precio_actual']; c=x.get('crece') or {}; sin=1 if x.get('bajaron') else 0; dy=PJ._dividendo(r,px)
    if x['tipo']=='valor estimado': continue
    if r.get('por_ventas') is True:
        d=r['ventas_ev']; f=c.get('ev_ventas'); Q.append([x['t'],NOM['ev_ventas'],1,d['hoy'],d['mediana'],(f-1) if f else None,1 if f else 0,d['ev_cap'],r['fair_value'],r['score_total'],LIM[0],LIM[1],dy,0]); continue
    for m,d in r['fair_value_detalle'].items():
        q=r['detalle'][m]; f=c.get(m); usa=bool(f and q.get('actual') and q.get('mediana'))
        Q.append([x['t'],NOM[m],d['peso'],q.get('actual'),q.get('mediana'),(f-1) if usa else None,1 if usa else 0,PJ._k(r) if m in PJ.CON_DEUDA else 1,d['precio'],q['score'],.0001,999,dy,sin])
# ------------------------------------------------------------------------------------------------------------- la calculadora
k=wb.create_sheet('Probá una empresa'); NQ=len(Q)+1; cta=lambda c:f"Cuentas!${c}$2:${c}${NQ}"
k['A1']='La cuenta completa de una empresa: escribí su ticker en la celda celeste'; k['A1'].font=Font(bold=True,size=13)
for i,(a,b,f,inp) in enumerate((('Ticker','KLAC',None,1),('Empresa',f'=IFERROR(INDEX(Todas!$B$2:$B${NT},MATCH($B$3,Todas!$A$2:$A${NT},0)),"No está en la app")',None,0),
      ('Precio de hoy',f'=IFERROR(INDEX(Todas!$D$2:$D${NT},MATCH($B$3,Todas!$A$2:$A${NT},0)),0)','#,##0.00',0),('Dividendo de un año, contra el precio',f'=IFERROR(INDEX({cta("M")},MATCH($B$3,{cta("A")},0)),0)','0.0%',0),
      ('Lo que se le pide por año a una acción',.09,'0%',1),('Cuánto le creemos a la suba',PJ.PARTE,'0%',1),('¿Le bajaron el pronóstico más de 10 % en 90 días?',f'=IF(IFERROR(INDEX({cta("N")},MATCH($B$3,{cta("A")},0)),0)=1,"Sí: la suba no cuenta","No")',None,0)),3):
    k[f'A{i}']=a; k[f'B{i}']=b; k[f'B{i}'].alignment=Alignment(horizontal='left')
    if f: k[f'B{i}'].number_format=f
    if inp: k[f'B{i}'].fill=CEL; k[f'B{i}'].font=NEG
k['C3']=f'=IF(COUNTIF({cta("A")},$B$3)>0,"",IF(COUNTIF(Todas!$A$2:$A${NT},$B$3)>0,"Pierde plata y se valora con su valor estimado: no va por esta cuenta","Ese ticker no está en la app"))'
k['C7']='Con 8 o con 10 % casi nada cambia'; k['C8']='100 % = tu propuesta · 0 % = la suba no cuenta. La baja cuenta siempre entera'
CB=['Método','Peso en su sector','Múltiplo de hoy','Su múltiplo habitual','Cuánto esperan que crezca','Precio según su historia (la app hoy)','Tu cuenta: precio dentro de un año','Tu cuenta, traída a hoy','El que cuenta en la propuesta','Puntos hoy','Puntos con la propuesta','Auxiliar: ¿se adelanta?','Auxiliar: valor con la deuda ÷ valor en bolsa','Auxiliar: historia','Auxiliar: con lo que esperan','Auxiliar: la que cuenta']
for j,c in enumerate(CB,1): z=k.cell(11,j,c); z.fill=GRI; z.alignment=Alignment(wrap_text=True,vertical='center')
F0=12
for i,n in enumerate(NOM.values(),F0):
    s=lambda c:f'SUMIFS({cta(c)},{cta("A")},$B$3,{cta("B")},$A{i})'; pr=lambda z:f'$B$5*MIN(MAX(1+$M{i}*({z}-1),1/3),3)'; pt=lambda z:f'100/(1+EXP(-4*({z}-1)))'; no=lambda v:f'=IF($B{i}=0,"",{v})'
    k[f'A{i}']=n; k[f'B{i}']='='+s('C'); k[f'C{i}']=no(f'IF({s("D")}=0,"",{s("D")})'); k[f'D{i}']=no(f'IF({s("E")}=0,"",{s("E")})'); k[f'L{i}']='='+s('G'); k[f'E{i}']=no(f'IF($L{i}=0,"",{s("F")})'); k[f'M{i}']='='+s('H')
    lim=lambda z:f'MIN(MAX({z},{s("K")}),{s("L")})'
    k[f'N{i}']=no(f'IF($L{i}=0,"",{s("E")}/{s("D")})'); k[f'O{i}']=no(f'IF($L{i}=0,"",1+((1+$M{i}*($N{i}*(1+$E{i})-1)+$B$6)/(1+$B$7)-1)/$M{i})'); k[f'P{i}']=no(f'IF($L{i}=0,"",IF($O{i}<$N{i},$O{i},$N{i}+IF(LEFT($B$9,1)="S",0,$B$8)*($O{i}-$N{i})))')
    k[f'F{i}']=no(s('I')); k[f'J{i}']=no(s('J'))
    k[f'G{i}']=no(f'IF($L{i}=0,{s("I")},{pr(lim(f"$N{i}*(1+$E{i})"))})'); k[f'H{i}']=no(f'IF($L{i}=0,{s("I")},{pr(lim(f"$O{i}"))})'); k[f'I{i}']=no(f'IF($L{i}=0,{s("I")},{pr(lim(f"$P{i}"))})'); k[f'K{i}']=no(f'IF($L{i}=0,{s("J")},{pt(lim(f"$P{i}"))})')
    for c,f in dict(B='0%',C='0.0',D='0.0',E='+0%;-0%;0%',F='#,##0.00',G='#,##0.00',H='#,##0.00',I='#,##0.00',J='0',K='0',M='0.00',N='0.00',O='0.00',P='0.00').items(): k[f'{c}{i}'].number_format=f
FN=F0+len(NOM)-1; t=FN+1
k[f'A{t}']='Fair Value y puntaje (promedio con los pesos)'; k[f'A{t+1}']='Contra el precio de hoy'; k[f'A{t+2}']='Qué dice'
for c in 'FGHIJK': k[f'{c}{t}']=f'=IFERROR(SUMPRODUCT($B${F0}:$B${FN},{c}{F0}:{c}{FN})/SUM($B${F0}:$B${FN}),"")'; k[f'{c}{t}'].number_format='#,##0.00' if c in 'FGHI' else '0.0'; k[f'{c}{t}'].font=NEG
for c in 'FGHI': k[f'{c}{t+1}']=f'=IFERROR({c}{t}/$B$5-1,"")'; k[f'{c}{t+1}'].number_format='+0%;-0%;0%'; k[f'{c}{t+1}'].font=NEG
dice=lambda c:f'=IF({c}{t}="","",IF(ROUND({c}{t},1)>=70,"Significativamente infravalorada",IF(ROUND({c}{t},1)>=58,"Moderadamente infravalorada",IF(ROUND({c}{t},1)>=42,"Razonablemente valuada",IF(ROUND({c}{t},1)>=30,"Moderadamente sobrevalorada","Significativamente sobrevalorada")))))'
k[f'F{t+2}']=dice('J'); k[f'I{t+2}']=dice('K')
for a in (t,t+1,t+2): k[f'A{a}'].font=NEG
for c in 'FI': k[f'{c}{t+2}'].font=NEG; k[f'{c}{t+2}'].alignment=Alignment(wrap_text=True,vertical='top')
for i,x in enumerate(('Cómo se lee: múltiplo habitual × lo que esperan que gane = lo que valdría dentro de un año. Para saber cuánto vale hoy se le suma el dividendo de ese año y se divide por 1,09.',
    'Donde no hay porcentaje de crecimiento, ese método queda como en la app (el PEG, el dividendo, o una empresa sin una ganancia medible). El crecimiento del EBITDA y de la caja lo deduce la app de la ganancia que esperan.'),t+4): k[f'A{i}']=x
# ------------------------------------------------------------------------------------------------------------------- la prueba
w=wb.create_sheet('La prueba'); r=1; T0=A['total']; N0=T0['n']; de=lambda z,k:round(100*z[k]/z['n'],1)
def tit(t):
    global r; w.cell(r,1,t).font=Font(bold=True,size=12); r+=1
def txt(t):
    global r; w.cell(r,1,t); r+=1
def tab(cab,filas,fmt={}):
    global r
    for j,v in enumerate(cab,1): c=w.cell(r,j,v); c.fill=GRI; c.font=NEG; c.alignment=Alignment(wrap_text=True,vertical='center',horizontal='center' if j>1 else 'left')
    r+=1
    for f in filas:
        for j,v in enumerate(f,1):
            c=w.cell(r,j,v); c.alignment=Alignment(horizontal='center' if j>1 else 'left')
            if j in fmt and isinstance(v,(int,float)): c.number_format=fmt[j]
        r+=1
    r+=1
ES=[('App hoy','app'),('Solo la baja','x0'),('La baja y un cuarto de la suba','x25'),('La baja y la mitad','x50'),('La baja y tres cuartos','x75'),('Todo: tu propuesta','x100')]; hoyl={'x0':'0.0','x25':'0.25','x50':'0.5','x75':'0.75','x100':'1.0'}
tit(f"¿Cuál acierta más? {N0:,} compras de {T0['emp']} empresas de EE.UU., de junio de 2022 a junio de 2025, con lo que los analistas esperaban ese día".replace(',','.',1))
txt('Acierta = ese día dijo barata, razonable o cara igual que la misma cuenta hecha un año después, con lo que la empresa ganó de verdad. Con los pesos de cada sector de la app. Diciendo siempre «cara» se acierta '+str(round(A['siempre_cara']))+' de cada 100.')
tab(['Cómo se calcula','Acierta, de cada 100','Más que la app','Intervalo de confianza: desde','Hasta','Cuando cambió la etiqueta, acertó la nueva','Acertó la app','Caras que rescató','No lo eran',f"Cambian de lado hoy, de {len(H['empresas'])}"],
    [[n,de(T0,k)]+([None]*8 if k=='app' else A['marg'][k]+A['cambia'][k][1:]+(A['rescate'].get(k) or [0,0])+[H['cambian'][hoyl[k]]['lado']]) for n,k in ES],{2:'0.0',3:'+0.0',4:'+0.0;-0.0',5:'+0.0'})
txt('Las pruebas anteriores decían que convenía la mitad o un cuarto. Estaban mal medidas: comparaban la ganancia que esperan los analistas con la nuestra, que se cuenta distinto, y miraban nueve meses en lugar de doce.'); r+=1
tit('De 5 en 5: aciertos de cada 100 según la parte de la suba que se cuenta (la app, '+str(de(T0,'app')).replace('.',',')+')')
VIEJA=[63.6,63.3,63.5,63.6,63.7,63.8,63.5,63.1,63.2,62.9,62.0,61.8,61.5,61.0,61.1,61.0,60.7,60.6,60.5,60.3,60.0]
tab(['Parte de la suba','Bien medido','La medición vieja'],[[p/100,v,VIEJA[i]] for i,(p,v) in enumerate(A['curva'])],{1:'0%',2:'0.0',3:'0.0'})
tit('Según lo que esperaban los analistas')
TR=('Que ganara menos (más de 5 % abajo)','Parecido (de −5 a +15 %)','De 15 a 40 % más','Más de 40 % más'); CO=[k for _,k in ES]; CN=[n for n,_ in ES]
fila=lambda n,z:[n,z['n']]+[round(100*z[k]/z['n']) for k in CO]+[z['esp']/100,z['paso']/100]
tab(['Esperaban que en 12 meses…','Compras']+CN+['Lo que esperaban (típico)','Lo que pasó (típico)'],[fila(n,A['esp'][str(i)]) for i,n in enumerate(TR)],{9:'+0%;-0%;0%',10:'+0%;-0%;0%'})
tit('Los 12 escenarios')
tab(['La app la veía… y esperaban…','Compras']+CN+['Un año después: baratas','Razonables','Caras'],[[f'{a} · {n.lower()}']+fila(n,A['casillas'][f'{i}{k}'])[1:8]+A['casillas'][f'{i}{k}']['v'] for i,a in enumerate(('Cara','Razonable','Barata')) for k,n in enumerate(TR)])
tit('Qué pasó cuando tu propuesta cambió la etiqueta')
NM={'02':'Cara → barata','01':'Cara → razonable','12':'Razonable → barata','21':'Barata → razonable','10':'Razonable → cara','20':'Barata → cara'}
tab(['Cambio','Compras','Acertó tu propuesta','Acertó la app','Ninguna de las dos','Un año después: baratas','Razonables','Caras','Cambian hoy'],[[n,m['n'],m['suya'],m['app'],m['n']-m['suya']-m['app']]+m['v']+[len(H['cambian']['1.0']['cuales'].get(k) or [])] for k,n in NM.items() for m in [A['mudanzas'][k]]])
tit('Año por año, aciertos de cada 100'); tab(['Año de la compra','Compras']+CN,[fila(y,z)[:8] for y,z in A['por_anio'].items()])
tit('Sector por sector, aciertos de cada 100 (con menos de 40 compras la diferencia es azar)'); tab(['Sector','Compras']+CN,[fila(q,z)[:8] for q,z in sorted(A['sector'].items(),key=lambda x:-x[1]['n']) if z['n']>=10])
tit('¿Se cumple lo que esperan? 3.084 pronósticos de 319 empresas, de 2022 a agosto de 2024, con la cuenta de los analistas')
tab(['Esperaban (típico)','Pasó (típico)'],[[-.25,-.33],[-.09,-.11],[.01,.02],[.10,.10],[.21,.24],[.90,.82]],{1:'+0%;-0%',2:'+0%;-0%'})
txt('Si en 90 días habían bajado el pronóstico más de 10 % y aun así esperaban una suba: esperaban +39 % y pasó +6 % (43 casos). Por eso ahí la suba no cuenta.'); r+=1
tit('Hasta dónde llega')
for q in ('Entre 2022 y 2025 no hubo recesión. En 25 años los analistas se pasaron 5,9 % en promedio; sin 2001, 2008, 2009 y 2020, 0,6 % (FactSet, 4/12/2026).','Bancos, aseguradoras, REIT y eléctricas llevan la misma regla, pero no hay pronósticos viejos para medirlas.','Acertar la etiqueta no fue ganar plata: un año después, 100 dólares en las que tu propuesta daba por baratas eran 116 y en las caras, 125. Con la app, 115 y 126.'): txt(q)
for c,a in zip('ABCDEFGHIJK',(46,14,14,16,16,18,16,16,16,18,14)): w.column_dimensions[c].width=a
# --------------------------------------------------------------------------------------------------------------------- las cuentas
q=wb.create_sheet('Cuentas'); q.append(['Ticker','Método','Peso','Múltiplo de hoy','Múltiplo habitual','Crecimiento esperado','¿Se adelanta?','Valor con la deuda ÷ valor en bolsa','Precio según su historia','Puntos hoy','Tope de abajo','Tope de arriba','Dividendo ÷ precio','Le vienen bajando el pronóstico'])
for f in Q: q.append(f)
for j in range(1,15): c=q.cell(1,j); c.fill=GRI; c.alignment=Alignment(wrap_text=True,vertical='center')
wb.save(S+'/fv/comparativa3.xlsx'); import collections; print('filas que cambian',len(camb),'todas',len(T),'cuentas',len(Q),collections.Counter(x['cambia'] for x in T))
