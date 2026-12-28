# TodoCedears — Guía de estilo aprobada

**Regla de Guille (21/12/2026): lo que está en esta guía está aprobado. No se cambia ningún color, brillo, letra ni tamaño sin su decisión expresa.**
Si algo nuevo de la app (por ejemplo, el modo oscuro del resto de las páginas) necesita un color que no está acá, se le presentan opciones y decide él.

Los valores salen del código: `ui/inicio.py` (paletas `CLARO` y `OSCURO`, constantes `ORO_*`, `CELESTE_*`, `FRANJA`, función `css_fondo_app`), `ui/estilo.py` (franja, cotizaciones, tabla y solapas) y `ui/tema.py` (`SCRIPT_TEMA`).
Si se cambia el código con una decisión nueva de Guille, se actualiza esta guía en el mismo momento.

---

## 1. Identidad: colores de Argentina (Guille, 21/12/2026)

| Elemento | Modo claro | Modo oscuro |
|---|---|---|
| «Todo» del logo | color del texto, `#111827` | blanco, `#F3F4F6` |
| «Cedears» del logo | celeste vivo, degradé `#4FAEF0 → #2A97E6 → #1A86D6` | celeste de la bandera, degradé `#9CC6EC → #74ACDF → #5E9BD3` |
| Brillo de «Cedears» | **sin brillo** | brillo celeste: `drop-shadow(0 0 2px rgba(116,172,223,.55))`, `(0 0 6px …,.30)`, `(0 0 12px …,.12)` |
| Mensaje («Conocelos antes de invertir.») | degradé `#167FCC → #2A97E6` | celeste `#74ACDF` |
| Botón «Comenzar» | dorado intermedio (opción C, 21/12): `#FFCF4A → #F8BC1E → #F2AE0C → #E09F0A` | dorado: `#FFD45C → #FCC63A → #F6B40E → #E5A50A` |
| Letra del botón | oscura, `#1A1206` | oscura, `#1A1206` |
| Sombra del botón | `0 6px 18px rgba(224,159,10,.30)` + brillo interno `inset 0 1px 0 rgba(255,255,255,.35)` | `0 8px 26px rgba(246,180,14,.35)` + brillo interno `inset 0 1px 0 rgba(255,255,255,.35)` |
| Franja de arriba (4 px) | celeste-blanca-celeste: `#74ACDF / #FFFFFF / #74ACDF` | igual |
| Etiqueta «Analizá, filtrá e invertí mejor» | letra `#0F6FB8`, fondo `#E8F4FD`, borde `#A9D3F5` | letra `#74ACDF`, fondo `rgba(116,172,223,.08)`, borde `rgba(116,172,223,.45)` |

El dorado se usa en el botón «Comenzar» y en «Evalúa tu Portfolio» (mismo dorado, misma letra y mismo brillo; Guille, 21/12/2026). En nada más.
El verde de antes (`#31CE91 → #16BD84`) ya no se usa en el inicio.

## 2. Fondo (en toda la app, los dos modos; v1.5.132)

| | Modo claro | Modo oscuro |
|---|---|---|
| Color de base | `#F5F9FD` | `#0B101B`, con un degradé hacia `#0E1A2B` abajo a la derecha |
| Resplandor celeste, arriba a la derecha | `radial-gradient(620px 460px at 100% 150px, rgba(42,151,230,.26), transparent 70%)` | `radial-gradient(640px 460px at 100% 150px, rgba(116,172,223,.20), transparent 70%)` |
| Resplandor dorado, abajo a la izquierda | `radial-gradient(640px 480px at 0% 100%, rgba(246,180,14,.16), transparent 70%)` | `radial-gradient(560px 420px at 0% 100%, rgba(246,180,14,.10), transparent 70%)` |
| Resplandor suave en el centro | `radial-gradient(420px 320px at 70% 62%, rgba(79,174,240,.10), transparent 70%)` | `radial-gradient(520px 380px at 72% 60%, rgba(116,172,223,.06), transparent 70%)` |

El fondo queda fijo detrás de todo y no se mueve al bajar por la página.

## 3. Textos y bordes

| | Modo claro | Modo oscuro |
|---|---|---|
| Texto principal | `#111827` | `#F3F4F6` |
| Texto secundario | `#6B7280` | `#9CA3AF` |
| Bordes | `#E5E7EB` / `#D1D5DB` | `rgba(255,255,255,.08)` / `rgba(255,255,255,.16)` |
| Tarjetas | blancas, borde `#E5E7EB`, sombra `0 10px 30px rgba(0,0,0,.06)` | vidrio esmerilado: degradé blanco 5 a 11 % sobre `rgba(28,40,54,.55)`, borde `rgba(255,255,255,.15)` |

## 4. Colores de los datos

| | Modo claro | Modo oscuro |
|---|---|---|
| Positivo / sube | `#1F8A63` sobre `#D3F1E5` | `#10B981` |
| Neutro | `#B7791F` sobre `#FCEBBC` | `#F59E0B` |
| Negativo / baja | `#D2553D` sobre `#FDE4DE` | `#EF4444` (baja: `#F87171`) |
| Gráfico de línea | `#1A8FE0` | `#74ACDF` |

Los colores de las categorías del Score de Seguridad del Dividendo salen de `data/score_dividendo.py` (`CATEGORIAS`) y no se tocan.

## 5. Letras

- Logo «TodoCedears»: Source Sans, peso 800, 40 px (32 px en el celular), espaciado −1 px.
- Título del inicio: peso 700, entre 34 y 46 px según la pantalla, espaciado −1,2 px.
- Toda la app: Inter (con Source Sans de respaldo), números de ancho fijo (Guille, 21/12/2026; antes Roboto Condensed).
- Textos justificados (regla general de Guille).

## 6. Tema al arrancar (opción C, 21/12/2026)

1. Si la persona eligió con la luna o el sol, se respeta siempre (queda guardado en su navegador).
2. Si no eligió: según su dispositivo (oscuro o claro).
3. Si el dispositivo no informa nada: oscuro.

## 7. Pantalla de «Comenzar» (decisiones de Guille, 20 y 21/12/2026)

- Franja de arriba solo con logo, interruptor claro/oscuro y toro. Sin links, buscador, menú ni «Comenzar» arriba.
- Sin barra de cotizaciones (por ahora) y sin pie ni aviso legal.
- «Powered by Claude AI» arriba a la derecha de la vista previa.
- Todo entra en la pantalla de la compu sin espacio desaprovechado (el bloque se agranda o achica según la pantalla).
- Tabla de muestra: solo el nombre de la empresa; los scores como cuadradito con el número en color, sin leyenda.
- Tabla de muestra: títulos «Rent. Div.» y «Seg. Div.», con los números centrados (21/12). La barrita de Valoración queda como estaba.
- Celular de muestra: Rent. Div. y Seg. Div. centrados.

## 8. Franja de arriba y cotizaciones (Guille, 21/12/2026; en todas las páginas menos la de «Comenzar»)

- Franja: continuación de la de «Comenzar» (rayita celeste-blanca-celeste, fondo blanco u oscuro según el modo). Ya no es negra. Logo, links, «Evalúa tu Portfolio» en dorado, ajustado al texto (7 × 12 px de aire, 32 px de alto; Guille, 22/12/2026: «sino sobra mucho y llama demasiado la atención»), interruptor luna / sol, toro y menú.
- Cotizaciones: nombre chico arriba; valor en negrita y porcentaje al lado (en una pastilla de color en el modo claro; suelto en el oscuro). Flecha a la derecha: al tocarla corre las cotizaciones; al llegar al final, vuelve al principio. Cuando ya se corrió, aparece otra flecha a la izquierda para volver. Antes de cada flecha la barra se difumina hacia su fondo (70 px), solo del lado en que hay más para ver. La cotización cortada siempre queda asomando y al final no queda un casillero vacío; si entran todas, no hay flechas (Guille, 22/12/2026).
- Orden: Dólar Oficial, MEP, CCL, Merval, S&P 500, Nasdaq, Dow 30, Russell 2000, Bitcoin, Oro, Petróleo Brent, Bono 10 años, VIX, Europa.

## 9. Tabla de empresas = pantalla de inicio (Guille, 21/12/2026)

- **Tamaño compacto en la compu (opción C, Guille, 22/12/2026), para ver más empresas y ETFs:** cotizaciones de 42 px de alto (nombre 11 px, valor 13 px); interruptor, buscador, filtro y Excel de 32 px de alto; renglones de la tabla de 48 px (en ETFs, más si la descripción ocupa tres renglones). El celular no cambia.

- Columnas: Nro. · Empresa · Ticker · Sector e Industria · País · Cap. Bursátil · Precio · Valoración · Calidad de la Empresa · Seguridad del Dividendo. El Dividend Yield queda para elegir en el Filtro.
- Títulos centrados en su columna, con la flechita de orden por fuera del texto. País también centrado; en Empresa y en Sector e Industria el contenido va a la izquierda.
- País: solo el nombre, sin bandera. Ticker: solo las letras, sin rectángulo. Nombre de empresa largo: se corta con «…».
- Precio y capitalización sin signo y con coma decimal. En la ficha el precio sigue con «US$».
- **Valoración (opción 2):** línea gris de 2 px y 170 px de ancho, con un puntito de 14 px del color de la categoría. Izquierda = barata, derecha = cara. Al ordenar por Valoración, los puntitos van en progresión perfecta (se ordena por el mismo puntaje que ubica el puntito). Sin letras; el nombre de la categoría se ve al pasar el mouse. Nunca en celeste.
- **Calidad y Seguridad del Dividendo:** número y barrita celeste. Guion si no hay dato. No se cambia («eso no lo varíes»); sin cuadraditos de color (Guille, 22/12/2026).
- Celular: una tarjeta por empresa, con «Barata · Cara» y el nombre de la categoría escrito.

| | Modo claro | Modo oscuro |
|---|---|---|
| Puntito, de barata a cara | `#15803D` `#82B93F` `#EAB308` `#F97316` `#DC2626` | `#22C55E` `#82B93F` `#EAB308` `#F97316` `#EF4444` |
| Línea | `#C3CAD4` | `rgba(255,255,255,.28)` |
| Barrita celeste | `#4FAEF0 → #2A97E6 → #1A86D6` sobre `#E5E7EB` | `#5E9BD3 → #74ACDF → #9CC6EC` sobre `rgba(255,255,255,.10)`, con brillo celeste |
| Interruptor Empresas / ETFs activo | letra `#0F6FB8`, fondo `#E8F4FD`, borde `#A9D3F5` | letra `#9CC6EC`, fondo `rgba(116,172,223,.16)`, borde `rgba(116,172,223,.45)` |

### Tabla de ETFs (Guille, 22/12/2026: «todos los cambios estéticos también a ETFs»)

- La misma tabla, con sus columnas: Nro. · ETF · Ticker · Precio · Descripción · Categoría · Gestor · AUM · Comisión · Div. Yield. Mismos títulos, letras, colores, fondo oscuro propio y tarjeta en el celular. Precio y AUM sin signo y con coma decimal.

## 10. Solapas de cada empresa y de cada ETF (Guille, 21 y 22/12/2026)

- Con íconos de línea, el mismo juego en los dos modos. La elegida se ilumina igual que el título elegido de la tabla: letra, ícono y subrayado en `#0F6FB8` (claro) y `#74ACDF` (oscuro). También las solapas de adentro (Estados Financieros).
- «Análisis Fundamental» pasa a **«Nuestro Análisis»** (lupa con barritas) y «Análisis Técnico y Rendimiento» pasa a **«Técnico»**.

### Rango de Fair Value razonable, en la solapa Valuación (Guille, 26/12/2026: «me gusta, de acuerdo»; nombre del 28/12/2026)

- Debajo del Fair Value: cartelito, «Rango de Fair Value razonable según nuestras estimaciones» con su «?» (13 px, hasta 235 px de ancho) y el rango en negrita (14,5 px). Fondo `#FDF0BD`, letra `#713F12`, esquinas de 12 px.
- En «Precio contra el Fair Value de cada método»: franja de 18 px de alto detrás de la línea, `#EAB308` al 42 %, con su renglón en la leyenda. En el modo oscuro se invierte con el resto de la ficha.

## 11. Pendiente (no decidido)

- El modo oscuro propio de lo que falta: fichas, mapa, ideas, cartera y los paneles (Filtro, Noticias, Calendario, menú). Hoy se invierten los colores.
- El Score de Calidad de la Empresa (hoy la columna muestra el puntaje de precio).
