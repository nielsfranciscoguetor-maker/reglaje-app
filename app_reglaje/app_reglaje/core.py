"""
Lógica del modelo IoT–RSM de optimización restringida (sin interfaz).
Componentes: balance de masa (C2), diseño Box–Behnken (C3), modelos RSM/ML (C4),
optimización restringida (C5), validación operativa (C6) e indicadores (C7).
"""
from __future__ import annotations

import itertools
import re
import unicodedata

import numpy as np
import pandas as pd
from scipy import optimize, stats

# --------------------------------------------------------------------------- columnas
REQUERIDAS = ["fecha", "lote", "familia", "kg_ingresado", "kg_conforme"]
OPCIONALES = ["precio_kg", "kg_retazo", "kg_reproceso", "kg_chatarra", "kg_perdida", "horas_efectivas",
              "velocidad_m_min", "separacion_mm", "guia_mm", "espesor_mm", "mediciones_total", "mediciones_ok", "motivo_rechazo"]
DESTINOS = ["kg_retazo", "kg_reproceso", "kg_chatarra", "kg_perdida"]

# participación de cada destino sobre la brecha cuando no existe pesaje (supuestos del diagnóstico)
SUPUESTOS = {"kg_retazo": 0.15, "kg_reproceso": 0.20, "kg_chatarra": 0.55, "kg_perdida": 0.05}  # 5 % queda por conciliar

METAS = {"merma_definitiva": 3.50, "brecha": 6.00, "rendimiento": 94.00, "reduccion_costo": 15.0,
         "conciliacion": 1.0, "lotes_completos": 95.0}

_ALIAS = {
    "fecha": ["fecha", "date", "dia"],
    "lote": ["lote", "codigo de lote", "cod lote", "id lote", "codigo"],
    "familia": ["familia", "perfil", "tipo de perfil", "producto"],
    "kg_ingresado": ["ingresado", "entrada", "acero ingresado", "kg ingresado", "masa ingresada", "kg entrada"],
    "kg_conforme": ["conforme", "producto conforme", "kg conforme", "masa conforme"],
    "precio_kg": ["precio", "precio kg", "precio por kg", "precio original", "costo kg"],
    "kg_retazo": ["retazo"], "kg_reproceso": ["reproceso"], "kg_chatarra": ["chatarra"], "kg_perdida": ["perdida"],
    "horas_efectivas": ["horas", "tiempo efectivo", "horas efectivas"],
    "velocidad_m_min": ["velocidad"], "separacion_mm": ["separacion", "gap"], "guia_mm": ["guia"],
    "espesor_mm": ["espesor"], "mediciones_total": ["mediciones total", "total mediciones"],
    "mediciones_ok": ["mediciones ok", "mediciones conformes", "en tolerancia"], "motivo_rechazo": ["motivo"],
}


def _limpio(s: str) -> str:
    s = unicodedata.normalize("NFD", str(s)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\(.*?\)", " ", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def normalizar_columnas(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Renombra columnas con nombres habituales a los nombres estándar del modelo."""
    mapa, usados = {}, set()
    for col in df.columns:
        c = _limpio(col)
        if c.replace(" ", "_") in REQUERIDAS + OPCIONALES:
            destino = c.replace(" ", "_")
        else:
            destino = None
            for std, alias in _ALIAS.items():
                if std in usados:
                    continue
                if any(c == a or c.startswith(a) or a in c for a in alias):
                    destino = std
                    break
        if destino and destino not in usados:
            mapa[col] = destino
            usados.add(destino)
    out = df.rename(columns=mapa)
    return out, mapa


def validar_lotes(df: pd.DataFrame) -> list[str]:
    """Devuelve alertas de calidad de datos (C2)."""
    alertas = []
    faltan = [c for c in REQUERIDAS if c not in df.columns]
    if faltan:
        alertas.append("Faltan columnas obligatorias: " + ", ".join(faltan))
        return alertas
    if df["lote"].duplicated().any():
        alertas.append(f"Hay {int(df['lote'].duplicated().sum())} códigos de lote duplicados.")
    for c in ["kg_ingresado", "kg_conforme"]:
        n = int(df[c].isna().sum())
        if n:
            alertas.append(f"{n} lotes sin valor en {c}.")
    mal = df[df["kg_conforme"] > df["kg_ingresado"]]
    if len(mal):
        alertas.append(f"{len(mal)} lotes con producto conforme mayor que el acero ingresado.")
    neg = df[(df["kg_ingresado"] <= 0) | (df["kg_conforme"] < 0)]
    if len(neg):
        alertas.append(f"{len(neg)} lotes con masas nulas o negativas.")
    return alertas


# --------------------------------------------------------------------------- C2: balance de masa
def balance_masa(df: pd.DataFrame, supuestos: dict | None = None, tolerancia: float = 0.01) -> pd.DataFrame:
    """Calcula brecha, destinos (medidos o estimados), residuo y merma definitiva por lote."""
    sup = supuestos or SUPUESTOS
    d = df.copy()
    for c in ["kg_ingresado", "kg_conforme"] + [c for c in DESTINOS if c in d.columns]:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d["brecha_kg"] = d["kg_ingresado"] - d["kg_conforme"]
    medido = pd.Series(True, index=d.index)
    for c in DESTINOS:
        if c not in d.columns:
            d[c] = np.nan
        medido &= d[c].notna()
    d["origen_destinos"] = np.where(medido, "medido", "estimado")
    for c in DESTINOS:
        d[c] = np.where(medido, d[c], d["brecha_kg"] * sup[c])
    d["residuo_kg"] = d["kg_ingresado"] - (d["kg_conforme"] + d[DESTINOS].sum(axis=1))
    d["conciliado"] = d["residuo_kg"].abs() <= tolerancia * d["kg_ingresado"]
    d["descarte_kg"] = d["kg_chatarra"] + d["kg_perdida"]
    d["brecha_pct"] = 100 * d["brecha_kg"] / d["kg_ingresado"]
    d["merma_def_pct"] = 100 * d["descarte_kg"] / d["kg_ingresado"]
    d["rendimiento_pct"] = 100 * d["kg_conforme"] / d["kg_ingresado"]
    return d


def evaluacion_economica(d: pd.DataFrame, precio_chatarra: float = 1.10, costo_reproceso: float = 0.80,
                         precio_defecto: float = 4.58) -> dict:
    """Costo neto = valor del descarte – venta de chatarra + reproceso (no suma el valor bruto de la brecha)."""
    precio = d["precio_kg"] if "precio_kg" in d.columns else pd.Series(precio_defecto, index=d.index)
    precio = pd.to_numeric(precio, errors="coerce").fillna(precio_defecto)
    valor_brecha = float((d["brecha_kg"] * precio).sum())
    costo_descarte = float((d["descarte_kg"] * precio).sum())
    recuperacion = float(d["kg_chatarra"].sum() * precio_chatarra)
    reproceso = float(d["kg_reproceso"].sum() * costo_reproceso)
    neto = costo_descarte - recuperacion + reproceso
    return {"valor_brecha": valor_brecha, "costo_descarte": costo_descarte, "recuperacion_chatarra": recuperacion,
            "costo_reproceso": reproceso, "costo_neto": neto,
            "precio_medio": valor_brecha / d["brecha_kg"].sum() if d["brecha_kg"].sum() else precio_defecto}


def ahorro_meta(d: pd.DataFrame, meta_merma_pct: float, precio_chatarra: float = 1.10, precio_defecto: float = 4.58) -> dict:
    """Ahorro estimado si el descarte baja a la meta, con el valor neto por kg descartado."""
    eco = evaluacion_economica(d, precio_chatarra=precio_chatarra, precio_defecto=precio_defecto)
    ing = d["kg_ingresado"].sum(); desc = d["descarte_kg"].sum()
    share_ch = d["kg_chatarra"].sum() / desc if desc else 0
    neto_kg = eco["precio_medio"] - share_ch * precio_chatarra
    nuevo = ing * meta_merma_pct / 100
    reduccion = max(desc - nuevo, 0.0)
    ahorro = reduccion * neto_kg
    return {"kg_menos": reduccion, "ahorro": ahorro, "pct_costo": 100 * ahorro / eco["costo_neto"] if eco["costo_neto"] else 0,
            "neto_por_kg": neto_kg}


def indicadores(d: pd.DataFrame) -> dict:
    ing = d["kg_ingresado"].sum(); conf = d["kg_conforme"].sum()
    k = {"lotes": int(len(d)), "kg_ingresado": float(ing), "kg_conforme": float(conf), "brecha_kg": float(ing - conf),
         "brecha_pct": 100 * (ing - conf) / ing, "rendimiento_pct": 100 * conf / ing,
         "merma_def_pct": 100 * d["descarte_kg"].sum() / ing, "descarte_kg": float(d["descarte_kg"].sum()),
         "conciliados_pct": 100 * d["conciliado"].mean(), "medidos_pct": 100 * (d["origen_destinos"] == "medido").mean()}
    if "horas_efectivas" in d.columns and pd.to_numeric(d["horas_efectivas"], errors="coerce").notna().any():
        h = pd.to_numeric(d["horas_efectivas"], errors="coerce")
        k["productividad_kg_h"] = float(d.loc[h.notna(), "kg_conforme"].sum() / h.sum())
    if {"mediciones_total", "mediciones_ok"} <= set(d.columns):
        t = pd.to_numeric(d["mediciones_total"], errors="coerce").sum()
        if t:
            k["conformidad_pct"] = float(100 * pd.to_numeric(d["mediciones_ok"], errors="coerce").sum() / t)
    completos = d[[c for c in REQUERIDAS if c in d.columns]].notna().all(axis=1) & (d["origen_destinos"] == "medido")
    k["lotes_completos_pct"] = float(100 * completos.mean())
    return k


def por_familia(d: pd.DataFrame) -> pd.DataFrame:
    g = d.groupby("familia").agg(lotes=("lote", "count"), kg_ingresado=("kg_ingresado", "sum"),
                                 kg_conforme=("kg_conforme", "sum"), brecha_kg=("brecha_kg", "sum"),
                                 descarte_kg=("descarte_kg", "sum")).reset_index()
    g["brecha_pct"] = 100 * g["brecha_kg"] / g["kg_ingresado"]
    g["merma_def_pct"] = 100 * g["descarte_kg"] / g["kg_ingresado"]
    return g


def por_mes(d: pd.DataFrame) -> pd.DataFrame:
    x = d.copy()
    x["fecha"] = pd.to_datetime(x["fecha"], errors="coerce", dayfirst=True)
    x = x.dropna(subset=["fecha"])
    x["mes"] = x["fecha"].dt.to_period("M").dt.to_timestamp()
    g = x.groupby("mes").agg(lotes=("lote", "count"), kg_ingresado=("kg_ingresado", "sum"),
                             kg_conforme=("kg_conforme", "sum"), descarte_kg=("descarte_kg", "sum")).reset_index()
    g["brecha_kg"] = g["kg_ingresado"] - g["kg_conforme"]
    g["brecha_pct"] = 100 * g["brecha_kg"] / g["kg_ingresado"]
    g["merma_def_pct"] = 100 * g["descarte_kg"] / g["kg_ingresado"]
    return g


def correlaciones(d: pd.DataFrame, objetivo: str = "merma_def_pct", metodo: str = "spearman") -> pd.DataFrame:
    """Correlación de cada variable numérica con la merma, con su valor p."""
    filas = []
    cand = [c for c in ["velocidad_m_min", "separacion_mm", "guia_mm", "espesor_mm", "horas_efectivas", "kg_ingresado", "precio_kg"]
            if c in d.columns]
    for c in cand:
        x = pd.to_numeric(d[c], errors="coerce"); y = d[objetivo]
        ok = x.notna() & y.notna()
        if ok.sum() < 5 or x[ok].nunique() < 3:
            continue
        r, p = (stats.spearmanr(x[ok], y[ok]) if metodo == "spearman" else stats.pearsonr(x[ok], y[ok]))
        filas.append({"variable": c, "n": int(ok.sum()), "r": float(r), "p_valor": float(p), "significativa (p<0,05)": p < 0.05})
    return pd.DataFrame(filas)


def anova_familia(d: pd.DataFrame, objetivo: str = "merma_def_pct") -> dict | None:
    grupos = [g[objetivo].dropna().values for _, g in d.groupby("familia") if g[objetivo].notna().sum() >= 2]
    if len(grupos) < 2:
        return None
    f, p = stats.f_oneway(*grupos)
    return {"F": float(f), "p_valor": float(p)}


# --------------------------------------------------------------------------- C3: Box–Behnken
def box_behnken(k: int = 3, centros: int = 3) -> np.ndarray:
    filas = []
    for i, j in itertools.combinations(range(k), 2):
        for a, b in itertools.product([-1, 1], repeat=2):
            x = [0] * k; x[i] = a; x[j] = b; filas.append(x)
    filas += [[0] * k for _ in range(centros)]
    return np.array(filas, dtype=float)


def matriz_doe(factores: list[dict], centros: int = 3, semilla: int = 2026) -> pd.DataFrame:
    """factores: [{'nombre','unidad','bajo','centro','alto'}]. Devuelve matriz codificada, física y orden aleatorio."""
    X = box_behnken(len(factores), centros)
    df = pd.DataFrame({"corrida": np.arange(1, len(X) + 1)})
    import random
    orden = list(range(1, len(X) + 1)); random.Random(semilla).shuffle(orden)
    df["orden"] = orden
    for i, f in enumerate(factores):
        df[f"x{i+1}"] = X[:, i]
    for i, f in enumerate(factores):
        df[f"{f['nombre']} ({f['unidad']})"] = [codificado_a_fisico(v, f) for v in X[:, i]]
    df["tipo"] = np.where((X == 0).all(axis=1), "Centro", "Borde")
    for r in ["merma_pct", "productividad_kg_h", "desviacion_mm"]:
        df[r] = np.nan
    return df


def codificado_a_fisico(v: float, f: dict) -> float:
    return f["centro"] + v * (f["alto"] - f["bajo"]) / 2


def fisico_a_codificado(val: float, f: dict) -> float:
    return (val - f["centro"]) / ((f["alto"] - f["bajo"]) / 2)


# ---------------------------------------------- hoja de pruebas para personal no especializado
RESP_HOJA = {"Merma definitiva (%)": "merma_pct", "Productividad (kg/h)": "productividad_kg_h",
             "Desviación dimensional (mm)": "desviacion_mm"}


def _sobre_t(f: dict) -> bool:
    return "sobre t" in str(f.get("unidad", "")).lower()


def hoja_pruebas(factores: list[dict], t: float) -> pd.DataFrame:
    """Hoja de 15 pruebas en valores de máquina, ordenada por orden de ejecución y con columnas vacías para anotar."""
    m = matriz_doe(factores).sort_values("orden")
    hoja = pd.DataFrame({"Prueba N°": m["orden"].to_numpy(), "Corrida del diseño": m["corrida"].to_numpy()})
    for i, f in enumerate(factores):
        v = np.array([codificado_a_fisico(x, f) for x in m[f"x{i+1}"]])
        if _sobre_t(f):
            hoja[f"{f['nombre']} (mm)"] = np.round(t + v, 3)
        else:
            hoja[f"{f['nombre']} ({f['unidad']})"] = np.round(v, 3)
    hoja["Tipo"] = m["tipo"].to_numpy()
    for c in RESP_HOJA:
        hoja[c] = np.nan
    return hoja.reset_index(drop=True)


def leer_hoja_pruebas(df: pd.DataFrame, factores: list[dict], t: float) -> tuple[pd.DataFrame, list[str]]:
    """Convierte la hoja llena (valores de máquina) o una matriz del repositorio (x1–x3) al formato del modelo."""
    alertas: list[str] = []
    cols = {_limpio(c): c for c in df.columns}
    out = pd.DataFrame(index=df.index)
    if all(k in cols for k in ("x1", "x2", "x3")):
        for i in range(3):
            out[f"x{i+1}"] = pd.to_numeric(df[cols[f"x{i+1}"]], errors="coerce")
    else:
        claves = ["velocidad", "separacion", "guia"]
        for i, (f, clave) in enumerate(zip(factores, claves)):
            c = next((cols[k] for k in cols if clave in k or _limpio(f["nombre"]) in k), None)
            if c is None:
                return pd.DataFrame(), [f"No encontré la columna de «{f['nombre']}». Usa la hoja descargada sin cambiar los títulos."]
            v = pd.to_numeric(df[c], errors="coerce")
            out[f"x{i+1}"] = [fisico_a_codificado((val - t) if _sobre_t(f) else val, f) for val in v]
    claves_r = {"merma_pct": ["merma"], "productividad_kg_h": ["productividad"], "desviacion_mm": ["desviacion"]}
    for r, ks in claves_r.items():
        c = cols.get(_limpio(r)) or next((cols[k] for k in cols if any(x in k for x in ks)), None)
        out[r] = pd.to_numeric(df[c], errors="coerce") if c is not None else np.nan
    for c_ext, c_std in (("prueba n", "orden"), ("orden", "orden"), ("corrida del diseno", "corrida"), ("corrida", "corrida")):
        if c_ext in cols and c_std not in out:
            out[c_std] = df[cols[c_ext]].to_numpy()
    if "orden" not in out:
        out["orden"] = np.arange(1, len(out) + 1)
    etiqueta = out["orden"].astype(str)
    for i, f in enumerate(factores):
        x = out[f"x{i+1}"]
        out[f"x{i+1}"] = x = x.round(6) + 0.0
        fuera = etiqueta[(x.abs() > 1.05) | x.isna()].tolist()
        if fuera:
            alertas.append(f"{f['nombre']}: las pruebas {', '.join(fuera)} están fuera de los niveles del plan o vacías. Revisa el espesor t o el valor anotado.")
    faltan = etiqueta[out[list(claves_r)].isna().any(axis=1)].tolist()
    if faltan:
        alertas.append(f"Faltan resultados en las pruebas {', '.join(faltan)}.")
    raras = etiqueta[(out["merma_pct"] < 0) | (out["merma_pct"] > 30)].tolist()
    if raras:
        alertas.append(f"La merma de las pruebas {', '.join(raras)} parece imposible (debe estar entre 0 y 30 %). ¿Se anotó en kg en vez de %?")
    neg = etiqueta[out["productividad_kg_h"] <= 0].tolist()
    if neg:
        alertas.append(f"La productividad de las pruebas {', '.join(neg)} debe ser mayor que 0 kg/h.")
    return out, alertas


# --------------------------------------------------------------------------- C4: RSM
def terminos_cuadraticos(k: int) -> list[tuple]:
    t = [()] + [(i,) for i in range(k)] + [(i, i) for i in range(k)] + list(itertools.combinations(range(k), 2))
    return t


def nombre_termino(t: tuple) -> str:
    if t == ():
        return "Intercepto"
    if len(t) == 1:
        return f"x{t[0]+1}"
    if t[0] == t[1]:
        return f"x{t[0]+1}²"
    return f"x{t[0]+1}·x{t[1]+1}"


def matriz_diseno(X: np.ndarray, terminos: list[tuple]) -> np.ndarray:
    cols = []
    for t in terminos:
        c = np.ones(len(X))
        for i in t:
            c = c * X[:, i]
        cols.append(c)
    return np.column_stack(cols)


class ModeloRSM:
    """Superficie de respuesta cuadrática ajustada por mínimos cuadrados, con eliminación opcional de términos."""

    def __init__(self, eliminar: bool = False, alfa: float = 0.10):
        self.eliminar, self.alfa = eliminar, alfa

    def fit(self, X: np.ndarray, y: np.ndarray):
        X = np.asarray(X, float); y = np.asarray(y, float)
        self.k = X.shape[1]
        terms = terminos_cuadraticos(self.k)
        while True:
            A = matriz_diseno(X, terms)
            beta, *_ = np.linalg.lstsq(A, y, rcond=None)
            res = y - A @ beta
            n, p = A.shape
            gl = max(n - p, 1)
            s2 = float(res @ res / gl)
            cov = s2 * np.linalg.pinv(A.T @ A)
            se = np.sqrt(np.clip(np.diag(cov), 1e-18, None))
            tval = beta / se
            pval = 2 * stats.t.sf(np.abs(tval), gl)
            if not self.eliminar or n - p <= 0:
                break
            cand = [(pv, t) for pv, t in zip(pval, terms) if t != () and pv > self.alfa]
            if not cand:
                break
            terms = [t for t in terms if t != max(cand)[1]]
        self.terms, self.beta, self.se, self.t, self.p, self.gl = terms, beta, se, tval, pval, gl
        yhat = A @ beta
        sst = float(((y - y.mean()) ** 2).sum()); sse = float(((y - yhat) ** 2).sum())
        H = A @ np.linalg.pinv(A.T @ A) @ A.T
        h = np.clip(np.diag(H), 0, 0.999999)
        press = float(((res / (1 - h)) ** 2).sum())
        self.metricas = {"n": n, "términos": p, "R2": 1 - sse / sst if sst else np.nan,
                         "R2_ajustado": 1 - (sse / gl) / (sst / (n - 1)) if sst and n - p > 0 else np.nan,
                         "R2_predicho": 1 - press / sst if sst else np.nan,
                         "RMSE": float(np.sqrt(sse / n)), "MAE": float(np.abs(res).mean())}
        self.metricas.update(falta_de_ajuste(X, y, yhat, p))
        self.y, self.yhat, self.X = y, yhat, X
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        X = np.atleast_2d(np.asarray(X, float))
        return matriz_diseno(X, self.terms) @ self.beta

    def tabla(self) -> pd.DataFrame:
        return pd.DataFrame({"término": [nombre_termino(t) for t in self.terms], "coeficiente": self.beta,
                             "error estándar": self.se, "t": self.t, "p-valor": self.p})

    def ecuacion(self, nombre: str = "y", dec: int = 3) -> str:
        partes = []
        for b, t in zip(self.beta, self.terms):
            s = f"{abs(b):.{dec}f}" + ("" if t == () else nombre_termino(t))
            partes.append(("– " if b < 0 else "+ ") + s if partes else ("–" if b < 0 else "") + s)
        return f"{nombre} = " + " ".join(partes)


def falta_de_ajuste(X, y, yhat, p) -> dict:
    """Prueba de falta de ajuste con las réplicas (error puro)."""
    df = pd.DataFrame(X).round(6).astype(str).agg("|".join, axis=1)
    grupos = pd.DataFrame({"g": df, "y": y}).groupby("g")["y"]
    sspe = float(sum(((v - v.mean()) ** 2).sum() for _, v in grupos))
    glpe = int(sum(len(v) - 1 for _, v in grupos))
    sse = float(((y - yhat) ** 2).sum()); n = len(y)
    gllof = n - p - glpe
    if glpe <= 0 or gllof <= 0 or sspe <= 0:
        return {"falta_ajuste_p": np.nan}
    F = ((sse - sspe) / gllof) / (sspe / glpe)
    return {"falta_ajuste_F": float(F), "falta_ajuste_p": float(stats.f.sf(F, gllof, glpe))}


# --------------------------------------------------------------------------- C4: comparación con ML
def comparar_modelos(X: np.ndarray, y: np.ndarray, semilla: int = 0) -> pd.DataFrame:
    """Compara RSM con GPR, Random Forest y Gradient Boosting mediante validación cruzada."""
    from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
    from sklearn.gaussian_process import GaussianProcessRegressor
    from sklearn.gaussian_process.kernels import RBF, ConstantKernel, WhiteKernel
    from sklearn.model_selection import KFold, LeaveOneOut

    X = np.asarray(X, float); y = np.asarray(y, float); n = len(y)
    cv = LeaveOneOut() if n < 30 else KFold(5, shuffle=True, random_state=semilla)

    def rsm():
        class _R:
            def fit(self, a, b): self.m = ModeloRSM().fit(a, b); return self
            def predict(self, a): return self.m.predict(a)
        return _R()

    modelos = {
        "RSM cuadrática (referencia)": rsm,
        "Regresión por procesos gaussianos": lambda: GaussianProcessRegressor(
            ConstantKernel(1.0) * RBF(length_scale=np.ones(X.shape[1])) + WhiteKernel(0.01), normalize_y=True, random_state=semilla),
        "Random Forest": lambda: RandomForestRegressor(n_estimators=300, min_samples_leaf=2, random_state=semilla),
        "Gradient Boosting": lambda: GradientBoostingRegressor(n_estimators=200, max_depth=2, learning_rate=0.05, random_state=semilla),
    }
    filas = []
    for nombre, fabrica in modelos.items():
        pred = np.zeros(n)
        for tr, te in cv.split(X):
            if len(tr) <= 10 and nombre.startswith("RSM"):
                pred[te] = np.nan; continue
            m = fabrica().fit(X[tr], y[tr]); pred[te] = m.predict(X[te])
        ok = ~np.isnan(pred)
        err = y[ok] - pred[ok]
        sst = ((y[ok] - y[ok].mean()) ** 2).sum()
        filas.append({"modelo": nombre, "MAE": float(np.abs(err).mean()), "RMSE": float(np.sqrt((err ** 2).mean())),
                      "R2 (validación)": float(1 - (err ** 2).sum() / sst) if sst else np.nan})
    df = pd.DataFrame(filas)
    rmse_rsm = df.loc[0, "RMSE"]
    mejor = df.iloc[1:].sort_values("RMSE").iloc[0]
    df["seleccionado"] = False
    if mejor["RMSE"] <= 0.9 * rmse_rsm and n >= 50:
        df.loc[df["modelo"] == mejor["modelo"], "seleccionado"] = True
    else:
        df.loc[0, "seleccionado"] = True
    df.attrs["validacion"] = "Leave-one-out" if n < 30 else "K-fold (k = 5)"
    return df


# --------------------------------------------------------------------------- C5: optimización restringida
def optimizar(m, q, d, q_min: float, tol_d: float, limites=(-1.0, 1.0), suma_max: float | None = 2.0,
              k: int = 3, con_restricciones: bool = True, semilla: int = 0) -> dict:
    """Minimiza m(x) sujeto a q(x) ≥ q_min, |d(x)| ≤ tol_d, –1 ≤ xi ≤ 1 y |x1| + |x2| + |x3| ≤ 2 (dominio del Box–Behnken, sección 3.6)."""
    lo, hi = limites
    cons = []
    if con_restricciones:
        cons += [{"type": "ineq", "fun": lambda x: q(x) - q_min},
                 {"type": "ineq", "fun": lambda x: tol_d - d(x)},
                 {"type": "ineq", "fun": lambda x: tol_d + d(x)}]
    if suma_max:
        cons.append({"type": "ineq", "fun": lambda x: suma_max - float(np.abs(x).sum())})
    rng = np.random.default_rng(semilla)
    inicios = [np.array(p, float) for p in itertools.product([-0.5, 0.0, 0.5], repeat=k)] + list(rng.uniform(lo, hi, size=(15, k)))
    mejor = None
    for x0 in inicios:
        r = optimize.minimize(lambda x: float(m(x)), x0, method="SLSQP", bounds=[(lo, hi)] * k, constraints=cons,
                              options={"ftol": 1e-10, "maxiter": 300})
        if not r.success:
            continue
        x = r.x
        factible = all(c["fun"](x) >= -1e-6 for c in cons)
        if factible and (mejor is None or r.fun < mejor[1] - 1e-9):
            mejor = (x, r.fun)
    if mejor is None:
        return {"factible": False}
    x = np.round(mejor[0], 4) + 0.0
    return {"factible": True, "x": x, "merma": float(m(x)), "productividad": float(q(x)), "desviacion": float(d(x)),
            "holgura_q": round(float(q(x) - q_min), 6), "holgura_d": round(float(tol_d - abs(d(x))), 6)}


def intervalo_prediccion(modelo: ModeloRSM, x: np.ndarray, nivel: float = 0.95) -> tuple[float, float]:
    A = matriz_diseno(np.atleast_2d(x), modelo.terms)
    A_all = matriz_diseno(modelo.X, modelo.terms)
    s2 = float(((modelo.y - modelo.yhat) ** 2).sum() / modelo.gl)
    var = s2 * (1 + (A @ np.linalg.pinv(A_all.T @ A_all) @ A.T).item())
    tq = stats.t.ppf(0.5 + nivel / 2, modelo.gl)
    yp = float(modelo.predict(x)[0])
    return yp - tq * np.sqrt(var), yp + tq * np.sqrt(var)


# --------------------------------------------------------------------------- C6: validación
def validar(referencia: list[float], propuesta: list[float], alfa: float = 0.05) -> dict:
    a = np.asarray([v for v in referencia if pd.notna(v)], float)
    b = np.asarray([v for v in propuesta if pd.notna(v)], float)
    out = {"n_ref": len(a), "n_prop": len(b), "media_ref": float(a.mean()) if len(a) else np.nan,
           "media_prop": float(b.mean()) if len(b) else np.nan}
    if len(a) < 3 or len(b) < 3:
        out["mensaje"] = "Se necesitan al menos 3 lotes por configuración (recomendado: 5)."
        return out
    normal = (stats.shapiro(a).pvalue > 0.05 if len(a) >= 3 else True) and (stats.shapiro(b).pvalue > 0.05 if len(b) >= 3 else True)
    t = stats.ttest_ind(b, a, equal_var=False, alternative="less")
    u = stats.mannwhitneyu(b, a, alternative="less")
    out.update({"normalidad": bool(normal), "p_t": float(t.pvalue), "p_mw": float(u.pvalue),
                "prueba": "t de Welch" if normal else "Mann-Whitney",
                "p_usado": float(t.pvalue if normal else u.pvalue)})
    out["merma_menor"] = out["p_usado"] < alfa
    return out


# --------------------------------------------------------------------------- modelo del documento (sección 3.6.1)
# Funciones ilustrativas del ejercicio de aplicación de la tesis (factores codificados).
def m_doc(x):
    x = np.asarray(x, float)
    return float(3.50 + 0.60 * (x[0] + 0.50) ** 2 + 0.40 * (x[1] - 0.50) ** 2 + 0.30 * x[2] ** 2)


def q_doc(x):
    x = np.asarray(x, float)
    return float(100 + 20 * x[0])


def d_doc(x):
    x = np.asarray(x, float)
    return float(0.20 + 0.40 * x[1] + 0.20 * x[2])


# Niveles del diseño Box–Behnken (Tabla de factores y niveles de la tesis)
FACTORES_DOC = [
    {"nombre": "Velocidad", "unidad": "m/min", "bajo": 8.0, "centro": 12.0, "alto": 16.0},
    {"nombre": "Separación de rodillos", "unidad": "mm sobre t", "bajo": 0.05, "centro": 0.10, "alto": 0.15},
    {"nombre": "Posición de guía", "unidad": "mm", "bajo": -1.0, "centro": 0.0, "alto": 1.0},
]
