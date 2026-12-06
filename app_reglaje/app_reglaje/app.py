"""
Sistema de apoyo al reglaje del perfilado en frío (Componente C7 del modelo IoT–RSM).
Ejecutar con:  streamlit run app.py
"""
from datetime import datetime
from io import BytesIO
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

import core
import guia

BASE = Path(__file__).parent
plt.rcParams.update({"font.family": "sans-serif", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
AZUL, ROJO, GRIS = "#1F3B5A", "#8E3B2F", "#9AA9BA"

st.set_page_config(page_title="Apoyo al reglaje – Perfilado en frío", page_icon="⚙️", layout="wide")

# ------------------------------------------------------------------ estilo
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, .stText, input, textarea, select, button {font-family: 'Inter', system-ui, sans-serif;}
#MainMenu, footer, [data-testid="stDecoration"] {visibility: hidden; height: 0;}
.block-container {padding-top: 1.4rem; padding-bottom: 3rem; max-width: 1280px;}
.hero {background: linear-gradient(120deg, #0F2A44 0%, #1F3B5A 60%, #2D5379 100%); color: #fff; border-radius: 18px;
       padding: 26px 30px 22px; margin-bottom: 22px; position: relative; overflow: hidden;}
.hero:after {content: ""; position: absolute; right: -60px; top: -60px; width: 240px; height: 240px; border-radius: 50%;
             background: radial-gradient(circle, rgba(200,16,46,.55) 0%, rgba(200,16,46,0) 70%);}
.hero .kicker {font-size: 13px; letter-spacing: .02em; opacity: .8; margin-bottom: 6px;}
.hero h1 {font-size: 30px; line-height: 1.15; margin: 0 0 8px; color: #fff; font-weight: 700; padding: 0;}
.hero p {margin: 0; font-size: 15.5px; opacity: .9; max-width: 820px;}
.chip {display: inline-block; background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.25); border-radius: 999px;
       padding: 3px 11px; font-size: 12.5px; margin: 12px 6px 0 0;}
[data-testid="stMetric"] {background: #fff; border: 1px solid #E3E8EE; border-radius: 14px; padding: 14px 16px 12px;
       box-shadow: 0 1px 2px rgba(16,24,40,.05), 0 6px 18px rgba(16,24,40,.04);}
[data-testid="stMetricLabel"] p {font-size: 13px; color: #5B6B7C; font-weight: 500;}
[data-testid="stMetricValue"] {font-size: 26px; font-weight: 700; color: #0F2A44;}
[data-testid="stSidebar"] {background: #F4F6F9; border-right: 1px solid #E3E8EE;}
[data-testid="stSidebar"] h1 {font-size: 21px; color: #0F2A44;}
h2, h3 {color: #0F2A44; font-weight: 650;}
.stTabs [data-baseweb="tab"] {font-weight: 600;}
.stButton > button, .stDownloadButton > button {border-radius: 10px; font-weight: 600;}
[data-testid="stDataFrame"] {border-radius: 12px; overflow: hidden; border: 1px solid #E3E8EE;}
.cfg {display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; margin: 6px 0 16px;}
.cfg-c {background: #0F2A44; color: #fff; border-radius: 14px; padding: 16px 18px;}
.cfg-l {font-size: 13px; opacity: .8;} .cfg-v {font-size: 30px; font-weight: 700; margin: 4px 0 2px;} .cfg-s {font-size: 12.5px; opacity: .75;}
@media (max-width: 700px) {.cfg {grid-template-columns: 1fr;}}
.pasos {display: flex; gap: 8px; flex-wrap: wrap; margin: 4px 0 18px;}
.pasos span {border-radius: 999px; padding: 6px 14px; font-size: 13px; font-weight: 600; background: #EEF2F6; color: #5B6B7C; border: 1px solid #E3E8EE;}
.pasos span.ok {background: #E7F4EC; color: #1D6B3A; border-color: #BFE3CC;}
.pasos span.act {background: #0F2A44; color: #fff; border-color: #0F2A44;}
.ciclo {display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 12px; margin: 8px 0 18px;}
.ciclo div {background: #fff; border: 1px solid #E3E8EE; border-radius: 14px; padding: 14px 14px 12px; box-shadow: 0 1px 2px rgba(16,24,40,.05);}
.ciclo b {display: inline-flex; align-items: center; justify-content: center; width: 28px; height: 28px; border-radius: 50%;
          background: #C8102E; color: #fff; font-size: 14px; margin-bottom: 6px;}
.ciclo h4 {margin: 2px 0 4px; font-size: 15.5px; color: #0F2A44; padding: 0;} .ciclo p {margin: 0; font-size: 13px; color: #5B6B7C; line-height: 1.4;}
@media (max-width: 900px) {.ciclo {grid-template-columns: 1fr 1fr;}}
.sem {display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 12px; margin: 8px 0 14px;}
.sem div {border-radius: 14px; padding: 14px 16px; border: 1px solid #E3E8EE; background: #fff; border-left-width: 6px;}
.sem .verde {border-left-color: #2E9E5B;} .sem .ambar {border-left-color: #E0A100;} .sem .rojo {border-left-color: #C8102E;}
.sem h5 {margin: 0 0 2px; font-size: 14.5px; color: #0F2A44; padding: 0;} .sem .v {font-weight: 700; font-size: 17px; margin: 2px 0 4px;}
.sem p {margin: 0; font-size: 12.8px; color: #5B6B7C; line-height: 1.4;}
.veredicto {border-radius: 14px; padding: 16px 20px; margin: 6px 0 14px; color: #fff; font-size: 15px;}
.veredicto b {font-size: 19px; display: block; margin-bottom: 2px;}
.veredicto.verde {background: #1D6B3A;} .veredicto.ambar {background: #8A6100;} .veredicto.rojo {background: #8E1B22;}
.instr {background: #FFF8E6; border: 1px solid #F1DDA6; border-radius: 14px; padding: 14px 18px; margin: 4px 0 16px; font-size: 14.5px;}
.instr h4 {margin: 0 0 6px; font-size: 15.5px; color: #6B4E00; padding: 0;} .instr ol {margin: 0 0 6px 18px; padding: 0;} .instr li {margin: 3px 0;}
.bot-hero {display: flex; gap: 18px; align-items: center; background: linear-gradient(120deg, #0F2A44 0%, #1F3B5A 70%, #2D5379 100%);
            color: #fff; border-radius: 18px; padding: 20px 26px; margin-bottom: 18px;}
.bot-cara {font-size: 52px; line-height: 1; background: rgba(255,255,255,.12); border-radius: 50%; width: 82px; height: 82px;
           display: flex; align-items: center; justify-content: center; flex: none; animation: flota 3s ease-in-out infinite;}
@keyframes flota {0%, 100% {transform: translateY(0);} 50% {transform: translateY(-5px);}}
.bot-hero h1 {color: #fff; font-size: 28px; margin: 0 0 4px; padding: 0; font-weight: 700;}
.bot-hero p {margin: 0; opacity: .9; font-size: 15.5px;}
[data-testid="stChatMessage"] {border-radius: 16px; padding: 12px 16px;}
[data-testid="stChatMessage"] p {font-size: 15.5px;}
.pie {color: #7A8896; font-size: 12.5px; margin-top: 28px; border-top: 1px solid #E3E8EE; padding-top: 10px;}
</style>
""", unsafe_allow_html=True)


def hero(titulo: str, texto: str, componente: str = ""):
    chips = f'<span class="chip">{componente}</span>' if componente else ""
    chips += f'<span class="chip">Perfil: {S.get("rol", "")}</span>'
    st.markdown(f'<div class="hero"><div class="kicker">Modelo IoT–RSM de optimización restringida · Perfilado en frío</div>'
                f'<h1>{titulo}</h1><p>{texto}</p>{chips}</div>', unsafe_allow_html=True)


# ------------------------------------------------------------------ estado
S = st.session_state
S.setdefault("bitacora", [])
S.setdefault("factores", [
    {"nombre": "Velocidad", "unidad": "m/min", "bajo": 8.0, "centro": 12.0, "alto": 16.0},
    {"nombre": "Separación de rodillos", "unidad": "mm sobre t", "bajo": 0.05, "centro": 0.10, "alto": 0.15},
    {"nombre": "Posición de guía", "unidad": "mm", "bajo": -1.0, "centro": 0.0, "alto": 1.0},
])
S.setdefault("supuestos", dict(core.SUPUESTOS))
S.setdefault("precios", {"chatarra": 1.10, "reproceso": 0.80})


def log(accion: str):
    S["bitacora"].append({"fecha y hora": datetime.now().strftime("%Y-%m-%d %H:%M"), "usuario": S.get("rol", ""), "acción": accion})


@st.cache_data
def cargar_csv(ruta: str) -> pd.DataFrame:
    return pd.read_csv(ruta)


def leer_archivo(archivo) -> pd.DataFrame:
    if archivo.name.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(archivo)
    return pd.read_csv(archivo, sep=None, engine="python")


def fmt(v, dec=2, suf=""):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "—"
    s = f"{v:,.{dec}f}".replace(",", " ").replace(".", ",")
    return s + suf


def ficha_pdf(f: dict) -> bytes:
    """Ficha de reglaje en PDF (A4) generada con matplotlib."""
    from matplotlib.backends.backend_pdf import PdfPages
    buf = BytesIO()
    fig = plt.figure(figsize=(8.27, 11.69)); fig.patch.set_facecolor("white")
    y = 0.95
    def linea(txt, size=11, bold=False, color="#1B2430", dy=0.032):
        nonlocal y
        fig.text(0.08, y, txt, fontsize=size, fontweight="bold" if bold else "normal", color=color, va="top", family="sans-serif"); y -= dy
    linea("FICHA DE REGLAJE – PERFILADO EN FRÍO", 16, True, "#0F2A44", dy=0.045)
    linea("Modelo IoT–RSM de optimización restringida (componentes C5 y C6)", 10, color="#5B6B7C", dy=0.05)
    for k, v in [("Lote", f["lote"]), ("Perfil", f["perfil"]), ("Emitida", f["fecha"]), ("Modelo", f["modelo"]), ("Estado", f["estado"])]:
        linea(f"{k}: {v}")
    y -= 0.02; linea("Configuración recomendada", 13, True, "#0F2A44", dy=0.04)
    for p in f["resumen"].split("; "):
        linea("•  " + p[0].upper() + p[1:], 12)
    y -= 0.02; linea("Respuestas previstas", 13, True, "#0F2A44", dy=0.04)
    linea(f"Merma definitiva: {f['merma']:.2f} %   (reglaje actual: {f['ref_merma']:.2f} %; mejora {f['ref_merma'] - f['merma']:.2f} pp)".replace(".", ","))
    linea(f"Productividad: {f['q']:.1f} kg/h   (holgura {f['holgura_q']:.1f} kg/h)".replace(".", ","))
    linea(f"Desviación dimensional: {f['d']:.2f} mm   (holgura {f['holgura_d']:.2f} mm)".replace(".", ","))
    if f.get("ip"):
        linea(f"Intervalo de predicción al 95 %: {f['ip'][0]:.2f} – {f['ip'][1]:.2f} %".replace(".", ","))
    linea(f"Descarte previsto en {f['masa']:.0f} kg: {f['masa'] * f['merma'] / 100:.1f} kg ({f['masa'] * (f['ref_merma'] - f['merma']) / 100:.1f} kg menos)".replace(".", ","))
    y -= 0.03; linea("Condiciones", 13, True, "#0F2A44", dy=0.04)
    for t_ in ["Aplicar solo dentro del dominio experimental validado.", "Validar con 5 lotes por configuración antes de liberar como estándar (C6).",
               "La liberación requiere firma de la Jefatura de Producción y conformidad de Calidad."]:
        linea("•  " + t_, 10.5)
    y -= 0.06; linea("Firma Jefatura de Producción: ______________________      Conformidad Calidad: ______________________", 10)
    with PdfPages(buf) as pdf:
        pdf.savefig(fig)
    plt.close(fig)
    return buf.getvalue()


@st.cache_data
def manual_bytes() -> bytes:
    return guia.manual_pdf()


def descarga_excel(dfs: dict) -> bytes:
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for nombre, df in dfs.items():
            df.to_excel(w, sheet_name=nombre[:31], index=False)
    return buf.getvalue()


# ------------------------------------------------------------------ barra lateral
# ------------------------------------------------------------------ modo sencillo: ReglaBot
BOT, OPE = "🤖", "👷"


def bot_calcular(r: dict) -> dict:
    """Aplica el modelo del documento (sección 3.6.1) a las respuestas del asistente."""
    FAC, t = core.FACTORES_DOC, r["t"]
    x_ref = np.array([core.fisico_a_codificado(r["v_ref"], FAC[0]), core.fisico_a_codificado(r["sep_ref"] - t, FAC[1]),
                      core.fisico_a_codificado(r["g_ref"], FAC[2])])
    con = core.optimizar(core.m_doc, core.q_doc, core.d_doc, r["qmin"], r["tol"])
    sin = core.optimizar(core.m_doc, core.q_doc, core.d_doc, r["qmin"], r["tol"], con_restricciones=False)
    m_ref = core.m_doc(x_ref)
    out = {"con": con, "sin": sin, "m_ref": m_ref, "factible": bool(con.get("factible"))}
    if out["factible"]:
        x = con["x"]
        out.update(vel=core.codificado_a_fisico(x[0], FAC[0]), hol=core.codificado_a_fisico(x[1], FAC[1]),
                   gui=core.codificado_a_fisico(x[2], FAC[2]), mejora=m_ref - con["merma"])
        out["sep"] = t + out["hol"]
        out["ref_ok"] = core.q_doc(x_ref) >= r["qmin"] - 1e-6 and abs(core.d_doc(x_ref)) <= r["tol"] + 1e-6
        out["emitir"] = out["mejora"] >= 0.20 - 1e-9 or not out["ref_ok"]
    return out


def bot_ficha(r: dict, c: dict) -> dict:
    perfil = f"{r['familia']} {fmt(r['h'], 0)} × {fmt(r['b'], 0)} × {fmt(r['t'], 2)} mm · grado {r['grado']}"
    resumen = f"Velocidad {fmt(c['vel'], 1)} m/min; separación de rodillos {fmt(c['sep'], 3)} mm (t + {fmt(c['hol'], 3)}); guía {fmt(c['gui'], 1)} mm"
    con = c["con"]
    return {"lote": r["lote"], "perfil": perfil, "resumen": resumen, "x": con["x"].tolist(), "merma": con["merma"], "q": con["productividad"],
            "d": con["desviacion"], "ip": None, "ref_merma": c["m_ref"], "holgura_q": con["holgura_q"], "holgura_d": con["holgura_d"],
            "modelo": "Documento (sección 3.6.1)", "estado": "Propuesta (pendiente de validación)",
            "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"), "masa": r["masa"], "qmin": r["qmin"]}


def bot_reiniciar():
    for k in ("bot_paso", "bot_hist", "bot_r", "bot_res"):
        S.pop(k, None)
    st.rerun()


def bot_avanzar(pregunta: str, respuesta: str, siguiente: int):
    S["bot_hist"] += [("bot", pregunta), ("ope", respuesta)]
    S["bot_paso"] = siguiente
    st.rerun()


def bot_atras():
    if len(S["bot_hist"]) >= 2:
        S["bot_hist"] = S["bot_hist"][:-2]
    S["bot_paso"] = max(1, S["bot_paso"] - 1)
    st.rerun()


def pantalla_bot():
    st.markdown('<div class="bot-hero"><div class="bot-cara">🤖</div><div><h1>ReglaBot</h1>'
                '<p>Te digo cómo ajustar la perfiladora para desperdiciar menos acero. Respondes 4 preguntas y te guío paso a paso.</p></div></div>',
                unsafe_allow_html=True)
    S.setdefault("bot_paso", 0); S.setdefault("bot_hist", [])
    S.setdefault("bot_r", {"lote": "L-2026-0412", "familia": "Canal C", "grado": "A36", "t": 2.0, "h": 100.0, "b": 50.0,
                           "v_ref": 12.0, "sep_ref": 2.075, "g_ref": 0.0, "qmin": 100.0, "tol": 0.50, "masa": 1000.0})
    r, paso = S["bot_r"], S["bot_paso"]
    for quien, txt in S["bot_hist"]:
        with st.chat_message("assistant" if quien == "bot" else "user", avatar=BOT if quien == "bot" else OPE):
            st.markdown(txt)

    def atras(col):
        if paso > 1 and col.button("↩ Cambiar mi respuesta anterior", key=f"atras{paso}"):
            bot_atras()

    if paso == 0:
        with st.chat_message("assistant", avatar=BOT):
            st.markdown("¡Hola! 👋 Soy **ReglaBot**. Te ayudo a poner la máquina en el punto donde se pierde menos acero, "
                        "sin bajar la producción y sin salir de medida.\n\nSolo necesito **4 datos**. ¿Empezamos?")
            if st.button("▶ Empezar", type="primary"):
                S["bot_paso"] = 1; st.rerun()

    elif paso == 1:
        q = "**Pregunta 1 de 4.** ¿Qué perfil vas a producir?"
        with st.chat_message("assistant", avatar=BOT):
            st.markdown(q)
            c = st.columns(3)
            for i, fam in enumerate(["Canal C", "Canal U", "Canal Z"]):
                if c[i].button(fam, key=f"fam{i}", type="primary" if fam == "Canal C" else "secondary"):
                    r["familia"] = fam
                    bot_avanzar(q, fam, 2)

    elif paso == 2:
        q = "**Pregunta 2 de 4.** ¿Qué medidas tiene? Míralas en el plano o en la orden de producción."
        with st.chat_message("assistant", avatar=BOT):
            st.markdown(q)
            if r["familia"] != "Canal C":
                st.caption("Ojo: mis números están calibrados con el canal C del caso. Para este perfil la recomendación es referencial "
                           "hasta que Ingeniería haga sus 15 pruebas.")
            c = st.columns(3)
            r["t"] = c[0].number_input("Espesor de la plancha t (mm)", 0.4, 6.0, float(r["t"]), step=0.1, format="%.2f")
            r["h"] = c[1].number_input("Alto del perfil (mm)", 10.0, 400.0, float(r["h"]), step=5.0, format="%.0f")
            r["b"] = c[2].number_input("Ancho del ala (mm)", 5.0, 200.0, float(r["b"]), step=5.0, format="%.0f")
            c = st.columns([1, 2])
            if c[0].button("Siguiente ▶", type="primary"):
                r["sep_ref"] = round(r["t"] + 0.075, 3)
                bot_avanzar(q, f"{r['familia']} de {fmt(r['h'], 0)} × {fmt(r['b'], 0)} mm, espesor {fmt(r['t'], 2)} mm", 3)
            atras(c[1])

    elif paso == 3:
        q = "**Pregunta 3 de 4.** ¿Cómo está ajustada la máquina ahora?"
        with st.chat_message("assistant", avatar=BOT):
            st.markdown(q)
            st.caption(f"Si no sabes, deja estos valores: son el ajuste habitual (12 m/min, separación t + 0,075 = {fmt(r['t'] + 0.075, 3)} mm y guía centrada).")
            c = st.columns(3)
            r["v_ref"] = c[0].number_input("Velocidad (m/min)", 8.0, 16.0, float(r["v_ref"]), step=0.5, format="%.1f")
            r["sep_ref"] = c[1].number_input("Separación entre rodillos (mm)", round(r["t"] + 0.05, 3), round(r["t"] + 0.15, 3),
                                             min(max(float(r["sep_ref"]), round(r["t"] + 0.05, 3)), round(r["t"] + 0.15, 3)), step=0.005, format="%.3f")
            r["g_ref"] = c[2].number_input("Posición de la guía (mm, 0 = centrada)", -1.0, 1.0, float(r["g_ref"]), step=0.1, format="%.1f")
            c = st.columns([1, 2])
            if c[0].button("Siguiente ▶", type="primary"):
                bot_avanzar(q, f"{fmt(r['v_ref'], 1)} m/min, separación {fmt(r['sep_ref'], 3)} mm, guía {fmt(r['g_ref'], 1)} mm", 4)
            atras(c[1])

    elif paso == 4:
        q = "**Pregunta 4 de 4.** ¿Cuánto debes producir como mínimo y cuánta tolerancia tiene el perfil?"
        with st.chat_message("assistant", avatar=BOT):
            st.markdown(q)
            st.caption("Si no sabes, deja estos valores: son los del caso (100 kg/h y ±0,50 mm).")
            c = st.columns(3)
            r["qmin"] = c[0].number_input("Producción mínima (kg/h)", 50.0, 140.0, float(r["qmin"]), step=5.0, format="%.0f")
            r["tol"] = c[1].number_input("Tolerancia (± mm)", 0.1, 2.0, float(r["tol"]), step=0.05, format="%.2f")
            r["masa"] = c[2].number_input("Peso del lote (kg)", 50.0, 50000.0, float(r["masa"]), step=50.0, format="%.0f")
            c = st.columns([1, 2])
            if c[0].button("🔍 Calcular", type="primary"):
                S["bot_res"] = bot_calcular(r)
                log(f"ReglaBot calculó el ajuste para {r['familia']} t = {r['t']:.2f} mm")
                bot_avanzar(q, f"Mínimo {fmt(r['qmin'], 0)} kg/h, tolerancia ±{fmt(r['tol'], 2)} mm, lote de {fmt(r['masa'], 0)} kg", 5)
            atras(c[1])

    elif paso == 5:
        res = S.get("bot_res") or bot_calcular(r)
        with st.chat_message("assistant", avatar=BOT):
            if not res["factible"]:
                st.markdown("😕 Con esa producción mínima y esa tolerancia **no hay un ajuste posible**. Baja un poco la producción mínima "
                            "o revisa la tolerancia con Calidad.")
                c = st.columns([1, 2]); atras(c[1])
            elif not res["emitir"]:
                st.markdown(f"👍 **Mejor no cambies nada.** Tu ajuste actual ya está casi en el mejor punto posible: cambiarlo "
                            f"{'solo bajaría la merma ' + fmt(res['mejora'], 2) + ' puntos' if res['mejora'] >= 0 else 'subiría la merma ' + fmt(-res['mejora'], 2) + ' puntos'}, "
                            f"y no vale la pena por menos de 0,20 puntos.\n\nMantén **{fmt(r['v_ref'], 1)} m/min**, separación **{fmt(r['sep_ref'], 3)} mm** "
                            f"y guía **{fmt(r['g_ref'], 1)} mm**.")
                c = st.columns([1, 2])
                if c[0].button("🔄 Empezar de nuevo"):
                    bot_reiniciar()
                atras(c[1])
            else:
                con = res["con"]
                st.markdown("¡Listo! ✅ **Pon la máquina así:**")
                tarjetas = [("1 · Velocidad", fmt(res["vel"], 1, " m/min"), "en el panel de la perfiladora"),
                            ("2 · Separación de rodillos", fmt(res["sep"], 3, " mm"), f"espesor {fmt(r['t'], 2)} + {fmt(res['hol'], 3)} mm"),
                            ("3 · Guía de entrada", fmt(res["gui"], 1, " mm"), "centrada" if abs(res["gui"]) < 0.05 else "respecto al centro")]
                st.markdown('<div class="cfg">' + "".join(f'<div class="cfg-c"><div class="cfg-l">{a}</div><div class="cfg-v">{v}</div><div class="cfg-s">{s_}</div></div>'
                                                          for a, v, s_ in tarjetas) + "</div>", unsafe_allow_html=True)
                ahorro = r["masa"] * res["mejora"] / 100
                if res["mejora"] >= 0:
                    efecto = (f"Con esto pierdes **{fmt(con['merma'], 2, ' %')}** de acero en vez de **{fmt(res['m_ref'], 2, ' %')}**. "
                              f"En tu lote de {fmt(r['masa'], 0, ' kg')} son **{fmt(ahorro, 1, ' kg')} menos de chatarra**")
                else:
                    efecto = (f"⚠️ Tu ajuste actual no llega a {fmt(r['qmin'], 0, ' kg/h')}, así que hay que cambiarlo. Ojo: producir más cuesta acero, "
                              f"la merma sube de **{fmt(res['m_ref'], 2, ' %')}** a **{fmt(con['merma'], 2, ' %')}** "
                              f"(**{fmt(-ahorro, 1, ' kg')} más de chatarra** en tu lote de {fmt(r['masa'], 0, ' kg')})")
                st.markdown(efecto + ", "
                            f"produciendo **{fmt(con['productividad'], 0, ' kg/h')}** y con el perfil dentro de medida "
                            f"(desviación {fmt(con['desviacion'], 2, ' mm')}; límite ±{fmt(r['tol'], 2, ' mm')}).")
                with st.expander("🤔 ¿Por qué este ajuste y no otro?"):
                    sin = res["sin"]
                    texto = ("Busqué la combinación de velocidad, separación y guía que pierde menos acero, pero cumpliendo dos reglas: "
                             f"producir al menos {fmt(r['qmin'], 0, ' kg/h')} y no salir de ±{fmt(r['tol'], 2, ' mm')}.")
                    if sin.get("factible") and sin["productividad"] < r["qmin"] - 1e-6:
                        texto += (f"\n\nSi fuera más lento ({fmt(core.codificado_a_fisico(sin['x'][0], core.FACTORES_DOC[0]), 1, ' m/min')}) perderías aún menos "
                                  f"({fmt(sin['merma'], 2, ' %')}), pero solo producirías {fmt(sin['productividad'], 0, ' kg/h')}: no alcanza el mínimo. "
                                  "Por eso me quedo con este ajuste.")
                    texto += "\n\nLos números salen del modelo de la tesis (sección 3.6.1)."
                    st.markdown(texto)
                ficha = bot_ficha(r, res)
                c = st.columns(3)
                if c[0].button("▶ Guíame en la máquina", type="primary"):
                    S["ficha"] = ficha
                    S["bot_hist"] += [("bot", f"Ajuste recomendado: **{ficha['resumen']}**. Merma prevista {fmt(con['merma'], 2, ' %')}."),
                                      ("ope", "Guíame en la máquina")]
                    S["bot_paso"] = 6; st.rerun()
                c[1].download_button("📄 Descargar ficha PDF", ficha_pdf(ficha), f"ficha_reglaje_{r['lote']}.pdf", mime="application/pdf")
                if c[2].button("🔄 Empezar de nuevo"):
                    bot_reiniciar()

    elif 6 <= paso <= 8:
        res = S["bot_res"]
        guia_txt = "centrada (0,0 mm)" if abs(res["gui"]) < 0.05 else f"en {fmt(res['gui'], 1, ' mm')} respecto al centro"
        instrucciones = {
            6: ("**Paso 1 de 4.** Pon la **velocidad en "
                f"{fmt(res['vel'], 1, ' m/min')}** en el panel de la perfiladora.", "Ya puse la velocidad ✅"),
            7: (f"**Paso 2 de 4.** Ajusta la **separación entre rodillos a {fmt(res['sep'], 3, ' mm')}**. "
                "Compruébala con galgas en cada estación antes de arrancar.", "Ya ajusté los rodillos ✅"),
            8: (f"**Paso 3 de 4.** Deja la **guía de entrada {guia_txt}**.", "Ya ajusté la guía ✅"),
        }
        q, ok = instrucciones[paso]
        with st.chat_message("assistant", avatar=BOT):
            st.markdown(q)
            c = st.columns([1, 2])
            if c[0].button(ok, type="primary"):
                bot_avanzar(q, ok, paso + 1)

    elif paso == 9:
        q = (f"**Paso 4 de 4.** Produce un **tramo de prueba** y mide la cota crítica del perfil. "
             f"¿La medida está dentro de **±{fmt(r['tol'], 2, ' mm')}** del plano?")
        with st.chat_message("assistant", avatar=BOT):
            st.markdown(q)
            c = st.columns([1, 1, 2])
            if c[0].button("Sí, está bien ✅", type="primary"):
                log("ReglaBot: tramo de prueba dentro de tolerancia"); bot_avanzar(q, "Sí, está dentro de medida", 10)
            if c[1].button("No, salió fuera ❌"):
                log("ReglaBot: tramo de prueba fuera de tolerancia"); bot_avanzar(q, "No, salió fuera de medida", 11)

    elif paso == 10:
        res = S["bot_res"]
        with st.chat_message("assistant", avatar=BOT):
            st.markdown(f"🎉 **¡Excelente!** Ya puedes producir el lote.\n\n"
                        f"Al terminar, **pesa la chatarra** y compárala con lo previsto: unos {fmt(r['masa'] * res['con']['merma'] / 100, 1, ' kg')} "
                        f"({fmt(res['con']['merma'], 2, ' %')}).\n\n"
                        "Para que este ajuste se vuelva el estándar de la planta, Ingeniería lo compara en 5 lotes contra 5 del ajuste anterior "
                        "y la Jefatura lo aprueba (modo completo → Validación y autorización).")
            if st.button("🔄 Calcular otro perfil", type="primary"):
                bot_reiniciar()

    elif paso == 11:
        res = S["bot_res"]
        with st.chat_message("assistant", avatar=BOT):
            st.markdown("🛑 **Detén la corrida** y revisa esto, en este orden:\n\n"
                        f"1. Mide otra vez la separación entre rodillos con galgas: debe ser **{fmt(res['sep'], 3, ' mm')}** en todas las estaciones.\n"
                        f"2. Confirma que la guía esté en **{fmt(res['gui'], 1, ' mm')}** y bien ajustada.\n"
                        f"3. Verifica que el espesor real de la bobina sea **{fmt(r['t'], 2, ' mm')}** (mídelo con micrómetro).\n\n"
                        "Si después de corregir sigue fuera de medida, **avisa a Ingeniería de Procesos**: el modelo se tiene que recalibrar con pruebas de esta máquina.")
            c = st.columns([1, 1, 2])
            if c[0].button("Corregí y ya está bien ✅", type="primary"):
                log("ReglaBot: corregido tras revisión"); bot_avanzar("¿Pudiste corregirlo?", "Sí, corregí y ya está dentro de medida", 10)
            if c[1].button("🔄 Empezar de nuevo"):
                bot_reiniciar()

    st.markdown('<div class="pie">Cardenas, J. y Guerra, N. · Universidad Peruana de Ciencias Aplicadas · 2026</div>', unsafe_allow_html=True)


st.sidebar.title("⚙️ Apoyo al reglaje")
MODOS = ["🤖 Asistente sencillo", "🧰 Modo completo"]
modo = st.sidebar.radio("¿Cómo quieres usarla?", MODOS, key="modo",
                        help="El asistente sencillo te guía paso a paso. El modo completo tiene todos los módulos de la tesis.")
if modo == MODOS[0]:
    st.sidebar.caption("Responde las preguntas de ReglaBot y te dirá qué poner en la máquina.")
    st.sidebar.divider()
    if st.sidebar.button("🔄 Empezar de nuevo", key="reinicio_lateral"):
        bot_reiniciar()
    st.sidebar.caption("Sistema de apoyo a la decisión: no envía órdenes a la perfiladora.")
    pantalla_bot()
    st.stop()

st.sidebar.caption("Modelo IoT–RSM de optimización restringida · Perfilado en frío")
ROLES = {
    "Ingeniería de Procesos": ["Guía de uso", "Modelamiento y optimización", "Entrenar el modelo (paso a paso)", "Panel de indicadores", "Registro y adquisición", "Balance de masa", "Repositorio experimental", "Validación y autorización", "Bitácora"],
    "Jefatura de Producción": ["Guía de uso", "Panel de indicadores", "Modelamiento y optimización", "Validación y autorización", "Bitácora"],
    "Producción": ["Guía de uso", "Registro y adquisición", "Validación y autorización", "Panel de indicadores"],
    "Calidad": ["Guía de uso", "Balance de masa", "Validación y autorización", "Panel de indicadores"],
    "Almacén": ["Guía de uso", "Balance de masa", "Registro y adquisición", "Panel de indicadores"],
    "Operario": ["Guía de uso", "Panel de indicadores"],
}
S["rol"] = st.sidebar.selectbox("Perfil de usuario", list(ROLES))
if S.get("ir_a") in ROLES[S["rol"]]:
    S["pagina"] = S.pop("ir_a")
elif S.get("pagina") not in ROLES[S["rol"]]:
    S["pagina"] = ROLES[S["rol"]][0]
pagina = st.sidebar.radio("Módulo", ROLES[S["rol"]], key="pagina")
if pagina != "Guía de uso":
    st.sidebar.caption("¿Primera vez? Abre **Guía de uso**: explica todo paso a paso.")

st.sidebar.divider()
st.sidebar.subheader("Datos de lotes")
fuente = st.sidebar.radio("Fuente", ["Datos de demostración", "Subir mi base (Excel o CSV)"], key="fuente")
if fuente == "Subir mi base (Excel o CSV)":
    archivo = st.sidebar.file_uploader("Base de lotes", type=["xlsx", "xls", "csv"])
    if archivo is not None:
        bruto, mapa = core.normalizar_columnas(leer_archivo(archivo))
        S["lotes"], S["mapa"], S["demo"] = bruto, mapa, False
else:
    S["lotes"], S["mapa"], S["demo"] = cargar_csv(str(BASE / "datos" / "lotes_demo.csv")), {}, True

plantilla = pd.DataFrame(columns=core.REQUERIDAS + core.OPCIONALES)
st.sidebar.download_button("Descargar plantilla de lotes (Excel)", descarga_excel({"lotes": plantilla}), "plantilla_lotes.xlsx")

if S.get("demo"):
    st.warning("Estás usando **datos de demostración sintéticos** (los totales por familia coinciden con el caso, pero la "
               "distribución por lote y por mes es simulada). Para resultados reales, sube la base de lotes de la empresa.")

lotes = S.get("lotes")
alertas = core.validar_lotes(lotes) if lotes is not None else ["No hay datos cargados."]
d = None
if lotes is not None and not any(a.startswith("Faltan columnas") for a in alertas):
    d = core.balance_masa(lotes, S["supuestos"])


def requiere_datos():
    if d is None:
        st.error("Carga una base de lotes válida para usar este módulo. " + " ".join(alertas))
        st.stop()


# ------------------------------------------------------------------ capacitación
def ir(destino: str):
    S["ir_a"] = destino
    st.rerun()


def pasos_html(etapas: list[str], actual: int) -> str:
    return '<div class="pasos">' + "".join(
        f'<span class="{"ok" if i < actual else ("act" if i == actual else "")}">{"✓ " if i < actual else ""}{i}. {e}</span>'
        for i, e in enumerate(etapas, 1)) + "</div>"


if pagina == "Guía de uso":
    hero("Guía de uso", "Todo lo necesario para usar la aplicación sin saber estadística: qué hace, qué te toca según tu perfil y cómo se entrena el modelo.", "Capacitación")
    st.markdown("### ¿Qué hace esta aplicación?")
    st.markdown(guia.QUE_HACE)
    st.markdown('<div class="ciclo">' + "".join(f"<div><b>{n_}</b><h4>{t_}</h4><p>{d_}</p></div>" for n_, t_, d_ in guia.CICLO) + "</div>",
                unsafe_allow_html=True)
    disponibles = ROLES[S["rol"]]
    c = st.columns(3)
    if "Modelamiento y optimización" in disponibles and c[0].button("🧮 Calcular un ajuste ahora", type="primary"):
        ir("Modelamiento y optimización")
    if "Entrenar el modelo (paso a paso)" in disponibles and c[1].button("🎓 Entrenar el modelo paso a paso"):
        ir("Entrenar el modelo (paso a paso)")
    c[2].download_button("📘 Descargar manual de usuario (PDF)", manual_bytes(), "Manual_de_usuario_reglaje.pdf",
                         mime="application/pdf")

    st.markdown(f"### Lo que haces tú como **{S['rol']}**")
    st.markdown("\n".join(f"{i}. {p}" for i, p in enumerate(guia.PASOS_ROL[S["rol"]], 1)))
    st.caption("Cambia de perfil en la barra lateral para ver los pasos de los demás.")

    tabs = st.tabs(["Práctica guiada", "Cómo se entrena el modelo", "Glosario", "Preguntas frecuentes", "Comprueba lo aprendido"])
    with tabs[0]:
        st.markdown("Haz estos ejercicios con el perfil **Ingeniería de Procesos** y los **datos de demostración**. No cambian nada real.")
        ejercicios = [
            ("Ejercicio 1 · Reproduce el resultado de la tesis",
             "Abre «Modelamiento y optimización», deja el «Modelo del documento» y los valores que aparecen por defecto (canal C 100 × 50 × 2,0 mm, reglaje actual 12 m/min, 2,075 mm y guía 0).",
             "Debe recomendar 12,0 m/min, 2,125 mm y guía 0,0 mm. La merma baja de 4,05 % a 3,65 % (0,40 pp) y en 1000 kg se descartan 4 kg menos."),
            ("Ejercicio 2 · Cambia el espesor",
             "Cambia el espesor t a 3,00 mm y la separación actual a 3,075 mm.",
             "La velocidad y la guía no cambian; la separación pasa a 3,125 mm porque siempre es t + 0,125 mm."),
            ("Ejercicio 3 · Pide más producción",
             "Vuelve a t = 2,00 mm y sube la productividad mínima a 110 kg/h.",
             "El ajuste actual (12 m/min) solo da 100 kg/h, así que hay que cambiarlo: la aplicación sube la velocidad a 14 m/min y la merma pasa de 4,05 % a 4,10 %. Producir más cuesta acero."),
            ("Ejercicio 4 · Emite y valida una ficha",
             "Con los valores del ejercicio 1, presiona «Enviar a validación (C6)» y luego abre «Validación y autorización».",
             "Anota 5 lotes de referencia y 5 de propuesta y presiona «Evaluar criterios». Si todo cumple, cambia al perfil Jefatura de Producción para liberar."),
        ]
        for tit, hacer, esperar in ejercicios:
            with st.expander(tit):
                st.markdown(f"**Qué hacer:** {hacer}\n\n**Qué deberías ver:** {esperar}")
    with tabs[1]:
        st.markdown("«Entrenar» es enseñarle a la aplicación cómo responde **tu** máquina. Se hace una vez por perfil y se repite si cambian los rodillos, "
                    "el proveedor de bobina o si la validación falla.")
        for i, (t_, d_) in enumerate(guia.PASOS_ENTRENAR, 1):
            st.markdown(f"**{i}. {t_}.** {d_}")
        st.markdown("**Cómo medir cada resultado**")
        st.markdown("\n".join(f"- **{t_}:** {d_}" for t_, d_ in guia.COMO_MEDIR))
    with tabs[2]:
        busca = st.text_input("Buscar una palabra", "", placeholder="por ejemplo: holgura")
        for t_, d_ in guia.GLOSARIO:
            if not busca or busca.lower() in (t_ + d_).lower():
                st.markdown(f"**{t_}.** {d_}")
    with tabs[3]:
        for p_, r_ in guia.FAQ:
            with st.expander(p_):
                st.markdown(r_)
    with tabs[4]:
        preguntas = [
            ("¿Qué valores de la máquina entrega la aplicación?",
             ["Velocidad, separación entre rodillos y posición de la guía", "Temperatura, presión y velocidad", "Solo la velocidad"], 0,
             "Son los tres factores del modelo (X1, X2 y X3)."),
            ("¿Por qué no recomienda siempre la merma más baja posible?",
             ["Porque es un error de la aplicación", "Porque esa opción baja la productividad por debajo del mínimo", "Porque la tesis no lo permite"], 1,
             "El mínimo sin restricciones baja a 3,50 %, pero solo produce 90 kg/h."),
            ("Si el semáforo del entrenamiento sale en rojo, ¿qué haces?",
             ["Uso el modelo igual", "Reviso las mediciones, repito las pruebas dudosas y vuelvo a entrenar", "Borro la aplicación"], 1,
             "Rojo significa que el modelo todavía no es confiable."),
            ("¿Quién libera un ajuste como estándar?",
             ["El operario", "Almacén", "La Jefatura de Producción, con conformidad de Calidad"], 2,
             "La liberación exige que la validación con 5 + 5 lotes cumpla."),
        ]
        aciertos = 0
        for i, (p_, ops, ok, why) in enumerate(preguntas):
            r_ = st.radio(f"{i + 1}. {p_}", ops, index=None, key=f"quiz{i}")
            if r_ is not None:
                if ops.index(r_) == ok:
                    aciertos += 1; st.success("Correcto. " + why)
                else:
                    st.error("No es correcto. " + why)
        st.progress(aciertos / len(preguntas), text=f"Respuestas correctas: {aciertos} de {len(preguntas)}")

elif pagina == "Entrenar el modelo (paso a paso)":
    hero("Entrenar el modelo (paso a paso)", "Enseña a la aplicación cómo responde tu máquina con 15 pruebas controladas. No necesitas saber estadística: sigue los cinco pasos.", "C3 · C4 · Asistente")
    ETAPAS = ["Perfil de prueba", "Hoja de pruebas", "Resultados", "Entrenar y revisar", "Usar el modelo"]
    S.setdefault("paso_ent", 1)
    S.setdefault("ent_perfil", {"familia": "Canal C", "t": 2.0, "grado": "A36"})
    paso = S["paso_ent"]
    st.markdown(pasos_html(ETAPAS, paso), unsafe_allow_html=True)
    P = S["ent_perfil"]

    def navegar(puede_seguir=True, texto_sig="Siguiente →"):
        c = st.columns([1, 1, 4])
        if paso > 1 and c[0].button("← Anterior", key=f"ant{paso}"):
            S["paso_ent"] = paso - 1; st.rerun()
        if paso < len(ETAPAS) and c[1].button(texto_sig, type="primary", disabled=not puede_seguir, key=f"sig{paso}"):
            S["paso_ent"] = paso + 1; st.rerun()

    if paso == 1:
        st.subheader("Paso 1. ¿Qué perfil vas a probar?")
        st.markdown("El modelo aprende para **un perfil a la vez** (misma familia, espesor y grado). Elige el perfil que más merma genera; en el caso de la tesis es el canal C.")
        c = st.columns(3)
        P["familia"] = c[0].selectbox("Familia", ["Canal C", "Canal U", "Canal Z"], index=["Canal C", "Canal U", "Canal Z"].index(P["familia"]))
        P["t"] = c[1].number_input("Espesor t (mm)", 0.4, 6.0, float(P["t"]), step=0.1, format="%.2f", help="Todas las pruebas se hacen con este espesor.")
        P["grado"] = c[2].text_input("Grado del acero", P["grado"])
        st.markdown("**Niveles de prueba.** Cada ajuste se prueba en tres niveles: bajo, medio y alto. Vienen de la tesis (sección 3.4).")
        st.dataframe(pd.DataFrame([{"Ajuste": f["nombre"], "Bajo": (f"t + {fmt(f['bajo'], 2)}" if "sobre t" in f["unidad"] else fmt(f["bajo"], 1)),
                                    "Medio": (f"t + {fmt(f['centro'], 2)}" if "sobre t" in f["unidad"] else fmt(f["centro"], 1)),
                                    "Alto": (f"t + {fmt(f['alto'], 2)}" if "sobre t" in f["unidad"] else fmt(f["alto"], 1)),
                                    "Unidad": f["unidad"]} for f in S["factores"]]), hide_index=True)
        with st.expander("Cambiar los niveles (solo Ingeniería de Procesos, con autorización de Jefatura)"):
            nuevos = []
            for i, f in enumerate(S["factores"]):
                c = st.columns(3)
                c[0].markdown(f"**{f['nombre']}** ({f['unidad']})")
                bajo = c[1].number_input("Bajo", value=float(f["bajo"]), key=f"eb{i}", format="%.3f")
                alto = c[2].number_input("Alto", value=float(f["alto"]), key=f"ea{i}", format="%.3f")
                nuevos.append({**f, "bajo": bajo, "alto": alto, "centro": (bajo + alto) / 2})
            S["factores"] = nuevos
        st.info("**Qué necesitas:** unas 2 a 3 horas de máquina, bobina suficiente para 15 tramos del mismo lote, balanza para pesar chatarra y pérdida, "
                "calibrador o escáner para medir la cota crítica y galgas para fijar la separación entre rodillos.")
        navegar()

    elif paso == 2:
        st.subheader("Paso 2. Descarga la hoja de 15 pruebas")
        hoja = core.hoja_pruebas(S["factores"], P["t"])
        st.markdown(f"Perfil: **{P['familia']} · t = {fmt(P['t'], 2, ' mm')} · {P['grado']}**. Corre las pruebas **en el orden de la columna «Prueba N°»** "
                    "(el orden aleatorio evita que el desgaste o la temperatura engañen al modelo).")
        st.dataframe(hoja.drop(columns=list(core.RESP_HOJA)), hide_index=True)
        st.markdown("**En cada prueba:** ajusta la máquina como dice la fila, produce un tramo y anota estos tres resultados en la hoja:")
        st.markdown("\n".join(f"- **{t_}:** {d_}" for t_, d_ in guia.COMO_MEDIR))
        instr = pd.DataFrame({"Instrucciones": [
            f"Perfil de prueba: {P['familia']}, espesor {fmt(P['t'], 2)} mm, grado {P['grado']}.",
            "1. Corre las pruebas en el orden de la columna «Prueba N°».",
            "2. Ajusta velocidad, separación entre rodillos (con galgas) y guía como indica cada fila.",
            "3. Produce un tramo por prueba y anota merma (%), productividad (kg/h) y desviación (mm).",
            "4. No cambies los títulos de las columnas ni el orden de las filas.",
            "5. Sube la hoja llena en el paso 3 del asistente."] + [f"{t_}: {d_}" for t_, d_ in guia.COMO_MEDIR]})
        st.download_button("⬇️ Descargar hoja de pruebas (Excel)", descarga_excel({"Pruebas": hoja, "Instrucciones": instr}),
                           f"hoja_15_pruebas_{P['familia'].replace(' ', '_')}_{P['t']:.2f}mm.xlsx", type="primary")
        navegar()

    elif paso == 3:
        st.subheader("Paso 3. Sube los resultados")
        firma = (round(float(P["t"]), 3), str(S["factores"]))
        if S.get("ent_firma") != firma:
            S["ent_firma"], S["ent_hoja"], S["ent_modelos"], S["ent_ejemplo"] = firma, None, None, False
        st.markdown("Sube la hoja llena. Si solo quieres practicar, usa los resultados de ejemplo (simulados con el modelo de la tesis).")
        c = st.columns([3, 2])
        sub = c[0].file_uploader("Hoja de pruebas llena (Excel o CSV)", type=["xlsx", "xls", "csv"])
        if sub is not None:
            S["ent_hoja"] = leer_archivo(sub); S["ent_ejemplo"] = False
        if c[1].button("Usar resultados de ejemplo"):
            h_ = core.hoja_pruebas(S["factores"], P["t"])
            demo = cargar_csv(str(BASE / "datos" / "doe_demo.csv")).set_index("orden")
            for col, r in core.RESP_HOJA.items():
                h_[col] = demo.loc[h_["Prueba N°"], r].to_numpy()
            S["ent_hoja"], S["ent_ejemplo"] = h_, True
        if S.get("ent_hoja") is None:
            S["ent_hoja"] = core.hoja_pruebas(S["factores"], P["t"])
        st.caption("También puedes escribir o corregir los resultados directamente en la tabla.")
        editada = st.data_editor(S["ent_hoja"], key="editor_ent", hide_index=True)
        datos_ent, alertas_ent = core.leer_hoja_pruebas(editada, S["factores"], P["t"])
        completas = int(datos_ent[["merma_pct", "productividad_kg_h", "desviacion_mm"]].notna().all(axis=1).sum()) if len(datos_ent) else 0
        st.progress(min(completas / 15, 1.0), text=f"Pruebas con resultados completos: {completas} de 15")
        for a in alertas_ent:
            st.warning(a)
        if not alertas_ent and completas:
            st.success("La hoja está completa y los valores son razonables.")
        S["ent_datos"] = datos_ent
        navegar(puede_seguir=completas >= 11)
        if completas < 11:
            st.caption("Se necesitan al menos 11 pruebas completas para continuar (lo ideal son las 15).")

    elif paso == 4:
        st.subheader("Paso 4. Entrena y revisa el semáforo")
        datos_ent = S.get("ent_datos")
        ok_datos = datos_ent is not None and len(datos_ent.dropna(subset=["merma_pct", "productividad_kg_h", "desviacion_mm"])) >= 11
        if not ok_datos:
            st.error("Faltan resultados. Vuelve al paso 3."); navegar(False); st.stop()
        if st.button("🎓 Entrenar el modelo", type="primary"):
            dd = datos_ent.dropna(subset=["x1", "x2", "x3", "merma_pct", "productividad_kg_h", "desviacion_mm"])
            Xd = dd[["x1", "x2", "x3"]].to_numpy(float)
            S["ent_modelos"] = {r: core.ModeloRSM(eliminar=True).fit(Xd, dd[r].to_numpy(float)) for r in ["merma_pct", "productividad_kg_h", "desviacion_mm"]}
            S["ent_entrenado_con"] = datos_ent.copy()
            log(f"Entrenó el modelo con {len(dd)} pruebas ({P['familia']}, t = {P['t']:.2f} mm)")
        mods = S.get("ent_modelos")
        if mods and not datos_ent.equals(S.get("ent_entrenado_con")):
            S["ent_modelos"] = mods = None
            st.warning("Los resultados cambiaron desde el último entrenamiento: vuelve a entrenar.")
        if mods:
            crit = guia.evaluar_modelo(mods["merma_pct"].metricas)
            nivel, titulo_v, texto_v = guia.veredicto(crit)
            st.markdown(f'<div class="veredicto {nivel}"><b>{titulo_v}</b>{texto_v}</div>', unsafe_allow_html=True)
            st.markdown('<div class="sem">' + "".join(f'<div class="{c_["nivel"]}"><h5>{c_["criterio"]}</h5><div class="v">{c_["valor"]}</div><p>{c_["texto"]}</p></div>'
                                                      for c_ in crit) + "</div>", unsafe_allow_html=True)
            col1, col2 = st.columns(2)
            with col1:
                mo = mods["merma_pct"]
                fig, ax = plt.subplots(figsize=(4.6, 3.6))
                lim = [min(mo.y.min(), mo.yhat.min()) - 0.1, max(mo.y.max(), mo.yhat.max()) + 0.1]
                ax.plot(lim, lim, ls="--", color=GRIS, lw=1); ax.scatter(mo.y, mo.yhat, color=AZUL, s=28, zorder=3)
                ax.set_xlabel("Merma medida (%)"); ax.set_ylabel("Merma que predice el modelo (%)"); ax.set_xlim(lim); ax.set_ylim(lim)
                st.pyplot(fig)
                st.caption("Cada punto es una prueba. Mientras más pegados a la línea, mejor aprendió el modelo.")
            with col2:
                st.markdown("**Las otras dos respuestas**")
                for r, nom in [("productividad_kg_h", "Productividad"), ("desviacion_mm", "Desviación dimensional")]:
                    m_ = mods[r].metricas
                    bien = m_["R2_ajustado"] >= 0.80
                    (st.success if bien else st.warning)(f"{nom}: el modelo explica el {100 * max(m_['R2_ajustado'], 0):.0f} % de sus variaciones.")
                with st.expander("Ver ecuaciones y estadística (para Ingeniería)"):
                    for r, sim in [("merma_pct", "m"), ("productividad_kg_h", "q"), ("desviacion_mm", "d")]:
                        st.code(mods[r].ecuacion(sim))
                    met = pd.DataFrame({r: mo_.metricas for r, mo_ in mods.items()}).T
                    st.dataframe(met[["n", "términos", "R2", "R2_ajustado", "R2_predicho", "RMSE", "falta_ajuste_p"]].round(4))
            navegar(puede_seguir=nivel != "rojo")
        else:
            st.info("Presiona «Entrenar el modelo». Tarda menos de un segundo.")
            navegar(False)

    elif paso == 5:
        st.subheader("Paso 5. Usa el modelo entrenado")
        mods = S.get("ent_modelos")
        if not mods:
            st.error("Primero entrena el modelo en el paso 4."); navegar(False); st.stop()
        st.markdown(f"El modelo de **{P['familia']} · t = {fmt(P['t'], 2, ' mm')} · {P['grado']}** está listo. Al presionar el botón:")
        st.markdown("1. Las pruebas pasan al repositorio experimental.\n2. Se abre «Modelamiento y optimización» con el **modelo ajustado** seleccionado.\n"
                    "3. Ingresas las medidas del perfil y obtienes el ajuste, ahora con intervalo de predicción al 95 %.\n"
                    "4. Antes de volverlo estándar, se valida con 5 + 5 lotes en «Validación y autorización».")
        if S.get("ent_ejemplo"):
            st.warning("Estás usando resultados de ejemplo: sirven para practicar, no para decidir en planta.")
        if st.button("✅ Usar este modelo para recomendar", type="primary"):
            dd = S["ent_datos"].copy()
            if "corrida" not in dd:
                dd["corrida"] = np.arange(1, len(dd) + 1)
            for i, f in enumerate(S["factores"]):
                dd[f"{f['nombre']} ({f['unidad']})"] = [core.codificado_a_fisico(v, f) for v in dd[f"x{i + 1}"]]
            dd["tipo"] = np.where((dd[["x1", "x2", "x3"]].abs() < 1e-6).all(axis=1), "Centro", "Borde")
            S["doe"] = dd.sort_values("corrida").reset_index(drop=True)
            S["fuente_doe_demo"] = bool(S.get("ent_ejemplo"))
            S["modelo_preferido"] = "ajustado"
            S["entrenado_info"] = f"{P['familia']}, t = {fmt(P['t'], 2, ' mm')}, {P['grado']}, {len(dd)} pruebas" + (" (ejemplo)" if S.get("ent_ejemplo") else "")
            log("Activó el modelo entrenado para las recomendaciones")
            ir("Modelamiento y optimización")
        navegar()

# ------------------------------------------------------------------ módulos
elif pagina == "Panel de indicadores":
    hero("Panel de indicadores", "Merma, aprovechamiento y costo del acero frente a las metas del modelo, por familia de perfil y por mes.", "C7 · Indicadores")
    requiere_datos()
    k = core.indicadores(d)
    eco = core.evaluacion_economica(d, S["precios"]["chatarra"], S["precios"]["reproceso"])
    c = st.columns(4)
    c[0].metric("Merma definitiva", fmt(k["merma_def_pct"], 2, " %"), f"meta ≤ {fmt(core.METAS['merma_definitiva'], 2, ' %')}", delta_color="off")
    c[1].metric("Brecha de aprovechamiento", fmt(k["brecha_pct"], 2, " %"), f"meta ≤ {fmt(core.METAS['brecha'], 2, ' %')}", delta_color="off")
    c[2].metric("Rendimiento", fmt(k["rendimiento_pct"], 2, " %"), f"meta ≥ {fmt(core.METAS['rendimiento'], 2, ' %')}", delta_color="off")
    c[3].metric("Costo neto de descarte y reproceso", "S/ " + fmt(eco["costo_neto"]), "meta: –15 %", delta_color="off")
    c = st.columns(4)
    c[0].metric("Lotes", f"{k['lotes']}")
    c[1].metric("Acero ingresado", fmt(k["kg_ingresado"], 0, " kg"))
    c[2].metric("Lotes conciliados (|residuo| ≤ 1 %)", fmt(k["conciliados_pct"], 1, " %"))
    c[3].metric("Lotes con pesaje real por destino", fmt(k["medidos_pct"], 1, " %"), "meta ≥ 95 %", delta_color="off")
    if "productividad_kg_h" in k or "conformidad_pct" in k:
        c = st.columns(4)
        if "productividad_kg_h" in k: c[0].metric("Productividad", fmt(k["productividad_kg_h"], 1, " kg/h"))
        if "conformidad_pct" in k: c[1].metric("Conformidad dimensional", fmt(k["conformidad_pct"], 1, " %"))

    col1, col2 = st.columns(2)
    fam = core.por_familia(d)
    with col1:
        st.subheader("Brecha por familia de perfil")
        fig, ax = plt.subplots(figsize=(5, 3))
        bars = ax.bar(fam["familia"], fam["brecha_pct"], color=[ROJO if v == fam["brecha_pct"].max() else AZUL for v in fam["brecha_pct"]], width=0.55)
        ax.axhline(core.METAS["brecha"], ls="--", color="#333", lw=1); ax.text(-0.4, core.METAS["brecha"] + 0.05, "meta 6,00 %", fontsize=8)
        for b, v in zip(bars, fam["brecha_pct"]):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.05, fmt(v, 2, " %"), ha="center", fontsize=8)
        ax.set_ylabel("% del acero ingresado"); ax.set_ylim(0, max(fam["brecha_pct"].max(), 6) * 1.2)
        st.pyplot(fig)
    with col2:
        st.subheader("Evolución mensual")
        mes = core.por_mes(d)
        if len(mes):
            fig, ax = plt.subplots(figsize=(5, 3))
            ax.plot(mes["mes"], mes["brecha_pct"], marker="o", color=AZUL, label="Brecha")
            ax.plot(mes["mes"], mes["merma_def_pct"], marker="s", color=ROJO, label="Merma definitiva")
            ax.axhline(core.METAS["brecha"], ls="--", color=AZUL, lw=0.8); ax.axhline(core.METAS["merma_definitiva"], ls="--", color=ROJO, lw=0.8)
            ax.set_ylabel("% del acero ingresado"); ax.legend(fontsize=8, frameon=False); fig.autofmt_xdate()
            st.pyplot(fig)
        else:
            st.info("La columna de fecha no tiene valores válidos.")
    st.subheader("Resumen por familia y por mes")
    t1, t2 = st.tabs(["Por familia", "Por mes"])
    t1.dataframe(fam.round(2), hide_index=True)
    t2.dataframe(core.por_mes(d).assign(mes=lambda x: x["mes"].dt.strftime("%Y-%m")).round(2), hide_index=True)
    st.subheader("Ficha de reglaje vigente")
    fv = S.get("ficha")
    if not fv:
        st.info("Aún no hay una ficha de reglaje emitida.")
    else:
        st.markdown(f"**{fv['perfil']}** · Lote {fv['lote']} · Estado: **{fv['estado']}**")
        st.markdown(f"{fv['resumen']} · Merma prevista {fmt(fv['merma'], 2, ' %')}")
        if not fv["estado"].startswith("Liberada"):
            st.warning("La ficha aún no está liberada: aplica el reglaje solo en corridas de validación autorizadas.")
        st.download_button("Descargar ficha PDF", ficha_pdf(fv), "ficha_reglaje.pdf", mime="application/pdf")

elif pagina == "Registro y adquisición":
    hero("Registro y adquisición de datos", "Carga la base de lotes o registra cada lote con sus masas por destino, horas efectivas y reglaje aplicado.", "C1 · Captura y trazabilidad")
    st.markdown("Carga la base desde la barra lateral o registra lotes manualmente. Las columnas obligatorias son "
                "`fecha`, `lote`, `familia`, `kg_ingresado` y `kg_conforme`; las demás (destinos, horas, reglaje, espesor) son opcionales.")
    if S.get("mapa"):
        st.caption("Columnas reconocidas: " + ", ".join(f"{a} → {b}" for a, b in S["mapa"].items()))
    for a in alertas:
        st.warning(a)
    if lotes is not None:
        st.subheader("Base de lotes")
        editado = st.data_editor(lotes, num_rows="dynamic", key="editor_lotes")
        if st.button("Guardar cambios en la sesión"):
            S["lotes"], S["demo"] = editado, False
            log("Actualizó la base de lotes"); st.success("Cambios guardados."); st.rerun()
    with st.expander("Registrar un lote nuevo"):
        with st.form("nuevo"):
            c = st.columns(3)
            f = c[0].date_input("Fecha"); lote = c[1].text_input("Código de lote"); fam = c[2].selectbox("Familia", ["Canal C", "Canal U", "Canal Z"])
            c = st.columns(4)
            kin = c[0].number_input("kg ingresados", 0.0, step=1.0); kc = c[1].number_input("kg conformes", 0.0, step=1.0)
            hrs = c[2].number_input("Horas efectivas", 0.0, step=0.1); prc = c[3].number_input("Precio S/ por kg", 0.0, value=4.58, step=0.01)
            c = st.columns(4)
            ret = c[0].number_input("kg retazo", 0.0); rep = c[1].number_input("kg reproceso", 0.0)
            cha = c[2].number_input("kg chatarra", 0.0); per = c[3].number_input("kg pérdida", 0.0)
            c = st.columns(4)
            vel = c[0].number_input("Velocidad (m/min)", 0.0); sep = c[1].number_input("Separación de rodillos (mm)", 0.0, step=0.01)
            gui = c[2].number_input("Posición de guía (mm)", -10.0, 10.0, 0.0, step=0.1); motivo = c[3].selectbox(
                "Motivo principal de rechazo", ["", "Rechazo dimensional (reglaje)", "Retazo por corte", "Piezas de prueba", "Defecto de bobina", "Otro"])
            if st.form_submit_button("Agregar lote"):
                if not lote or kin <= 0:
                    st.error("Indica el código de lote y los kg ingresados.")
                else:
                    fila = {"fecha": f.strftime("%d/%m/%Y"), "lote": lote, "familia": fam, "kg_ingresado": kin, "kg_conforme": kc,
                            "precio_kg": prc, "kg_retazo": ret, "kg_reproceso": rep, "kg_chatarra": cha, "kg_perdida": per,
                            "horas_efectivas": hrs or np.nan, "velocidad_m_min": vel or np.nan, "separacion_mm": sep or np.nan,
                            "guia_mm": gui, "motivo_rechazo": motivo}
                    base = lotes if lotes is not None else pd.DataFrame()
                    S["lotes"] = pd.concat([base, pd.DataFrame([fila])], ignore_index=True); S["demo"] = False
                    log(f"Registró el lote {lote}"); st.success(f"Lote {lote} agregado."); st.rerun()

elif pagina == "Balance de masa":
    hero("Balance de masa y evaluación económica", "Concilia la masa de cada lote, separa lo medido de lo estimado y calcula el costo neto del descarte.", "C2 · Base de datos y balance")
    requiere_datos()
    with st.expander("Supuestos para lotes sin pesaje por destino y precios", expanded=False):
        c = st.columns(4)
        sup = {}
        for i, (kcol, lab) in enumerate([("kg_retazo", "Retazo"), ("kg_reproceso", "Reproceso"), ("kg_chatarra", "Chatarra"), ("kg_perdida", "Pérdida")]):
            sup[kcol] = c[i].number_input(f"{lab} (% de la brecha)", 0.0, 100.0, 100 * S["supuestos"][kcol], step=1.0) / 100
        c = st.columns(2)
        pch = c[0].number_input("Precio de venta de chatarra (S/ por kg)", 0.0, value=S["precios"]["chatarra"], step=0.05)
        prp = c[1].number_input("Costo de reproceso (S/ por kg)", 0.0, value=S["precios"]["reproceso"], step=0.05)
        if st.button("Aplicar supuestos"):
            S["supuestos"], S["precios"] = sup, {"chatarra": pch, "reproceso": prp}; st.rerun()
    st.caption(f"Saldo por conciliar implícito en los supuestos: {fmt(100 * (1 - sum(S['supuestos'].values())), 1, ' %')} de la brecha.")
    k = core.indicadores(d)
    eco = core.evaluacion_economica(d, S["precios"]["chatarra"], S["precios"]["reproceso"])
    c = st.columns(4)
    c[0].metric("Brecha total", fmt(k["brecha_kg"], 1, " kg"), fmt(k["brecha_pct"], 2, " %"), delta_color="off")
    c[1].metric("Descarte definitivo", fmt(k["descarte_kg"], 1, " kg"), fmt(k["merma_def_pct"], 2, " %"), delta_color="off")
    c[2].metric("Valor bruto de la brecha", "S/ " + fmt(eco["valor_brecha"]))
    c[3].metric("Costo neto", "S/ " + fmt(eco["costo_neto"]))
    st.subheader("Evaluación económica")
    st.dataframe(pd.DataFrame({
        "Concepto": ["Valor del descarte a precio de compra", "Menos: venta de chatarra", "Más: costo de reproceso", "Costo neto de descarte y reproceso"],
        "Monto (S/)": [eco["costo_descarte"], -eco["recuperacion_chatarra"], eco["costo_reproceso"], eco["costo_neto"]]}).round(2), hide_index=True)
    meta = st.slider("Meta de merma definitiva (%)", 1.0, 6.0, core.METAS["merma_definitiva"], 0.05)
    a = core.ahorro_meta(d, meta, S["precios"]["chatarra"])
    st.info(f"Si la merma definitiva baja a {fmt(meta, 2, ' %')}, se dejarían de descartar {fmt(a['kg_menos'], 0, ' kg')} "
            f"y el ahorro estimado sería S/ {fmt(a['ahorro'])} ({fmt(a['pct_costo'], 1, ' %')} del costo neto actual).")
    st.subheader("Balance por lote")
    solo_no = st.checkbox("Mostrar solo lotes no conciliados")
    cols = ["fecha", "lote", "familia", "kg_ingresado", "kg_conforme"] + core.DESTINOS + ["residuo_kg", "conciliado", "origen_destinos", "brecha_pct", "merma_def_pct"]
    vista = d[~d["conciliado"]] if solo_no else d
    st.dataframe(vista[cols].round(2), hide_index=True)
    st.download_button("Descargar balance (Excel)", descarga_excel({"balance": d[cols].round(3), "por_familia": core.por_familia(d).round(3)}), "balance_masa.xlsx")
    st.subheader("Correlación con la merma definitiva")
    corr = core.correlaciones(d)
    if len(corr):
        st.dataframe(corr.round(4), hide_index=True)
    else:
        st.caption("Para calcular correlaciones se necesitan columnas de proceso (velocidad, separación, guía, espesor) con al menos 5 lotes medidos.")
    an = core.anova_familia(d)
    if an:
        st.caption(f"ANOVA de la merma por familia: F = {fmt(an['F'], 3)}, p = {fmt(an['p_valor'], 4)}"
                   + (" (diferencia significativa)" if an["p_valor"] < 0.05 else " (sin diferencia significativa)"))

elif pagina == "Repositorio experimental":
    hero("Repositorio experimental (diseño Box–Behnken)", "Define los niveles de los tres factores y genera las 15 corridas con sus valores físicos y orden aleatorio.", "C3 · Variables y DOE")
    st.markdown("Define los niveles de los tres factores. La aplicación genera las 15 corridas (12 de borde y 3 centrales) en orden aleatorio.")
    nuevos = []
    for i, f in enumerate(S["factores"]):
        c = st.columns([3, 2, 2, 2, 2])
        nombre = c[0].text_input(f"Factor X{i+1}", f["nombre"], key=f"n{i}")
        unidad = c[1].text_input("Unidad", f["unidad"], key=f"u{i}")
        bajo = c[2].number_input("Nivel –1", value=float(f["bajo"]), key=f"b{i}", format="%.3f")
        alto = c[4].number_input("Nivel +1", value=float(f["alto"]), key=f"a{i}", format="%.3f")
        c[3].number_input("Nivel 0", value=(bajo + alto) / 2, key=f"c{i}", disabled=True, format="%.3f")
        nuevos.append({"nombre": nombre, "unidad": unidad, "bajo": bajo, "centro": (bajo + alto) / 2, "alto": alto})
    S["factores"] = nuevos
    origen = st.radio("Respuestas", ["Usar corridas de demostración (simuladas)", "Ingresar o subir mis corridas"], horizontal=True,
                      index=1 if S.get("fuente_doe_demo") is False else 0)
    S["fuente_doe_demo"] = origen.startswith("Usar")
    if origen.startswith("Usar"):
        doe = cargar_csv(str(BASE / "datos" / "doe_demo.csv")).copy()
        base = core.matriz_doe(S["factores"])
        doe = pd.concat([base.drop(columns=["merma_pct", "productividad_kg_h", "desviacion_mm"]), doe[["merma_pct", "productividad_kg_h", "desviacion_mm"]]], axis=1)
        st.caption("Las respuestas de demostración se simularon con las funciones del ejercicio ilustrativo de la tesis más un error aleatorio.")
    else:
        sub = st.file_uploader("Subir matriz con respuestas (CSV o Excel)", type=["csv", "xlsx"])
        doe = leer_archivo(sub) if sub is not None else S.get("doe", core.matriz_doe(S["factores"]))
    doe = st.data_editor(doe, key="editor_doe", disabled=["corrida", "orden", "x1", "x2", "x3", "tipo"])
    S["doe"] = doe
    completas = doe[["merma_pct", "productividad_kg_h", "desviacion_mm"]].notna().all(axis=1).sum()
    st.progress(int(completas) / len(doe), text=f"Corridas con respuestas completas: {completas} de {len(doe)}")
    st.download_button("Descargar matriz (Excel)", descarga_excel({"DOE": doe}), "matriz_box_behnken.xlsx")

elif pagina == "Modelamiento y optimización":
    hero("Modelamiento y optimización", "Ingresa las dimensiones del perfil y el reglaje actual: el modelo calcula la configuración de la máquina con menor merma que mantiene la productividad y la tolerancia.", "C4 · C5")
    fuente_modelo = st.radio("Modelo predictivo", ["Modelo del documento (ejercicio de la sección 3.6.1)", "Modelo ajustado con las corridas del repositorio experimental"],
                             index=1 if S.get("modelo_preferido") == "ajustado" else 0, horizontal=True, help="El modelo del documento usa las funciones ilustrativas de la tesis. El modelo ajustado usa las 15 corridas Box–Behnken cargadas en el repositorio experimental.")
    usar_doc = fuente_modelo.startswith("Modelo del documento")
    FAC = core.FACTORES_DOC if usar_doc else S["factores"]
    doe = S.get("doe")
    if doe is None:
        doe = cargar_csv(str(BASE / "datos" / "doe_demo.csv"))
    datos = doe.dropna(subset=["merma_pct", "productividad_kg_h", "desviacion_mm"])
    modelos = None
    if len(datos) >= 11:
        Xd = datos[["x1", "x2", "x3"]].to_numpy(float)
        modelos = {r: core.ModeloRSM(eliminar=True).fit(Xd, datos[r].to_numpy(float)) for r in ["merma_pct", "productividad_kg_h", "desviacion_mm"]}
    if usar_doc:
        fm, fq, fd = core.m_doc, core.q_doc, core.d_doc
        st.caption("Funciones del documento: m(x) = 3,50 + 0,60(x1 + 0,50)² + 0,40(x2 – 0,50)² + 0,30x3² · q(x) = 100 + 20x1 · d(x) = 0,20 + 0,40x2 + 0,20x3. "
                   "Son ilustrativas: los coeficientes reales se estiman con las 15 corridas del diseño Box–Behnken.")
    else:
        if modelos is None:
            st.error("El repositorio experimental necesita al menos 11 corridas completas para ajustar el modelo."); st.stop()
        fm, fq, fd = [(lambda M: (lambda x: float(M.predict(np.asarray(x, float))[0])))(modelos[r]) for r in ["merma_pct", "productividad_kg_h", "desviacion_mm"]]
        if S.get("entrenado_info"):
            st.success(f"Modelo entrenado con el asistente: {S['entrenado_info']}.")
        if S.get("fuente_doe_demo", True):
            st.caption("Las corridas cargadas son de demostración (simuladas). Para usar datos reales, entrena el modelo con el asistente «Entrenar el modelo (paso a paso)».")

    tabs = st.tabs(["Recomendación de reglaje", "Ajuste RSM", "Comparación con ML", "Superficie de respuesta"])
    with tabs[0]:
        st.subheader("1. Perfil y lote")
        c = st.columns(4)
        lote_id = c[0].text_input("Lote", "L-2026-0412", help="Código del lote que vas a producir. Sirve para identificar la ficha.")
        familia = c[1].selectbox("Familia", ["Canal C", "Canal U", "Canal Z"], help="Forma del perfil. El ejemplo de la tesis es un canal C.")
        grado = c[2].text_input("Grado del acero", "A36", help="Calidad del acero de la bobina, tal como figura en el certificado.")
        masa = c[3].number_input("Masa del lote (kg)", 1.0, value=1000.0, step=50.0, help="Peso del acero que entra a la máquina. Se usa para calcular cuántos kg se ahorran.")
        c = st.columns(4)
        t = c[0].number_input("Espesor t (mm)", 0.4, 6.0, 2.0, step=0.1, format="%.2f", help="Espesor de la plancha. La separación entre rodillos se calcula como t + una holgura.")
        h = c[1].number_input("Alto del alma h (mm)", 10.0, 400.0, 100.0, step=5.0, help="Altura de la cara principal del perfil, según el plano.")
        b = c[2].number_input("Ancho del ala b (mm)", 5.0, 200.0, 50.0, step=5.0, help="Ancho de cada ala del perfil, según el plano.")
        tol = c[3].number_input("Tolerancia dimensional |d| ≤ (mm)", 0.05, 5.0, 0.50, step=0.05, help="Cuánto puede alejarse la medida real de la del plano. En el caso es ±0,50 mm.")
        st.subheader("2. Reglaje actual (referencia) y límites")
        c = st.columns(4)
        v_ref = c[0].number_input("Velocidad actual (m/min)", float(FAC[0]["bajo"]), float(FAC[0]["alto"]), float(FAC[0]["centro"]), step=0.5, help="Velocidad a la que trabaja hoy la máquina con este perfil (se lee en el panel de la perfiladora).")
        sep_ref = c[1].number_input("Separación de rodillos actual (mm)", round(t + FAC[1]["bajo"], 3), round(t + FAC[1]["alto"], 3),
                                    round(t + FAC[1]["centro"] - (FAC[1]["alto"] - FAC[1]["bajo"]) / 4, 3), step=0.005, format="%.3f",
                                    help="Se mide como espesor + holgura. En el documento, el reglaje de referencia es t + 0,075 mm.")
        g_ref = c[2].number_input("Posición de guía actual (mm)", float(FAC[2]["bajo"]), float(FAC[2]["alto"]), float(FAC[2]["centro"]), step=0.1, help="Desplazamiento de la guía de entrada respecto al centro. 0 = centrada.")
        qmin = c[3].number_input("Productividad mínima aprobada (kg/h)", 0.0, value=100.0, step=5.0, help="La recomendación nunca baja de esta producción por hora. En el caso son 100 kg/h.")
        mejora_min = 0.20
        x_ref = np.array([core.fisico_a_codificado(v_ref, FAC[0]), core.fisico_a_codificado(sep_ref - t, FAC[1]), core.fisico_a_codificado(g_ref, FAC[2])])
        if usar_doc and familia != "Canal C":
            st.warning("El ejercicio del documento corresponde al canal C. Para canales U y Z, los modelos deben ajustarse con sus propias corridas (C3 y C4).")

        sin = core.optimizar(fm, fq, fd, qmin, tol, con_restricciones=False)
        con = core.optimizar(fm, fq, fd, qmin, tol)
        m_ref = fm(x_ref)
        st.subheader("3. Configuración recomendada para la máquina")
        if not con.get("factible"):
            st.error("No existe una configuración factible con estos límites: revisa la productividad mínima o la tolerancia. Se mantiene el reglaje actual.")
        else:
            x = con["x"]
            vel = core.codificado_a_fisico(x[0], FAC[0]); hol = core.codificado_a_fisico(x[1], FAC[1]); gui = core.codificado_a_fisico(x[2], FAC[2])
            mejora = m_ref - con["merma"]
            ref_ok = fq(x_ref) >= qmin - 1e-6 and abs(fd(x_ref)) <= tol + 1e-6
            emitir = mejora >= mejora_min - 1e-9 or not ref_ok
            tarjetas = [("Velocidad de avance", fmt(vel, 1, " m/min"), "Factor X1"),
                        ("Separación de rodillos", fmt(t + hol, 3, " mm"), f"t + {fmt(hol, 3)} mm · Factor X2"),
                        ("Posición de guía", fmt(gui, 1, " mm"), ("centrada" if abs(gui) < 0.05 else "respecto al eje") + " · Factor X3")]
            st.markdown('<div class="cfg">' + "".join(f'<div class="cfg-c"><div class="cfg-l">{a}</div><div class="cfg-v">{v}</div><div class="cfg-s">{s_}</div></div>' for a, v, s_ in tarjetas) + "</div>", unsafe_allow_html=True)
            sep_txt = fmt(t + hol, 3, " mm")
            gui_txt = "centrada (0,0 mm)" if abs(gui) < 0.05 else f"desplazada {fmt(gui, 1, ' mm')} respecto al centro (signo según la escala de la máquina)"
            if not emitir:
                st.markdown(f'''<div class="instr"><h4>🛠️ Qué hacer en la máquina</h4>
<b>No cambies el ajuste actual</b> ({fmt(v_ref, 1, " m/min")}, separación {fmt(sep_ref, 3, " mm")}, guía {fmt(g_ref, 1, " mm")}).
La mejor opción que respeta la productividad y la tolerancia {("reduce la merma en solo " + fmt(mejora, 2) + " pp") if mejora >= 0 else ("aumentaría la merma en " + fmt(-mejora, 2) + " pp")}, y un cambio solo se justifica con una mejora de 0,20 pp o más.</div>''', unsafe_allow_html=True)
            else:
              st.markdown(f'''<div class="instr"><h4>🛠️ Qué hacer en la máquina</h4><ol>
<li>Ajusta la <b>velocidad de avance</b> a <b>{fmt(vel, 1, " m/min")}</b>.</li>
<li>Pon la <b>separación entre rodillos</b> en <b>{sep_txt}</b> (espesor {fmt(t, 2, " mm")} + holgura {fmt(hol, 3, " mm")}); compruébala con galgas.</li>
<li>Deja la <b>guía de entrada</b> {gui_txt}.</li></ol>
Resultado esperado: de cada {fmt(masa, 0, " kg")} de acero se descartarían unos <b>{fmt(masa * con["merma"] / 100, 1, " kg")}</b> en vez de {fmt(masa * m_ref / 100, 1, " kg")},
produciendo {fmt(con["productividad"], 1, " kg/h")} y con el perfil dentro de ±{fmt(tol, 2, " mm")}.</div>''', unsafe_allow_html=True)
            c = st.columns(4)
            c[0].metric("Merma prevista", fmt(con["merma"], 2, " %"), f"{fmt(-mejora, 2)} pp frente al reglaje actual", delta_color="inverse")
            c[1].metric("Productividad prevista", fmt(con["productividad"], 1, " kg/h"), f"holgura {fmt(con['holgura_q'], 1)} kg/h", delta_color="off")
            c[2].metric("Desviación dimensional", fmt(con["desviacion"], 2, " mm"), f"holgura {fmt(con['holgura_d'], 2)} mm", delta_color="off")
            c[3].metric("Descarte en este lote", fmt(masa * con["merma"] / 100, 1, " kg"), f"{fmt(-masa * mejora / 100, 1)} kg frente al actual", delta_color="inverse")
            ip = None
            if not usar_doc:
                ip = core.intervalo_prediccion(modelos["merma_pct"], x)
                st.caption(f"Intervalo de predicción al 95 % de la merma: {fmt(ip[0], 2)} – {fmt(ip[1], 2)} %.")
            if not ref_ok and mejora < mejora_min - 1e-9:
                st.warning(f"El reglaje actual no cumple la productividad mínima o la tolerancia: hay que cambiarlo aunque la merma prevista sea {fmt(con['merma'], 2, ' %')} (antes {fmt(m_ref, 2, ' %')}).")
            if not emitir:
                st.warning(f"La mejora prevista ({fmt(mejora, 2)} pp) es menor que 0,20 pp: se mantiene el reglaje actual (criterio de la sección 3.6).")
            if con["holgura_q"] <= 0.5:
                st.warning("Holgura de productividad cercana a 0 kg/h: confirmar con 5 lotes por configuración antes de liberar (C6).")

            st.markdown("**Alternativas evaluadas**")
            def fila(nombre, xx):
                mq, md = fq(xx), fd(xx)
                ok = mq >= qmin - 1e-6 and abs(md) <= tol + 1e-6
                return [nombre, fmt(core.codificado_a_fisico(xx[0], FAC[0]), 1), fmt(t + core.codificado_a_fisico(xx[1], FAC[1]), 3),
                        fmt(core.codificado_a_fisico(xx[2], FAC[2]), 1), fmt(fm(xx), 2, " %"), fmt(mq, 1), fmt(md, 2),
                        "Sí" if ok else ("No: q < q mín" if mq < qmin - 1e-6 else "No: fuera de tolerancia")]
            filas = []
            if sin.get("factible"): filas.append(fila("Mínimo sin restricciones", sin["x"]))
            filas.append(fila("Reglaje actual (referencia)", x_ref))
            filas.append(fila("Óptimo restringido (recomendado)", x))
            st.dataframe(pd.DataFrame(filas, columns=["Alternativa", "Velocidad (m/min)", "Separación (mm)", "Guía (mm)", "Merma prevista", "q (kg/h)", "d (mm)", "¿Factible?"]), hide_index=True)
            if sin.get("factible") and fq(sin["x"]) < qmin - 1e-6:
                st.caption(f"El mínimo sin restricciones reduce la merma a {fmt(sin['merma'], 2, ' %')}, pero baja la productividad a {fmt(sin['productividad'], 1)} kg/h; por eso se descarta.")

            perfil_txt = f"{familia} {fmt(h, 0)} × {fmt(b, 0)} × {fmt(t, 2)} mm · grado {grado}"
            resumen = f"Velocidad {fmt(vel, 1)} m/min; separación de rodillos {fmt(t + hol, 3)} mm (t + {fmt(hol, 3)}); guía {fmt(gui, 1)} mm"
            ficha = {"lote": lote_id, "perfil": perfil_txt, "resumen": resumen, "x": x.tolist(), "merma": con["merma"], "q": con["productividad"],
                     "d": con["desviacion"], "ip": ip, "ref_merma": m_ref, "holgura_q": con["holgura_q"], "holgura_d": con["holgura_d"],
                     "modelo": "Documento (sección 3.6.1)" if usar_doc else "RSM ajustado con corridas", "estado": "Propuesta (pendiente de validación)",
                     "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"), "masa": masa, "qmin": qmin}
            c = st.columns(3)
            if c[0].button("Enviar a validación (C6)", type="primary", disabled=not emitir):
                S["ficha"] = ficha; S.pop("val_ok", None)
                log(f"Emitió ficha de reglaje para {lote_id}: {resumen}"); st.success("Ficha enviada al módulo de validación y autorización.")
            c[1].download_button("Exportar ficha PDF", ficha_pdf(ficha), f"ficha_reglaje_{lote_id}.pdf", mime="application/pdf")
    with tabs[1]:
        if modelos is None:
            st.info("Carga al menos 11 corridas completas en el repositorio experimental.")
        else:
            nombres = {"merma_pct": ("m", "Merma definitiva (%)"), "productividad_kg_h": ("q", "Productividad (kg/h)"), "desviacion_mm": ("d", "Desviación (mm)")}
            met = pd.DataFrame({nombres[r][1]: mo.metricas for r, mo in modelos.items()}).T
            st.dataframe(met[["n", "términos", "R2", "R2_ajustado", "R2_predicho", "RMSE", "MAE", "falta_ajuste_p"]].round(4))
            for r, mo in modelos.items():
                with st.expander(f"Ecuación y coeficientes: {nombres[r][1]}"):
                    st.code(mo.ecuacion(nombres[r][0]))
                    st.dataframe(mo.tabla().round(4), hide_index=True)
            ok = modelos["merma_pct"].metricas["R2_ajustado"] >= 0.80
            (st.success if ok else st.warning)(f"R² ajustado de la merma: {fmt(modelos['merma_pct'].metricas['R2_ajustado'], 3)} (meta del OE3: ≥ 0,80).")
    with tabs[2]:
        st.markdown("Validación cruzada. Un modelo de aprendizaje automático reemplaza a la RSM solo si reduce el RMSE en al menos 10 % y hay 50 observaciones o más.")
        if modelos is None:
            st.info("Carga al menos 11 corridas completas en el repositorio experimental.")
        else:
            resp = st.selectbox("Respuesta", ["merma_pct", "productividad_kg_h", "desviacion_mm"],
                                format_func=lambda r: {"merma_pct": "Merma definitiva (%)", "productividad_kg_h": "Productividad (kg/h)", "desviacion_mm": "Desviación (mm)"}[r])
            if st.button("Ejecutar comparación"):
                with st.spinner("Entrenando modelos…"):
                    comp = core.comparar_modelos(datos[["x1", "x2", "x3"]].to_numpy(float), datos[resp].to_numpy(float))
                st.caption("Validación: " + comp.attrs.get("validacion", ""))
                st.dataframe(comp.round(4), hide_index=True)
                log(f"Comparó modelos para {resp}")
    with tabs[3]:
        x3 = st.slider("Posición de guía (x3 codificado)", -1.0, 1.0, 0.0, 0.1)
        g = np.linspace(-1, 1, 61); A, B = np.meshgrid(g, g)
        Z = np.array([fm([a, b_, x3]) for a, b_ in zip(A.ravel(), B.ravel())]).reshape(A.shape)
        Q = np.array([fq([a, b_, x3]) for a, b_ in zip(A.ravel(), B.ravel())]).reshape(A.shape)
        fig, ax = plt.subplots(figsize=(5.8, 4.2))
        cs = ax.contourf(A, B, Z, levels=14, cmap="RdYlGn_r"); fig.colorbar(cs, label="Merma prevista (%)")
        qmin_v = 100.0
        if Q.min() < qmin_v < Q.max():
            cq = ax.contour(A, B, Q, levels=[qmin_v], colors="k", linewidths=1.5, linestyles="--")
            ax.clabel(cq, fmt={qmin_v: "q = 100 kg/h"}, fontsize=8)
        ax.set_xticks([-1, 0, 1]); ax.set_xticklabels(["8", "12", "16"]); ax.set_yticks([-1, 0, 1]); ax.set_yticklabels(["t+0,05", "t+0,10", "t+0,15"])
        ax.set_xlabel("Velocidad (m/min)"); ax.set_ylabel("Separación de rodillos (mm)")
        st.pyplot(fig)
        st.caption("La línea discontinua marca la productividad mínima de 100 kg/h: a su izquierda las configuraciones no son factibles.")

elif pagina == "Validación y autorización":
    hero("Validación y autorización del reglaje", "Compara en planta el reglaje propuesto con el de referencia y decide si se convierte en estándar.", "C6 · Validación")
    ficha = S.get("ficha")
    if not ficha:
        st.info("Aún no hay una ficha de reglaje emitida. Genérala en el módulo Modelamiento y optimización."); st.stop()
    ip_txt = f" (IP 95 %: {fmt(ficha['ip'][0], 2)} – {fmt(ficha['ip'][1], 2)} %)" if ficha.get("ip") else ""
    st.markdown(f"**Perfil:** {ficha['perfil']} · Lote {ficha['lote']}  \n**Reglaje propuesto:** {ficha['resumen']}  \n"
                f"**Merma prevista:** {fmt(ficha['merma'], 2, ' %')}{ip_txt} · **Reglaje actual:** {fmt(ficha['ref_merma'], 2, ' %')} · **Estado:** {ficha['estado']}")
    st.markdown("Registra la merma definitiva observada en las corridas pareadas (al menos 5 lotes por configuración, misma familia, espesor y grado).")
    base = S.get("corridas_val", pd.DataFrame({"lote": [f"V-{i:02d}" for i in range(1, 11)],
                                                "configuración": ["Referencia"] * 5 + ["Propuesta"] * 5,
                                                "merma_pct": [np.nan] * 10, "productividad_kg_h": [np.nan] * 10,
                                                "mediciones_en_tolerancia_pct": [np.nan] * 10, "balance_conciliado": [True] * 10}))
    val = st.data_editor(base, num_rows="dynamic", key="editor_val",
                         column_config={"configuración": st.column_config.SelectboxColumn(options=["Referencia", "Propuesta"])})
    S["corridas_val"] = val
    if st.button("Evaluar criterios de aceptación", type="primary"):
        ref = val.loc[val["configuración"] == "Referencia", "merma_pct"].tolist()
        pro = val.loc[val["configuración"] == "Propuesta", "merma_pct"].tolist()
        r = core.validar(ref, pro)
        if "p_usado" not in r:
            st.error(r.get("mensaje", "Datos insuficientes.")); st.stop()
        prop = val[val["configuración"] == "Propuesta"]
        qmin = ficha.get("qmin", 100.0)
        c1 = r["merma_menor"]
        c2 = (ficha["ip"][0] <= r["media_prop"] <= ficha["ip"][1]) if ficha.get("ip") else None
        c3 = pd.to_numeric(prop["productividad_kg_h"], errors="coerce").mean() >= qmin
        c4 = (pd.to_numeric(prop["mediciones_en_tolerancia_pct"], errors="coerce") >= 100).all() and prop["balance_conciliado"].astype(bool).all()
        crit = pd.DataFrame({"Criterio": [f"Merma menor que la referencia ({r['prueba']}, p = {fmt(r['p_usado'], 4)})",
                                          "Merma observada dentro del intervalo de predicción al 95 %",
                                          f"Productividad media ≥ {fmt(qmin, 1)} kg/h",
                                          "100 % de mediciones en tolerancia y balance conciliado"],
                             "Cumple": ["No aplica (modelo ilustrativo sin intervalo)" if c is None else ("Sí" if c else "No") for c in [c1, c2, c3, c4]]})
        st.dataframe(crit, hide_index=True)
        st.caption(f"Merma media: referencia {fmt(r['media_ref'], 2, ' %')} · propuesta {fmt(r['media_prop'], 2, ' %')}")
        S["val_ok"] = all(c for c in [c1, c2, c3, c4] if c is not None)
        log("Evaluó la validación: " + ("cumple" if S["val_ok"] else "no cumple"))
    if "val_ok" in S:
        if S["val_ok"]:
            st.success("La configuración cumple los criterios.")
            if S["rol"] == "Jefatura de Producción" or S["rol"] == "Ingeniería de Procesos":
                if st.button("Liberar como reglaje estándar (requiere Jefatura)", disabled=S["rol"] != "Jefatura de Producción"):
                    ficha["estado"] = f"Liberada por Jefatura de Producción el {datetime.now():%Y-%m-%d}"
                    log("Liberó el reglaje como estándar"); st.success("Reglaje liberado.")
        else:
            st.error("La configuración no cumple: se rechaza y los datos vuelven a Ingeniería para recalibrar el modelo.")
            if st.button("Registrar rechazo"):
                ficha["estado"] = "Rechazada; pendiente de recalibración"; log("Rechazó la ficha de reglaje")

elif pagina == "Bitácora":
    hero("Bitácora de acciones", "Registro de lo que hizo cada perfil de usuario durante la sesión.", "C7 · Trazabilidad")
    if S["bitacora"]:
        st.dataframe(pd.DataFrame(S["bitacora"]), hide_index=True)
    else:
        st.info("Aún no hay acciones registradas en esta sesión.")

st.sidebar.divider()
st.sidebar.caption("Sistema de apoyo a la decisión: no envía órdenes a la perfiladora.")
st.markdown('<div class="pie">Cardenas, J. y Guerra, N. · Universidad Peruana de Ciencias Aplicadas · 2026</div>', unsafe_allow_html=True)
