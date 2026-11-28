"""Compara dos corridas del proyecto: ¿dan las mismas cifras en otro computador?

USO 1 (cada integrante, en su computador, después de clonar el repositorio):
      python codigo/comparar_corridas.py <nombre>
   1) guarda una copia de resultados/ tal como viene en el repositorio;
   2) corre python codigo/main.py y guarda su consola en resultados/verificaciones/corrida_<nombre>.txt;
   3) compara cifra por cifra con la copia y guarda resultados/verificaciones/comparacion_<nombre>.txt;
   4) deja resultados/ como venía del repositorio (solo quedan los dos archivos nuevos de verificaciones/).
   Esos dos archivos son los que cada integrante sube con su cuenta de GitHub.

USO 2 (comparar dos archivos cualesquiera):
      python codigo/comparar_corridas.py <cifras_A.csv> <cifras_B.csv> [etiqueta]

Compara cada ID de cifras_informe.csv: textos exactos y números con tolerancia relativa 1e-10 (y absoluta 1e-12):
entre versiones distintas de numpy/pandas el último dígito binario puede cambiar (≈1e-13 relativo), lo que no
altera ninguna cifra impresa. No compara las columnas de líneas de código.
"""
import math
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

TOL_REL, TOL_ABS = 1e-10, 1e-12
OPCIONALES = {"V01": "scikit-learn"}   # validación que main.py omite si falta ese paquete
RAIZ = Path(__file__).resolve().parents[1]
VERIF = RAIZ / "resultados" / "verificaciones"


def comparar(a, b):
    A = pd.read_csv(a, dtype={"valor": str}, keep_default_na=False).set_index("id")["valor"]
    B = pd.read_csv(b, dtype={"valor": str}, keep_default_na=False).set_index("id")["valor"]
    lineas = [f"A: {a}  ({len(A)} cifras)", f"B: {b}  ({len(B)} cifras)"]
    solo_a, solo_b = sorted(set(A.index) - set(B.index)), sorted(set(B.index) - set(A.index))
    distintas, exactas, max_rel = [], 0, 0.0
    for i in A.index.intersection(B.index):
        x, y = A[i], B[i]
        try:
            fx, fy = float(x), float(y)
            if (np.isnan(fx) and np.isnan(fy)) or fx == fy:
                iguales, exactas = True, exactas + 1
            else:
                iguales = math.isclose(fx, fy, rel_tol=TOL_REL, abs_tol=TOL_ABS)
                if np.isfinite(fx) and np.isfinite(fy) and max(abs(fx), abs(fy)) > 1e-8:   # sin residuos ~0
                    max_rel = max(max_rel, abs(fx - fy) / max(abs(fx), abs(fy)))
        except ValueError:
            iguales = x == y
            exactas += iguales
        if not iguales:
            distintas.append(f"    {i}: A = {x} | B = {y}")
    n = len(A.index.intersection(B.index))
    lineas.append(f"Cifras comparadas: {n}; iguales (tolerancia relativa {TOL_REL}): {n - len(distintas)}; distintas: {len(distintas)}")
    lineas.append(f"  idénticas bit a bit: {exactas}; mayor diferencia relativa en las demás (sin contar residuos < 1e-8): {max_rel:.1e}")
    lineas += distintas
    if solo_a or solo_b:
        lineas.append(f"Solo en A: {solo_a}")
        lineas.append(f"Solo en B: {solo_b}")
    faltan = [i for i in solo_a + solo_b if i not in OPCIONALES]
    ok = not distintas and not faltan
    if ok and (solo_a or solo_b):
        lineas.append("  " + "; ".join(f"{i} solo se calcula si está instalado {OPCIONALES[i]}" for i in solo_a + solo_b)
                      + " (es una validación; ninguna otra cifra depende de ese paquete).")
    lineas.append("[OK] Las dos corridas producen las mismas cifras." if ok else "[REVISAR] Las corridas difieren.")
    return ok, lineas


def entorno():
    return (f"Entorno de esta comparación: Python {platform.python_version()}, pandas {pd.__version__}, "
            f"numpy {np.__version__}, {platform.system()} {platform.release()}")


def guardar(texto, nombre_archivo):
    VERIF.mkdir(parents=True, exist_ok=True)
    (VERIF / nombre_archivo).write_text(texto + "\n", encoding="utf-8")
    print(f"Guardado en resultados/verificaciones/{nombre_archivo}")


def mi_corrida(nombre):
    """Uso 1: corre main.py en este computador y lo compara con lo que trae el repositorio, sin dejar cambios."""
    res = RAIZ / "resultados"
    respaldo = Path(tempfile.mkdtemp(prefix="resultados_repo_"))
    if res.exists():
        shutil.copytree(res, respaldo / "resultados", ignore=shutil.ignore_patterns("verificaciones"))
    print(f"Corriendo python codigo/main.py en este computador ({nombre})... (1 a 2 minutos)")
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    p = subprocess.run([sys.executable, str(RAIZ / "codigo" / "main.py")], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=env)
    guardar(f"Corrida de python codigo/main.py hecha por {nombre}. {entorno()}\n\n" + p.stdout + p.stderr,
            f"corrida_{nombre}.txt")
    if p.returncode != 0:
        print(p.stdout[-2000:] + p.stderr[-2000:])
        sys.exit("[REVISAR] main.py terminó con error: ver el archivo de la corrida")
    nueva = respaldo / "cifras_nueva.csv"
    shutil.copy(res / "cifras_informe.csv", nueva)
    repo = respaldo / "resultados" / "cifras_informe.csv"
    if repo.exists():
        ok, lineas = comparar(repo, nueva)
        lineas[0] = f"A: resultados/cifras_informe.csv del repositorio  ({lineas[0].split('(')[-1]}"
        lineas[1] = f"B: la corrida de {nombre} en este computador  ({lineas[1].split('(')[-1]}"
    else:
        ok, lineas = False, ["El repositorio no traía resultados/cifras_informe.csv: no hay con qué comparar."]
    texto = "\n".join([f"Verificación de {nombre}.", entorno()] + lineas)
    print(texto)
    guardar(texto, f"comparacion_{nombre}.txt")
    if (respaldo / "resultados").exists():                       # resultados/ vuelve a quedar como en el repositorio
        for f in (respaldo / "resultados").rglob("*"):
            if f.is_file():
                destino = res / f.relative_to(respaldo / "resultados")
                destino.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, destino)
    shutil.rmtree(respaldo, ignore_errors=True)
    print("resultados/ quedó como en el repositorio; súbanse solo los dos archivos nuevos de resultados/verificaciones/.")
    return ok


if __name__ == "__main__":
    if len(sys.argv) == 2:
        sys.exit(0 if mi_corrida(sys.argv[1]) else 1)
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    ok, lineas = comparar(sys.argv[1], sys.argv[2])
    texto = "\n".join([entorno()] + lineas)
    print(texto)
    if len(sys.argv) > 3:
        guardar(texto, f"comparacion_{sys.argv[3]}.txt")
    sys.exit(0 if ok else 1)
