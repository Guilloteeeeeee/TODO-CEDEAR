"""
v1.5.58 (Guille, 10/11/2026): suma al archivo histórico propio los AÑOS VIEJOS de la SEC (gratis: data.sec.gov, «companyfacts») de todas las
empresas de la app que presentan informes allí. Así el Score de Seguridad del Dividendo puede mirar 12 años de ganancias (la vara de Weiss)
y no solo los 4 que trae Yahoo.

- Solo suma años MÁS VIEJOS que el más viejo de Yahoo, en la misma moneda. Nunca toca los años de Yahoo (mandan). Los que ya habían venido de la
  SEC se rehacen en cada corrida (v1.5.61), así una corrección llega también a lo ya sumado.
- Antes de sumar, controla que en el año que tienen los dos la SEC y lo guardado coincidan (resultado neto o ingresos dentro de 5 %).
- v1.5.61: pasa la ganancia por acción de la SEC a la base de Yahoo (en los ADR la SEC informa por acción ordinaria y Yahoo por ADR).
  Si no coinciden (por ejemplo, otra moneda o un año fiscal corrido), esa empresa se saltea y queda anotada en el resultado.
- v1.5.72 (Guille 17/11/2026: el gasto por intereses «tiene que estar sí o sí»): además completa, en los años que trae Yahoo, el gasto por
  intereses y los intereses pagados cuando Yahoo los deja vacíos (data/sec.huecos, año por año: misma moneda y resultado neto o ingresos
  dentro de 5 %). Quedan aparte (reg["huecos"]) y la app los usa solo donde Yahoo no tiene el dato.
- No cambia el cache, los puntajes ni la pantalla. Lo guardado queda en data/historico/estados.json (y el registro en cambios.json).

La SEC pide (https://www.sec.gov/os/accessing-edgar-data) que cada programa se identifique con un nombre y un mail de contacto y que no haga más
de 10 pedidos por segundo. Este hace uno cada medio segundo. El contacto es el mismo de piloto_sec (archivo .sec_contacto, queda solo en tu PC).

Uso (desde la carpeta del proyecto):
    python bajar_sec.py           (todas las empresas, unos 10 a 15 minutos)
    python bajar_sec.py KO PEP    (solo esas)
"""
import datetime as dt
import json
import os
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

from data import historico as H  # noqa: E402
from data import sec as S  # noqa: E402

ARCH_CONTACTO = os.path.join(AQUI, ".sec_contacto")
PAUSA = 0.5
MAX_FALLOS_SEGUIDOS = 8


def _contacto():
    c = os.environ.get("SEC_CONTACTO")
    if not c and os.path.exists(ARCH_CONTACTO):
        c = open(ARCH_CONTACTO, encoding="utf-8").read().strip()
    if not c:
        c = input("La SEC pide un nombre y un mail de contacto (por ejemplo: TodoCedears tu@mail.com): ").strip()
        with open(ARCH_CONTACTO, "w", encoding="utf-8") as f:
            f.write(c)
    return c


def _get(url, ua):
    import requests
    r = requests.get(url, headers={"User-Agent": ua, "Accept-Encoding": "gzip, deflate"}, timeout=60)
    r.raise_for_status()
    return r.json()


def _empresas():
    cache = json.load(open(os.path.join(AQUI, "data", "cache_datos.json"), encoding="utf-8"))["data"]
    return [r["ticker"] for r in cache]


def _cifras(rec):
    return {g: rec.get(g) for g in H.GRUPOS if rec.get(g)}


# v1.5.66: empresas que cambiaron de registrante en la SEC: el número nuevo todavía no tiene informes anuales y la historia quedó en el viejo.
# ExxonMobil: desde el 1/7/2026 la que cotiza como XOM es ExxonMobil Holdings Corporation (cambio de domicilio a Texas); los 10-K hasta 2025
# los presentó Exxon Mobil Corporation.
CIK_ANTERIOR = {"XOM": "0000034088"}


def procesar(ticker, facts, archivo, cambios, hoy=None, splits=None):
    """Suma los años viejos de un ticker al archivo (dict de estados.json ya leído). -> (estado, detalle, años sumados).
    v1.5.61: los años que ya habían venido de la SEC se rehacen cada vez (son de la SEC, no de Yahoo: se pueden volver a bajar), con la ganancia
    por acción pasada a la base de Yahoo (data/sec.factor_por_accion: ADR). Un año que cambia queda anotado en cambios.json («sec_corregido»).
    Estados: ok (años nuevos), corregido (solo se corrigieron años ya sumados), nada_nuevo, no_coincide, sin_datos."""
    tk = ticker.upper()
    hoy = hoy or dt.date.today().isoformat()
    sec_anios = S.a_anios(facts)
    if not sec_anios:
        return "sin_datos", "la SEC no tiene informes anuales con estos datos (" + S.diagnostico(facts) + ")", []
    reg = archivo.get(tk) or {}
    previos = {a: r for a, r in (reg.get("anios") or {}).items() if r.get("fuente") == "SEC"}
    base = dict(reg)
    if previos:
        base["anios"] = {a: r for a, r in reg["anios"].items() if a not in previos}
    sec_anios, nota_mon = S.con_etiqueta_de_lo_guardado(sec_anios, base)     # v1.5.90: Vale, Embraer, Petrobras (Yahoo rotula BRL)
    ok, det = S.coincide(sec_anios, base)
    if ok is False:
        return "no_coincide", det, []
    if ok is None and base.get("anios"):
        return "no_coincide", det, []
    # v1.5.66: cada informe de la SEC se lleva a la base de hoy de Yahoo con su propio factor (directo o encadenado: sec.llevar_a_base)
    sec_b, fac, sin_base = S.llevar_a_base(sec_anios, facts, base, splits, hoy)
    nuevo, todos = H.sumar_anios_viejos(base, sec_b, tk, None, hoy=hoy)
    nuevo["otra_definicion"] = S.otra_definicion(sec_anios, base, tk)      # 24/12/2026: filas que la ficha no muestra en los años viejos (otra definición)
    distintos = sorted({f for f, _ in fac.values() if f != 1.0})
    det_f = (f"ganancia por acción llevada a la base de Yahoo (factores {', '.join(f'{x:g}' for x in distintos)})" if distintos else "")
    if sin_base:
        det_f = (det_f + "; " if det_f else "") + f"{len(sin_base)} años sin ganancia por acción (su informe no se pudo llevar a la base de Yahoo)"
    if nota_mon:
        det_f = (det_f + "; " if det_f else "") + nota_mon
    factor = distintos[0] if distintos else 1.0
    # red de seguridad (v1.5.63): si la unión SEC → Yahoo salta y el año de la unión no se verificó en directo, queda afuera la ganancia por
    # acción de la SEC (los montos sí se guardan). Con verificación directa un salto es real (fusión, preferidas: Agnico Eagle, Corning).
    ok_u, rel = S.union_por_accion(nuevo, splits)
    if ok_u is False:
        an_n = nuevo.get("anios") or {}
        ult = max((a for a, r in an_n.items() if r.get("fuente") == "SEC" and S.EPS_ROT in (r.get("resultados") or {})), default=None)
        if not ult or an_n[ult].get("modo_accion") != "directo":
            S.quitar_por_accion(nuevo)
            det_f = f"ganancia por acción de la SEC sin verificar (relación de acciones {rel} en la unión): queda afuera"
            factor = "sin_eps"
    anios = dict(nuevo.get("anios") or {})
    sumados, corregidos = [], []
    for a in todos:
        if a not in previos:
            sumados.append(a)
        elif _cifras(previos[a]) == _cifras(anios[a]):
            anios[a] = previos[a]                    # sin cambios: queda el registro de antes (con su fecha de captura)
        else:
            corregidos.append(a)
    for a, r in previos.items():                     # lo que ya estaba y ahora no vino, queda (solo se agrega)
        anios.setdefault(a, r)
    if det_f:
        det = f"{det} · {det_f}"
    if not sumados and not corregidos:
        if reg and reg.get("otra_definicion") != nuevo["otra_definicion"]:
            archivo[tk] = {**reg, "otra_definicion": nuevo["otra_definicion"]}
        return "nada_nuevo", det, []
    nuevo["anios"] = dict(sorted(anios.items()))
    archivo[tk] = nuevo
    if sumados:
        H._anotar(cambios, "anios_sec", tk, anios=sumados, detalle="años sumados desde SEC (hacia atrás)")
    if corregidos:
        H._anotar(cambios, "sec_corregido", tk, anios=corregidos,
                  detalle=f"años de la SEC rehechos ({det_f})" if det_f else "años de la SEC rehechos")
    if sumados:
        return "ok", det + (f" · además se corrigieron {len(corregidos)} años ya sumados" if corregidos else ""), sumados
    return "corregido", f"{len(corregidos)} años corregidos · {det}", corregidos


def sin_intereses(archivo, tickers):
    """v1.5.72: empresas que pagan dividendo sin gasto por intereses ni intereses pagados en su último año (para cargar a mano con fuente)."""
    try:
        cache = {r["ticker"]: r for r in json.load(open(os.path.join(AQUI, "data", "cache_datos.json"), encoding="utf-8"))["data"]}
    except (OSError, ValueError):
        cache = {}
    out = []
    for t in tickers:
        reg = archivo.get(t.upper()) or {}
        an = {a: r for a, r in (reg.get("anios") or {}).items() if r.get("fuente") != "SEC"}
        if not an or not ((cache.get(t) or {}).get("annual_dividend") or 0) > 0:
            continue
        u = max(an)
        hz = (reg.get("huecos") or {}).get(u) or {}
        tiene = any(((an[u].get(g) or {}).get(r) is not None) or ((hz.get(g) or {}).get(r) is not None)
                    for g, r in (("resultados", "Gasto por intereses"), ("flujo", "Intereses pagados")))
        if not tiene:
            out.append(f"{t} ({u})")
    return out or ["ninguna"]


def main(tickers=None):
    tickers = [t.upper() for t in (tickers or _empresas())]
    ua = _contacto()
    print("Bajando la lista de empresas de la SEC...")
    mapa = {v["ticker"].upper(): str(v["cik_str"]).zfill(10) for v in _get("https://www.sec.gov/files/company_tickers.json", ua).values()}
    time.sleep(PAUSA)
    archivo = H.leer("estados.json", {})
    cambios = H.leer("cambios.json", [])
    splits = H.leer("splits.json", {})
    filas, seguidos = {"ok": [], "corregido": [], "nada_nuevo": [], "no_coincide": [], "sin_datos": [], "sin_cik": [], "error": [],
                       "huecos": [], "huecos_no": []}, 0
    from data import control_ventas as CV            # v1.5.125: ventas con parche de Stock Analysis que la SEC confirma o desestima
    registro_ventas, alertas_sec = CV.leer(), []
    from data import control_filas as CF              # v1.5.127: medición de la opción C del EBITDA
    oficial, oficial_sin_sec = {}, []
    from data import medicion_ev as ME                # v1.5.127 (Guille 15/12): prueba de la valuación EV/EBITDA propia (no cambia datos)
    medicion_ev, mcap_ev, usan_ev = {}, {}, set()
    from data import ev_ebitda as EVp                 # v1.5.127 (Guille 16/12): EV/EBITDA propio → data/historico/ev_sec.json
    ev_sec = EVp.leer_sec()
    try:
        from config import sectors as _SC
        _grupos_ev = {g for g, v in _SC.SECTOR_CONFIG.items() if "ev_ebitda" in (v.get("metrics") or {})}
        for _r in json.load(open(os.path.join(AQUI, "data", "cache_datos.json"), encoding="utf-8"))["data"]:
            mcap_ev[_r["ticker"].upper()] = _r.get("market_cap")
            if (_r.get("grupo_valuacion") or _r.get("sector")) in _grupos_ev:
                usan_ev.add(_r["ticker"].upper())
    except Exception as ex:  # noqa: BLE001
        print(f"  (no pude leer el cache para la prueba de EV/EBITDA: {ex})")
    print(f"Sumando años viejos de la SEC a {len(tickers)} empresas (no cierres la ventana)...")
    for i, t in enumerate(tickers, 1):
        cik = mapa.get(t.replace("-", "."), mapa.get(t))
        if not cik:
            filas["sin_cik"].append(t)
            alertas_sec += CV.resolver_con_sec(t, None, registro_ventas, presenta=False)
            print(f"  {i:3d}/{len(tickers)} {t:6} no presenta informes en la SEC")
            continue
        try:
            facts = _get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json", ua)
            seguidos = 0
        except Exception as ex:  # noqa: BLE001
            seguidos += 1
            filas["error"].append(f"{t}: {type(ex).__name__} {str(ex)[:60]}")
            print(f"  {i:3d}/{len(tickers)} {t:6} error al bajar")
            if seguidos >= MAX_FALLOS_SEGUIDOS:
                filas["error"].append(f"La SEC dejó de responder ({seguidos} seguidos): se corta acá. Lo ya sumado quedó guardado; probá de nuevo en un rato.")
                break
            time.sleep(PAUSA)
            continue
        if not S.a_anios(facts) and t in CIK_ANTERIOR:
            try:
                time.sleep(PAUSA)
                viejo = _get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{CIK_ANTERIOR[t]}.json", ua)
                if S.a_anios(viejo):
                    facts = viejo
                    print(f"  {i:3d}/{len(tickers)} {t:6} usa los informes de su registrante anterior ({viejo.get('entityName', '?')})")
            except Exception:  # noqa: BLE001
                pass
        # v1.5.127 (21/12/2026, error evidente informado a Guille): los casos de VALE, PBR y EMBJ quedan rotulados BRL (Yahoo rotula mal la
        # moneda) y la SEC los trae en USD: sin la etiqueta de lo guardado (v1.5.90) quedaban «pendiente de la SEC» para siempre.
        _sec_ventas, _ = S.con_etiqueta_de_lo_guardado(S.a_anios(facts), archivo.get(t.upper()))
        alertas_sec += CV.resolver_con_sec(t, _sec_ventas, registro_ventas)       # v1.5.125
        try:                                              # v1.5.127 (Guille 15/12): medición de la opción C del EBITDA
            _sa = S.a_anios(facts)
            if any((x.get("resultados") or {}).get("Resultado operativo") is not None for x in _sa.values()):
                oficial[t] = CF.medir_oficial(_sa, archivo.get(t.upper()))
            else:
                oficial_sin_sec.append(t)
        except Exception as ex:  # noqa: BLE001
            filas["error"].append(f"{t}: medición del resultado operativo oficial: {ex}")
        try:                                              # v1.5.127 (Guille 16/12): datos de la SEC para la valuación EV/EBITDA propia
            ev_sec[t.upper()] = EVp.desde_sec(facts)
        except Exception as ex:  # noqa: BLE001
            filas["error"].append(f"{t}: datos de la SEC para el EV/EBITDA: {type(ex).__name__} {ex}")
        try:                                              # v1.5.127 (Guille 15/12): prueba de la valuación EV/EBITDA propia
            medicion_ev[t] = ME.medir(facts, archivo.get(t.upper()), mcap_ev.get(t.upper()))
        except Exception as ex:  # noqa: BLE001
            filas["error"].append(f"{t}: prueba de EV/EBITDA: {type(ex).__name__} {ex}")
        estado, det, sumados = procesar(t, facts, archivo, cambios, splits=splits.get(t))
        # v1.5.72: celdas que Yahoo deja vacías en sus años (gasto por intereses, intereses pagados) y la SEC sí tiene
        hz, hz_no = S.huecos(S.a_anios(facts), archivo.get(t.upper()))
        if hz:
            archivo[t.upper()], cambiados = H.completar_huecos(archivo.get(t.upper()), hz, t.upper(), cambios)
            filas["huecos"].append(f"{t}: {', '.join(sorted(hz))}" + (" (ya estaban)" if not cambiados else ""))
        if hz_no:
            filas["huecos_no"].append(f"{t}: " + "; ".join(hz_no))
        if estado == "ok":
            filas["ok"].append(f"{t}: +{len(sumados)} años ({sumados[0]}–{sumados[-1]})" + (f" · {det.split(' · ', 1)[1]}" if " · " in det else ""))
        else:
            filas[estado].append(f"{t}: {det}")
        print(f"  {i:3d}/{len(tickers)} {t:6} {estado}" + (f" +{len(sumados)} años desde {sumados[0]}" if sumados and estado == "ok" else ""))
        if i % 25 == 0:
            H.escribir("estados.json", dict(sorted(archivo.items())))
            H.escribir("cambios.json", cambios)
        time.sleep(PAUSA)
    n_arch = CV.aplicar_al_archivo(archivo, registro_ventas)     # v1.5.125
    H.escribir("estados.json", dict(sorted(archivo.items())))
    H.escribir("cambios.json", cambios)
    CV.escribir(registro_ventas)
    n_paq = 0
    try:
        from data import paquetes_yahoo as PY
        paq, fecha_paq = PY.cargar()
        n_paq = CV.aplicar_resueltos(paq, registro_ventas)
        if n_paq:
            from data import yahoo_extra as YX               # v1.5.127: los márgenes con las ventas corregidas
            for v in paq.values():
                if (v or {}).get("estados"):
                    YX.calcular_ratios(v["estados"])
            with open(PY.RUTA, "w", encoding="utf-8") as f:
                json.dump({"fecha": fecha_paq, "datos": {t: PY.a_json(v) for t, v in paq.items()}}, f, ensure_ascii=False)
    except Exception as ex:  # noqa: BLE001
        alertas_sec.append({"ticker": "-", "tipo": "error", "detalle": f"no se pudieron pasar las ventas resueltas a los paquetes: {ex}"})
    try:
        from data import alertas_datos as AD
        AD.escribir("sec", f"{dt.datetime.now():%d/%m/%Y}", alertas_sec)
    except Exception:  # noqa: BLE001
        pass
    pend = sum(1 for c in registro_ventas.values() if c.get("estado") == CV.PENDIENTE)
    r = H.resumen()
    texto = [f"AÑOS VIEJOS DE LA SEC ({dt.datetime.now():%d/%m/%Y %H:%M})",
             f"Archivo: {r['empresas_con_estados']} empresas, {r['anios_fiscales']} años fiscales (el más viejo, {r['anio_mas_viejo']})", "",
             f"■ Con años sumados: {len(filas['ok'])}"] + [f"   {x}" for x in filas["ok"]] + [
             "", f"■ Años ya sumados que se corrigieron (base por acción de los ADR, por ejemplo): {len(filas['corregido'])}"] + [
             f"   {x}" for x in filas["corregido"]] + [
             "", f"■ Ya tenían todo (nada para sumar): {len(filas['nada_nuevo'])}",
             "", f"■ No coinciden con Yahoo (se saltearon, para revisar): {len(filas['no_coincide'])}"] + [f"   {x}" for x in filas["no_coincide"]] + [
             "", f"■ Sin datos anuales en la SEC: {len(filas['sin_datos'])}"] + [f"   {x}" for x in filas["sin_datos"]] + [
             "", f"■ No presentan informes en la SEC: {len(filas['sin_cik'])} ({', '.join(filas['sin_cik'])})",
             "", f"■ Errores: {len(filas['error'])}"] + [f"   {x}" for x in filas["error"]] + [
             "", f"■ Renglones que Yahoo dejaba vacíos, completados desde la SEC (intereses y, desde el 24/12/2026, los demás): {len(filas['huecos'])}"] + [
             f"   {x}" for x in filas["huecos"]] + [
             "", f"■ Renglones que no se completaron porque el año no coincide: {len(filas['huecos_no'])}"] + [f"   {x}" for x in filas["huecos_no"]] + [
             "", "■ Siguen sin gasto por intereses en su último año (ni Yahoo ni la SEC): " + ", ".join(sin_intereses(archivo, tickers)),
             "", f"■ Control de ventas (v1.5.125): {len([a for a in alertas_sec if a['tipo'] == 'ventas resueltas'])} resueltas con la SEC "
                 f"({n_arch} en el archivo, {n_paq} en los paquetes); siguen pendientes: {pend}"] + [
             f"   {a['ticker']}: {a['detalle']}" for a in alertas_sec] + CF.texto_oficial(oficial, oficial_sin_sec) + ME.texto(medicion_ev, usan_ev)
    EVp.escribir_sec(ev_sec)
    with open(os.path.join(AQUI, "data", "medicion_ev.json"), "w", encoding="utf-8") as f:
        json.dump({"fecha": str(__import__("datetime").date.today()), "usan_ev": sorted(usan_ev), "empresas": medicion_ev}, f, ensure_ascii=False, indent=1)
    with open(os.path.join(AQUI, "resultados_sec.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(texto) + "\n")
    print("\n" + "\n".join(texto))
    print("\nListo. Mandame data/historico/estados.json, data/historico/cambios.json, data/parches_datos.json, data/paquetes_yahoo.json, "
          "data/alertas_datos.json, data/medicion_ev.json, data/historico/ev_sec.json y resultados_sec.txt")


if __name__ == "__main__":
    main(sys.argv[1:] or None)
