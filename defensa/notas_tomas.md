# Notas de defensa – Tomás Chuquimia (referencias 9 a 12 y armado del proyecto)

Proyecto: ¿superan fuera de muestra la mínima varianza, la paridad de riesgo y las versiones escaladas por volatilidad (_VM) a 1/N en el IPSA, netas de costos de transacción?

Mis cuatro artículos explican por qué 1/N es difícil de superar en la selección de acciones:
- Platanakis et al. (2021): la hipótesis previa.
- Chan et al. (1999): qué se puede esperar de la mínima varianza.
- Brandt et al. (2009) y Campbell y Thompson (2008): por qué las carteras que estiman retornos esperados (Markowitz, Tu y Zhou) son frágiles.

Todas las líneas citadas son de `codigo/main.py`. Las cifras llevan su ID de `resultados/cifras_informe.csv`.

---

## Cómo armamos el proyecto (mi parte)
- **Plan por fases con Claude (F0 a F9):**
  - cada fase la propuso y ejecutó la IA, y yo la revisé y la aprobé antes de seguir;
  - el detalle de cada fase y de cada decisión está en la memoria técnica (fuera del repositorio) y el resumen, en `bitacora_ia.md`.
- **Decisiones de diseño:**
  - **datos 100 % públicos:** sin acceso a Bloomberg; el cambio está declarado en §3;
  - **muestra hasta el 30-06-2026:** Yahoo congeló después los precios de Santiago (`qa_calidad_mensual.csv`);
  - **un solo `codigo/main.py`:** se corre con un comando;
  - **regla de las cifras:** toda cifra del informe sale del código con su ID y su línea.
- **Datos:**
  - corrí `codigo/00_descargar_datos.py` (Yahoo Finance: precios OHLC, volumen y dividendos);
  - exporté la TPM desde la Base de Datos Estadísticos del Banco Central;
  - revisé la reconstrucción de la composición histórica del IPSA (`datos/ipsa_eventos.csv`): 20 fechas de revisión, cada una con su fuente (U05).
- **Corridas de verificación en mi computador:** la última fue en Windows con Spyder, y las 626 cifras comunes coinciden con las del repositorio (`resultados/verificaciones/comparacion_pc_tomas_windows_spyder.txt`).
- **Repositorio y entrega:** push inicial, colaboradores, enlace en Webcursos.

---

## 9. Platanakis, Sutcliffe y Ye (2021), Horses for courses: Mean-variance for asset allocation and 1/N for stock selection, EJOR 288(1), 302–317
- **Qué hace:** compara media-varianza y 1/N en las dos etapas que usan los grandes inversionistas: primero repartir entre clases de activos y después elegir acciones dentro de cada clase.
- **Datos:** acciones de EE. UU., Japón, Reino Unido e internacionales; en los apéndices, portafolios industriales de Fama-French (5, 10, 12 y 17 industrias).
- **Hallazgo (puntos destacados, PDF p. 3; resumen, p. 4):**
  - media-varianza es mejor que 1/N para asignar entre clases de activos;
  - 1/N es mejor para elegir acciones;
  - la combinación de media-varianza primero y 1/N después supera a las demás.
  - La razón: con acciones individuales, el error de estimación pesa más que el beneficio de optimizar.
- **Uso en el proyecto (informe §1, §2 y §8):**
  - nuestro problema es de selección de acciones dentro del IPSA, así que la hipótesis previa es que 1/N es difícil de superar;
  - en la auditoría ajustamos la redacción para que el informe no diga más que el artículo (`bitacora_ia.md`).
- **Resultado:**
  - 1/N queda con un Sharpe neto de 0,309 (T2.EW.sharpe);
  - de las 13 estrategias comparadas, ninguna tiene una diferencia significativa (P01 = 0);
  - solo Tu y Zhou lo supera en Sharpe, y a costa de una volatilidad de 134 % (T2.TZ_M.vol).

## 10. Chan, Karceski y Lakonishok (1999), On portfolio optimization: Forecasting covariances and choosing the risk model, RFS 12(5), 937–974
- **Qué hace:** compara modelos para pronosticar la matriz de covarianza y mide cuánto sirven para optimizar carteras.
- **Datos:**
  - cada año entre 1973 y 1997 eligen al azar 250 acciones de NYSE y Amex;
  - pronostican con los 60 meses previos;
  - pesos no negativos, sin ventas cortas porque son caras para un inversionista individual (PDF p. 3).
- **Hallazgo:**
  - optimizar ayuda a controlar el riesgo;
  - en la introducción reportan que, con covarianzas históricas, la mínima varianza tiene una desviación estándar de 12,94 % anual, contra 16,62 % de la cartera equiponderada (la comparación detallada está en las pp. 16–17);
  - los distintos modelos de covarianza dan resultados parecidos.
- **Uso en el proyecto (informe §2, §4.2 y §5):**
  - la mínima varianza principal es sin ventas cortas (`GMV_SOLO_LARGOS`, línea 58);
  - esperamos que baje la volatilidad;
  - esperamos que la covarianza muestral y la de Ledoit-Wolf rindan parecido.
- **Código:**
  - `pesos_gmv` (línea 480): SLSQP más un refinamiento exacto por conjunto activo que cumple las condiciones KKT (validación V02);
  - `cov_muestral` (línea 452) y `cov_ledoit_wolf` (línea 457);
  - la versión con cortos (GMVU) usa la fórmula cerrada Σ⁻¹1 / 1'Σ⁻¹1 (robustez).
- **Resultado:**
  - **Volatilidad:** baja como en Chan et al.: 18,1 % en la mínima varianza (LW) contra 19,8 % en 1/N (T1.GMV_LW.vol, T1.EW.vol).
  - **Retorno:** también baja. Sharpe bruto 0,158 contra 0,325 y neto 0,084 contra 0,309.
  - **Costos:** rota más, 0,27 contra 0,06 al mes, y paga 1,32 % contra 0,31 % al año.
  - **Concentración:** tiene en promedio 16,3 acciones con peso positivo (C07).

## 11. Brandt, Santa-Clara y Valkanov (2009), Parametric portfolio policies: Exploiting characteristics in the cross-section of equity returns, RFS 22(9), 3411–3447
- **Qué hace:** propone modelar los pesos como función de las características de cada acción (tamaño, valor, momentum) en vez de estimar medias y covarianzas de todos los activos.
- **Datos:** todas las acciones de CRSP-Compustat.
- **Hallazgo (PDF p. 2):**
  - sus pesos son sensatos y rinden bien fuera de muestra;
  - el enfoque tradicional de estimar μ y Σ da resultados notoriamente ruidosos e inestables.
- **Uso en el proyecto (informe §2 y §5):** explica por qué Markowitz, que usa μ y Σ estimados, toma posiciones extremas y pierde todo el capital.
- **Código:**
  - `pesos_mv` (línea 513): w = Σ⁻¹μ / γ (línea 516), con γ = 3 (`GAMMA`, línea 57); el resto va a la tasa libre de riesgo, positivo si invierte y negativo si se endeuda;
  - la exposición bruta Σ|w| se registra en la línea 638;
  - la regla de quiebra está en `simular` (línea 678): si un día la pérdida llega al 100 %, la estrategia queda en cero;
  - la fecha de quiebra se guarda en `metricas` (línea 701).
- **Resultado:**
  - la exposición bruta promedio de Markowitz muestral es 33,9 veces el capital, con un máximo de 71,0 (C05);
  - quiebra el 16-01-2019 (muestral) y el 18-01-2019 (LW) (T1Q);
  - las 4 estrategias de Markowitz quiebran (O05);
  - con el doble de historia (504 días) igual quiebran (R01).

## 12. Campbell y Thompson (2008), Predicting excess stock returns out of sample: Can anything beat the historical average?, RFS 21(4), 1509–1531
- **Qué hace:** responde a Goyal y Welch, que encontraron que ningún predictor del premio por riesgo le gana fuera de muestra al promedio histórico.
- **Datos:** retornos del mercado de EE. UU., con predictores de valoración, de finanzas corporativas y de tasas de interés.
- **Hallazgo (PDF p. 2):**
  - con restricciones de signo en los coeficientes y en los pronósticos, los predictores superan levemente al promedio histórico;
  - el poder predictivo fuera de muestra es pequeño, aunque económicamente relevante;
  - una variable que sí predice puede rendir mal fuera de muestra durante períodos largos.
- **Uso en el proyecto (informe §2 y §5):** estimar retornos esperados es difícil, así que las carteras que usan μ (Markowitz, Tu y Zhou) son frágiles.
- **Código:**
  - μ̂ es la media del retorno en exceso de la ventana: Markowitz la toma de `calcular_pesos` (línea 630) y Tu y Zhou la calcula en `pesos_tz` (línea 554);
  - la robustez cambia la historia (R1, línea 973) y el período (R2, línea 979).
- **Resultado:**
  - duplicar la historia no arregla Markowitz (R01);
  - la ventaja de Tu y Zhou desaparece desde octubre de 2022: −0,704 contra 1/N (T6.TZ_M.R2_desde_2022_10) y −0,788 la versión escalada.

---

## Preguntas probables
- **¿Por qué Tu y Zhou tiene el mayor Sharpe y aun así no "gana"?**
  - Tiene una volatilidad de 134 % y una caída máxima de 95 %, y crece apenas 0,6 % al año contra 9,2 % de 1/N. El Sharpe usa la media aritmética, y con esa volatilidad la riqueza casi no crece.
  - Paga 18,6 % al año en costos.
  - Deja de superar a 1/N con 89 pb por unidad transada, su diferencia no es significativa (p = 0,75) y se da vuelta en R2.
- **¿Por qué quiebra Markowitz?**
  - Σ⁻¹μ con un μ ruidoso da posiciones de decenas de veces el capital (C05).
  - Con ese apalancamiento, un día malo basta para perder el 100 % (línea 678).
- **¿Cómo se rastrea una cifra del informe?**
  - En la consola cada cifra sale como `[ID] valor ← línea N`.
  - `resultados/cifras_informe.csv` tiene la descripción, el valor y la línea de cada una.
  - `resultados/mapa_cifras_informe.csv` dice en qué sección y línea del informe aparece cada número.
- **¿Cómo hacemos una modificación en vivo?**
  1. cambiar un valor en la PARTE 0 de `main.py` (líneas 40–74): por ejemplo `VENTANA`, `GAMMA`, `EXCLUIR_NEMOS`, `COSTOS_FIJOS_PB` o `FIN_MUESTRA`;
  2. antes, copiar `resultados/cifras_informe.csv`;
  3. correr `python codigo/main.py` (o F5 en Spyder);
  4. correr `python codigo/comparar_corridas.py <copia> resultados/cifras_informe.csv`, que lista exactamente qué cifras cambiaron.
- **¿Qué hizo la IA y qué hicieron ustedes?**
  - La IA escribió el código, el generador del informe y los borradores.
  - El grupo decidió la pregunta y el método, aprobó cada fase, corrió el código y verificó las referencias contra los PDF.
  - Está en `bitacora_ia.md`.
- **¿Hay sesgo de supervivencia?**
  - Fueron miembros 36 acciones (D12) y Yahoo tiene 33 (D01).
  - Hay un sesgo residual hasta el 31-08-2022 (U03); por eso R2 parte en octubre de 2022.
- **¿Qué versión leíste?**
  - Platanakis: manuscrito aceptado (repositorio de la U. de Reading).
  - Chan: NBER Working Paper 7039 (1999).
  - Brandt: NBER Working Paper 10996 (2004).
  - Campbell y Thompson: NBER Working Paper 11468 (2005), con otro título.
