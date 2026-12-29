"""Efecto del error de deuda y reparto de la ventaja de Z entre corte y pronóstico."""
import sys;sys.path.insert(0,'/home/claude/revision_ciega6')
from base import *
import warnings;warnings.filterwarnings('ignore')
A0=lee('con_pronostico_de_analistas.csv').sort_values(['ticker','fecha']).reset_index(drop=True); d=A0.deuda_neta/A0.valor_en_bolsa; dd=(d-d.groupby(A0.ticker).shift(1)); sal=set(A0.ticker[dd.abs()>.15])
def corre(X,W,n):
    k=(W>0).sum(1)>=2; X=X[k].reset_index(drop=True); W=W[k]; o=maneras(X,W); o['Z']=o['T']; R=etiq(o['R']); E={m:etiq(o[m],C15 if m=='Z' else C58) for m in 'KMSTZ'}; E['K15']=etiq(o['K'],C15); print(n,'n',len(X),'empresas',X.ticker.nunique(),' '.join(f'{m} {100*(e==R).mean():.1f}/{100*(e*R==-1).mean():.1f}/{100*(R[e==1]==1).mean():.0f}' for m,e in E.items()))
W=mascara(A0); corre(A0,W,'todo'); W1=W.copy(); W1[:,2]=0; corre(A0,W1,'sin EV/EBITDA (P/E y P/flujo)'); m=~A0.ticker.isin(sal).values; print('empresas con la deuda saltando más de 15 % del valor en bolsa de un trimestre a otro:',len(sal)); corre(A0[m].reset_index(drop=True),W[m],'sin esas empresas')
X=A0; W2=W.copy(); W2[:,2]=0; 
# etiqueta de K con y sin corregir deuda en las que tienen EV
k=(W>0).sum(1)>=2; print('filas en que entra EV/EBITDA:',int((W[k][:,2]>0).sum()),'de',int(k.sum()))
