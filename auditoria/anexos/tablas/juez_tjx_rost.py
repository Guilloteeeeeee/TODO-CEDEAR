import json
SCR="/tmp/claude-0/-home-user-TODO-CEDEAR/7c37991f-5c1f-5c83-9ebd-d8ce4b904e42/scratchpad"
est=json.load(open(SCR+"/repo/data/historico/estados.json"))
for t in ("TJX","ROST"):
    e=est.get(t) or est.get("datos",{}).get(t)
    if e is None:
        print(t,"sin", list(est.keys())[:5]); continue
    # buscar dividendos pagados por año
    def walk(o,path=""):
        if isinstance(o,dict):
            for k,v in o.items():
                if "ividend" in str(k):
                    print(t,path+"/"+str(k), str(v)[:300])
                walk(v,path+"/"+str(k))
    walk(e)
