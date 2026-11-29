import sys; sys.path.insert(0, "/tmp/claude-0/-home-user-TODO-CEDEAR/7c37991f-5c1f-5c83-9ebd-d8ce4b904e42/scratchpad/herramientas")
import base as B
d = B.datos(); res, e1, e3 = B.calcular()
for t in ("AIG","TRV","IBKR","BX"):
    r3 = B.V1.calcular(e3[t])
    out=[t, "hoy", r3["score"], B.capa(d["cache"][t], res[t]["historial"], r3, B.OP1)[0], B.capa(d["cache"][t], res[t]["historial"], r3, B.OP2)[0]]
    for s in (120, 50):
        e = dict(e3[t]); e["solvencia"]=s; e["solvencia_requisito"]=100
        r = B.V1.calcular(e)
        out += [f"solv{s}", r["score"], B.capa(d["cache"][t], res[t]["historial"], r, B.OP1)[0], B.capa(d["cache"][t], res[t]["historial"], r, B.OP2)[0]]
    print(out)
