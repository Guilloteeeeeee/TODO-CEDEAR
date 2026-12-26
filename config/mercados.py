"""
Mercado donde cotiza cada empresa y si lo hace como ADR (v1.2.47).

MERCADO: lo informa Yahoo Finance (bajar_fichas.py lo guarda en data/fichas.json; si falta, la app lo pide en el momento). Aca solo se
traducen los codigos de Yahoo a un nombre corto.

ADR: American Depositary Receipt, el certificado que representa acciones de una empresa extranjera y cotiza en Estados Unidos. Yahoo no lo
informa, asi que la lista de abajo esta armada a mano (empresas extranjeras que cotizan en Estados Unidos con certificados ADR/ADS). Revisada
el 24/10/2026. Casos que NO son ADR aunque sean extranjeras: acciones ordinarias que cotizan directo en Estados Unidos (SHOP, SPOT, NU, AEM, ACN,
MDT, LIN, RACE, MELI) y AZN, que dejo el programa de ADS y cotiza directo en la bolsa de Nueva York desde febrero de 2026. ASML cotiza con
"New York Registry Shares" (acciones de registro de Nueva York, no ADR). Desde la v1.5.17: AMX, BCS, BIDU, JD, LYG y VOD son ADR; CCJ, GRMN, JCI, TEAM y BG no (acciones ordinarias). Si una empresa cambia de esquema, editar este conjunto.
"""

ADR = frozenset({
    "BHP", "ITUB", "PBR", "VALE", "BABA", "NTES", "NVO", "TTE", "SAP", "SIEGY", "HDB", "IBN", "INFY", "PDD", "SONY", "TM", "ING", "EQNR",
    "BBVA", "SAN", "NVS", "TSM", "ARM", "BP", "DEO", "GSK", "HSBC", "RIO", "SHEL", "UL", "MUFG",
    "AMX", "BCS", "BIDU", "JD", "LYG", "VOD",   # v1.5.17 (tanda 1): ADS que presentan 20-F
    "XPEV", "NIO", "SE", "TCOM", "FMX", "HMC", "ERIC", "NGG", "KB", "HMY", "GFI",   # v1.5.26 (tanda 2): ADS
})

# Extranjeras que cotizan directo en EE.UU. con acciones ordinarias (no son ADR). Sirve para que bajar_fichas no vuelva a avisar por ellas.
NO_ADR = frozenset({
    "ACN", "AEM", "ASML", "AZN", "LIN", "MDT", "MELI", "NU", "RACE", "SHOP", "SPOT",
    "CCJ", "GRMN", "JCI", "TEAM", "BG",          # v1.5.17 (tanda 1)
    "NBIS", "STNE", "XP", "PAGS", "STLA", "PHG", "B", "KGC", "PAAS", "NXE",   # v1.5.26 (tanda 2): acciones ordinarias, no ADR
    "LAC",                                       # v1.5.29: Lithium Americas (Canadá, NYSE): acción ordinaria, no ADR (lo marcó bajar_fichas)
})

ADR = ADR | frozenset(["ABEV", "AKO-B", "ASR", "BAK", "BBD", "BSBR", "CX", "E", "EMBJ", "GGB", "JMIA", "JOYY", "KEP", "KOF", "LND", "MFG", "NMR", "NOK", "PAC", "PKX", "SBS", "SID", "SUZ", "TS", "TIMB", "TV", "TX", "UGP", "VIST", "VIV", "WB"])   # v1.5.37 (tanda 3): ADS / ADR
NO_ADR = NO_ADR | frozenset(["AGRO", "AEG", "ARCO", "BIOX", "CAAP", "CLS", "GLNG", "GLOB", "GPRK", "LAR", "NG", "SDA"])   # v1.5.37 (tanda 3): acciones ordinarias, no ADR
NO_ADR = NO_ADR | frozenset(["BB", "MUX", "IREN"])   # v1.5.48: BlackBerry y McEwen (Canadá, NYSE) e IREN (Australia, Nasdaq) cotizan con acciones ordinarias; bajar_fichas avisaba por ellas

ADR = ADR | frozenset(["SKHY", "DTEA", "NSAN"])   # v1.5.141 (tanda 4): SK hynix (Nasdaq desde julio de 2026) y los ADR del OTC de Deutsche Telekom y Nissan
NO_ADR = NO_ADR | frozenset(["ADS", "BAS", "BAYN", "BSN", "EOAN", "MBG", "NEC1", "PCRF", "SMSN", "HHPD", "BBAS3", "BPA11", "HAPV3", "LREN3", "MGLU3", "NATU3",
                             "PRIO3", "RENT3", "WEGE3", "B3SA3", "RDOR3", "EQTL3"])   # v1.5.141 (tanda 4): el CEDEAR es de la acción de su bolsa (Samsung y Hon Hai: del certificado de Londres)


_MERCADOS = {
    "NMS": "Nasdaq", "NGM": "Nasdaq", "NCM": "Nasdaq", "NASDAQ": "Nasdaq", "NASDAQGS": "Nasdaq", "NASDAQGM": "Nasdaq", "NASDAQCM": "Nasdaq",
    "NYQ": "NYSE", "NYSE": "NYSE", "NYS": "NYSE",
    "ASE": "NYSE American", "NYSEAMERICAN": "NYSE American", "AMEX": "NYSE American",
    "PCX": "NYSE Arca", "NYSEARCA": "NYSE Arca", "BATS": "Cboe BZX", "BTS": "Cboe BZX",
    "PNK": "OTC", "OQB": "OTC", "OQX": "OTC", "OTC": "OTC", "OTCPK": "OTC", "OTCMARKETSOTCPK": "OTC",
}


def es_adr(ticker):
    return str(ticker or "").upper() in ADR


def mercado_texto(codigo):
    """Nombre corto del mercado a partir del codigo o nombre que da Yahoo ('NMS', 'NYQ', 'NasdaqGS', 'NYSE'...). None si no se reconoce."""
    if not isinstance(codigo, str) or not codigo.strip():
        return None
    k = "".join(ch for ch in codigo.upper() if ch.isalnum())
    return _MERCADOS.get(k)
