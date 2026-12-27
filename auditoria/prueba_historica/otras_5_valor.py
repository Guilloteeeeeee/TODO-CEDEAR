# Cinco fórmulas de valor intrínseco hechas con los balances de ese día (definidas antes de mirar el resultado)
# Uso (desde la carpeta de la app): python auditoria/prueba_historica/otras_5_valor.py CARPETA   (CARPETA = donde se guardan los datos; ver LEEME.md)
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); RAIZ=os.path.abspath(os.getcwd()); os.chdir(sys.argv[1])
from otras_medidas import *
X=pd.read_pickle('x1.pkl'); X=X[~X.fin_].copy()                      # sin bancos, seguros ni inmobiliarias (se valoran de otra forma)
def enorm(r):
    h=[z for z in r.H if z['rev'] and z['rev']>0]
    if len(h)<3 or not r.rev or r.rev<=0: return np.nan
    a=[z['ni']/z['rev'] for z in h if z['ni'] is not None]; b=[z['fcf']/z['rev'] for z in h if z['fcf'] is not None]
    m=[np.median(x) for x in (a,b) if len(x)>=3]
    return r.rev*np.mean(m) if m else np.nan
X['E']=[enorm(r) for r in X.itertuples()]
X['g0']=(0.5*X.q_cr+0.5*.05).clip(0,.15)
def vp(e,g,n,r=.09,gf=.03):
    v,x=0.,e
    for k in range(1,n+1):
        x*=1+g+(gf-g)*k/n; v+=x/(1+r)**k
    return v+x*(1+gf)/(r-gf)/(1+r)**n
X['q3']=np.where(X.cq>=2/3,2,np.where(X.cq>=1/3,1,0)); ok=(X.E>0)&X.g0.notna()&X.cq.notna()
X['F1']=np.where(X.E>0,X.E/.09/X.cap,np.nan); 
X['F2']=[vp(e,g,10)/c if o else np.nan for e,g,c,o in zip(X.E,X.g0,X.cap,ok)]
X['F3']=[vp(e,g,(5,10,15)[q])/c if o else np.nan for e,g,c,o,q in zip(X.E,X.g0,X.cap,ok,X.q3)]
R=lambda s:s.groupby([X.m,X.y]).rank(pct=True)
ev=(X.cap+X.nd2).where(lambda s:s>0); ic=X['pat']+X.nd2; roic=np.where(ic>0,X.op/ic,np.where(X.op>0,99,np.nan)); X['roic']=roic
X['F4']=R(X.op/ev)+R(pd.Series(roic,index=X.index).where(X.op.notna()))
X['EP']=X.E/X.cap; X['GPA']=X.gp/X.as_; X['F5']=R(X.GPA)+R(X.EP)
X.to_pickle('x3.pkl')
F=[('cal','calidad'),('score','barata contra su historia (la app)'),('EP','ganancia normal / precio'),('F1','F1 lo que gana hoy'),('F2','F2 + crecimiento'),('F3','F3 + dura según la calidad'),('F4','F4 fórmula mágica'),('F5','F5 utilidad bruta + precio')]
for nom,W in (('A = app',X[X.app]),('B = otras',X[~X.app])):
    for n in (1,3,5):
        print('\n---',nom,n,'años (arriba = lo que la fórmula prefiere)'); print(pd.DataFrame([dict(medida=k,**tercios(W,c,n)) for c,k in F]).to_string(index=False))
for nom,W in (('A = app',X[X.app]),('B = otras',X[~X.app])):
    W=W[W.F3.notna()&W.score.notna()]; f=lambda c:W.groupby('y')[c].rank(pct=True)
    G=[('LISTA DE HOY: buena + barata c/historia',(W.cq>=1/3)&(W.score>=58)),('LISTA NUEVA: buena + barata F3',(W.cq>=1/3)&(f('F3')>=2/3)),('buena + barata F1',(W.cq>=1/3)&(f('F1')>=2/3)),('muy buena + barata F1',(W.cq>=2/3)&(f('F1')>=2/3)),('muy buena + barata F3',(W.cq>=2/3)&(f('F3')>=2/3)),('muy buena, cualquier precio',W.cq>=2/3),('floja + barata F1',(W.cq<1/3)&(f('F1')>=2/3)),('muy buena + cara F3',(W.cq>=2/3)&(f('F3')<1/3))]
    for n in (3,5): print('\n---',nom,n,'años'); tabla(W,G,n)
