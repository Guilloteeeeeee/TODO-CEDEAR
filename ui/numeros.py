"""Los números como se escriben en la Argentina: coma decimal y punto de miles (la tabla ya los mostraba así; ver GUIA_DE_ESTILO.md, punto 8)."""
_CAMBIO = str.maketrans({",": ".", ".": ","})


def ar(texto):
    """«1,234.56» → «1.234,56». Recibe el número como lo arma Python (coma de miles y punto decimal), con su signo, «%» o «x»."""
    return str(texto).translate(_CAMBIO)
