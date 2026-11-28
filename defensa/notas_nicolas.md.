# Notas de defensa – Nicolás Lama (referencias 1 a 3)

Proyecto: ¿superan fuera de muestra la mínima varianza, la paridad de riesgo y las versiones escaladas por volatilidad (_VM) a 1/N en el IPSA, netas de costos de transacción?

## 1. Daniel y Moskowitz (2016), Momentum crashes, JFE 122(2), 221–247
- Qué hace: estudia por qué el momentum (comprar ganadores y vender perdedores) sufre caídas extremas y si se pueden anticipar.
- Datos: acciones de EE. UU. de 1927 a 2013, además de otros mercados y clases de activos.
- Hallazgo: los crashes ocurren en "estados de pánico", después de caídas del mercado y con volatilidad alta. Una estrategia dinámica que escala la exposición según la media y la varianza pronosticadas aproximadamente duplica el Sharpe de la versión estática (PDF p. 2 y p. 5).
- Uso en el proyecto: junto con Moreira y Muir (2017), es la base de las versiones _VM (informe §2 y §4.4). Cada cartera base se multiplica por s_t = min{σ²_larga / σ²_corta, 2}: con volatilidad reciente alta se invierte menos en acciones y con volatilidad reciente baja, más.
- Código: la función `exposicion` (línea 579 de codigo/main.py) calcula s_t con ventanas de 252 y 21 días y tope 2; en `calcular_pesos` (línea 641) se aplica w[b + "_VM"] = s * w[b].
- Resultado: en el IPSA el escalamiento empeora el Sharpe neto en 6 de 6 carteras base (O06/O07). En 1/N baja de 0,309 a 0,074 (T2.EW.sharpe y T2.EW_VM.sharpe). La exposición promedio es 1,326, con un rango de 0,13 a 2,00 (C06).

## 2. Ang, Hodrick, Xing y Zhang (2009), High idiosyncratic volatility and low returns, JFE 91(1), 1–23
- Qué hace: revisa si las acciones con alta volatilidad idiosincrática rinden menos también fuera de EE. UU.
- Datos: 23 mercados desarrollados entre 1980 y 2003, con regresiones de Fama–MacBeth y portafolios por quintiles.
- Hallazgo: el quintil de mayor volatilidad idiosincrática rinde 1,31 % mensual menos que el de menor volatilidad; el efecto es significativo en cada país del G7 y se mueve en conjunto entre países (PDF p. 2 y p. 4).
- Uso en el proyecto: motiva sesgar la cartera hacia acciones de menor riesgo (mínima varianza y paridad de riesgo). En el IPSA, la mínima varianza no supera a 1/N (Sharpe neto 0,084 contra 0,309). Limitación: el artículo usa solo mercados desarrollados (informe §2 y §5).

## 3. Bekaert y Harvey (1997), Emerging equity market volatility, JFE 43(1), 29–77
- Qué hace: caracteriza la volatilidad de 20 mercados emergentes (incluye Chile) y explica por qué difiere entre países.
- Método: modelos GARCH(1,1) con errores t y asimetrías; separa la volatilidad que viene de factores mundiales de la que viene de factores locales.
- Hallazgo: la volatilidad es alta, varía en el tiempo y es asimétrica. Chile está entre los 12 países con volatilidad sobre 33 % (PDF p. 6). La liberalización financiera reduce o mantiene la volatilidad en 13 de 17 países.
- Uso en el proyecto: como la volatilidad en emergentes es alta y variable, tiene sentido probar el escalamiento por volatilidad en Chile (informe §1 y §2). El PDF es un escaneo y se leyó con OCR.

## Preguntas probables
- ¿Por qué el escalamiento empeora en Chile? s_t varía mucho (0,13 a 2,00): eso genera rotación y costos, y el apalancamiento en momentos de calma se revierte. Sin apalancamiento (R4, tope 1), 1/N escalada sigue perdiendo (−0,158 de Sharpe frente a 1/N).
- ¿Qué versión leíste? La working paper de NBER; los hallazgos son los mismos que en la versión publicada.
- ¿Qué es la volatilidad idiosincrática? La desviación estándar de los residuos de un modelo de factores: el riesgo de una acción que no se explica por el mercado, el tamaño ni el valor.
