"""
Logos de las empresas (v1.2.16).

Por que cambio: la app usaba logo.clearbit.com, un servicio que dejo de funcionar, y el truco de
mostrar iniciales cuando falla la imagen (atributo onerror) no corre dentro de st.markdown, asi que
quedaban cuadros vacios.

Ahora, para cada ticker, en este orden:
  1. Archivo local static/logos/<TICKER>.png (o .webp/.jpg/.svg): no depende de ningun servicio. Se generan con
     descargar_logos.bat (una vez, en la PC). Desde la v1.5.22 NO se incrustan en la pagina (con 215 empresas eran 1,1 MB por cada
     recarga): la pagina trae solo la direccion app/static/logos/<TICKER>.png (Streamlit sirve la carpeta static/, ver
     .streamlit/config.toml) y el navegador baja cada logo una sola vez y lo guarda.
  2. Si no hay archivo y LOGOS_EN_LINEA == "google": favicon del dominio de la empresa servido por
     Google (lo carga el navegador de quien mira la app).
  3. Si no hay nada: circulo con las iniciales (siempre se ve algo).
"""
import base64
import functools
import hashlib
import urllib.parse
from pathlib import Path

try:
    from config.ajustes import LOGOS_EN_LINEA
except Exception:  # noqa: BLE001
    LOGOS_EN_LINEA = "google"

CARPETA_LOGOS = Path(__file__).resolve().parent.parent / "static" / "logos"      # v1.5.22: antes assets/logos (ver docstring)
URL_STATIC_LOGOS = "app/static/logos"      # direccion relativa (sirve igual en local y en Streamlit Cloud, que muestra la app bajo /~/+/)
EXTENSIONES = {".png": "image/png", ".webp": "image/webp", ".jpg": "image/jpeg",
               ".jpeg": "image/jpeg", ".svg": "image/svg+xml"}

# Dominio de cada empresa (para el favicon y para el script de descarga)
DOMINIOS = {
    "AEM": "agnicoeagle.com", "ECL": "ecolab.com", "MRSH": "marshmclennan.com",
    "AAPL": "apple.com", "MSFT": "microsoft.com", "GOOGL": "google.com",
    "AMZN": "amazon.com", "NVDA": "nvidia.com", "META": "meta.com",
    "TSLA": "tesla.com", "JPM": "jpmorganchase.com", "V": "visa.com",
    "MA": "mastercard.com", "AVGO": "broadcom.com", "UNH": "unitedhealthgroup.com",
    "JNJ": "jnj.com", "XOM": "exxonmobil.com", "WMT": "walmart.com",
    "LLY": "lilly.com", "HD": "homedepot.com", "PG": "pg.com",
    "COST": "costco.com", "MRK": "merck.com", "ABBV": "abbvie.com",
    "CVX": "chevron.com", "KO": "coca-cola.com", "PEP": "pepsico.com",
    "BAC": "bankofamerica.com", "NFLX": "netflix.com", "CRM": "salesforce.com",
    "ORCL": "oracle.com", "ACN": "accenture.com", "MCD": "mcdonalds.com",
    "CSCO": "cisco.com", "IBM": "ibm.com", "ADBE": "adobe.com",
    "NOW": "servicenow.com", "QCOM": "qualcomm.com", "TXN": "ti.com",
    "INTC": "intel.com", "AMD": "amd.com", "GE": "ge.com",
    "CAT": "caterpillar.com", "DE": "deere.com", "BA": "boeing.com",
    "LMT": "lockheedmartin.com", "RTX": "rtx.com", "HON": "honeywell.com",
    "UNP": "up.com", "NEE": "nexteraenergy.com", "DIS": "disney.com",
    "SBUX": "starbucks.com", "NKE": "nike.com", "SPOT": "spotify.com",
    "SHOP": "shopify.com", "SLB": "slb.com", "PFE": "pfizer.com",
    "TMO": "thermofisher.com", "ABT": "abbott.com", "GS": "goldmansachs.com",
    "MS": "morganstanley.com", "AXP": "americanexpress.com", "BRK-B": "berkshirehathaway.com",
    "BKNG": "booking.com", "UBER": "uber.com", "ABNB": "airbnb.com",
    "PYPL": "paypal.com", "COIN": "coinbase.com", "MELI": "mercadolibre.com",
    "PLTR": "palantir.com", "PANW": "paloaltonetworks.com", "CRWD": "crowdstrike.com",
    "ANET": "arista.com", "SNOW": "snowflake.com", "MU": "micron.com",
    "ASML": "asml.com", "TSM": "tsmc.com", "SAP": "sap.com",
    "NVO": "novonordisk.com", "NVS": "novartis.com", "AZN": "astrazeneca.com",
    "GILD": "gilead.com", "AMGN": "amgen.com", "VRTX": "vrtx.com",
    "ISRG": "intuitivesurgical.com", "DHR": "danaher.com", "MDT": "medtronic.com",
    "BHP": "bhp.com", "RIO": "riotinto.com", "VALE": "vale.com",
    "FCX": "fcx.com", "NEM": "newmont.com", "LIN": "linde.com",
    "SHW": "sherwin-williams.com", "SCCO": "southerncopper.com",
    "XOM": "exxonmobil.com", "CVX": "chevron.com", "SHEL": "shell.com",
    "TTE": "totalenergies.com", "COP": "conocophillips.com", "BP": "bp.com",
    "PBR": "petrobras.com.br", "EQNR": "equinor.com",
    "O": "realtyincome.com", "PLD": "prologis.com", "WELL": "welltower.com",
    "VZ": "verizon.com", "T": "att.com", "TMUS": "t-mobile.com",
    "PM": "pmi.com", "MO": "altria.com", "UL": "unilever.com",
    "DEO": "diageo.com", "CL": "colgate.com", "MDLZ": "mondelezinternational.com",
    "TGT": "target.com", "TM": "toyota.com", "SONY": "sony.com",
    "BABA": "alibaba.com", "PDD": "pinduoduo.com", "HSBC": "hsbc.com",
    "SAN": "santander.com", "BBVA": "bbva.com", "ITUB": "itau.com.br",
    "IBN": "icicibank.com", "HDB": "hdfcbank.com", "MUFG": "mufg.jp",
    "ING": "ing.com", "NU": "nu.com.br", "IBKR": "interactivebrokers.com",
    "BX": "blackstone.com", "SPGI": "spglobal.com", "SCHW": "schwab.com",
    "USB": "usbank.com", "BNY": "bny.com", "FISV": "fiserv.com",
    "C": "citigroup.com", "AIG": "aig.com", "TJX": "tjx.com",
    "ROST": "rossstores.com", "GM": "gm.com", "RACE": "ferrari.com",
    "ORLY": "oreillyauto.com", "FDX": "fedex.com", "MMM": "3m.com",
    "PSX": "phillips66.com", "GEV": "gevernova.com", "HWM": "howmet.com",
    "PCAR": "paccar.com", "SIEGY": "siemens.com", "ARM": "arm.com",
    "AMAT": "appliedmaterials.com", "LRCX": "lamresearch.com",
    "KLAC": "kla.com", "ADI": "analog.com", "MRVL": "marvell.com",
    "INFY": "infosys.com", "DELL": "dell.com", "WDC": "westerndigital.com",
    "MSI": "motorolasolutions.com", "ADP": "adp.com", "CEG": "constellationenergy.com",
    "VST": "vistratenergy.com", "TLN": "talenenergy.com", "CVS": "cvshealth.com",
    "BMY": "bms.com", "GSK": "gsk.com", "NTES": "netease.com",
    # --- Tanda 1 (v1.5.16) ---
    "F": "ford.com",
    "EBAY": "ebay.com",
    "CCL": "carnival.com",
    "LVS": "sands.com",
    "DECK": "deckers.com",
    "JD": "jd.com",
    "AVY": "averydennison.com",
    "HSY": "thehersheycompany.com",
    "KMB": "kimberly-clark.com",
    "SYY": "sysco.com",
    "BG": "bunge.com",
    "BIIB": "biogen.com",
    "MRNA": "modernatx.com",
    "CAH": "cardinalhealth.com",
    "NTRA": "natera.com",
    "JCI": "johnsoncontrols.com",
    "SNA": "snapon.com",
    "DAL": "delta.com",
    "UAL": "united.com",
    "AAL": "aa.com",
    "OXY": "oxy.com",
    "BKR": "bakerhughes.com",
    "HAL": "halliburton.com",
    "CCJ": "cameco.com",
    "NUE": "nucor.com",
    "MOS": "mosaicco.com",
    "DD": "dupont.com",
    "DOW": "dow.com",
    "IP": "internationalpaper.com",
    "IFF": "iff.com",
    "DOCU": "docusign.com",
    "TWLO": "twilio.com",
    "TEAM": "atlassian.com",
    "VRSN": "verisign.com",
    "HPQ": "hp.com",
    "GLW": "corning.com",
    "GRMN": "garmin.com",
    "SNDK": "sandisk.com",
    "SWKS": "skyworksinc.com",
    "ALAB": "asteralabs.com",
    "PINS": "pinterest.com",
    "SNAP": "snap.com",
    "ROKU": "roku.com",
    "BIDU": "baidu.com",
    "WFC": "wellsfargo.com",
    "BCS": "barclays.com",
    "LYG": "lloydsbankinggroup.com",
    "AMX": "americamovil.com",
    "VOD": "vodafone.com",
    # --- Tanda 2 (v1.5.26) ---
    "SPCX": "spacex.com",
    "HOOD": "robinhood.com",
    "MSTR": "microstrategy.com",
    "CRWV": "coreweave.com",
    "RBLX": "roblox.com",
    "RKLB": "rocketlabusa.com",
    "OKLO": "oklo.com",
    "NBIS": "nebius.com",
    "FSLR": "firstsolar.com",
    "XPEV": "xpeng.com",
    "NIO": "nio.com",
    "SE": "sea.com",
    "TCOM": "trip.com",
    "STNE": "stone.co",
    "XP": "xpinc.com",
    "PAGS": "pagbank.com.br",
    "EFX": "equifax.com",
    "ZM": "zoom.us",
    "UPST": "upstart.com",
    "HIMS": "forhims.com",
    "PATH": "uipath.com",
    "AI": "c3.ai",
    "ETSY": "etsy.com",
    "TEM": "tempus.com",
    "ASTS": "ast-science.com",
    "RGTI": "rigetti.com",
    "B": "barrick.com",
    "KGC": "kinross.com",
    "HMY": "harmony.com",
    "GFI": "goldfields.com",
    "PAAS": "panamericansilver.com",
    "CDE": "coeur.com",
    "HL": "hecla.com",
    "MP": "mpmaterials.com",
    "NXE": "nexgenenergy.ca",
    "LAC": "lithiumamericas.com",
    "FMX": "femsa.com",
    "STLA": "stellantis.com",
    "HMC": "honda.com",
    "ERIC": "ericsson.com",
    "PHG": "philips.com",
    "NGG": "nationalgrid.com",
    "GT": "goodyear.com",
    "HOG": "harley-davidson.com",
    "ANF": "abercrombie.com",
    "URBN": "urbn.com",
    "YELP": "yelp.com",
    "TRIP": "tripadvisor.com",
    "XYZ": "block.xyz",
    "KB": "kbfg.com",
}

DOMINIOS.update({   # Tanda 3 (v1.5.37)
    "AAP": "advanceautoparts.com",
    "ABEV": "ambev.com.br",
    "AGRO": "adecoagro.com",
    "AEG": "aegon.com",
    "AKO-B": "koandina.com",
    "ARCO": "arcosdorados.com",
    "ASR": "asur.com.mx",
    "BAK": "braskem.com",
    "BB": "blackberry.com",
    "BBD": "bradesco.com.br",
    "BIOX": "biocerescrops.com",
    "BMNR": "bitminetech.io",
    "BSBR": "santander.com.br",
    "CAAP": "corporacionamericaairports.com",
    "CAR": "avisbudgetgroup.com",
    "CLS": "celestica.com",
    "CX": "cemex.com",
    "E": "eni.com",
    "EMBJ": "embraer.com",
    "GGB": "gerdau.com",
    "GLNG": "golarlng.com",
    "GLOB": "globant.com",
    "GPRK": "geopark.com",
    "HUT": "hut8.com",
    "IREN": "iren.com",
    "JMIA": "jumia.com",
    "JOYY": "joyy.com",
    "KEEL": "keelinfra.com",
    "KEP": "kepco.co.kr",
    "KOF": "coca-colafemsa.com",
    "LAR": "lithiumarg.com",
    "LND": "brasil-agro.com",
    "MFG": "mizuhogroup.com",
    "MUX": "mcewenmining.com",
    "NG": "novagold.com",
    "NMR": "nomuraholdings.com",
    "NOK": "nokia.com",
    "ONDS": "ondas.com",
    "PAC": "aeropuertosgap.com.mx",
    "PBI": "pitneybowes.com",
    "PKX": "posco-inc.com",
    "RIOT": "riotplatforms.com",
    "SATL": "satellogic.com",
    "SBS": "sabesp.com.br",
    "SDA": "suncartech.com",
    "SID": "csn.com.br",
    "SPCE": "virgingalactic.com",
    "SUZ": "suzano.com.br",
    "TS": "tenaris.com",
    "TIMB": "tim.com.br",
    "TV": "televisa.com",
    "TX": "ternium.com",
    "UGP": "ultra.com.br",
    "VIST": "vistaenergy.com",
    "VIV": "telefonica.com.br",
    "WB": "weibo.com",
    "XRX": "xerox.com",
    "TRV": "travelers.com",
})
DOMINIOS.update({   # tanda 4 (v1.5.141)
    "SKHY": "skhynix.com",
    "SMSN": "samsung.com",
    "HHPD": "honhai.com",
    "NEC1": "nec.com",
    "ADS": "adidas.com",
    "MBG": "mercedes-benz.com",
    "NSAN": "nissan-global.com",
    "PCRF": "panasonic.com",
    "LREN3": "lojasrenner.com.br",
    "MGLU3": "magazineluiza.com.br",
    "BSN": "danone.com",
    "NATU3": "natura.com.br",
    "BAS": "basf.com",
    "BAYN": "bayer.com",
    "HAPV3": "hapvida.com.br",
    "EOAN": "eon.com",
    "DTEA": "telekom.com",
    "PRIO3": "prio3.com.br",
    "RENT3": "localiza.com",
    "WEGE3": "weg.net",
    "BBAS3": "bb.com.br",
    "BPA11": "btgpactual.com",
    "ANT": "anthropic.com",
    "B3SA3": "b3.com.br",
    "RDOR3": "rededorsaoluiz.com.br",
    "EQTL3": "equatorialenergia.com.br",
})



_COLORES_INICIALES = ["#dbeafe", "#dcfce7", "#fef3c7", "#fce7f3", "#ede9fe", "#e0f2fe", "#ffedd5", "#f1f5f9"]


def _archivo_local(ticker: str):
    for ext in EXTENSIONES:
        p = CARPETA_LOGOS / f"{ticker}{ext}"
        if p.is_file():
            return p
    return None


@functools.lru_cache(maxsize=512)
def _data_uri(ticker: str):
    p = _archivo_local(ticker)
    if p is None:
        return None
    try:
        return f"data:{EXTENSIONES[p.suffix.lower()]};base64," + base64.b64encode(p.read_bytes()).decode("ascii")
    except OSError:
        return None


@functools.lru_cache(maxsize=512)
def _url_static(ticker: str):
    """Direccion del logo servido por Streamlit (static/logos), o None si no hay archivo."""
    p = _archivo_local(ticker)
    return None if p is None else f"{URL_STATIC_LOGOS}/{urllib.parse.quote(p.name)}"


def url_favicon(ticker: str, tam: int = 64):
    dom = DOMINIOS.get(ticker)
    if not dom or LOGOS_EN_LINEA != "google":
        return None
    return f"https://www.google.com/s2/favicons?domain={dom}&sz={tam}"


def logo_url(ticker: str):
    """Fuente de la imagen (data URI local o favicon), o None si solo hay iniciales."""
    return _url_static(ticker) or url_favicon(ticker)


def logo_html(ticker: str, tam: int = 28) -> str:
    """HTML del logo (sin JavaScript): imagen si hay, si no un circulo con iniciales."""
    src = logo_url(ticker)
    if src:
        return (f'<img class="tv-logo" src="{src}" width="{tam}" height="{tam}" alt="" loading="lazy" '
                f'style="width:{tam}px;height:{tam}px;border-radius:6px;object-fit:contain;flex-shrink:0;background:#fff">')
    ini = "".join(ch for ch in str(ticker) if ch.isalnum())[:2].upper() or "?"
    color = _COLORES_INICIALES[int(hashlib.md5(str(ticker).encode()).hexdigest(), 16) % len(_COLORES_INICIALES)]
    return (f'<span class="tv-ini" style="display:inline-block;flex-shrink:0;text-align:center;border-radius:50%;'
            f'font-weight:700;color:#475569;width:{tam}px;height:{tam}px;background:{color};'
            f'line-height:{tam}px;font-size:{max(tam // 2 - 1, 9)}px">{ini}</span>')
