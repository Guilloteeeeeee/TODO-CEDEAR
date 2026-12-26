"""
Baja de Yahoo Finance, para cada empresa, los datos que usan las solapas de la pagina de la empresa (dividendos, directivos, accionistas, calendario y estados
financieros con los 4 ultimos trimestres) y busca la foto del CEO en Wikipedia. Todo se guarda en data/paquetes_yahoo.json. NO cambia el cache ni los puntajes.
La app usa este archivo cuando Yahoo no responde desde la nube (pasa seguido: Yahoo limita los pedidos de las IP compartidas).

Uso (desde la carpeta del proyecto):
    python bajar_paquetes_yahoo.py            (todas las empresas, unos 20 a 30 minutos)
    python bajar_paquetes_yahoo.py NVDA AMD   (solo esas)

Una empresa a la vez, con pausa; se guarda de a poco (si lo cortas, lo ya bajado queda). Si Yahoo empieza a rechazar, se frena y lo dice.
"""
import datetime
import json
import os
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

from data import foto_ceo as fc  # noqa: E402
from data import paquetes_yahoo as py  # noqa: E402
from data import yahoo_extra as yx  # noqa: E402

PAUSA_S = 2.0


def sec_eps_consulta():
    """Regla del error grosero, opción A (Guille 21/12/2026): antes de descartar la ganancia por acción anual de Stock Analysis se consulta la
    SEC. Devuelve una función (ticker) -> {año: (ganancia por acción diluida, moneda)} que baja los informes de la SEC solo de las empresas
    que lo necesitan (una vez cada una). Usa el contacto de bajar_sec.bat (.sec_contacto); sin contacto, no consulta (queda la regla de antes)."""
    try:
        import bajar_sec as BS
        from data import sec as SEC
    except Exception:  # noqa: BLE001
        return None
    ua = os.environ.get("SEC_CONTACTO")
    if not ua and os.path.exists(BS.ARCH_CONTACTO):
        ua = open(BS.ARCH_CONTACTO, encoding="utf-8").read().strip()
    if not ua:
        return None
    try:
        mapa = {v["ticker"].upper(): str(v["cik_str"]).zfill(10)
                for v in json.load(open(os.path.join(AQUI, "data", "sec_company_tickers.json"), encoding="utf-8")).values()}
    except (OSError, ValueError):
        mapa = {}
    guardado = {}

    def informes(t):
        """companyfacts de la SEC, una sola bajada por empresa y corrida."""
        if t not in guardado:
            guardado[t] = None
            cik = mapa.get(t)
            if cik:
                try:
                    guardado[t] = BS._get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json", ua)
                except Exception:  # noqa: BLE001
                    pass
                time.sleep(0.5)
        return guardado[t]

    def eps(ticker):
        facts = informes(str(ticker).upper())
        try:
            return {a: (v[0], v[1]) for a, v in SEC.anuales(facts, "Ganancia por acción (diluida)").items()} if facts else {}
        except Exception:  # noqa: BLE001
            return {}

    def flujo(ticker, fin):
        """24/12/2026: flujo de 12 meses según la SEC, solo para las que Yahoo publica con dos cuentas distintas (control_filas.arbitrar_12m)."""
        facts = informes(str(ticker).upper())
        return SEC.flujo_12m(facts, datetime.date.fromisoformat(str(fin)[:10])) if facts else {}
    def dividendos(ticker):
        facts = informes(str(ticker).upper())
        return SEC.anuales(facts, "Dividendos pagados") if facts else {}
    eps.flujo, eps.dividendos = flujo, dividendos
    return eps



def _guardar(datos, fecha):
    with open(py.RUTA, "w", encoding="utf-8") as f:
        json.dump({"fecha": fecha, "datos": {t: py.a_json(v) for t, v in datos.items()}}, f, ensure_ascii=False)


def _ceo(gob):
    for d in (gob or {}).get("directivos") or []:
        c = str(d.get("cargo") or "").lower()
        if "ceo" in c or "chief executive" in c:
            return d.get("nombre")
    return None


def _anotar_eps(t, est, det_sa, rep):
    """v1.5.122: de dónde salió la ganancia por acción de 12 meses de cada empresa (Yahoo en los estados, resumen de Yahoo, Stock Analysis o nada)."""
    res = est.get("resultados") or {}
    anios = res.get("anios") or []
    ttm = next((a for a in anios if isinstance(a, str) and a.endswith("(TTM)")), None)
    fila = next((f for f in res.get("filas") or [] if f[0] == yx.EPS_ROT), None)
    if ttm is None or fila is None or fila[1][anios.index(ttm)] is None:
        rep["sin"].append(f"{t} ({det_sa or 'sin columna de 12 meses' if ttm is None else det_sa or 'Yahoo no la trae'})")
        return
    f = ((est.get("fuentes") or {}).get(yx.EPS_ROT) or {}).get(ttm)
    rep["resumen" if f == yx.FUENTE_EPS_RESUMEN else ("sa" if f else "yahoo")].append(t)


def _texto_eps(rep):
    out = [f"Ganancia por acción de 12 meses: {len(rep['yahoo'])} de los estados de Yahoo, {len(rep['resumen'])} del resumen de Yahoo, "
           f"{len(rep['sa'])} de Stock Analysis, {len(rep['sin'])} sin dato"]
    if rep["sa"]:
        out.append("  De Stock Analysis: " + ", ".join(rep["sa"]))
    if rep["sin"]:
        out.append("  SIN ganancia por acción de 12 meses: " + "; ".join(rep["sin"]))
    return out


def main(tickers=None):
    cache = json.load(open(os.path.join(AQUI, "data", "cache_datos.json"), encoding="utf-8"))["data"]
    nombres = {r["ticker"]: r.get("nombre") or r["ticker"] for r in cache}
    todos = sorted(nombres)
    tickers = [t.upper() for t in tickers] if tickers else todos
    parte = set(tickers) if len(set(tickers)) < len(todos) else None      # 25/12/2026: una bajada de pocas no borra las alertas ni la medición de las demás
    datos, fecha_vieja = py.cargar()
    datos = {t: x for t, x in datos.items() if t in nombres}      # 24/12/2026: sin las que salieron de la app (Roku)
    fecha = datetime.datetime.now().strftime("%d/%m/%Y")
    alertas = []                                          # v1.5.125: van a data/alertas_datos.json (la tarea programada las manda por mail)
    from data import control_ventas as CV
    from data import control_filas as CF                 # v1.5.127: las 3 capas de control (Guille 13/12)
    from data import historico as hist_
    from ui import estados_visual as EVIS
    yx._MEDIR_SA = True                                   # capa 3: bajar también los estados de Stock Analysis (medición)
    yx.SEC_EPS = sec_eps_consulta()                       # Guille 21/12/2026: opción A del error grosero (la SEC antes de descartar)
    medicion = []
    archivo_est, registro_ventas = hist_.leer("estados.json", {}), CV.leer()
    pagos_hist = hist_.leer("dividendos.json", {})
    try:
        fi = json.load(open(os.path.join(AQUI, "data", "fichas.json"), encoding="utf-8"))
        meses = {t: x.get("mes_cierre_fiscal") for t, x in (fi.get("datos") or fi).items() if isinstance(x, dict)}
    except (OSError, ValueError):
        meses = {}
    avisos, seguidos_sin_dato, fallos_foto = [], 0, 0
    eps_rep = {"yahoo": [], "resumen": [], "sa": [], "sin": []}
    print(f"Bajando los datos de Yahoo de {len(tickers)} empresas (una por una, con pausa; no cierres la ventana)...")
    for i, t in enumerate(tickers, 1):
        t0 = time.time()
        try:
            p = yx.bajar_paquete(t, timeout=30.0)
        except Exception as e:  # noqa: BLE001
            p = {}
            avisos.append(f"{t}: error {type(e).__name__}")
        util = {k: p.get(k) for k in py.CLAVES if p.get(k)}
        if not util:
            seguidos_sin_dato += 1
            avisos.append(f"{t}: Yahoo no devolvio nada")
            print(f"  {i:3d}/{len(tickers)} {t:6} SIN DATOS")
            if seguidos_sin_dato >= 5:
                avisos.append("Yahoo dejo de responder (5 seguidas sin datos): se corta aca. Espera un rato y volve a correrlo; lo ya bajado queda guardado.")
                break
            time.sleep(PAUSA_S * 3)
            continue
        seguidos_sin_dato = 0
        # v1.5.125: lo que ni Yahoo ni Stock Analysis resolvieron se toma de la bajada anterior (Guille 13/12: «el último dato bueno guardado»)
        det_sa = p.get("eps_sa")
        if det_sa and "error grosero de Yahoo" in str(det_sa):     # Guille 21/12/2026 (c): entra Stock Analysis, pero se avisa cuál dato estaba mal
            alertas.append({"ticker": t, "tipo": "ganancia por acción de 12 meses", "detalle": "Yahoo con error grosero; se usa Stock Analysis: " + str(det_sa)})
        if det_sa and (str(det_sa).startswith("no cierra") or str(det_sa).startswith("no está en la tabla de ADR")):   # v1.5.127: no los que salieron bien
            alertas.append({"ticker": t, "tipo": "ganancia por acción de 12 meses", "detalle": str(det_sa)})
        desc = [x for x in (p.get("por_accion_sa") or []) if "descartado" in str(x)]
        if desc:                                          # v1.5.127: ganancia por acción anual de Stock Analysis con error grosero
            alertas.append({"ticker": t, "tipo": "ganancia por acción anual", "detalle": "error grosero de Stock Analysis (unidad o moneda); "
                            "queda el último dato bueno: " + "; ".join(desc)})
        conf = [x for x in (p.get("por_accion_sa") or []) if "a confirmar" in str(x)]
        if conf:                                          # v1.5.127 (Guille 14/12): entra Stock Analysis, a confirmar con la SEC
            alertas.append({"ticker": t, "tipo": "ganancia por acción anual", "detalle": "entra Stock Analysis pero no cierra con el resultado de "
                            "los accionistas comunes ÷ acciones; a confirmar con la SEC (correr bajar_sec.bat): " + "; ".join(conf)})
        viejo = (datos.get(t) or {}).get("estados")
        if util.get("estados") and not util["estados"].get("moneda"):   # 24/12/2026: si Yahoo no contestó el resumen, la moneda de siempre (Netflix, Fiserv)
            util["estados"]["moneda"] = (viejo or {}).get("moneda") or next((r.get("moneda_estados") for r in cache if r["ticker"] == t), None) or "USD"
        CF.corregir_a_mano(t, util.get("estados"))            # 24/12/2026: correcciones con fuente (data/correcciones_estados.json), antes que nada
        # v1.5.127 (Guille 19/12, B1 y E1): cambio de familia del resultado operativo y extraordinarios de la ficha y el score → mail
        fu_n, fu_v = ((util.get("estados") or {}).get("fuentes") or {}), ((viejo or {}).get("fuentes") or {})
        if fu_n.get("familia_ebitda") and fu_v.get("familia_ebitda") and fu_n["familia_ebitda"] != fu_v["familia_ebitda"]:
            alertas.append({"ticker": t, "tipo": "resultado operativo (ficha y score)", "detalle": f"cambió de {fu_v['familia_ebitda']} a "
                            f"{fu_n['familia_ebitda']}: {fu_n.get('familia_motivo') or ''}"})
        for _al in fu_n.get("alertas_ebitda") or []:
            alertas.append({"ticker": t, "tipo": "resultado operativo (ficha y score)", "detalle": _al})
        tomados = yx.ultimo_dato_bueno(util.get("estados"), viejo, fecha_vieja or "bajada anterior") if util.get("estados") else []
        if tomados:
            alertas.append({"ticker": t, "tipo": "dato anterior", "detalle": "no se resolvió en esta bajada; queda el último dato bueno: " + ", ".join(tomados)})
        if util.get("estados"):                           # Guille 21/12/2026, opción 2: también sobre lo que vino de la bajada anterior
            cont_hechos = (p.get("eps_continuas") or []) + yx.eps_continuas(util["estados"])
            if cont_hechos:
                alertas.append({"ticker": t, "tipo": "ganancia del negocio que sigue", "detalle": "vendió o separó un negocio (discontinuadas "
                                "de más de 5 %): se usa la ganancia de las operaciones continuas en " + "; ".join(cont_hechos)})
        _anotar_eps(t, util.get("estados") or {}, det_sa, eps_rep)     # v1.5.122
        if util.get("estados"):                           # v1.5.125: control de las ventas de cada año (Guille 13/12)
            sa = p.get("sa") or {}
            if CF.columnas_que_faltan(util["estados"], p.get("sa_estados")):      # 25/12/2026: Panasonic, el flujo del último año
                CF.corregir_a_mano(t, util["estados"])        # otra vez: la depreciación de ese año va a mano, y la columna recién ahora existe
            CF.renglones_de_sa(t, util["estados"], p.get("sa_estados"))       # 25/12/2026: Lojas Renner y Hapvida
            CF.deuda_de_sa(util["estados"], p.get("sa_estados"))              # 25/12/2026: E.ON
            CF.cerrar_cuentas(util["estados"])      # 24/12/2026: renglones que salen de una cuenta exacta (antes de comparar con lo guardado)
            al1, cambiados, en_reemplazo = CF.capa1(t, util["estados"], viejo, fecha_vieja)   # v1.5.127: filas que cambian de nombre
            alertas += al1
            alertas += CV.revisar(t, util["estados"], archivo_est.get(t), sa.get("ingresos"), sa.get("moneda"), registro_ventas,
                                  sa_provisiones=sa.get("provisiones"), nombre_cambio=("Ingresos" in cambiados))
            CV.doce_meses(t, util["estados"], sa.get("ingresos"), sa.get("moneda"), sa.get("provisiones"))     # 24/12/2026: los 12 meses con la misma definición
            CF.arbitrar_12m(util["estados"], p.get("sa_estados"),      # 24/12/2026: cuando las dos cuentas de 12 meses de Yahoo no coinciden: SEC → Stock Analysis
                            sec=(lambda fin, _t=t: yx.SEC_EPS.flujo(_t, fin)) if yx.SEC_EPS else None)
            CF.deuda_por_partes(util["estados"], p.get("sa_estados"))    # 24/12/2026: antes de comparar con lo guardado, para no avisar siempre lo mismo (XP 2022)
            alertas += CF.capa2(t, util["estados"], archivo_est.get(t), registro_ventas, p.get("sa_estados"), cambiados, en_reemplazo)
            alertas += CF.completar_faltantes(t, util["estados"], viejo, fecha_vieja)
            CF.caja_de_la_misma_fuente(util["estados"])                  # 25/12/2026: Nu, la caja del trimestre con la definición de los años
            CF.completar_12m(util["estados"], p.get("sa_estados"), ticker=t,      # 24/12/2026: casilleros de 12 meses que Yahoo deja vacíos
                             sec=(lambda fin, _t=t: yx.SEC_EPS.flujo(_t, fin)) if yx.SEC_EPS else None)
            CF.completar_anio(util["estados"], p.get("sa_estados"))      # 24/12/2026: un año que Yahoo cargó a medias (Harmony y BrasilAgro 2025)
            CF.deuda_por_partes(util["estados"], p.get("sa_estados"))    # 24/12/2026: deuda total que era solo la de largo plazo (ADP) o que no venía (BlackBerry)
            CF.dividendos_en_cero(util["estados"], pagos_hist.get(t), meses.get(t) or 12, p.get("sa_estados"),      # 24/12/2026: Bradesco, Sabesp, Suzano
                                  sec=(lambda _t=t: yx.SEC_EPS.dividendos(_t)) if yx.SEC_EPS else None)
            CF.cerrar_cuentas(util["estados"])      # otra vez: con lo que se completó en el camino
            if EVIS.familia(t, util["estados"]) != "financiera":        # 24/12/2026: ingresos − costo = utilidad bruta (Avis, GeoPark, Hut 8); en los bancos no se muestran
                CF.bruta_que_cierra(util["estados"], t)
            medicion += CF.capa3_medir(t, util["estados"], p.get("sa_estados"))   # v1.5.127: medición contra Stock Analysis (sin cambios)
            yx.calcular_ratios(util["estados"])          # v1.5.127: los márgenes con las cifras que quedaron
        ceo = _ceo(p.get("gobierno"))
        util["foto_ceo"] = fc.buscar_foto(ceo, nombres.get(t, t)) if ceo else None
        ant = datos.get(t) or {}
        if not util["foto_ceo"] and ant.get("foto_ceo") and (not ceo or _ceo(ant.get("gobierno")) == ceo):
            util["foto_ceo"] = ant["foto_ceo"]                # 24/12/2026: si Wikipedia no responde, queda la foto guardada del mismo CEO
        # 24/12/2026: si Yahoo no contestó el resumen (la beta estaba y ahora no viene), esas partes llegan a medias (XP quedaba sin directivos): van las guardadas
        if (ant.get("agenda") or {}).get("beta") is not None and (util.get("agenda") or {}).get("beta") is None:
            util = {k: v for k, v in util.items() if k not in ("gobierno", "dividendos", "agenda") or not ant.get(k)}
        faltan = [k for k in py.CLAVES if k not in util]
        for k in faltan:                                      # 24/12/2026: la parte que Yahoo no contestó queda con la de la bajada anterior (antes se borraba)
            if ant.get(k):
                util[k] = ant[k]
        datos[t] = util
        motivo = ""
        if not util["foto_ceo"] and fallos_foto < 3:      # v1.2.60: el motivo de las primeras fotos que no salen (queda tambien en el .txt)
            fallos_foto += 1
            motivo = f"sin CEO en Yahoo" if not ceo else fc.diagnostico(ceo, nombres.get(t, t))
            avisos.append(f"{t}: foto no encontrada ({ceo}): {motivo}")
            print(f"        motivo foto: {motivo[:300]}")
        print(f"  {i:3d}/{len(tickers)} {t:6} ok  foto={'si' if util['foto_ceo'] else 'no'}" + (f"  (faltan: {', '.join(faltan)})" if faltan else ""))
        if i % 10 == 0:
            _guardar(datos, fecha)
        time.sleep(max(0.0, PAUSA_S - (time.time() - t0)))
    _guardar(datos, fecha)
    # v1.5.48: archivo histórico propio: los años fiscales se suman a data/historico/estados.json (los viejos que Yahoo ya no trae quedan guardados)
    try:
        from data import historico as hist
        r = hist.archivar_estados(datos)
        try:                                              # v1.5.127: el EBITDA de los años guardados con la cuenta de la app
            arch_e = hist.leer("estados.json", {})
            fams = {tk: ((x.get("estados") or {}).get("fuentes") or {}).get("familia_ebitda") for tk, x in datos.items()}
            if CF.ebitda_en_archivo(arch_e, fams):         # Guille 19/12 (B1): con la familia de la valuación
                hist.escribir("estados.json", arch_e)
        except Exception as ex:  # noqa: BLE001
            print(f"(No se pudo rehacer el EBITDA del archivo: {ex})")
        avisos.insert(0, f"Archivo histórico: {r['empresas']} empresas, {r['anios_nuevos']} años fiscales nuevos guardados, {r['correcciones']} correcciones de años ya guardados (ver data/historico/cambios.json)")
    except Exception as ex:  # noqa: BLE001
        avisos.insert(0, f"(No se pudo actualizar el archivo histórico: {ex})")
    avisos.extend(_texto_eps(eps_rep))
    try:                                                  # v1.5.127: informe de la medición contra Stock Analysis (capa 3)
        CF.escribir_medicion(medicion, fecha, solo=parte)
        avisos.append("Medición contra Stock Analysis (no cambia datos; ver data/medicion_sa.json):")
        avisos.extend("   " + x for x in (CF.resumen_medicion(medicion) or ["sin comparaciones (Stock Analysis no respondió)"]))
    except Exception as ex:  # noqa: BLE001
        avisos.append(f"(No se pudo guardar la medición contra Stock Analysis: {ex})")
    try:                                                  # v1.5.125
        CV.escribir(registro_ventas)
        pend = sum(1 for c in registro_ventas.values() if c.get("estado") == CV.PENDIENTE)
        if pend:
            avisos.append(f"Ventas con parche de Stock Analysis pendientes de la SEC: {pend} (correr bajar_sec.bat; ver data/parches_datos.json)")
        from data import alertas_datos as AD
        AD.escribir("paquetes", fecha, alertas, solo=parte)
        avisos.append(f"Alertas para revisar (van por mail): {len(alertas)} (ver data/alertas_datos.json)")
    except Exception as ex:  # noqa: BLE001
        avisos.append(f"(No se pudieron guardar las alertas: {ex})")
    con_foto = sum(1 for v in datos.values() if v.get("foto_ceo"))
    texto = [f"Empresas con datos de Yahoo guardados: {len(datos)} de {len(todos)}", f"Con foto del CEO: {con_foto}", ""] + [f"- {a}" for a in avisos]
    with open(os.path.join(AQUI, "resultados_paquetes_yahoo.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(texto) + "\n")
    print("\n" + "\n".join(texto))
    print("\nListo. Se guardo data/paquetes_yahoo.json, la carpeta data/historico, data/medicion_sa.json y resultados_paquetes_yahoo.txt")


if __name__ == "__main__":
    main(sys.argv[1:] or None)
