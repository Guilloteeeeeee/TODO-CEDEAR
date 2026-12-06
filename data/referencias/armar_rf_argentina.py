"""Arma data/rf_argentina.json con la lista de ONs y bonos que pasó Guille (copiada de Club FCI, clubfci2.netlify.app, 06/12/2026)."""
import json, re, sys

# (texto del nombre en la lista) -> (emisor, sector GICS de la app; None = sin sector, decisión de Guille 06/12/2026: Tango Energy, Energy Solar 360, DQD, Gente de la Pampa, Hijos de Salvador Muñoz)
EMISORES = [
    ("SAN MIGUEL", "San Miguel", "Consumo Básico"),
    ("GEN.MEDITERRANEA", "Generación Mediterránea", "Servicios Públicos"),
    ("GEMSA", "Generación Mediterránea", "Servicios Públicos"),
    ("CLISA", "CLISA", "Industria"),
    ("TANGO ENERGY", "Tango Energy", None),
    ("CROWN POINT", "Crown Point Energía", "Energía"),
    ("EDENOR", "Edenor", "Servicios Públicos"),
    ("PETROLEOS SUDAMERICANOS", "Petróleos Sudamericanos", "Energía"),
    ("MSU GREEN ENERGY", "MSU Green Energy", "Servicios Públicos"),
    ("MSU ENERGY", "MSU Energy", "Servicios Públicos"),
    ("MSU S.A.", "MSU S.A.", "Consumo Básico"),
    ("FIPLASTO", "Fiplasto", "Industria"),
    ("COMP. GRAL DE COMB", "CGC", "Energía"),
    ("CIA. GRAL. COMBUSTIBLES", "CGC", "Energía"),
    ("CGC", "CGC", "Energía"),
    ("LAB. RICHMOND", "Laboratorios Richmond", "Salud"),
    ("LAB.RICHMOND", "Laboratorios Richmond", "Salud"),
    ("PCR/LDTP", "PCR / Luz de Tres Picos", "Materiales Básicos"),
    ("ENERGY SOLAR 360", "Energy Solar 360", None),
    ("FARMCITY", "Farmcity", "Consumo Básico"),
    ("LUZ TRES PICOS", "Luz de Tres Picos", "Servicios Públicos"),
    ("CREDICUOTAS", "Credicuotas", "Finanzas"),
    ("MIRGOR", "Mirgor", "Consumo Discrecional"),
    ("PECOM", "PECOM Servicios Energía", "Energía"),
    ("TELECOM", "Telecom Argentina", "Comunicación"),
    ("SIDERSA", "Sidersa", "Materiales Básicos"),
    ("EDESA", "EDESA", "Servicios Públicos"),
    ("CAPEX", "Capex", "Energía"),
    ("PETROQ. COMODORO", "Petroquímica Comodoro Rivadavia", "Materiales Básicos"),
    ("VISTA ENERGY", "Vista Energy", "Energía"),
    ("YPF ENERGIA ELECTRICA", "YPF Luz", "Servicios Públicos"),
    ("YPF", "YPF", "Energía"),
    ("HAVANNA", "Havanna", "Consumo Discrecional"),
    ("PAMPA ENERGIA", "Pampa Energía", "Servicios Públicos"),
    ("PROMEDON", "Promedon", "Salud"),
    ("PLAZA LOGISTICA", "Plaza Logística", "Inmobiliario"),
    ("TRANS. GAS DEL SUR", "TGS", "Energía"),
    ("PLUSPETROL", "Pluspetrol", "Energía"),
    ("JOHN DEERE CREDIT", "John Deere Credit", "Finanzas"),
    ("IRSA", "IRSA", "Inmobiliario"),
    ("AEROPUERTOS ARG", "Aeropuertos Argentina 2000", "Industria"),
    ("CNH IND.CAPITAL", "CNH Industrial Capital", "Finanzas"),
    ("EPEC", "EPEC", "Servicios Públicos"),
    ("TECPETROL", "Tecpetrol", "Energía"),
    ("CENTRAL DOCK SUD", "Central Dock Sud", "Servicios Públicos"),
    ("OTAMERICA", "OTAmerica Ebytem", "Energía"),
    ("OILTANKING", "OTAmerica Ebytem", "Energía"),
    ("DQD", "DQD", None),
    ("SCANIA CREDIT", "Scania Credit", "Finanzas"),
    ("GENNEIA", "Genneia", "Servicios Públicos"),
    ("AES ARG", "AES Argentina Generación", "Servicios Públicos"),
    ("PAN AMERICAN ENERGY", "Pan American Energy", "Energía"),
    ("GRUPO ST", "Grupo ST", "Finanzas"),
    ("CRESUD", "Cresud", "Industria"),
    ("MASTELLONE", "Mastellone Hermanos", "Consumo Básico"),
    ("BANCO BBVA", "BBVA Argentina", "Finanzas"),
    ("CENTRAL PUERTO", "Central Puerto", "Servicios Públicos"),
    ("EDEMSA", "EDEMSA", "Servicios Públicos"),
    ("OLEODUCTOS DEL VALLE", "Oleoductos del Valle", "Energía"),
    ("INVERSORA JURAMENTO", "Inversora Juramento", "Consumo Básico"),
    ("LOMA NEGRA", "Loma Negra", "Materiales Básicos"),
    ("RAGHSA", "RAGHSA", "Inmobiliario"),
    ("MACRO", "Banco Macro", "Finanzas"),
    ("PROFERTIL", "Profertil", "Materiales Básicos"),
    ("ARCOR", "Arcor", "Consumo Básico"),
    ("VMOS", "VMOS", "Energía"),
    ("TARJETA NARANJA", "Tarjeta Naranja", "Finanzas"),
    ("BANCO BST", "Banco BST", "Finanzas"),
    ("BANCO HIPOTECARIO", "Banco Hipotecario", "Finanzas"),
    ("PUENTE HNOS", "Puente Hnos.", "Finanzas"),
    ("BANCO SUPERVIELLE", "Banco Supervielle", "Finanzas"),
    ("BANCO MARIVA", "Banco Mariva", "Finanzas"),
    ("IEB CONSTRUCCIONES", "IEB Construcciones", "Industria"),
    ("ICBC ARGENTINA", "ICBC Argentina", "Finanzas"),
    ("COMPANIA MEGA", "Compañía Mega", "Energía"),
    ("BANCO COMAFI", "Banco Comafi", "Finanzas"),
    ("LEDESMA", "Ledesma", "Consumo Básico"),
    ("MINERA EXAR", "Minera Exar", "Materiales Básicos"),
    ("CAMUZZI", "Camuzzi Gas Pampeana", "Servicios Públicos"),
    ("FUTUROS Y OPCIONES", "Futuros y Opciones", "Finanzas"),
    ("BANCO DE VALORES", "Banco de Valores", "Finanzas"),
    ("ALUAR", "Aluar", "Materiales Básicos"),
    ("CT BARRAGAN", "Central Térmica Barragán", "Servicios Públicos"),
    ("BANCO PATAGONIA", "Banco Patagonia", "Finanzas"),
    ("BANCO GALICIA", "Banco Galicia", "Finanzas"),
    ("GALICIA", "Banco Galicia", "Finanzas"),
    ("BANCOR", "Bancor", "Finanzas"),
    ("GENERACION LITORAL", "Generación Litoral", "Servicios Públicos"),
    ("ALBANESI ENERGIA", "Albanesi Energía", "Servicios Públicos"),
    ("MINAS ARG", "Minas Argentinas", "Materiales Básicos"),
    ("HIJOS DE SALVADOR MUNOZ", "Hijos de Salvador Muñoz", None),
    ("RIZOBACTER", "Rizobacter", "Materiales Básicos"),
    ("VITALCAN", "Vitalcan", "Consumo Básico"),
    ("GENTE DE LA PAMPA", "Gente de la Pampa", None),
]
SOBERANOS = ("BONAR", "GLOBAL")
BCRA = ("BOPREAL",)
PROVINCIAS = ("PBA", "BUENOS AIRES", "CORDOBA", "SAN JUAN", "SANTA FE", "NEUQUEN", "MENDOZA", "CIUDAD DE BS AS", "SALTA")


def emisor(nombre):
    n = nombre.upper()
    for clave, em, sec in EMISORES:
        if n.startswith(clave) or clave in n:
            return em, sec
    raise SystemExit(f"Sin emisor: {nombre}")


def leer(ruta):
    lineas = [l.strip() for l in open(ruta, encoding="utf-8")]
    out = []
    i = 0
    while i < len(lineas):
        m = re.fullmatch(r"([A-Z0-9]{4,6})\s*/\s*([A-Z0-9]{4,6})?", lineas[i])
        if m and i + 2 < len(lineas):
            nombre, datos = lineas[i + 1], lineas[i + 2]
            f = re.search(r"\b(\d{2})/(\d{2})/(\d{4})\b", datos)
            if not f:
                raise SystemExit(f"Sin fecha: {lineas[i:i+3]}")
            vence = f"{f.group(3)}-{f.group(2)}-{f.group(1)}"
            out.append(([t for t in m.groups() if t], nombre, vence))
            i += 3
        else:
            i += 1
    return out


def armar(rutas):
    bonos = {}
    for ruta in rutas:
        for tks, nombre, vence in leer(ruta):
            n = nombre.upper()
            if n.startswith(SOBERANOS):
                reg = {"tipo": "soberano", "nombre": nombre, "vence": vence}
            elif n.startswith(BCRA):
                reg = {"tipo": "bcra", "nombre": nombre, "vence": vence}
            elif n.startswith(PROVINCIAS):
                reg = {"tipo": "provincial", "nombre": nombre, "vence": vence}
            else:
                em, sec = emisor(nombre)
                reg = {"tipo": "on", "nombre": nombre, "vence": vence, "emisor": em, "sector": sec}
            for t in tks:
                if t in bonos and bonos[t]["vence"] != vence:
                    raise SystemExit(f"Ticker repetido con otra fecha: {t}")
                bonos[t] = reg
    return bonos


if __name__ == "__main__":
    salida, *rutas = sys.argv[1:]
    bonos = armar(rutas)
    json.dump({"fuente": "Club FCI (clubfci2.netlify.app), lista copiada por Guille el 06/12/2026",
               "fecha": "2026-12-06",
               "nota": "Ticker -> tipo (on / soberano / bcra / provincial), vencimiento y, en las ONs, emisor y sector GICS (null = a decidir por Guille). "
                       "Renovar cuando Guille pase una lista nueva (salen ONs nuevas).",
               "bonos": dict(sorted(bonos.items()))},
              open(salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    from collections import Counter
    print(len(bonos), "tickers", Counter(r["tipo"] for r in bonos.values()))
    print("sin sector:", sorted({r["emisor"] for r in bonos.values() if r["tipo"] == "on" and not r["sector"]}))
