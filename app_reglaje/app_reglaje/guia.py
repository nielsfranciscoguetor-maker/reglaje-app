"""
Contenido de capacitación del sistema de apoyo al reglaje: guía en la aplicación y manual en PDF.
El mismo texto alimenta la página «Guía de uso» y el manual descargable.
"""
from io import BytesIO
import textwrap

import numpy as np

# ------------------------------------------------------------------ idea general
QUE_HACE = (
    "Esta aplicación le dice al equipo cómo ajustar la perfiladora para desperdiciar menos acero. "
    "Tú ingresas las medidas del perfil que vas a producir y el ajuste que usas hoy; la aplicación responde "
    "con tres valores para poner en la máquina: la velocidad, la separación entre rodillos y la posición de la guía. "
    "La recomendación siempre respeta dos condiciones: no bajar la producción por debajo del mínimo aprobado "
    "y no salir de la tolerancia de medidas del perfil."
)

CICLO = [
    ("1", "Medir", "Se registran los lotes y se pesa el acero que entra y el que sale (conforme, retazo, reproceso, chatarra)."),
    ("2", "Entrenar", "Se hacen 15 pruebas controladas en la máquina para que la aplicación aprenda cómo responde."),
    ("3", "Recomendar", "Con las medidas del perfil, la aplicación calcula el ajuste con menos merma."),
    ("4", "Validar", "Se prueba el ajuste en 5 lotes y se compara con 5 lotes del ajuste actual."),
    ("5", "Estandarizar", "Si cumple, la Jefatura lo libera y el operario lo aplica con la ficha de reglaje."),
]

# ------------------------------------------------------------------ glosario
GLOSARIO = [
    ("Merma definitiva", "Acero que se pierde para siempre (chatarra y pérdida), como porcentaje del acero que entra. Es lo que queremos bajar."),
    ("Brecha de aprovechamiento", "Todo el acero que no sale como producto conforme: retazo, reproceso, chatarra y pérdida."),
    ("Reglaje", "El ajuste de la máquina antes de producir: velocidad, separación entre rodillos y posición de la guía."),
    ("Separación de rodillos (t + holgura)", "Distancia entre rodillos. Se expresa como el espesor de la plancha (t) más una pequeña holgura en mm."),
    ("Posición de guía", "Cuánto se desplaza la guía de entrada respecto al centro (0 mm = centrada)."),
    ("Productividad (q)", "Kilos de perfil conforme por hora. La recomendación nunca baja del mínimo aprobado (100 kg/h en el caso)."),
    ("Desviación dimensional (d)", "Cuánto se aleja la medida del perfil de la medida del plano. Debe quedar dentro de la tolerancia (±0,50 mm en el caso)."),
    ("Holgura", "Margen que queda antes de romper una condición. Holgura 0 significa que se está justo en el límite."),
    ("Punto porcentual (pp)", "Diferencia entre dos porcentajes: pasar de 4,05 % a 3,65 % es bajar 0,40 pp."),
    ("Entrenar el modelo", "Enseñarle a la aplicación cómo se comporta tu máquina usando los resultados de 15 pruebas controladas."),
    ("Box–Behnken", "Plan de 15 pruebas que combina tres niveles de cada ajuste (bajo, medio, alto). Es el mínimo de pruebas para aprender curvas."),
    ("RSM (superficie de respuesta)", "Ecuación que convierte los tres ajustes en una predicción de merma, productividad y desviación."),
    ("R² ajustado", "Qué parte de las variaciones de la merma explica el modelo. 1 es perfecto; la tesis exige 0,80 o más."),
    ("RMSE", "Error típico de la predicción, en puntos porcentuales. La tesis exige 0,50 pp o menos para la merma."),
    ("Validación", "Prueba real en planta: 5 lotes con el ajuste actual y 5 con el propuesto, comparados con una prueba estadística."),
]

# ------------------------------------------------------------------ pasos por rol
PASOS_ROL = {
    "Ingeniería de Procesos": [
        "Carga la base de lotes desde la barra lateral (o usa los datos de demostración para practicar).",
        "Revisa el Panel de indicadores para ver la merma actual por familia de perfil.",
        "Entrena el modelo con el asistente «Entrenar el modelo (paso a paso)»: descarga la hoja de 15 pruebas, coordina su ejecución y sube los resultados.",
        "En «Modelamiento y optimización» ingresa el perfil (espesor, alto, ancho, tolerancia) y el ajuste actual. Copia la configuración recomendada.",
        "Presiona «Enviar a validación (C6)» y coordina con Producción las 5 + 5 corridas de comparación.",
        "Revisa la Bitácora para dejar constancia de lo que se hizo.",
    ],
    "Jefatura de Producción": [
        "Revisa el Panel de indicadores y la ficha de reglaje vigente.",
        "En «Modelamiento y optimización» revisa la propuesta y la tabla de alternativas: el ajuste sin restricciones se descarta si baja la productividad.",
        "En «Validación y autorización» evalúa los criterios. Si todos cumplen, presiona «Liberar como reglaje estándar».",
        "Firma la ficha de reglaje impresa junto con Calidad.",
    ],
    "Producción": [
        "Registra cada lote en «Registro y adquisición»: kg que entran, kg conformes y horas efectivas.",
        "Ejecuta las corridas de validación en el orden indicado y anota merma, productividad y % de medidas en tolerancia en «Validación y autorización».",
        "Consulta el Panel para ver cómo va la merma de la semana.",
    ],
    "Calidad": [
        "En «Balance de masa» verifica que cada lote cuadre (residuo de 1 % o menos).",
        "Durante la validación confirma que el 100 % de las medidas esté dentro de la tolerancia.",
        "Da conformidad en la ficha de reglaje antes de que se libere.",
    ],
    "Almacén": [
        "Registra los pesos de retazo, reproceso y chatarra de cada lote.",
        "Revisa en «Balance de masa» los lotes que no concilian y corrige los pesos.",
    ],
    "Operario": [
        "Abre el Panel de indicadores y busca la «Ficha de reglaje vigente».",
        "Revisa que la ficha esté liberada (si dice «Propuesta», solo se usa en corridas de validación autorizadas).",
        "Ajusta la máquina con los tres valores de la ficha: velocidad, separación entre rodillos (mide con galgas) y posición de la guía.",
        "Si el perfil sale fuera de medida, detén la corrida y avisa a Ingeniería de Procesos.",
    ],
}

# ------------------------------------------------------------------ entrenamiento
PASOS_ENTRENAR = [
    ("Elige el perfil de prueba", "Una sola familia, espesor y grado de acero (por ejemplo, canal C de 2,0 mm, A36). El modelo vale para ese perfil."),
    ("Descarga la hoja de 15 pruebas", "La aplicación arma las 15 combinaciones de velocidad, separación y guía, ya en el orden en que se deben correr."),
    ("Corre las pruebas en planta", "En cada prueba ajusta la máquina como dice la fila, produce un tramo y anota tres datos: merma (%), productividad (kg/h) y desviación (mm)."),
    ("Sube la hoja llena", "La aplicación revisa que no falten datos y que los valores sean razonables."),
    ("Presiona «Entrenar»", "La aplicación calcula las ecuaciones y te muestra un semáforo: verde = listo para usar, ámbar = revisar, rojo = repetir pruebas."),
    ("Usa el modelo", "Con un clic el modelo entrenado pasa al módulo de recomendación. Luego se valida con 5 + 5 lotes antes de volverlo estándar."),
]

COMO_MEDIR = [
    ("Merma definitiva (%)", "Pesa la chatarra y la pérdida del tramo y divide entre el peso del acero que entró. Multiplica por 100."),
    ("Productividad (kg/h)", "Kilos de perfil conforme del tramo divididos entre las horas efectivas de la prueba."),
    ("Desviación dimensional (mm)", "Medida real menos medida del plano en la cota crítica (con signo). Usa el promedio de las mediciones del tramo."),
]

FAQ = [
    ("¿Tengo que saber estadística para usarla?", "No. ReglaBot te hace 4 preguntas y te dice qué poner en la máquina. Los cálculos estadísticos están en pestañas aparte para quien quiera revisarlos."),
    ("¿La aplicación mueve la máquina?", "No. Es un sistema de apoyo a la decisión: recomienda; la persona ajusta la máquina y la Jefatura autoriza."),
    ("¿Qué pasa si cambio de espesor?", "La separación de rodillos se recalcula sola (t + holgura). Si cambias de familia o de grado, conviene entrenar el modelo con pruebas de ese perfil."),
    ("¿Por qué no me recomienda la merma más baja posible?", "Porque esa opción baja la productividad por debajo del mínimo. La aplicación busca la merma más baja que respeta producción y tolerancia."),
    ("¿Cuándo no emite una recomendación?", "Cuando la mejora prevista es menor que 0,20 pp; en ese caso conviene mantener el ajuste actual."),
    ("¿Cada cuánto se vuelve a entrenar?", "Cuando la validación no cumple, cuando cambian rodillos o proveedor de bobina, o cuando la merma real se aleja de la prevista."),
]


# ------------------------------------------------------------------ semáforo del modelo entrenado
def evaluar_modelo(metricas: dict) -> list[dict]:
    """Traduce las métricas del modelo de merma a criterios en lenguaje simple con semáforo."""
    r2a, r2p, rmse, lof, n = (metricas.get(k) for k in ("R2_ajustado", "R2_predicho", "RMSE", "falta_ajuste_p", "n"))

    def es(v):
        return v is not None and not (isinstance(v, float) and np.isnan(v))

    out = []
    if es(r2a):
        nivel = "verde" if r2a >= 0.80 else ("ambar" if r2a >= 0.60 else "rojo")
        out.append({"criterio": "¿Explica bien la merma?", "nivel": nivel, "valor": f"R² ajustado = {r2a:.3f}".replace(".", ","),
                    "texto": f"El modelo explica el {100 * max(r2a, 0):.0f} % de lo que cambia la merma entre pruebas. Meta de la tesis: 80 % o más."})
    if es(rmse):
        nivel = "verde" if rmse <= 0.50 else ("ambar" if rmse <= 0.75 else "rojo")
        out.append({"criterio": "¿Cuánto se equivoca?", "nivel": nivel, "valor": f"RMSE = {rmse:.3f} pp".replace(".", ","),
                    "texto": f"En promedio la predicción se aleja ±{rmse:.2f} puntos de la merma real. Meta de la tesis: 0,50 pp o menos.".replace(".", ",", 1)})
    if es(r2p):
        nivel = "verde" if (r2p >= 0.70 and (not es(r2a) or r2a - r2p <= 0.20)) else ("ambar" if r2p >= 0.40 else "rojo")
        out.append({"criterio": "¿Predice pruebas que no vio?", "nivel": nivel, "valor": f"R² predicho = {r2p:.3f}".replace(".", ","),
                    "texto": "Se quita cada prueba, se predice con las demás y se compara. Debe ser 0,70 o más y parecido al R² ajustado."})
    if es(lof):
        nivel = "verde" if lof > 0.05 else "ambar"
        out.append({"criterio": "¿Le falta alguna curva?", "nivel": nivel, "valor": f"p = {lof:.3f}".replace(".", ","),
                    "texto": "Compara el error del modelo con la variación natural de las 3 pruebas centrales. Si p es mayor que 0,05, no le falta nada."})
    if es(n):
        nivel = "verde" if n >= 15 else ("ambar" if n >= 11 else "rojo")
        out.append({"criterio": "¿Hay suficientes pruebas?", "nivel": nivel, "valor": f"{int(n)} de 15",
                    "texto": "El plan Box–Behnken tiene 15 pruebas. Con menos de 11 no se puede entrenar."})
    return out


def veredicto(criterios: list[dict]) -> tuple[str, str, str]:
    niveles = [c["nivel"] for c in criterios]
    if "rojo" in niveles:
        return ("rojo", "No apto todavía",
                "Revisa las mediciones de las pruebas marcadas, repite las que tengan datos dudosos y vuelve a entrenar.")
    if "ambar" in niveles:
        return ("ambar", "Usable con precaución",
                "Puedes calcular el ajuste, pero valida con 5 + 5 lotes antes de usarlo y considera repetir las pruebas centrales.")
    return ("verde", "Listo para recomendar",
            "El modelo cumple las metas del OE3. Úsalo en «Modelamiento y optimización» y valida la propuesta en planta.")


# ------------------------------------------------------------------ manual PDF
def manual_pdf() -> bytes:
    """Manual de usuario (A4) generado con matplotlib, sin dependencias adicionales."""
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages

    AZUL, GRIS, TXT = "#0F2A44", "#5B6B7C", "#1B2430"
    buf = BytesIO()
    pdf = PdfPages(buf)
    estado = {"fig": None, "y": 0.0, "pag": 0}

    def nueva():
        if estado["fig"] is not None:
            pie(); pdf.savefig(estado["fig"]); plt.close(estado["fig"])
        estado["fig"] = plt.figure(figsize=(8.27, 11.69)); estado["y"] = 0.94; estado["pag"] += 1

    def pie():
        estado["fig"].text(0.08, 0.035, "Manual de usuario · Sistema de apoyo al reglaje · Cardenas, J. y Guerra, N. · UPC · 2026",
                           fontsize=7.5, color=GRIS)
        estado["fig"].text(0.92, 0.035, str(estado["pag"]), fontsize=7.5, color=GRIS, ha="right")

    def texto(t, size=10, bold=False, color=TXT, ancho=95, sangria=0.08, antes=0.0, despues=0.006, inter=1.45, reserva=None):
        lineas = textwrap.wrap(t, ancho) or [""]
        alto = len(lineas) * size * inter / 72 / 11.69 + antes + despues
        if reserva is None:
            reserva = 0.05 if bold else 0.0
        if estado["y"] - alto - reserva < 0.07:
            nueva()
        estado["y"] -= antes
        for ln in lineas:
            estado["fig"].text(sangria, estado["y"], ln, fontsize=size, fontweight="bold" if bold else "normal", color=color, va="top")
            estado["y"] -= size * inter / 72 / 11.69
        estado["y"] -= despues

    def titulo(t):
        texto(t, 14, True, AZUL, antes=0.02, despues=0.012, reserva=0.08)

    nueva()
    texto("MANUAL DE USUARIO", 20, True, AZUL, despues=0.004, reserva=0)
    texto("Sistema de apoyo al reglaje del perfilado en frío (modelo IoT–RSM)", 12, color=GRIS, despues=0.02)
    texto("Para quién es: personal de Ingeniería de Procesos, Jefatura de Producción, Producción, Calidad, Almacén y operarios. "
          "No se necesita saber estadística.", 10, color=GRIS, despues=0.02)

    titulo("1. ¿Qué hace la aplicación?")
    texto(QUE_HACE)
    titulo("2. El ciclo de trabajo")
    for n_, t_, d_ in CICLO:
        texto(f"{n_}. {t_}", 10.5, True, despues=0.0)
        texto(d_, 10, sangria=0.11, ancho=90)

    titulo("3. Cómo entrar")
    for t_ in ["Abre el enlace reglaje-perfilado.streamlit.app en cualquier navegador (computadora, tablet o celular).",
               "Al abrir aparece ReglaBot, el asistente sencillo: hace 4 preguntas (perfil, medidas, ajuste actual y producción mínima), "
               "dice qué poner en la máquina y guía al operario paso a paso hasta el tramo de prueba.",
               "Para ver todos los módulos de la tesis, elige «Modo completo» en la barra lateral y luego tu «Perfil de usuario».",
               "En el modo completo, si es la primera vez, abre «Guía de uso»: tiene este mismo contenido con ejercicios para practicar.",
               "Para practicar sin riesgo, deja «Datos de demostración» en la barra lateral."]:
        texto("•  " + t_, sangria=0.09, ancho=92)

    titulo("4. Calcular el ajuste de la máquina (5 minutos)")
    for i, t_ in enumerate(["Entra con el perfil Ingeniería de Procesos y abre «Modelamiento y optimización».",
                            "En «1. Perfil y lote» escribe el código de lote, la familia, el grado, la masa, el espesor t, el alto del alma, el ancho del ala y la tolerancia.",
                            "En «2. Reglaje actual» escribe cómo está la máquina hoy y la productividad mínima aprobada.",
                            "En «3. Configuración recomendada» aparecen tres tarjetas oscuras: esos son los valores que se ponen en la máquina.",
                            "Lee el recuadro «Qué hacer en la máquina»: está en palabras simples para el operario.",
                            "Presiona «Exportar ficha PDF» para imprimir la ficha y «Enviar a validación (C6)» para iniciar la prueba en planta."], 1):
        texto(f"{i}. {t_}", sangria=0.09, ancho=92)
    texto("Ejemplo del documento (canal C 100 × 50 × 2,0 mm): la aplicación recomienda 12,0 m/min, separación de rodillos de 2,125 mm "
          "(t + 0,125) y guía centrada (0,0 mm). La merma prevista baja de 4,05 % a 3,65 % (0,40 pp menos), con 100 kg/h y una desviación "
          "de 0,40 mm, dentro de la tolerancia de 0,50 mm. En un lote de 1000 kg se descartan 4 kg menos.", 10, color=AZUL, antes=0.008)

    titulo("5. Entrenar el modelo con datos de la planta")
    texto("«Entrenar» significa enseñarle a la aplicación cómo responde tu máquina. Se hace una sola vez por perfil "
          "(y se repite si cambian los rodillos, el proveedor de bobina o si la validación falla).")
    for i, (t_, d_) in enumerate(PASOS_ENTRENAR, 1):
        texto(f"Paso {i}. {t_}", 10.5, True, despues=0.0, antes=0.004)
        texto(d_, 10, sangria=0.11, ancho=90)
    texto("Cómo medir cada resultado de una prueba", 10.5, True, antes=0.012)
    for t_, d_ in COMO_MEDIR:
        texto(f"•  {t_}: {d_}", sangria=0.09, ancho=92)
    texto("Cómo leer el semáforo del entrenamiento", 10.5, True, antes=0.012)
    for t_ in ["Verde: listo para recomendar (R² ajustado ≥ 0,80 y RMSE ≤ 0,50 pp, metas del OE3).",
               "Ámbar: se puede usar con precaución; valida con 5 + 5 lotes antes de estandarizar.",
               "Rojo: revisa las mediciones, repite las pruebas dudosas y vuelve a entrenar."]:
        texto("•  " + t_, sangria=0.09, ancho=92)

    titulo("6. Validar y liberar el ajuste")
    for t_ in ["Producción corre 5 lotes con el ajuste actual y 5 con el propuesto (misma familia, espesor y grado).",
               "En «Validación y autorización» se anotan la merma, la productividad y el % de medidas en tolerancia de cada lote.",
               "La aplicación aplica la prueba estadística (α = 0,05) y revisa productividad, tolerancia y balance de masa.",
               "Si todo cumple, la Jefatura de Producción presiona «Liberar como reglaje estándar» y firma la ficha con Calidad.",
               "Si no cumple, se registra el rechazo y se vuelve a entrenar el modelo."]:
        texto("•  " + t_, sangria=0.09, ancho=92)

    titulo("7. Qué hace cada perfil")
    for rol, pasos in PASOS_ROL.items():
        texto(rol, 10.5, True, antes=0.006, despues=0.002)
        for i, p in enumerate(pasos, 1):
            texto(f"{i}. {p}", 9.5, sangria=0.10, ancho=96)

    titulo("8. Glosario")
    for t_, d_ in GLOSARIO:
        texto(f"{t_}: {d_}", 9.5, sangria=0.08, ancho=100)

    titulo("9. Preguntas frecuentes")
    for p, r in FAQ:
        texto(p, 10, True, despues=0.0, antes=0.004)
        texto(r, 9.5, sangria=0.08, ancho=100)

    pie(); pdf.savefig(estado["fig"]); plt.close(estado["fig"])
    pdf.close()
    return buf.getvalue()
