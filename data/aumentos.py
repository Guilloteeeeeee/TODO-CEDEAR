"""
Años seguidos de aumentos del dividendo: una sola cuenta para toda la app (24/12/2026, error corregido).

Había tres números para lo mismo. Coca-Cola: 23 años en la ficha (sumaba por año calendario y un pago corrido de diciembre a enero cortaba la racha), 63 en
el Score de Seguridad y 64 en la lista de Reyes. Exxon: 4 en el score («lleva solo 4 años seguidos subiendo el dividendo») y 44 en la lista de Aristócratas:
la mediana de los pagos del año no ve el aumento que se hace en el último trimestre.

Ahora manda la lista de Reyes y Aristócratas que cargó Guille (data/ideas_listas.json) y, en el resto, la cuenta del score: un año es de aumento si subió
el pago habitual o si los pagos regulares del año sumaron más que los del anterior. El número se guarda en data/score_dividendo.json y lo muestra la ficha.
"""
import json
import os

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ideas_listas.json")
_LISTA = None


def lista():
    """{ticker: años seguidos de aumentos} de las listas de Reyes y Aristócratas; {} si no se puede leer."""
    global _LISTA
    if _LISTA is None:
        try:
            with open(RUTA, encoding="utf-8") as f:
                d = json.load(f)
            _LISTA = {}
            for k in ("aristocratas", "reyes"):
                for t, n in ((d.get(k) or {}).get("anios") or {}).items():
                    _LISTA[str(t).upper()] = max(int(n), _LISTA.get(str(t).upper(), 0))
        except (OSError, ValueError, TypeError):
            _LISTA = {}
    return _LISTA


def racha(ticker, contada):
    """La racha que vale: la de la lista si la empresa está; si no, la contada con los pagos que trae Yahoo."""
    return lista().get(str(ticker or "").upper()) or int(contada or 0)
