"""v1.5.98 (análisis 1 de Guille, 05/12/2026): ETFs de un solo sector en la Diversificación Sectorial (opción A), ONs concentradas en un sector,
bonos que vencen pronto, leyenda del gráfico de Estructura, bonos TZV/TAMAR reconocidos como argentinos. Cartera armada con las posiciones de un
resumen de Balanz (solo tickers y montos, sin datos personales)."""
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ui import cartera as C, cartera_informe as CI, cartera_visual as CV  # noqa: E402
import data.etfs as DE  # noqa: E402

ok = bad = 0


def chk(c, m):
    global ok, bad
    if c:
        ok += 1
    else:
        bad += 1
        print("MAL:", m)


rows = json.load(open(os.path.join(ROOT, "data", "cache_datos.json"), encoding="utf-8"))["data"]
emp = {C.clave_tk(r["ticker"]): {"nombre": r.get("nombre"), "sector": r.get("sector"), "pais": r.get("pais"), "categoria": r.get("categoria"), "beta": r.get("beta")} for r in rows}
etfs = C.etfs_con_yahoo({C.clave_tk(e["ticker"]): e for e in DE.cargar()})


def P(t, m, tipo, vence=None):
    d = {"ticker": t, "monto": m, "tipo": tipo, "moneda": "usd"}
    if vence:
        d["vence"] = vence
    return d


pos = [P("Efectivo en pesos", 3043, "Efectivo"), P("Efectivo en dólares", 2870, "Efectivo"),
       P("AO27", 5578, "Bonos", "2027-10-29"), P("TMVE8", 975, "Bonos", "2028-01-31"), P("TTD26", 1864, "Bonos", "2026-12-15"), P("TZV27", 96, "Bonos", "2027-06-30"),
       P("TZX27", 570, "Bonos", "2027-06-30")]
pos += [P(t, m, "Cedears") for t, m in {"DIA": 135, "EEM": 562, "GLD": 88, "IEUR": 1229, "NVDA": 123, "QQQ": 35, "RSP": 305, "SPHQ": 643, "SPY": 983, "VALE": 262,
                                         "VEA": 1161, "XLB": 381, "XLC": 690, "XLE": 365, "XLF": 360, "XLI": 927, "XLK": 732, "XLP": 1625, "XLRE": 382, "XLU": 752,
                                         "XLV": 1799, "XLY": 773}.items()]
pos += [P(t, m, "Corporativos") for t, m in {"IRCPO": 1166, "PLC4O": 1037, "TLCPO": 1011, "TSC4O": 982, "TTCAO": 2051, "VSCVO": 1078, "VSCXO": 950, "YM34O": 2433,
                                              "YM44O": 955, "YMCXO": 1081}.items()]
res = C.analizar(pos, 65, "Conservador", emp, etfs)
res["hoy"] = datetime.date(2026, 12, 4)

# 1) sectores: los 11 ETFs sectoriales cuentan (antes: solo NVDA y VALE = 68% Cíclico / 32% Sensible / 0% Defensivo)
s = res["super"]
chk(abs(s["defensivo"] - 45.5) < 1 and abs(s["sensible"] - 30.9) < 1 and abs(s["ciclico"] - 23.5) < 1, f"supersectores con los ETFs sectoriales: {s}")
chk(abs(res["sector_ubicado_pct"] - 64.5) < 1, "se ubica el 64,5% de la Renta Variable (acciones + ETFs de un sector)")
chk(C.sector_de_etf("XLV") == "Salud" and C.sector_de_etf("SPY", etfs) is None, "XLV es Salud; SPY es amplio")
sec = dict(C.devolucion(res, 65, "Conservador", "Gabriela"))
todo = " ".join(" ".join(v) for v in sec.values())
concl = " ".join(sec["Conclusiones finales"])
chk("Sumar empresas defensivas" not in concl and "además de Materiales Básicos" not in concl, "ya no pide sumar defensivas ni otros sectores además de Materiales")
chk("**Tus empresas y ETFs están muy bien repartidos entre los supersectores**" in todo, "v1.5.102: con acciones y ETFs sectoriales, texto de Guille")
chk("Este punto mira" not in todo and "no entran porque" not in todo, "v1.5.99: sin la frase que Guille no pidió")
chk("19 ETFs de Renta Variable" in todo, "los ETFs se cuentan como de Renta Variable (GLD va en Oro)")

# 2) ONs concentradas en Energía (8 de 10, 83%)
chk(C.emisor_on("YMCXO") == ("YPF", "Energía") and C.emisor_on("ZZ12O") is None and C.emisor_on("AAPL") is None, "emisor por código de BYMA, sin adivinar")
chk("se concentran en el sector **Energía**: el ==82,9%==" in todo and "TTCAO" in todo, "aviso de ONs concentradas en Energía")
chk("sumar Obligaciones Negociables de otros sectores además de Energía" in concl, "ajuste de ONs en las conclusiones")

# 3) bonos que vencen pronto
chk("**TTD26 vence el 15/12/2026** (dentro de 11 días)" in todo and "==5,2%== de lo invertido" in todo, "aviso de TTD26 que vence pronto")
res2 = dict(res, hoy=datetime.date(2026, 10, 1))
chk("vence el" not in " ".join(" ".join(v) for v in dict(C.devolucion(res2, 65, "Conservador", "Gabriela")).values()), "sin aviso si falta más de un mes")
chk(C.vencimiento_de("BONO NACION TASA DUAL 15/12/26 $ CG") == datetime.date(2026, 12, 15) and C.vencimiento_de("VTO. 31/01/2028") == datetime.date(2028, 1, 31)
    and C.vencimiento_de("Notes due 2033") is None, "lectura de la fecha de vencimiento")

# 4) bonos argentinos nuevos y geografía sin «Sin ubicar»
chk(C.subtipo_rf("TMVE8") == "ar" and C.subtipo_rf("TZV27") == "ar", "TMVE8 y TZV27 son bonos argentinos")
chk("Sin ubicar" not in todo and abs(res["geo"]["argentina"] - 60.5) < 1, "Argentina 61% sin posiciones sin ubicar")

# 5) leyenda del gráfico de Estructura
chk(C.leyenda_estructura(res) == "Porcentajes sobre lo invertido. No se contempla la liquidez.", "leyenda de Guille")
h = CV.visual_html(res, 65, "Conservador", "Gabriela", "04/12/2026", None)
chk("Porcentajes sobre lo invertido. No se contempla la liquidez." in h, "leyenda en pantalla")
pdf = CI.pdf_informe(res, 65, "Conservador", nombre="Gabriela", hoy=datetime.date(2026, 12, 4))
try:
    import io
    from pypdf import PdfReader
    tx = "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)
    chk("Porcentajes sobre lo invertido. No se contempla la liquidez." in tx, "leyenda en el PDF")
    chk("Portfolio de" not in tx, "encabezados sin «Portfolio de» (solo la fecha)")
except ImportError:
    pass
sin_liq = C.analizar([q for q in pos if q["tipo"] != "Efectivo"], 65, "Conservador", emp, etfs)
chk(C.leyenda_estructura(sin_liq) == "", "sin liquidez no va la leyenda")

# v1.5.99 (Guille): con menos del 25% de la Renta Variable ubicado por sector, no hay conclusiones de sectores
amplia = [P("SPY", 5000, "Cedears"), P("VEA", 3000, "Cedears"), P("VALE", 262, "Cedears"), P("NVDA", 123, "Cedears"), P("AO27", 4000, "Bonos")]
ra = C.analizar(amplia, 65, "Conservador", emp, etfs)
sa = dict(C.devolucion(ra, 65, "Conservador", "X"))
ta = " ".join(sa["Diversificación sectorial"])
ca = " ".join(sa["Conclusiones finales"])
chk(ra["sector_ubicado_pct"] < C.SECTOR_MIN_UBICADO, "la cartera de prueba tiene poco ubicado por sector")
chk("La mayor parte de tu Renta Variable está en ETFs amplios, que ya vienen diversificados entre sectores. El resto de tus posiciones (acciones sueltas y ETFs de un solo sector) son apenas el =="
    in ta and "daría una idea equivocada de cómo está ponderada tu cartera." in ta, "v1.5.103: texto de Guille con el % ubicado")
chk(C.tortas(ra)["super"] == [] and C.tortas(ra)["gics"] == [], "v1.5.102: con menos del 25% ubicado, sin tortas de sectores")
chk("Sumar empresas" not in ca and "Considerar otros sectores" not in ca and "muy bien repartid" not in ca, "sin conclusiones de sectores")
# v1.5.100 (Guille): con solo ETFs, «Tus empresas (vía ETFs) están muy bien repartidas…»
solo_etf = [P(t, m, "Cedears") for t, m in {"RSP": 211, "SPHQ": 163, "SPY": 181, "VEA": 246, "XLC": 138, "XLE": 66, "XLF": 121, "XLI": 71, "XLK": 123, "XLP": 311,
                                             "XLRE": 98, "XLU": 141, "XLV": 350, "XLY": 154}.items()] + [P("AO27", 2072, "Bonos")]
rs = C.analizar(solo_etf, 50, "Moderado", emp, etfs)
ss = dict(C.devolucion(rs, 50, "Moderado", "X"))
chk("**Tus empresas (vía ETFs) están muy bien repartidas entre los supersectores**" in " ".join(ss["Diversificación sectorial"])
    and "**Tus empresas (vía ETFs) están muy bien repartidas** entre los supersectores." in " ".join(ss["Conclusiones finales"]), "texto de Guille con solo ETFs")
chk("(vía ETFs)" not in todo, "con acciones sueltas sigue «Tus empresas»")
# v1.5.101 (Guille): sector que falta, XME / URA, texto de «Sin ubicar»
chk("De los 11 sectores, el único que no tenés es **Materiales Básicos**." in " ".join(ss["Diversificación sectorial"])
    and "Considerar sumar empresas o ETFs del sector Materiales Básicos." in " ".join(ss["Conclusiones finales"]), "sector que falta (Materiales Básicos)")
chk("De los 11 sectores" not in todo, "Gabriela tiene los 11 sectores: sin aviso")
chk(C.sector_de_etf("XME") == "Materiales Básicos" and C.sector_de_etf("URA") == "Energía", "XME = Materiales Básicos, URA = Energía")
rx = C.analizar([P("SPY", 1000, "Cedears"), P("XYZ Corp", 50, "Acciones"), P("AO27", 500, "Bonos")], 50, "Moderado", emp, etfs)
tx_g = " ".join(dict(C.devolucion(rx, 50, "Moderado", "X")).get("Diversificación geográfica", []))
chk("Si nos indicás el país en el paso 3 («Esto es lo que leímos»), lo afinamos." in tx_g and "Excel" not in tx_g, "texto de «Sin ubicar» aprobado por Guille")
# v1.5.102: Beta bajo con perfil Agresivo (Guille: que no choque con el Objetivo por edad)
rb = dict(res, beta={"valor": 0.82, "cubierto_pct": 100.0})
tb = " ".join(dict(C.devolucion(rb, 55, "Agresivo", "X")).get(C.TIT_BETA, []))
chk("Según el objetivo para tu edad y perfil de riesgo, es un dato para tener en cuenta." in tb and "busca más crecimiento" not in tb, "frase del Beta de Guille")

# v1.5.102: Tenencias de INVIU (Excel con fórmulas sin el resultado guardado: el monto sale de cantidad × precio y el TC MEP del archivo)
import io as _io
import openpyxl
wb = openpyxl.Workbook()
ws = wb.active
for fila in [[None], ["Fecha de solicitud:", "30/11/2026"], ["TC USD MEP:", 1659.356], ["TC USD CCL:", 1757.598], [None], ["Tenencias en Portfolio"],
             ["Tipo de Activo: Moneda"], ["Ticker", "Nombre", "Cantidad", "Garantía", "Disponibles", "Moneda", "Precio actual", "Monto $", "Equivalente U$S"],
             ["ARS", "Pesos", "=SUM(D9:E9)", 0, 7354.4375, "ARS", 1, "=C9*G9", "=C9*G9/B3"], ["USD", "Dólar", "=SUM(D10:E10)", 0, 100.4, "ARS", 1659.356, "=1", "=1"],
             ["Tipo de Activo: Bonos"], ["Ticker", "Nombre", "Cantidad", "Garantía", "Disponibles", "Moneda", "Precio actual", "Monto $", "Equivalente U$S"],
             ["AO27", "USD BONO TESORO NACIONAL 6% Vto. 29/10/2027", "=1", 0, 1019, "ARS", 1688, "=1", "=1"],
             ["YM34O", "YPF SA Vto. 17/01/2034", "=1", 0, 1000, "ARS", 1726.5, "=1", "=1"],
             ["Tipo de Activo: Cedear"], ["Ticker", "Nombre", "Cantidad", "Garantía", "Disponibles", "Moneda", "Precio actual", "Monto $", "Equivalente U$S"],
             ["XLV", "THE HEALTH CARE SELECT SECTOR SPDR FUND", "=1", 0, 51, "ARS", 11100, "=1", "=1"]]:
    ws.append(fila)
bio = _io.BytesIO()
wb.save(bio)
pi, ni = C.leer_archivo_info("Tenencias.xlsx", bio.getvalue())
dpi = {p["ticker"]: p for p in pi}
chk(len(pi) == 5 and abs(dpi["AO27"]["monto"] - 1019 * 1688 / 1659.356) < 0.05 and dpi["AO27"]["tipo"] == "Bonos" and dpi["AO27"].get("vence") == "2027-10-29",
    "INVIU: bono con monto, tipo y vencimiento")
chk(dpi["YM34O"]["tipo"] == "Obligación negociable" and C.subtipo_rf("YM34O", dpi["YM34O"]["tipo"]) == "on", "INVIU: la ON se reconoce aunque venga en «Bonos»")
chk(abs(dpi["Efectivo en dólares"]["monto"] - 100.4) < 0.01 and dpi["Efectivo en pesos"]["tipo"] == "Efectivo" and dpi["XLV"]["tipo"] == "Cedear", "INVIU: efectivo y CEDEARs")
chk(C.sector_de_etf("SMH") == "Tecnología", "v1.5.103: SMH = Tecnología")
chk(C.emisor_on("PN42O") == ("Pan American Energy", "Energía") and C.emisor_on("DNC7O")[1] == "Servicios Públicos" and C.emisor_on("RUCDO")[1] == "Servicios Públicos",
    "v1.5.105: Pan American Energy (Energía), Edenor y MSU Energy (Servicios Públicos)")
chk(C.emisor_on("MR46O") == ("Generación Mediterránea", "Servicios Públicos"), "v1.5.106: Generación Mediterránea = Servicios Públicos")
_c = C.clasificar(P("AAPL.E", 100, "Acciones"), emp, etfs)
_b = C.clasificar(P("BA.C", 100, "Acciones"), emp, etfs)
chk(_c["fuente"] == "empresa" and _c["ticker"] == "AAPL" and "Bank of America" in str((_b.get("info") or {}).get("nombre")),
    "v1.5.106: «AAPL.E» se reconoce como AAPL y «BA.C» sigue siendo Bank of America")
# v1.5.107 (Guille): SCHD es ETF solo para la evaluación; atomización con más de 40 empresas + ETFs; emisores y bonos del informe de Inviu
_s = C.clasificar(P("SCHD.E", 100, "Acciones"), emp, etfs)
chk(_s["fuente"] == "etf" and _s["ticker"] == "SCHD" and C._geo_de(_s, etfs) == "usa", "v1.5.107: SCHD (y SCHD.E) = ETF de USA en la evaluación")
chk("SCHD" not in {C.clave_tk(e["ticker"]) for e in DE.cargar()}, "v1.5.107: SCHD no entra en la tabla de ETFs")
_emps = [k for k, v in emp.items() if str(v.get("pais") or "").lower() in ("united states", "estados unidos")][:35]
_rv = [P(k, 100, "Cedears") for k in _emps] + [P(k, 100, "Cedears") for k in ("SPY", "QQQ", "VIG", "XLE", "XLV", "SCHD")]
_ra = C.analizar(_rv, 45, "Moderado", emp, etfs)
_dv = dict(C.devolucion(_ra, 45, "Moderado", "X"))
_txt = " ".join(_dv["Diversificación sectorial (detalle GICS)"]) + " ".join(_dv["Conclusiones finales"])
chk(f"Tu Renta Variable tiene **{len(_emps) + 6} posiciones** ({len(_emps)} empresas y 6 ETFs)" in _txt and "Considerar agrupar las posiciones más chicas" in _txt,
    "v1.5.107: aviso de atomización con más de 40 posiciones")
_rb = C.analizar(_rv[:30] + _rv[-6:], 45, "Moderado", emp, etfs)
chk("agrupar las posiciones" not in str(C.devolucion(_rb, 45, "Moderado", "X")), "v1.5.107: con 36 posiciones no hay aviso de atomización")
chk(all(C.emisor_on(t)[1] == s for t, s in (("RCCJC", "Consumo Básico"), ("LOC3D", "Materiales Básicos"), ("LMS7D", "Materiales Básicos"), ("NPCAD", "Servicios Públicos"),
    ("TBC6O", "Servicios Públicos"), ("HBC4C", "Finanzas"), ("BACAC", "Finanzas"), ("MTCGC", "Consumo Básico"), ("SNS9O", "Consumo Básico"), ("ARC1C", "Industria"), ("CLSIC", "Industria"))),
    "v1.5.107: emisores de ONs del informe de Inviu")
chk(all(C.subtipo_rf(t) == "ar" for t in ("BPA7D", "BPY6D", "SF27D", "CH24D", "SA24D", "BA27", "GE30", "TO26", "D16E6", "PMM29")),
    "v1.5.107: BOPREAL, provincias, Globales en euros, Bonte y letras dólar linked = Renta Fija Argentina (no ONs)")
# v1.5.108 (Guille): Capex = Energía, Cresud = Industria (conglomerado); aviso de ONs largas (70% o más vence en más de 7 años)
chk(C.emisor_on("CAC5C")[1] == "Energía" and C.emisor_on("CS38D")[1] == "Industria", "v1.5.108: Capex = Energía y Cresud = Industria")
import datetime as _dt
# v1.5.108 (regla de Guille): Renta Fija con vencimiento en más de 5 años (solo la que tiene fecha) por encima del 50% de la Renta Fija
_rfs = [P("YM34O", 400, "Obligaciones negociables", vence="2034-01-17"), P("GD38", 200, "Bonos", vence="2038-01-09"),
        P("PN42O", 300, "Obligaciones negociables", vence="2027-04-17"), P("ZZZ1O", 100, "Obligaciones negociables"), P("SPY", 1000, "Cedears")]
_rl = C.analizar(_rfs, 45, "Moderado", emp, etfs); _rl["hoy"] = _dt.date(2026, 12, 5)
_dl = dict(C.devolucion(_rl, 45, "Moderado", "X"))
chk(round(C.rf_largo(_rl)["pct"]) == 60 and C.RF_LARGO_TXT in " ".join(_dl["Estructura de tu cartera"]) and "plazos largos" not in " ".join(_dl["Conclusiones finales"]),
    "v1.5.108: observación de Renta Fija larga (60%, gobierno + corporativa), solo en Estructura")
_rfs[0] = P("YM34O", 300, "Obligaciones negociables", vence="2034-01-17"); _rfs[3] = P("ZZZ1O", 200, "Obligaciones negociables")
_rl = C.analizar(_rfs, 45, "Moderado", emp, etfs); _rl["hoy"] = _dt.date(2026, 12, 5)
chk(round(C.rf_largo(_rl)["pct"]) == 50 and "plazos largos" not in str(C.devolucion(_rl, 45, "Moderado", "X")),
    "v1.5.108: con 50% justo (y la ON sin fecha no cuenta como larga) no hay observación")
# v1.5.109: lista de ONs y bonos de Guille (Club FCI, 06/12/2026) en data/rf_argentina.json
_tb = C.rf_tabla()
chk(len(_tb) > 600 and _tb["AEC3O"]["emisor"] == "AES Argentina Generación", "v1.5.109: la lista de ONs y bonos se lee")
chk(C.emisor_on("AEC3O") == ("AES Argentina Generación", "Servicios Públicos") and C.emisor_on("AERDO")[0] == "Aeropuertos Argentina 2000",
    "v1.5.109: AEC3O es AES (no Aeropuertos) y AERDO sigue siendo Aeropuertos")
chk(C.emisor_on("HJCLO") == ("John Deere Credit", "Finanzas") and C.emisor_on("MIC6O") == ("Mirgor", "Consumo Discrecional") and C.emisor_on("PQCSO")[1] == "Materiales Básicos"
    and C.emisor_on("LQC1O")[1] == "Materiales Básicos" and C.emisor_on("FPC1O")[1] == "Industria" and C.emisor_on("PECNO") is None,
    "v1.5.109: sectores de Guille (Mirgor, PCR, Fiplasto…); Tango Energy sin sector")
chk(all(C.subtipo_rf(x) == "ar" for x in ("AN29", "BA7DD", "BB37D", "BDC33", "SJO35", "PBA27", "BPA8D", "S24DD")), "v1.5.109: soberanos, provincias y BOPREAL de la lista = Renta Fija Argentina")
chk(C.subtipo_rf("BPCXD") == "on" and C.subtipo_rf("PBS2M") == "on", "v1.5.109: ONs de Supervielle y Promedon son ONs")
_c = C.clasificar(P("TTCAO", 100, ""), emp, etfs)
chk(_c["clase"] == "rf" and C.vence_tabla("TTCAO") == "2033-01-22", "v1.5.109: ON de la lista sin tipo = Renta Fija, con su vencimiento")
_rl = C.analizar([P("TTCAO", 600, "Obligaciones negociables"), P("PN42O", 400, "Obligaciones negociables"), P("SPY", 1000, "Cedears")], 45, "Moderado", emp, etfs)
_rl["hoy"] = _dt.date(2026, 12, 6)
chk(round(C.rf_largo(_rl)["pct"]) == 60, "v1.5.109: la fecha de la lista cuenta para la Renta Fija larga cuando el broker no la trae")
# v1.5.111 (texto de Guille, 07/12/2026): sectores que faltan con exposición indirecta por ETFs de mercado amplio
_sin = [k for k, v in emp.items() if C.GICS_DE.get(v.get("sector")) not in (None, "Industria", "Energía")
        and str(v.get("pais") or "").lower() in ("united states", "estados unidos")]
_por_g = {}
for k in _sin:
    _por_g.setdefault(C.GICS_DE.get(emp[k]["sector"]), k)
_rv = [P(k, 300, "Cedears") for k in _por_g.values()] + [P(k, 300, "Cedears") for k in ("XLB", "XLRE", "XLU")]
_rv += [P(k, m, "Cedears") for k, m in (("SPY", 1430), ("IEUR", 460), ("VEA", 300), ("RSP", 190), ("QQQ", 150), ("ARKK", 120))]
_ri = C.analizar(_rv, 45, "Moderado", emp, etfs)
_di = dict(C.devolucion(_ri, 45, "Moderado", "X"))
_ti = " ".join(_di["Diversificación sectorial"])
chk("Si bien no tenés exposición directa, los ETFs amplios como SPY, IEUR, VEA, RSP y QQQ te exponen en forma indirecta a los dos, y ARKK, a Industria." in _ti,
    "v1.5.111/112: amplios de mayor a menor peso «a los dos» y el temático ARKK (tiene Industria, no Energía) aparte")
def _frase(extra):
    rv = [P(k, 300, "Cedears") for k in _por_g.values()] + [P(k, 300, "Cedears") for k in ("XLB", "XLRE", "XLU")] + [P(k, m, "Cedears") for k, m in extra]
    r = C.analizar(rv, 45, "Moderado", emp, etfs)
    return " ".join(dict(C.devolucion(r, 45, "Moderado", "X"))["Diversificación sectorial"])
chk("los ETFs amplios como SPY, VEA y QQQ te exponen en forma indirecta a los dos, e ITA, a Industria." in _frase((("SPY", 1430), ("VEA", 300), ("QQQ", 150), ("ITA", 200))),
    "v1.5.112: ejemplo aprobado por Guille (ITA aparte, «e ITA, a Industria»)")
chk("los ETFs amplios como SPY y VEA te exponen" in _frase((("SPY", 1430), ("VEA", 300), ("GDX", 200))), "v1.5.112: GDX no tiene Industria ni Energía: no se nombra")
chk("Si bien no tenés exposición directa, ITA te expone en forma indirecta a Industria." in _frase((("ITA", 200),)), "v1.5.112: sin ETFs de mercado amplio, frase adaptada (Guille)")
chk("TQQQ" not in _frase((("SPY", 1430), ("TQQQ", 200))), "v1.5.112: los apalancados no se nombran (Guille)")
chk("Considerar sumar empresas o ETFs" in " ".join(_di["Conclusiones finales"]), "v1.5.111: el ajuste del sector que falta se queda")
# v1.5.113 (textos y regla de Guille, 07/12/2026): advertencia por ETFs apalancados e inversos
_ra = C.analizar([P("SPY", 5000, "Cedears"), P("TQQQ", 30, "Cedears"), P("SH", 20, "Cedears"), P("VXX", 10, "Cedears")], 45, "Moderado", emp, etfs)
_da = dict(C.devolucion(_ra, 45, "Moderado", "X"))
_ea, _ca = _da["Estructura de tu cartera"], _da["Conclusiones finales"]
chk(_ea[-4].startswith("Tenés ETFs apalancados (TQQQ). Estos productos buscan multiplicar el resultado del día del índice en cuestión")
    and _ea[-3].startswith("Tenés ETFs inversos (SH). Estos productos buscan dar el resultado opuesto")
    and _ea[-2] == "Tenés ETFs de volatilidad (VXX). Estos productos siguen contratos de futuros sobre el índice de volatilidad (VIX) que van renovando todo el tiempo. Por eso, a lo largo de meses o años pueden perder valor aunque el VIX no cambie. Están pensados para plazos cortos, no para mantener a largo plazo."
    and _ea[-1].startswith("__Nota 1: La cartera teórica"),
    "v1.5.113: advertencias (apalancados, inversos, volatilidad) al final de Estructura, justo antes de la Nota (Guille)")
_aj = [x for x in _ca if x[:1].isdigit()]
_nb = sum(1 for x in _aj if "**" in x.split(". ", 1)[1][:3])
chk(any("Considerar si los ETFs apalancados, inversos o de volatilidad (TQQQ, SH y VXX) siguen teniendo sentido en tu cartera de largo plazo." in x for x in _aj),
    "v1.5.113: ajuste en las Conclusiones")
chk("apalancados, inversos o de volatilidad" in _aj[-1], "07/12 (Guille): el ajuste de apalancados, inversos o de volatilidad va al final")
chk("apalancados" not in str(C.devolucion(C.analizar([P("SPY", 5000, "Cedears")], 45, "Moderado", emp, etfs), 45, "Moderado", "X")), "v1.5.113: sin apalancados ni inversos, no aparece")
_dv = C.devolucion(C.analizar([P("SPY", 5000, "Cedears"), P("VXX", 10, "Cedears")], 45, "Moderado", emp, etfs), 45, "Moderado", "X")
chk("Considerar si los ETFs apalancados, inversos o de volatilidad (VXX)" in str(_dv) and "ETFs apalancados (" not in str(_dv),
    "v1.5.113: solo VXX → su advertencia y el ajuste nombra siempre los tres tipos (Guille)")
# 07/12/2026 (Guille): nota de los ETFs amplios debajo de la de Morningstar, plazo largo en las Conclusiones (D2 + D3) y orden de la devolución
_rs = C.analizar([P("XLP", 340, "Cedears"), P("XLV", 340, "Cedears"), P("XLU", 165, "Cedears"), P("XLK", 131, "Cedears"), P("XLY", 151, "Cedears"), P("XLC", 138, "Cedears"),
                  P("XLF", 90, "Cedears"), P("XLB", 70, "Cedears"), P("XLRE", 67, "Cedears"), P("XLE", 66, "Cedears"), P("XLI", 63, "Cedears"),
                  P("IEUR", 230, "Cedears"), P("VEA", 228, "Cedears"), P("IVV", 182, "Cedears"),
                  P("YM34O", 1040, "Obligación negociable"), P("TSC4O", 990, "Obligación negociable"), P("VSCXO", 964, "Obligación negociable"), P("IRCPO", 995, "Obligación negociable"),
                  P("AO27", 1036, "Bonos"), P("GLD", 99, "Cedears")], 58, "Moderado", emp, etfs)
_rs["hoy"] = datetime.date(2026, 12, 7)
_ds = dict(C.devolucion(_rs, 58, "Moderado", "X"))
_ss = _ds["Diversificación sectorial"]
_im = [i for i, x in enumerate(_ss) if x.startswith("__Nota 3: Morningstar")][0]
chk(_ss[_im + 1] == "__Nota 4: Los ETFs amplios (como IEUR, VEA e IVV) no se consideran para el cálculo de la diversificación sectorial.__", "nota de los ETFs amplios de la cartera, debajo de Morningstar")
_ac = [x.split(". ", 1)[1] for x in _ds["Conclusiones finales"] if x[:1].isdigit()]
_i1 = [i for i, x in enumerate(_ac) if x.startswith("Considerar sumar Obligaciones Negociables")][0]
chk(_ac[_i1 - 1].startswith(("Aumentar progresivamente", "Ir acercando", "Si tenés la opción")) and _ac[_i1 + 1] == C.RF_LARGO_AJUSTE and "La mayor parte de tu Renta Fija es de plazo largo**" not in str(_ac),
    "Conclusiones: ponderación, ONs y el plazo largo en un solo punto («M2», orden de la devolución)")
chk("**Por qué:** la mayor parte de tu Renta Fija es de plazo largo (vencimientos a más de 5 años); si la cobrás al vencimiento no te afecta" in C.RF_LARGO_AJUSTE, "M2: texto aprobado")
chk(any(x.startswith("##Comparada") and x.endswith("esto es lo que vemos:") for x in _ds["Conclusiones finales"]), "frase sin «en orden de importancia»")
chk("no se consideran para el cálculo" not in str(C.devolucion(C.analizar([P("XLP", 300, "Cedears"), P("XLV", 300, "Cedears")], 45, "Moderado", emp, etfs), 45, "Moderado", "X")),
    "sin ETFs amplios, sin la nota")
# 07/12/2026 (Guille): notas numeradas de corrido en todo el informe
_todas = [x for _, ps in C.devolucion(_rs, 58, "Moderado", "X") for x in ps if x.startswith("__Nota")]
chk([x.split(":")[0] for x in _todas] == [f"__Nota {i}" for i in range(1, len(_todas) + 1)] and len(_todas) >= 4, f"notas numeradas 1..{len(_todas)}")
# nota corta «como especificamos anteriormente» cuando no salen las tortas de sectores (pocas posiciones ubicadas)
_dc = dict(C.devolucion(C.analizar([P("SPY", 5000, "Cedears"), P("XLV", 100, "Cedears")], 45, "Moderado", emp, etfs), 45, "Moderado", "X"))
chk(any(x.endswith(": Los ETFs amplios, como especificamos anteriormente, no se consideran para el cálculo de la diversificación sectorial.__") for x in _dc["Diversificación sectorial"]),
    "nota corta sin tortas de sectores")
# «L1»: 0,1% a 0,4% de liquidez → «Tenés apenas X»; 0,0% → «No tenés liquidez cargada»
_l1 = " ".join(dict(C.devolucion(C.analizar([P("SPY", 6000, "Cedears"), P("Efectivo en dólares", 5, "Efectivo")], 45, "Moderado", emp, etfs), 45, "Moderado", "X"))["Liquidez"])
chk("Tenés apenas ==0,1%== de liquidez. Es una decisión completamente tuya" in _l1 and "No tenés liquidez cargada" not in _l1, "L1: 0,1% de liquidez")
_l0 = " ".join(dict(C.devolucion(C.analizar([P("SPY", 6000, "Cedears")], 45, "Moderado", emp, etfs), 45, "Moderado", "X"))["Liquidez"])
chk("No tenés liquidez cargada." in _l0, "L1: sin liquidez")
# «C1»: con 0% de cripto y referencia con cripto, entra en el ajuste de ponderación
_c1 = str(C.devolucion(C.analizar([P("SPY", 6000, "Cedears"), P("AO27", 800, "Bonos")], 55, "Agresivo", emp, etfs), 55, "Agresivo", "X"))
chk("Aumentar progresivamente la ponderación de Renta Fija, Oro y Criptoactivos." in _c1 and "En una posición pequeña, los criptoactivos pueden sumar crecimiento" in _c1, "C1: cripto en el ajuste")
# «R2»: ONs por emisor (también con una sola ON)
_r2 = C.devolucion(C.analizar([P("SPY", 3000, "Cedears"), P("YM34O", 600, "Obligación negociable"), P("YMCXO", 500, "Obligación negociable"), P("TLCQO", 300, "Obligación negociable")],
                              45, "Moderado", emp, etfs), 45, "Moderado", "X")
_r2e = " ".join(dict(_r2)["Estructura de tu cartera"])
chk("Tus Obligaciones Negociables se concentran en un solo emisor: el ==78,6%== de lo que tenés en ONs es de YPF (YM34O y YMCXO)." in _r2e
    and "se concentran en el sector **Energía**" in _r2e, "R2: emisor y sector, los dos")
_r2c = [x for x in dict(_r2)["Conclusiones finales"] if x[:1].isdigit()]
_ion = [i for i, x in enumerate(_r2c) if "de otros sectores además de Energía" in x][0]
chk("Considerar sumar Obligaciones Negociables de otros emisores." in _r2c[_ion + 1], "R2: ajuste del emisor después del de sector")
_r21 = " ".join(dict(C.devolucion(C.analizar([P("SPY", 3000, "Cedears"), P("TSC4O", 900, "Obligación negociable")], 45, "Moderado", emp, etfs), 45, "Moderado", "X"))["Estructura de tu cartera"])
chk("el ==100,0%== de lo que tenés en ONs es de TGS (TSC4O)" in _r21, "R2: también con una sola ON")
# «P2» (Guille, 07/12/2026): con Oro de menos y Renta Fija de más salen los dos ajustes de ponderación
_p2 = [x.split(". ", 1)[1] for x in dict(C.devolucion(C.analizar([P("SPY", 5200, "Cedears"), P("AO27", 4200, "Bonos"), P("GLD", 240, "Cedears"), P("IBIT", 320, "Cedears")],
                                                                    55, "Agresivo", emp, etfs), 55, "Agresivo", "X"))["Conclusiones finales"] if x[:1].isdigit()]
_ip = [i for i, x in enumerate(_p2) if x.startswith("Aumentar progresivamente la ponderación de Oro")]
chk(_ip and _p2[_ip[0] + 1] == "Ir acercando de a poco la ponderación de Renta Fija a la de la cartera de referencia. **Por qué:** acercarla a la de referencia le da más lugar al crecimiento del capital, algo acorde a tu momento como inversor.",
    "P2: «Aumentar Oro» y «Ir acercando Renta Fija»")
# 07/12/2026 (Guille): ajuste de Argentina solo si viene de la Renta Variable (acciones argentinas > 20% de la RV), también con Estados Unidos bajo
_ga = [x.split(". ", 1)[1] for x in dict(C.devolucion(C.analizar([P("GGAL", 3000, "Acciones"), P("YPFD", 1000, "Acciones"), P("SPY", 4000, "Cedears"), P("AO27", 3000, "Bonos")],
                                                                    40, "Moderado", emp, etfs), 40, "Moderado", "X"))["Conclusiones finales"] if x[:1].isdigit()]
chk(any(x.startswith("Ir llevando parte de lo invertido en Argentina hacia otros países desarrollados (Estados Unidos, Europa, Japón, Canadá).") for x in _ga),
    "Argentina: con acciones argentinas > 20% de la RV sale el ajuste")
_gb = str(C.devolucion(C.analizar([P("SPY", 3000, "Cedears"), P("AO27", 3000, "Bonos"), P("AL30", 3000, "Bonos"), P("YM34O", 2000, "Obligación negociable")], 40, "Moderado", emp, etfs), 40, "Moderado", "X"))
chk("Ir llevando parte de lo invertido en Argentina" not in _gb and "Darle más lugar a Estados Unidos" in _gb, "Argentina alta por Renta Fija: sin ajuste de Argentina")
# 07/12/2026 (Guille): Renta Fija argentina > 20% de la RF → primer ajuste de la Renta Fija, bonos con grado de inversión
_gf = [x.split(". ", 1)[1] for x in dict(C.devolucion(C.analizar([P("SPY", 3000, "Cedears"), P("AO27", 1000, "Bonos"), P("YM34O", 600, "Obligación negociable"),
                                                                   P("YMCXO", 500, "Obligación negociable")], 40, "Moderado", emp, etfs), 40, "Moderado", "X"))["Conclusiones finales"] if x[:1].isdigit()]
_ig = [i for i, x in enumerate(_gf) if x.startswith("Si tenés la opción, considerar derivar parte de tu Renta Fija argentina hacia bonos soberanos y corporativos con grado de inversión (por ejemplo")]
_io = [i for i, x in enumerate(_gf) if "Obligaciones Negociables de otros" in x]
chk(_ig and _io and _ig[0] < min(_io), "RF argentina: ajuste de grado de inversión, primero de la Renta Fija")
chk("considerar derivar parte de tu Renta Fija argentina" not in str(C.devolucion(C.analizar([P("SPY", 3000, "Cedears"), P("BND", 2000, "Cedears")], 40, "Moderado", emp, etfs), 40, "Moderado", "X")),
    "sin Renta Fija argentina, sin el ajuste")
# v1.5.104 (Guille): las partes de la liquidez suman el total que se muestra
rl = C.analizar([P("Fondo MM", 1740, "Money Market"), P("Efectivo en pesos", 1620, "Efectivo"), P("SPY", 4000, "Cedears"), P("AO27", 2640, "Bonos")], 50, "Moderado", emp, etfs)
tl = " ".join(dict(C.devolucion(rl, 50, "Moderado", "X"))["Liquidez"])
import re as _re
_tot = round(float(_re.search(r"Tenés ==([\d,]+)%== de liquidez", tl).group(1).replace(",", ".")) * 10)
_partes = [round(float(x.replace(",", ".")) * 10) for x in _re.findall(r"\(([\d,]+)%\)", tl.split("Esa liquidez está en")[1].split(". ")[0])]
chk(_tot == sum(_partes), f"liquidez: {_tot / 10}% = suma de las partes {_partes}")
print(f"OK {ok} MAL {bad}")
sys.exit(1 if bad else 0)
