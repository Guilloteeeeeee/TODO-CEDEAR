"""28/12/2026. ¿Y si se exige más antes de decir «barata» o «cara»? (Morningstar: cuanto menos previsible la empresa, más descuento se pide.) Uso: python auditoria/prueba_historica/panel_6.py CARPETA_CICLO  (después de panel_4.py)
  Mira qué tan confiable es cada etiqueta: de las que llama baratas, cuántas terminaron baratas y cuántas caras."""
import sys,os,io,contextlib; sys.dont_write_bytecode=True
sys.path[:0]=['auditoria/pronosticos','auditoria/prueba_historica','.']; C=os.path.abspath(sys.argv[1]); import numpy as np,pandas as pd
A=pd.read_pickle(C+'/con_analistas.pkl'); N=pd.read_pickle(C+'/notas.pkl')
pt=lambda r:100/(1+np.exp(-4*(r-1)))      # del cociente (mediana ÷ hoy) al puntaje de la app
print('los cortes de la app, en precio: 58 =',round(100*(1-1/(1+np.log(58/42)/4))),'% por debajo · 42 =',round(100*(1/(1+np.log(42/58)/4)-1)),'% por encima · 70 =',round(100*(1-1/(1+np.log(70/30)/4))),'% · 30 =',round(100*(1/(1+np.log(30/70)/4)-1)),'%')
def lab(s,lo=42.,hi=58.): s=np.asarray(s,float); return np.where(s>=hi,2,np.where(s>=lo,1,0))
MS={'10 %':(pt(1/1.10),pt(1/.90)),'15 %':(pt(1/1.15),pt(1/.85)),'25/20 %':(pt(1/1.25),pt(1/.80))}; print({k:(round(a,1),round(b,1)) for k,(a,b) in MS.items()})
def fila(n,l,t): b,c=l==2,l==0; print(f'   {n:44} acierta {100*(l==t).mean():.0f} | al revés {100*(abs(l-t)==2).mean():.1f} | dice barata {100*b.mean():.0f} % de las veces: lo era {100*(t[b]==2).mean():.0f}, era cara {100*(t[b]==0).mean():.0f} | dice cara {100*c.mean():.0f} %: lo era {100*(t[c]==0).mean():.0f}, era barata {100*(t[c]==2).mean():.0f}')
def bloque(n,d,ms):
    d=d[d.v1.notna()&d[['s_'+m for m in ms]].notna().all(axis=1)]; t=lab(d.v1); print(f'{n}: {len(d)}')
    for m in ms: fila(m,lab(d['s_'+m]),t)
    a,b=lab(d.s_app),lab(d['s_'+ms[-1]]); fila(f'solo si coinciden la app y «{ms[-1]}»',np.where(a==b,a,1),t)
    for k,(lo,hi) in MS.items(): fila(f'«{ms[-1]}» pidiendo {k}',lab(d['s_'+ms[-1]],lo,hi),t)
    for k,(lo,hi) in MS.items(): fila(f'app pidiendo {k}',lab(d.s_app,lo,hi),t)
for n,q in(('TODAS',slice(None)),('CÍCLICAS',True),('RESTO',False)):
    bloque(n+' 2021-2025, con analistas',A if n=='TODAS' else A[A.cic==q],['app','analistas','an23','juntos']); bloque(n+' 2013-2025, sin analistas',N if n=='TODAS' else N[N.cic==q],['app','arboles'])
