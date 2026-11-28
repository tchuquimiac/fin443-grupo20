# E2 – Nugget FC · ¿Le ganan las carteras basadas en riesgo a 1/N en el IPSA?

Programación en Finanzas (FIN443), Magíster en Finanzas UAI, 2026.
Grupo Nugget FC: Tomás Chuquimia (`Tchuquimiac`), Nicolás Lama (`nicolama7`), Mateo Campos (`Mateocv14`), Vicente Parodi (`vicenteparodi`).

## Pregunta
¿Superan fuera de muestra las carteras de mínima varianza, paridad de riesgo y escaladas por volatilidad (*volatility-managed*) al portafolio 1/N en las acciones del IPSA, una vez descontados los costos de transacción estimados con datos públicos? ¿Y a partir de qué costo deja cada una de superarlo?

La respuesta y todas las cifras están en `informe.pdf`.

## Cómo se ejecuta (un comando)
```
pip install -r requirements.txt
python codigo/main.py
```
- También se puede abrir `codigo/main.py` en Spyder y presionar F5.
- Si no está instalado scikit-learn, `main.py` corre igual y omite solo la validación V01 (626 cifras en vez de 627; ninguna otra cambia). Con `pip install -r requirements.txt` queda instalado.
- Todo el proyecto es ese único archivo: lee los datos ya descargados de `datos/`, no usa internet y escribe todo en `resultados/`.
- Tarda menos de dos minutos.
- No tiene rutas propias: todas cuelgan de la ubicación del repositorio (`RAIZ`, PARTE 0).

## Qué muestra la consola
Cada cifra sale con su identificador, su valor y **la línea de `codigo/main.py` que la calcula**:
```
[S01] Spread efectivo mediano (acción-mes, ec. 10 'monthly corrected'): 0.0069 fracción del precio   ← línea 1366 (a partir de línea 740)
```
- **"a partir de":** cuando la línea que calcula la cifra solo resume, anualiza o cambia de unidad un resultado, se agrega la línea de la fórmula de origen.
- **Tablas:** la consola indica la línea que calcula cada columna.
- **Secciones de la consola:** 1 datos · 2 universo · 3 carteras · 4 resultados brutos · 5 spreads · 6 resultados netos · 7 costo de equilibrio · 8 test de Sharpe · 9 sensibilidad, robustez y figuras · 10 validación (16 pruebas que terminan en [OK]).

## Qué produce (`resultados/`)
| Archivo | Contenido |
|---|---|
| `log_ejecucion.txt` | Copia completa de la consola |
| `cifras_informe.csv` | Las 627 cifras: `id`, descripción, valor, unidad, `calculado_en` (línea de `main.py` que la calcula) y `a_partir_de` |
| `tablas/` | T1 bruto, T2 neto, T3 costo de equilibrio, T4 test de Sharpe, T5 sensibilidad a costos, T6 robustez, liquidez anual, universo mes a mes y controles de calidad de los datos |
| `series/` | Pesos objetivo, retornos diarios brutos y netos, spreads mensuales |
| `figuras/` | F1 riqueza neta, F2 Sharpe vs costo, F3 rotación y costos, F4 spreads, F5 exposición del escalamiento |

Archivos auxiliares, que **no** son parte del comando principal:
- `mapa_cifras_informe.csv`, `auditoria_informe.txt` y `citas_por_seccion.csv`: los escribe `informe/generar_informe.py` al armar el PDF. Son el mapa de cada número del informe con la línea que lo calcula y los controles de que no hay números escritos a mano.
- `verificaciones/`: la escribe `codigo/comparar_corridas.py` al comparar dos corridas.

## Estructura de `codigo/main.py` (un solo archivo, por partes)
| Parte | Contenido |
|---|---|
| 0 | **Parámetros**: lo único que se cambia (ventana, costos, período, acciones a excluir, rutas) |
| 1 | Registro de cifras: cada número se imprime con su ID y la línea que lo calcula |
| 2 | Datos: lectura de Yahoo y del Banco Central, retorno total con dividendos, limpieza y calidad |
| 3 | Universo point-in-time del IPSA (sin sesgo de supervivencia) |
| 4 | Ventana de 252 días y covarianzas (muestral y Ledoit-Wolf) |
| 5 | Carteras: 1/N, mínima varianza, paridad de riesgo, Markowitz y Tu-Zhou |
| 6 | Escalamiento por volatilidad |
| 7 | Pesos en cada rebalanceo y motor del backtest (deriva, rotación, quiebra) |
| 8 | Métricas: CAGR, volatilidad, Sharpe, máxima caída, rotación |
| 9 | Spreads de Abdi y Ranaldo, costos y costo de equilibrio |
| 10 | Test de Sharpe de Ledoit y Wolf (HAC y bootstrap) y ajuste de Holm |
| 11 | Robustez (ventana larga, subperíodo, otro bloque, sin apalancamiento) |
| 12 | Figuras |
| 13 | Validación (V01–V16) |
| 14 | `main()`: corre todo en orden |

## Datos (todos públicos, ya descargados en `datos/`)
- **Composición histórica del IPSA** (`ipsa_eventos.csv`): reconstruida desde los anuncios de rebalanceo de S&P Dow Jones Indices, la Bolsa de Santiago y la prensa, con la fuente de cada evento. La lista oficial MSCI IPSA (`msci_ipsa_2026_09_01.csv`) sirve de control. Detalle en `datos/LEEME_datos.md`.
- **Precios, volumen y dividendos**: Yahoo Finance (`.SN`), un CSV por acción en `datos/yahoo/acciones/`, más el ETF It Now IPSA como referencia en `datos/yahoo/indices/`.
- **Tasa libre de riesgo**: TPM diaria del Banco Central de Chile (`datos/bcch/PEM_TPMyTASAS_tpm.xlsx`).
- **Muestra**: rebalanceos de septiembre de 2018 a mayo de 2026; Yahoo congeló los precios de Santiago después de junio de 2026.
- **Descarga**: los datos se bajaron una vez, el 27-11-2026, con `codigo/00_descargar_datos.py`. Ese script necesita internet y sobrescribe `datos/yahoo/`, por eso **no** es parte del comando principal: con los archivos del repositorio se reproducen exactamente las cifras.

**Cambios respecto de la inscripción:** sin acceso a Bloomberg, los datos pasaron a fuentes públicas, el período quedó acotado a la era del S&P/CLX IPSA y el spread pasó de observado a estimado (Abdi y Ranaldo, 2017). La pregunta y el método no cambiaron.

## Cambiar un supuesto (modificación en vivo)
Se cambia un valor en la **PARTE 0** de `codigo/main.py` y se vuelve a correr. Ejemplos:
- `VENTANA = 126`: ventana de estimación.
- `GAMMA = 5`
- `VM_TOPE = 1.0`
- `EXCLUIR_NEMOS = ["SQM-B"]`: sacar una acción.
- `FIN_MUESTRA = "2024-12-31"`: otro período.
- `COSTOS_FIJOS_PB = [5, 200]`

La consola muestra los parámetros usados (`PAR.*`, con su línea) y las cifras nuevas con los mismos ID.

## Otros archivos del repositorio
- `informe.pdf` (9 páginas): lo arma `python informe/generar_informe.py` desde `resultados/cifras_informe.csv`.
  - Requiere xelatex, de TeX Live o MiKTeX; sin LaTeX deja `informe/informe.tex`.
  - La plantilla `informe/plantilla_informe.tex` no tiene números escritos a mano.
- `codigo/comparar_corridas.py`: verifica la corrida en otro computador.
  - `python codigo/comparar_corridas.py <nombre>`: corre `main.py`, lo compara cifra por cifra con lo que trae el repositorio y deja la evidencia en `resultados/verificaciones/` (`corrida_<nombre>.txt` y `comparacion_<nombre>.txt`), sin cambiar nada más.
  - Con dos archivos, compara dos `cifras_informe.csv` cualesquiera.
- `referencias_E2.csv`, `bitacora_ia.md`, `contribuciones.md` y `AGENTS.md` (reglas para asistentes de IA que trabajen en el repositorio).
