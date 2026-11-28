# Bitácora de uso de IA – E2 Nugget FC

## 1. Herramientas
| Herramienta | Para qué | Cómo se usó |
|---|---|---|
| **Claude (Anthropic), modelo Claude Opus 5.5**, en claude.ai (proyecto "PFinanzas") | Planificación, búsqueda y verificación de referencias, reconstrucción de la composición del IPSA, todo el código, el generador del informe y los borradores de los documentos | Sesiones de trabajo del 27 y 28-11-2026 conducidas por Tomás, fase por fase (F0 a F9, más la auditoría final): Claude proponía y ejecutaba cada fase y Tomás la revisaba y aprobaba antes de seguir. Claude trabajó sobre la carpeta del proyecto en el computador de Tomás (aplicación de escritorio) y en un entorno de ejecución propio. Con la aprobación de Tomás, Claude subió commits al repositorio desde la cuenta de Tomás; esos commits llevan la marca `Co-Authored-By: Claude` |
| Spyder / Python en los computadores del grupo | Correr la descarga de datos y `main.py` | Lo ejecutan los integrantes, no la IA |

Desde el entorno de Claude no se puede acceder a Yahoo Finance ni al Banco Central. Por eso **Tomás descargó los datos**: corrió `codigo/00_descargar_datos.py` y exportó la TPM desde la BDE.

## 2. Prompts principales (instrucciones de Tomás, textuales o casi textuales)
1. *Planificación (F0):* "Quiero que entiendas la E2, te pongas un plan de ejecución, y la planificación va primero y iremos corriendo fase a fase… todo esté bien documentado en un md, que todo esté bien ordenado en carpetas, que todo sea ejecutable por mí y demostrable, todos los resultados que extraigamos y que estén en el informe deben estar en la salida al correr los códigos… ningún cálculo que no sepamos explicar."
2. *Fuente de verdad:* "Debes guiarte todo por el PDF de instrucciones E2, ese es el que cuenta."
3. *Referencias:* "Si otro grupo ya las utilizó hay que volver a buscar 15 mínimo que sean no utilizadas en el foro… que sean descargables el PDF… y que no se repitan con las del foro."
4. *Cambio de datos:* "No puedo extraer la data de Bloomberg porque no tengo el acceso. ¿Cómo podemos reformular lo que teníamos pero ahora con data 100 % pública? Investígalo y proponme el cambio."
5. *Ejecución:* "Con eso + la investigación necesito que me crees ahora cómo ejecutaremos… ir por fases, y te voy aprobando… Lee los papers también… si no puedes hacer algo tú dime y lo hago yo."
6. *Regla de las cifras:* "Todo lo calculado debe estar documentado en el md, y todo calculado en un lugar. No hagas cálculos tú que salgan en el informe y no tengamos cómo demostrarlo, todo debe estar justificado, idealmente en el output del código."
7. *Informe:* "Todo lo que esté en el informe, sepamos exactamente de dónde lo sacamos, y de qué parte del código se ejecutó… Nada calculado por ti a la hora de crear el informe… Las referencias o citas deben ser reales… asegúrate que sean reales de los papers."
8. *Línea de cálculo:* "Quiero que la consola muestre también qué línea exactamente calcula el número… lo mismo con los otros docs… de qué línea de código se calculó eso y en qué código."
9. *Auditoría y un solo código:* "Quiero que le hagas una auditoría completa a todo lo que creamos y los entregables, veas de nuevo papers, instrucciones de la E2, y compares con el informe… lo ideal… que el code sea solo uno, y que se conecte a la carpeta de los datos… es clave que cumplamos con todo lo que se nos exige." (Decisión de Tomás: un solo `codigo/main.py`.)
10. *Corrida en Windows + Spyder (28-11):* "Ya, clone el repo, y corrí main.py, y este fue el output… Es clave que todo lo que puedas chequear tú directamente del GitHub lo veas tú." (Tomás pegó la consola; Claude revisó su `log_ejecucion.txt` y `cifras_informe.csv` en su carpeta.)
11. *Notas de defensa (28-11):* "Entrégame qué poner en las notas de Mateo… crea todo… ciérrame defensa notas Tomás también y completa más contribuciones.md… según lo que equivalen esas referencias en el informe y modelo."
12. *Auditoría final (28-11):* "Quiero que… vuelvas a… auditar sumamente completo todo lo del GitHub… sobre todo en lo esencial que pide el instructivo que tenga el repositorio… Lo más importante es el LEEME… todo debe funcionar perfecto… se clona el repo, se ejecuta, y listo… Debes asegurarte en un 100 %."

## 3. Qué produjo la IA
- El plan por fases y la memoria técnica del proyecto (fuera del repositorio).
- La lista de referencias candidatas, chequeada contra los DOI ya registrados en el foro; los mensajes de registro.
- `datos/ipsa_eventos.csv`: los eventos de entrada y salida del IPSA, cada uno con su fuente pública.
- Todo `codigo/` y `informe/`, y los borradores de `referencias_E2.csv`, `LEEME.md`, `contribuciones.md` y esta bitácora.
- La unión del código en un solo `codigo/main.py` (antes eran `config.py` y 13 módulos). Se hizo con un script mecánico que no toca los cálculos: las 627 cifras y todas las tablas y series quedaron idénticas a las de la versión por módulos.
- Los borradores de `defensa/notas_tomas.md`, `defensa/notas_mateo.md` y `defensa/notas_vicente.md`, armados desde `referencias_E2.csv`, el texto de los PDF, el informe y `resultados/cifras_informe.csv` (cada dato lleva su página o su ID). Cada responsable los revisa y los edita.

## 4. Qué verificó el grupo y cómo
**Que las cifras salen del código y se reproducen**
- Cada cifra del informe es un marcador que `informe/generar_informe.py` reemplaza desde `resultados/cifras_informe.csv`. Si falta un ID, el generador se detiene.
- `informe/auditoria_informe.txt` lista los números escritos a mano fuera de fórmulas; resultado: 0.
- La consola, `resultados/cifras_informe.csv` e `informe/mapa_cifras_informe.csv` dan, para cada número, la línea de `codigo/main.py` que lo calcula (y la de la fórmula de origen cuando corresponde).
- Tomás corrió la descarga y `main.py` en su computador (fases F3 a F7) y, el 28-11, el repositorio descargado de GitHub en Windows con Spyder.
- La comparación cifra por cifra entre entornos distintos (siete entornos: Linux y Windows; Python 3.10 a 3.14; pandas 2.2 a 3.1) está en `verificaciones/` (índice en `verificaciones/LEEME.md`).
- Auditoría final (28-11): se borró `resultados/` completo y el comando lo regeneró entero, con todas las tablas, series, figuras y cifras idénticas byte a byte (solo cambia la hora en `log_ejecucion.txt`). También se corrió en entornos nuevos instalados desde `requirements.txt` y desde una carpeta de trabajo distinta, y se probaron los cambios de parámetros que el `LEEME.md` da como ejemplo de modificación en vivo: todos corren y terminan con las validaciones en [OK].

**Pruebas automáticas (V01–V16, sección 10 de la consola)**
- Ledoit-Wolf propio contra scikit-learn.
- Condiciones KKT de la mínima varianza en todas las matrices.
- Paridad de riesgo exacta.
- Motor del backtest contra una implementación independiente.
- Que no se mira el futuro (se cambia el futuro y los pesos pasados no cambian).
- Casos hechos a mano: deriva y rotación, y spread de Abdi y Ranaldo.
- Costos y costo de equilibrio.
- Tamaño del test con H0 verdadera (simulación).
- Error estándar contra la fórmula iid.
- El núcleo de robustez reproduce exactamente la tabla principal.

**Errores de la IA o de los datos detectados al revisar, y corregidos**

| Problema | Cómo se detectó | Corrección |
|---|---|---|
| El universo contaba 38 acciones en vez de 36 (nemos con espacios partidos) | Controles del universo (lista MSCI y conteos de prensa) | Separador "\|" |
| *Adj Close* de Yahoo con dividendos grandes mal ajustados (Colbún, oct-2021) | Retornos extremos revisados uno a uno | Retorno total reconstruido con cierre y dividendos |
| LATAM: aumento de capital sin ajustar durante el Capítulo 11 | Retornos extremos | Retornos anulados en ese período |
| Yahoo congeló los precios de Santiago desde julio de 2026 | Control de calidad mensual | Muestra hasta el 30-06-2026 |
| La mínima varianza con SLSQP no cumplía exactamente KKT | Prueba V02 | Refinamiento exacto por conjunto activo |
| Markowitz perdía más del 100 % del capital y seguía operando | Revisión de resultados | Regla de quiebra |
| El costo de equilibrio con multiplicadores muy grandes cambiaba de signo | Revisión de T3 | Primer cruce y rango acotado |
| En la robustez R2, estrategias quebradas mostraban diferencias absurdas | Revisión de T6 | Se marcan como "no aplica" |
| `stack()` trata distinto los datos faltantes en pandas 2 y 3 (cifra S03 distinta) | Comparación entre dos computadores | `dropna()` explícito |
| La copia de archivos al computador de Tomás a veces dejaba versiones antiguas | Huella md5 de los archivos | Verificación md5 después de cada copia |
| `universo_eventos.csv` y `universo_mensual.csv` estaban en `resultados/` pero el comando principal no los generaba (venían de una prueba suelta) | Auditoría: comparación de archivos al unir el código | Ahora los genera `main()` (sección 2 de la consola) |
| Riesgo de error de codificación (acentos y flechas) en la consola de Windows | Auditoría | `main()` fija la salida en UTF-8; probado con codificación cp1252 |
| Redacción de dos citas más fuerte que el texto del artículo (Platanakis et al.; Novy-Marx y Velikov) | Auditoría: relectura de los papers | Redacción ajustada a lo que dice cada artículo |
| En Spyder aparecía el aviso "global statement … run in an empty namespace" al correr `main.py` (no cambiaba resultados) | Corrida de Tomás en Windows + Spyder | Se quitó la instrucción `global` (el diccionario de marcas se llena en su lugar). `main.py` mantiene el mismo número de líneas: ninguna "línea N" cambió y las 627 cifras quedaron idénticas bit a bit |
| Sin scikit-learn, `comparar_corridas.py` daba [REVISAR] solo porque faltaba la validación V01 | Misma corrida (626 cifras en vez de 627) | V01 se trata como validación opcional; todas las demás cifras deben coincidir. Evidencia: `verificaciones/comparacion_pc_tomas_windows_spyder.txt` (626 de 626 iguales) |
| `resultados/` tenía archivos que el comando no genera (los del informe y los de verificación), así que borrar la carpeta y volver a correr no la reproducía entera | Auditoría final: se borró `resultados/` y se comparó lo generado con lo del repositorio | Se movieron a `informe/` (mapa, auditoría y citas del informe) y a `verificaciones/`. Ahora `resultados/` es exactamente lo que escribe `python codigo/main.py` |
| Dos tablas del informe eran más anchas que la página y un ID quedaba cortado en el margen | Auditoría final: revisión visual del PDF y de los avisos de LaTeX | Encabezados en dos filas, menos espacio entre columnas y los IDs pueden cortarse en un guion bajo (0 líneas desbordadas) |
| `datos/LEEME_datos.md` tenía instrucciones de la TPM desactualizadas (decía frecuencia mensual y otro nombre de archivo) y citaba `config.py`, que ya no existe | Auditoría final | Corregido según los archivos reales y la PARTE 0 de `main.py` |

**Referencias**
- Los 15 DOI y los de las fuentes de los métodos se verificaron en Crossref (autores, año, revista, volumen y páginas). Los 15 se volvieron a verificar el 28-11 en la auditoría final: todos coinciden.
- Las afirmaciones del informe atribuidas a cada artículo se buscaron en el texto del PDF; la página queda en `referencias_E2.csv`. El PDF de Bekaert y Harvey (1997) no tenía texto y se leyó con OCR.
- `informe/citas_por_seccion.csv` comprueba que cada artículo se cita en las secciones que declara la columna `uso`.
- Cada artículo tiene un responsable (columna `responsable` de `referencias_E2.csv`): Tomás, 9 a 12; Nicolás, 1 a 3; Mateo, 5 a 8; Vicente, 4 y 13 a 15. El responsable revisa en el PDF el resumen, el uso y la página, y deja sus notas de defensa en `defensa/notas_<nombre>.md`.

## 5. Límites del uso de IA
- La IA no decidió la pregunta ni el método: vienen de la inscripción del grupo.
- La IA no tuvo acceso a WoS/JCR: el cuartil lo confirmó el grupo. Mateo Campos revisó las 6 revistas en el JCR 2025 (acceso UAI, 28-11-2026): Journal of Financial Economics, The Review of Financial Studies, Journal of Political Economy, Journal of Financial and Quantitative Analysis y European Journal of Operational Research son Q1, y Journal of Financial Markets es Q2 (94/243 en Business, Finance). Las 15 referencias cumplen WoS Q1–Q2. Detalle en `verificaciones/cuartiles_jcr_2025.md`.
- La IA no envió correos ni hizo commits con la cuenta de Nicolás, Mateo o Vicente: cada uno subió lo suyo con su propia cuenta.
- Ningún PDF disponible es la versión publicada: 13 son working papers, uno es el manuscrito aceptado (Platanakis et al.) y otro un manuscrito del autor (Amihud). Por eso la columna `pagina` indica en qué versión se comprobó cada uso.

**Búsqueda y verificación de referencias (Nicolás Lama, `nicolama7`)**

- Herramienta: Claude (Anthropic), en una sesión propia de Nicolás, en paralelo a la de Tomás.
- Prompts principales: "Necesito 15 referencias WoS Q1–Q2 que existan, tengan PDF descargable y no estén registradas en el foro (adjunto capturas del foro)"; "dame cada una con DOI, cita APA, revista, cuartil y responsable".
- Qué verificó Nicolás:
  - Que cada DOI existiera en Crossref y que autores, año, revista, volumen y páginas coincidieran con la cita APA.
  - Que ningún DOI estuviera ya registrado en el foro (Ctrl+F de cada DOI antes de publicar).
  - Que cada PDF fuera el artículo correcto (título y autores en la primera página).
  - En las referencias 1 a 3, que el resumen, el uso y la página de referencias_E2.csv calzaran con el texto del PDF.
- Lo que la IA propuso y se descartó: varias referencias candidatas que ya estaban registradas por otros grupos en el foro.
