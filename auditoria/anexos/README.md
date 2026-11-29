# Anexos de la auditoría del Score de Seguridad del Dividendo (29/11/2026)

Acompañan a `auditoria/INFORME_AUDITORIA.md`. Son los archivos de trabajo de la auditoría, tal como los dejaron sus autores; el informe es la síntesis y, donde un auditor y su refutador no coinciden, manda lo que dice el informe (columna «Veredicto del refutador»).

**Aclaración sobre las rutas.** En estos archivos aparecen rutas que empiezan con «SCR/…» (o con `/tmp/claude-0/…/scratchpad/…`). Son de la carpeta temporal donde se hizo la auditoría, que no se sube al repositorio: `SCR/repo` era una copia de solo lectura del repo; `SCR/trabajo/<id>/` eran las carpetas de scripts de cada auditor y refutador; `SCR/material/` tenía el Word pasado a texto y la planilla pasada a CSV. Las tablas que respaldan los números del informe están copiadas acá en `tablas/`. Los scripts de cada auditor no se copiaron (se pueden rehacer con la herramienta de abajo).

## Contenido

- `hallazgos/`: los hallazgos de los 10 auditores. Cada área tiene dos archivos: `A«N».md` (primera pasada) y `A«N»_continuacion.md` (segunda pasada de otro auditor Opus: hallazgos nuevos y correcciones; existe porque a la primera pasada se le impuso un tope de pasos). Áreas: A1 fidelidad al Word (versión 2) · A2 decisiones de la versión 3 · A3 versión 1 · A4 historial de dividendos · A5 datos contables · A6 sectores especiales · A7 estadística de la comparación con SSD · A8 versiones 3.1 y 3.2 · A9 respaldo teórico · A10 casos por empresa.
- `refutaciones/`: los veredictos de los 10 refutadores Opus (`R«N».md` revisa los dos archivos de `A«N»`). Una primera pasada de refutadores con Sonnet se descartó entera y no está acá.
- `NOTAS_JUEZ.md`: verificaciones propias del coordinador (recálculo idéntico, resultado de las pruebas, casos revisados en los pagos crudos) y la nota de proceso.
- `herramienta_auditoria.py`: la herramienta común para recalcular las 5 versiones de las 158 empresas en un segundo (`datos()`, `calcular()`, `capa()`, `cat()`). Corre desde la carpeta del repositorio.
- `tablas/`: salidas de texto, CSV o JSON chicos que respaldan los números principales:
  - Pagos erráticos (punto 1): `A4_erraticos_variantes.txt` (las variantes k / W / historia corta).
  - Suspensiones y recortes (H02, H05, H13): `A4_suspensiones.txt`, `A4_medidas.txt`, `A4b_recorte_en_curso.txt`.
  - Marcas de crisis (H06): `A4b_marcas_de_crisis.txt`, `A8b_efecto_crisis.txt`.
  - Los 14 cambios de la versión 3: `A2_ablacion_14_cambios.txt` y la verificación independiente `R2_ablacion_14_cambios.txt`.
  - Utilities (punto 2) y prueba ácida: `A6_utilities_punto2.txt`, `A6_prueba_acida.txt`.
  - Concordancia, bordes, kappa, sobreajuste y validación cruzada (H28, H29, puntos 3 y 4): `A7_*.txt`, `A7b_*.txt`, `R7_grilla.txt`, `R7_recortes_2020.txt`.
  - Versiones 3.1 y 3.2 (H01, H07, H08, H25-H30): `A8_cambios_de_categoria.md` (las 92 y 87 empresas que cambian, con la razón), `A8_ciclicas_por_industria.md`, `A8_tabla_capa.csv`, `A8_variantes_capa.txt`, `A8b_universo_69.txt`, `A8b_mitades.txt`, `A8b_orden.txt`, `A8b_31_vs_32.txt`.
  - Casos por empresa (A10): `A10_tabla_casos.csv`, `A10b_resumen_filas.txt`.
  - Fuentes consultadas en internet por A9: `A9b_notas_fuentes_web.md`.
  - Verificaciones del juez: `juez_h03_variable_capital.py` y `juez_h03_salida.txt` (H03: qué pasa si la variable de capital que falta valiera gris o cero), `juez_tjx_rost.py` y `juez_tjx_rost_dividendos_pagados.txt` (H11: dividendos pagados de TJX y Ross por ejercicio).

## Archivos de `tablas/`

    A10_tabla_casos.csv
    A10b_resumen_filas.txt
    A2_ablacion_14_cambios.txt
    A4_erraticos_variantes.txt
    A4_medidas.txt
    A4_suspensiones.txt
    A4b_marcas_de_crisis.txt
    A4b_recorte_en_curso.txt
    A6_prueba_acida.txt
    A6_utilities_punto2.txt
    A7_bordes_ssd.txt
    A7_concordancia_recalculo.txt
    A7_freno_mitades.txt
    A7_grilla_validacion_cruzada.txt
    A7_kappa_bootstrap.txt
    A7_recalibraciones_triviales.txt
    A7_sectores_reglas.txt
    A7b_auc_potencia.txt
    A7b_bloque_fuera_de_muestra.txt
    A7b_bordes_grupos.txt
    A7b_kfold.txt
    A7b_recortes_2020.txt
    A8_cambios_de_categoria.md
    A8_ciclicas_por_industria.md
    A8_tabla_capa.csv
    A8_variantes_capa.txt
    A8b_31_vs_32.txt
    A8b_efecto_crisis.txt
    A8b_mitades.txt
    A8b_orden.txt
    A8b_universo_69.txt
    A9b_notas_fuentes_web.md
    R2_ablacion_14_cambios.txt
    R7_grilla.txt
    R7_recortes_2020.txt
    juez_h03_salida.txt
    juez_h03_variable_capital.py
    juez_tjx_rost.py
    juez_tjx_rost_dividendos_pagados.txt
