"""Genera informe.pdf a partir de informe/plantilla_informe.tex y de resultados/cifras_informe.csv.

REGLA: el informe no tiene ningún número escrito a mano. Cada número es un marcador <<ID|formato>> que este
script reemplaza por el valor que main.py imprimió y guardó con ese ID. Si un ID no existe, el script se detiene.

Uso (después de correr python codigo/main.py):   python informe/generar_informe.py
Produce:
  informe/informe.tex                   la plantilla con los valores ya puestos (se puede revisar línea a línea)
  informe.pdf                           si hay xelatex instalado (TeX Live o MiKTeX); si no, solo el .tex
  resultados/mapa_cifras_informe.csv    cada número del informe: ID, valor en el CSV, texto impreso, sección,
                                        línea de la plantilla y la línea de codigo/main.py que lo calcula
  resultados/citas_por_seccion.csv      en qué secciones se cita cada referencia (y si coincide con 'uso')
  resultados/auditoria_informe.txt      números literales que quedaron en el texto (deben ser solo nombres,
                                        números de ecuaciones de los papers o constantes de fórmulas)

Formatos: n0..n4 (decimales), p0..p2 (fracción -> %), q1..q2 (valor ya en %), d (fecha dd-mm-aaaa), y (año),
s (texto tal cual, con coma decimal), e (notación científica).  Sufijo |x = sin etiqueta del ID (títulos y tablas).
"""
import csv
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
INF = RAIZ / "informe"
PLANTILLA = INF / "plantilla_informe.tex"
CIFRAS = RAIZ / "resultados" / "cifras_informe.csv"
REFS = RAIZ / "referencias_E2.csv"
FUENTES = INF / "fuentes_metodo.csv"
SALIDA_TEX = INF / "informe.tex"
MAPA = RAIZ / "resultados" / "mapa_cifras_informe.csv"
AUDIT = RAIZ / "resultados" / "auditoria_informe.txt"

# Claves de cita de las 15 referencias registradas (n de referencias_E2.csv -> clave usada en la plantilla)
CLAVES_15 = {1: "daniel2016", 2: "ang2009", 3: "bekaert1997", 4: "harvey1995", 5: "hou2020", 6: "harvey2016",
             7: "demiguel2015", 8: "abdi2017", 9: "platanakis2021", 10: "chan1999", 11: "brandt2009",
             12: "campbell2008", 13: "bekaert2007", 14: "pastor2003", 15: "amihud2002"}

# Nombres de las estrategias en las tablas (el código de main.py va entre paréntesis)
NOMBRE = {"EW": "1/N", "GMV_M": "Mín. varianza (muestral)", "GMV_LW": "Mín. varianza (LW)",
          "ERC_M": "Paridad de riesgo (muestral)", "ERC_LW": "Paridad de riesgo (LW)",
          "MV_M": "Markowitz (muestral)", "MV_LW": "Markowitz (LW)", "TZ_M": "Tu-Zhou (muestral)",
          "GMVU_M": "Mín. var. con cortos (muestral)", "GMVU_LW": "Mín. var. con cortos (LW)",
          "ETF_IPSA": "ETF IPSA (referencia)"}


def nombre(e):
    if e.endswith("_VM"):
        return NOMBRE[e[:-3]] + " escalada"
    return NOMBRE[e]


# ----------------------------------------------------------------------------------------------------- cifras
cif = pd.read_csv(CIFRAS, dtype={"valor": str}, keep_default_na=False)
CIF = cif.set_index("id")
if CIF.index.duplicated().any():
    sys.exit(f"IDs duplicados en cifras_informe.csv: {CIF.index[CIF.index.duplicated()].tolist()}")


def _num(v):
    return float(v)


def _coma(x):
    return x.replace(".", ",")


def _menos(t):
    return t.replace("-", "−", 1) if t.startswith("-") else t


def formatear(id_, fmt):
    """Devuelve el texto LaTeX del valor con ID id_ según el formato. Solo cambia la presentación (redondeo,
    coma decimal, fracción a porcentaje); el valor sale tal cual del CSV."""
    if id_ not in CIF.index:
        raise KeyError(id_)
    v = CIF.loc[id_, "valor"]
    if v in ("", "nan", "NaN"):
        return "—"
    if fmt == "s":
        t = re.sub(r"(\d)\.(\d)", r"\1,\2", str(v)).strip("[]")
        return t.replace("_", r"\_").replace("%", r"\%").replace("&", r"\&")
    if fmt == "d":
        a, m, d = str(v)[:10].split("-")
        return f"{d}-{m}-{a}"
    if fmt == "y":
        return str(v)[:4]
    x = _num(v)
    if x != x:
        return "—"
    if x in (float("inf"), float("-inf")):
        return r"$\infty$"
    if fmt == "e":
        if x == 0:
            return "0"
        m_, e_ = f"{x:.1e}".split("e")
        return rf"${_coma(m_)}\times 10^{{{int(e_)}}}$"
    k = int(fmt[1:])
    if fmt[0] == "n":
        return _menos(_coma(f"{x:.{k}f}"))
    if fmt[0] == "p":
        return _menos(_coma(f"{100 * x:.{k}f}")) + r"\,\%"
    if fmt[0] == "q":
        return _menos(_coma(f"{x:.{k}f}")) + r"\,\%"
    raise ValueError(f"formato desconocido: {fmt}")


# ----------------------------------------------------------------------------------------------- citas
refs = pd.read_csv(REFS)
fuentes = pd.read_csv(FUENTES)


def autores_anio(apa):
    """'Ang, A., Hodrick, R. J., ... (2009). ...' -> ('Ang et al.', '2009') según APA 7."""
    m = re.match(r"(.+?) \((\d{4})\)\.", apa)
    autores, anio = m.group(1), m.group(2)
    partes = [x.strip() for x in autores.replace("& ", "").split(", ")]   # apellido, iniciales, apellido, ...
    apellidos = partes[0::2]
    if len(apellidos) == 1:
        txt = apellidos[0]
    elif len(apellidos) == 2:
        txt = f"{apellidos[0]} y {apellidos[1]}"
    else:
        txt = f"{apellidos[0]} et al."
    return txt, anio


CITA = {}
for _, r in refs.iterrows():
    CITA[CLAVES_15[int(r.n)]] = autores_anio(r.cita_apa)
for _, r in fuentes.iterrows():
    CITA[r.clave] = autores_anio(r.cita_apa)
CITADAS = set()


def cita_texto(m):
    tipo, claves = m.group(1), [c.strip() for c in m.group(2).split(",")]
    for c in claves:
        if c not in CITA:
            sys.exit(f"Cita desconocida: {c}")
        CITADAS.add(c)
    if tipo == "cita":                                    # Autor (año)
        return "; ".join(f"{CITA[c][0]} ({CITA[c][1]})" for c in claves)
    return "(" + "; ".join(f"{CITA[c][0]}, {CITA[c][1]}" for c in claves) + ")"    # (Autor, año)


def _orden(t):
    """Orden alfabético sin tildes (APA): Pástor va antes que Platanakis."""
    import unicodedata
    return "".join(ch for ch in unicodedata.normalize("NFD", t) if unicodedata.category(ch) != "Mn").lower()


def bloque_referencias():
    def esc(t):
        t = t.replace("&", r"\&").replace("%", r"\%").replace("_", r"\_")
        return re.sub(r"(\w+): (\w)", r"\1: \2", t)
    lin = [r"\subsection*{Referencias registradas por el grupo (las 15 de referencias\_E2.csv)}",
           r"\begin{refs}"]
    for _, r in refs.sort_values("cita_apa", key=lambda c: c.map(_orden)).iterrows():
        doi = r.doi
        lin.append(r"\item " + esc(r.cita_apa) + rf" \url{{https://doi.org/{doi}}}")
    lin.append(r"\end{refs}")
    lin.append(r"\subsection*{Fuentes de los métodos implementados (no registradas; no cuentan entre las 15)}")
    lin.append(r"\begin{refs}")
    for _, r in fuentes.sort_values("cita_apa", key=lambda c: c.map(_orden)).iterrows():
        d = r.doi_o_id
        extra = rf" \url{{https://doi.org/{d}}}" if d.startswith("10.") else rf" \url{{https://www.jstor.org/stable/{d.split()[1]}}}"
        lin.append(r"\item " + esc(r.cita_apa) + extra)
    lin.append(r"\end{refs}")
    return "\n".join(lin)


# ----------------------------------------------------------------------------------------------- tablas
def tabla_principal():
    """Tabla 1: T1 (bruto) y T2 (neto) de main.py."""
    filas = []
    est = [e for e in CIF.index.str.extract(r"^T1\.(.+)\.sharpe$")[0].dropna()]
    for e in est:
        q = f"T1Q.{e}"
        if q in CIF.index:
            fila = [nombre(e), r"\multicolumn{5}{c}{\emph{pierde todo el capital el <<" + q + r"|d|x>>}}",
                    f"<<T1.{e}.rotacion|n2|x>>", f"<<T2.{e}.costo_anual|p1|x>>"]
        elif e == "ETF_IPSA":
            fila = [nombre(e), f"<<T1.{e}.sharpe|n3|x>>", "—", "—", f"<<T1.{e}.cagr|p1|x>>",
                    f"<<T1.{e}.mdd|p0|x>>", "—", "—"]
        else:
            fila = [nombre(e), f"<<T1.{e}.sharpe|n3|x>>", f"<<T2.{e}.sharpe|n3|x>>",
                    f"<<T2.{e}.dif_sharpe_vs_1N|n3|x>>" if e != "EW" else "—",
                    f"<<T2.{e}.cagr|p1|x>>", f"<<T2.{e}.mdd|p0|x>>",
                    f"<<T1.{e}.rotacion|n2|x>>", f"<<T2.{e}.costo_anual|p1|x>>"]
        filas.append(" & ".join(fila) + r" \\")
        if e in ("TZ_M", "TZ_M_VM"):
            filas.append(r"\addlinespace[2pt]")
    return "\n".join(filas)


def tabla_equilibrio():
    """Tabla 2: T3 (costo de equilibrio) y T4 (test) de main.py."""
    filas = []
    for e in CIF.index.str.extract(r"^T4\.(.+)\.p_holm$")[0].dropna():
        fila = [nombre(e), f"<<T3.{e}.costo_estimado_pb|n0|x>>", f"<<T3.{e}.c_equilibrio_pb|n0|x>>",
                f"<<T3.{e}.k_equilibrio|n2|x>>", f"<<T4.{e}.dif_sharpe_anual|n3|x>>", f"<<T4.{e}.error_est_anual|n3|x>>",
                f"<<T4.{e}.p_hac|n2|x>>", f"<<T4.{e}.p_bootstrap|n2|x>>", f"<<T4.{e}.p_holm|n2|x>>"]
        filas.append(" & ".join(fila) + r" \\")
    return "\n".join(filas)


def tabla_robustez():
    """Tabla 3: T6 de main.py (solo estrategias que no quiebran en la muestra principal)."""
    filas = []
    for e in CIF.index.str.extract(r"^T6\.(.+)\.principal$")[0].dropna():
        if f"T1Q.{e}" in CIF.index:
            continue
        fila = [nombre(e)] + [f"<<T6.{e}.{c}|n3|x>>" for c in
                              ["principal", "R1_ventana_504", "R2_desde_2022_10", "R4_vm_sin_apalancar"]] + \
               [f"<<T6.{e}.R3_p_boot_b10|n2|x>>"]
        filas.append(" & ".join(fila) + r" \\")
    return "\n".join(filas)


def tabla_liquidez():
    """Tabla de datos: S06 de main.py (spread AR mediano y proporción de retornos cero por año)."""
    filas = []
    for a in CIF.index.str.extract(r"^S06\.(\d{4})\.spread_mediano$")[0].dropna():
        filas.append(rf"\anio{{{a}}} & <<S06.{a}.spread_mediano|p2|x>> & "
                     f"<<S06.{a}.prop_retornos_cero_promedio|p1|x>> \\\\")
    return "\n".join(filas)


def tabla_validacion():
    """Tabla de validación: V01-V16 de main.py (PARTE 13)."""
    filas = []
    for v in sorted(i for i in CIF.index if re.fullmatch(r"V\d\d", i)):
        desc = CIF.loc[v, "descripcion"].replace(" [OK]", "").replace("%", r"\%").replace("_", r"\_").replace("&", r"\&")
        desc = desc.replace("δ", r"$\delta$").replace("≈", r"$\approx$")
        c, b = CIF.loc[v, "calculado_en"], CIF.loc[v, "a_partir_de"]
        donde = (c + (f" (a partir de {b})" if b else "")).replace("_", r"\_")
        filas.append(rf"{v} & \desccsv{{{desc}}} & <<{v}|g|x>> & \lineas{{{donde}}} \\")
    return "\n".join(filas)


def secciones_por_cita(txt):
    """Dónde cita el informe cada referencia (§sección o §sección.subsección) y si coincide con la columna 'uso'
    de referencias_E2.csv. Se escribe en resultados/citas_por_seccion.csv."""
    sec = sub = 0
    donde = {}
    for linea in txt.split("\n"):
        if re.search(r"\\section\{", linea):
            sec, sub = sec + 1, 0
        elif re.search(r"\\subsection\{", linea):
            sub += 1
        for m in re.finditer(r"\\citap?\{([^}]*)\}", linea):
            for c in m.group(1).split(","):
                donde.setdefault(c.strip(), set()).update({f"§{sec}", f"§{sec}.{sub}"} if sub else {f"§{sec}"})
    filas = []
    for _, r in refs.iterrows():
        c = CLAVES_15[int(r.n)]
        dice = set(re.findall(r"§\d(?:\.\d)?", r.uso))
        esta = donde.get(c, set())
        falta = sorted(d for d in dice if d not in esta)
        filas.append({"n": r.n, "clave": c, "uso_dice": " ".join(sorted(dice)), "informe_cita_en": " ".join(sorted(esta)),
                      "declarado_pero_no_citado": " ".join(falta)})
        if falta:
            print(f"  AVISO: {c} dice usarse en {falta} pero el informe no la cita ahí")
    pd.DataFrame(filas).to_csv(RAIZ / "resultados" / "citas_por_seccion.csv", index=False)


def nota_lineas(columnas):
    """Texto 'columna: línea que la calcula' para el pie de una tabla, leído de cifras_informe.csv.
    columnas: [(nombre en la tabla, patrón de ID de una celda)]. Las líneas son de codigo/main.py."""
    partes = []
    for nom, pat in columnas:
        ids = [i for i in CIF.index if re.fullmatch(pat, i)]
        if not ids:
            sys.exit(f"nota_lineas: ningún ID calza con {pat}")
        c, b = CIF.loc[ids[0], "calculado_en"], CIF.loc[ids[0], "a_partir_de"]
        partes.append(f"{nom}: {c}" + (f" (a partir de {b})" if b else ""))
    t = "; ".join(partes).replace("_", r"\_")
    return r"\lineas{Línea de codigo/main.py que calcula cada columna: " + t + ".}"


NOTAS = {
    "principal": [("Sharpe bruto", r"T1\.EW\.sharpe"), ("Sharpe neto", r"T2\.EW\.sharpe"),
                  ("Δ Sharpe", r"T2\.EW\.dif_sharpe_vs_1N"), ("CAGR", r"T2\.EW\.cagr"), ("MDD", r"T2\.EW\.mdd"),
                  ("rotación", r"T1\.EW\.rotacion"), ("costo anual", r"T2\.EW\.costo_anual"), ("quiebra", r"T1Q\..*")],
    "equilibrio": [("costo AR", r"T3\.TZ_M\.costo_estimado_pb"), ("c*", r"T3\.TZ_M\.c_equilibrio_pb"),
                   ("k*", r"T3\.TZ_M\.k_equilibrio"), ("Δ Sharpe", r"T4\.TZ_M\.dif_sharpe_anual"),
                   ("error estándar", r"T4\.TZ_M\.error_est_anual"), ("p HAC", r"T4\.TZ_M\.p_hac"),
                   ("p bootstrap", r"T4\.TZ_M\.p_bootstrap"), ("p Holm", r"T4\.TZ_M\.p_holm")],
    "robustez": [("principal", r"T6\.TZ_M\.principal"), ("R1", r"T6\.TZ_M\.R1_ventana_504"),
                 ("R2", r"T6\.TZ_M\.R2_desde_2022_10"), ("R4", r"T6\.TZ_M\.R4_vm_sin_apalancar"),
                 ("R3", r"T6\.TZ_M\.R3_p_boot_b10")],
    "liquidez": [("spread", r"S06\.2020\.spread_mediano"), ("retornos cero", r"S06\.2020\.prop_retornos_cero_promedio")],
}


# ------------------------------------------------------------------------------------------- reemplazo
def main():
    txt = PLANTILLA.read_text(encoding="utf-8")
    txt = txt.replace("<<TABLA:principal>>", tabla_principal())
    txt = txt.replace("<<TABLA:equilibrio>>", tabla_equilibrio())
    txt = txt.replace("<<TABLA:robustez>>", tabla_robustez())
    txt = txt.replace("<<TABLA:liquidez>>", tabla_liquidez())
    txt = txt.replace("<<TABLA:validacion>>", tabla_validacion())
    for k, cols in NOTAS.items():
        txt = txt.replace(f"<<LINEAS:{k}>>", nota_lineas(cols))
    secciones_por_cita(txt)
    # copia para la auditoría: marcadores y citas se reemplazan por símbolos sin dígitos
    aud = re.sub(r"\\citap?\{[^}]*\}", "⟦CITA⟧", txt)
    aud = re.sub(r"<<[A-Za-z0-9_.\-]+\|[a-z0-9]+(\|x)?>>", "⟦VALOR⟧", aud)
    txt = re.sub(r"\\(citap?)\{([^}]*)\}", cita_texto, txt)

    mapa, faltan = [], []
    sec, sub, titulo_sec = 0, 0, "Título y resumen"
    flotante = None                       # tabla o figura en curso (su leyenda)
    salida = []
    for nl, linea in enumerate(txt.split("\n"), start=1):
        if re.search(r"\\section\{", linea):
            sec, sub = sec + 1, 0
            titulo_sec = re.search(r"\\section\{([^}]*)\}", linea).group(1)
        elif re.search(r"\\subsection\{", linea):
            sub += 1
            titulo_sec = re.search(r"\\subsection\{([^}]*)\}", linea).group(1)
        if re.search(r"\\begin\{(table|figure)\}", linea):
            flotante = "flotante"
        mc = re.search(r"\\caption(?:of\{\w+\})?\{([^.(]*)", linea)
        if mc:
            flotante = ("Tabla: " if "table" in linea or flotante != "figura" else "") + re.sub(r"<<[^>]*>>", "", mc.group(1)).strip()
        lugar = f"§{sec}" + (f".{sub}" if sub else "") + f" {titulo_sec}" if sec else titulo_sec
        seccion = f"{lugar} · {flotante}" if flotante and flotante != "flotante" else lugar
        if re.search(r"\\end\{(table|figure|minipage)\}", linea):
            flotante = None

        def rep(m):
            id_, fmt, sin = m.group(1), m.group(2), m.group(3)
            if fmt == "g":                                     # automático para la tabla de validación
                v = CIF.loc[id_, "valor"] if id_ in CIF.index else ""
                try:
                    x = float(v)
                    # residuos de redondeo de máquina (< 1e-12): su valor exacto depende de la versión de numpy, así
                    # que el informe muestra la cota; el valor exacto está en la consola y en cifras_informe.csv
                    fmt = "cota" if abs(x) < 1e-12 else ("e" if abs(x) < 1e-3 else "n4")
                except ValueError:
                    fmt = "s"
            if fmt == "cota":
                t = r"$<10^{-12}$"
                mapa.append({"n": len(mapa) + 1, "id": id_, "formato": "cota < 1e-12", "valor_csv": CIF.loc[id_, "valor"],
                             "texto_informe": t, "seccion_informe": seccion, "linea_informe_tex": nl,
                             "descripcion": CIF.loc[id_, "descripcion"], "calculado_en": CIF.loc[id_, "calculado_en"],
                             "a_partir_de": CIF.loc[id_, "a_partir_de"]})
                return t if sin else t + r"\cid{" + id_.replace("_", r"\_") + "}"
            try:
                t = formatear(id_, fmt)
            except KeyError:
                faltan.append(id_)
                return "??"
            mapa.append({"n": len(mapa) + 1, "id": id_, "formato": fmt, "valor_csv": CIF.loc[id_, "valor"],
                         "texto_informe": t, "seccion_informe": seccion, "linea_informe_tex": nl,
                         "descripcion": CIF.loc[id_, "descripcion"], "calculado_en": CIF.loc[id_, "calculado_en"],
                         "a_partir_de": CIF.loc[id_, "a_partir_de"]})
            return t if sin else t + r"\cid{" + id_.replace("_", r"\_") + "}"

        salida.append(re.sub(r"<<([A-Za-z0-9_.\-]+)\|([a-z]\d?|s|d|y|e|g)(\|x)?>>", rep, linea))
    if faltan:
        sys.exit(f"IDs que la plantilla pide y no están en cifras_informe.csv: {sorted(set(faltan))}")
    tex = "\n".join(salida).replace("<<REFERENCIAS>>", bloque_referencias())
    no_citadas = set(CLAVES_15.values()) - CITADAS
    if no_citadas:
        print(f"  AVISO: referencias registradas que el texto no cita: {sorted(no_citadas)}")
    SALIDA_TEX.write_text(tex, encoding="utf-8")

    # figuras: archivo -> función que la dibuja (PARTE 12) y línea de main() que la llama
    lineas_main = (RAIZ / "codigo" / "main.py").read_text(encoding="utf-8").split("\n")
    lineas_fig = lineas_main
    for fig in re.findall(r"\\includegraphics(?:\[[^]]*\])?\{([^}]*)\}", tex):
        fid = Path(fig).stem.split("_")[0]
        ln = next((i + 1 for i, l in enumerate(lineas_main) if f'("{fid}", ' in l), None)
        func = re.search(rf'\("{fid}", (\w+)\(', lineas_main[ln - 1]).group(1) if ln else "?"
        lf = next((i + 1 for i, l in enumerate(lineas_fig) if l.startswith(f"def {func}(")), None)
        mapa.append({"n": len(mapa) + 1, "id": fid, "formato": "figura", "valor_csv": f"resultados/figuras/{Path(fig).name}",
                     "texto_informe": "(figura)", "seccion_informe": "figura", "linea_informe_tex": "",
                     "descripcion": f"Figura generada por la función {func}",
                     "calculado_en": f"línea {lf} (función {func})", "a_partir_de": f"línea {ln}"})
    pd.DataFrame(mapa).to_csv(MAPA, index=False, quoting=csv.QUOTE_MINIMAL)

    auditar(aud)
    print(f"  {len(mapa)} números y figuras en el informe, todos con ID -> {MAPA.relative_to(RAIZ)}")
    print(f"  Plantilla con valores: {SALIDA_TEX.relative_to(RAIZ)}")
    compilar()


# ------------------------------------------------------------------------------------------- auditoría
PERMITIDOS = [   # (patrón, por qué no es una cifra calculada)
    (r"1/N", "nombre de la estrategia equiponderada"),
    (r"\b[A-Z]{1,3}\d{1,2}[A-Za-z]?\b", "identificador de cifra, tabla, figura o variante (T2, V10, R1, F4...)"),
    (r"(ecs?|ecuaciones?)\.? \d+( y \d+)?", "número de ecuación del artículo citado"),
    (r"Proposición \d", "número de proposición del artículo citado"),
    (r"Capítulo 11", "nombre del procedimiento de quiebra de EE. UU."),
    (r"§\d(\.\d)?", "referencia a una sección del informe"),
    (r"\b(Q1|Q2)\b", "cuartil de la revista"),
    (r"S\\?&P", "nombre"),
    (r"FIN443", "código del curso"),
    (r"ecuaci[oó]n(es)? \d+( y \d+)?", "número de ecuación del artículo citado"),
    (r"secci[oó]n(es)? \d+( y \d+)? de la consola", "sección de la salida de main.py"),
    (r"VAR\(1\)", "nombre del método de preblanqueo (Andrews y Monahan)"),
    (r"\\_M\b|\\_LW\b|\\_VM\b", "sufijo de estrategia"),
]


def auditar(tex):
    cuerpo = tex.split(r"\begin{document}", 1)[1].split(r"\section*{Referencias}", 1)[0]
    cuerpo = cuerpo.replace(r"\section", "\n\\section")
    cuerpo = re.sub(r"(?<!\\)%.*", "", cuerpo)                                   # comentarios
    cuerpo = re.sub(r"\\cid\{[^}]*\}", "", cuerpo)
    cuerpo = re.sub(r"\\desccsv\{[^}]*\}", " ", cuerpo)
    cuerpo = re.sub(r"\\lineas\{[^}]*\}", " ", cuerpo)          # líneas de código leídas de cifras_informe.csv       # descripción de la cifra, tal cual la imprime el código
    cuerpo = re.sub(r"\\anio\{\d{4}\}", " ", cuerpo)           # año de la fila de S06 (es el índice de la tabla del código)
    cuerpo = re.sub(r"\\(label|ref|includegraphics|url|href|graphicspath|vspace|hspace|addlinespace|"
                    r"setlength|cmidrule|multicolumn|begin|end|fontsize|resizebox|small|footnotesize)"
                    r"(\[[^]]*\])?(\{[^}]*\})*", " ", cuerpo)
    cuerpo = re.sub(r"[\d.]+\\(textwidth|linewidth|columnwidth|baselineskip)", " ", cuerpo)
    cuerpo = re.sub(r"\\texttt\{[^}]*\}", " ", cuerpo)                     # nombres de archivos y módulos
    cuerpo = re.sub(r"\\\\\[[\d.]+pt\]|black!\d+|\\dimexpr\\linewidth-\d\\fboxsep|\(lr\)\{\d-\d\}", " ", cuerpo)
    lineas_out, revisar = [], 0
    for i, l in enumerate(cuerpo.split("\n"), 1):
        lim = l
        motivo = []
        for pat, por in PERMITIDOS:
            if re.search(pat, lim):
                motivo.append(por)
                lim = re.sub(pat, " ", lim)
        # en fórmulas ($...$) los números son constantes de la fórmula (exponentes, 1, 2, 4 del estimador)
        formulas = re.findall(r"\$[^$]*\$", lim)
        lim_txt = re.sub(r"\$[^$]*\$", " ", lim)
        for f in formulas:
            if re.search(r"\d", f):
                lineas_out.append(f"  [fórmula]  {f.strip()}")
        for m in re.finditer(r"\d+([.,]\d+)?", lim_txt):
            revisar += 1
            lineas_out.append(f"  [REVISAR]  '{m.group(0)}' en: {l.strip()[:140]}")
    AUDIT.write_text("Números literales que quedan en el texto del informe (fuera de los marcadores <<ID>>).\n"
                     "[fórmula] = constante dentro de una fórmula; [REVISAR] = número escrito a mano (debe ser 0).\n"
                     f"Permitidos por nombre: {', '.join(p for _, p in PERMITIDOS)}\n\n" + "\n".join(lineas_out) +
                     f"\n\nNúmeros escritos a mano fuera de fórmulas: {revisar}\n", encoding="utf-8")
    print(f"  Auditoría: {revisar} números escritos a mano fuera de fórmulas -> {AUDIT.relative_to(RAIZ)}")


def compilar():
    exe = shutil.which("xelatex")
    if exe is None:
        print("  xelatex no está instalado: se generó informe/informe.tex (compilar con TeX Live o MiKTeX).")
        return
    for _ in range(2):
        r = subprocess.run([exe, "-interaction=nonstopmode", "-halt-on-error", "informe.tex"], cwd=INF,
                           capture_output=True, text=True)
        if r.returncode != 0:
            print(r.stdout[-3000:])
            sys.exit("Error al compilar informe.tex")
    shutil.copy(INF / "informe.pdf", RAIZ / "informe.pdf")
    paginas = re.search(r"Output written on informe.pdf \((\d+) page", r.stdout)
    print(f"  informe.pdf: {paginas.group(1) if paginas else '?'} páginas (máximo 10)")


if __name__ == "__main__":
    main()
