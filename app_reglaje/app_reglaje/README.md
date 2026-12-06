# Aplicación de apoyo al reglaje del perfilado en frío

Esta aplicación corresponde al **Componente 7 (C7)** del modelo IoT–RSM de optimización restringida descrito en la tesis
*Modelo de optimización restringida basado en RSM e IoT para reducir la merma de acero en el perfilado en frío*.
Está hecha en Python y Streamlit.

## Cómo ejecutarla

1. Instala Python 3.10 o superior desde https://www.python.org (en Windows, marca la casilla "Add Python to PATH").
2. Descomprime esta carpeta.
3. En Windows, haz doble clic en `ejecutar_app_windows.bat`. En Mac o Linux, ejecuta `./ejecutar_app_mac_linux.sh`.
   También puedes abrir una terminal en la carpeta y escribir:
   ```
   pip install -r requirements.txt
   streamlit run app.py
   ```
4. Se abrirá el navegador en `http://localhost:8501`.

Para publicarla en internet gratis, sube la carpeta a un repositorio de GitHub y despliégala en
https://share.streamlit.io (Streamlit Community Cloud), indicando `app.py` como archivo principal.

## Dos formas de usarla

- **Asistente sencillo (ReglaBot)**: es lo que aparece al abrir. Hace 4 preguntas (perfil, medidas, ajuste actual y producción mínima),
  dice qué velocidad, separación de rodillos y posición de guía poner y guía al operario paso a paso hasta el tramo de prueba.
- **Modo completo**: todos los módulos de la tesis, según el perfil de usuario.

## Módulos

| Módulo | Componente | Qué hace |
|---|---|---|
| Guía de uso | Capacitación | Explica la aplicación en lenguaje simple: ciclo de trabajo, pasos por perfil, práctica guiada con resultados esperados, glosario, preguntas frecuentes, autoevaluación y manual de usuario en PDF. |
| Modelamiento y optimización | C4 y C5 | Recibe las dimensiones del perfil y el reglaje actual y entrega la configuración de la máquina (velocidad, separación de rodillos y guía) con menor merma que respeta la productividad mínima y la tolerancia. Incluye instrucciones para el operario, ajuste RSM, comparación con ML y superficie de respuesta. |
| Entrenar el modelo (paso a paso) | C3 y C4 | Asistente de cinco pasos para personal no especializado: elige el perfil, descarga la hoja de 15 pruebas Box–Behnken en valores de máquina, sube los resultados, entrena y lee un semáforo con las metas del OE3 (R² ajustado ≥ 0,80 y RMSE ≤ 0,50 pp). |
| Panel de indicadores | C7 | Merma definitiva, brecha, rendimiento, costo neto, evolución mensual, brecha por familia y ficha de reglaje vigente. |
| Registro y adquisición | C1 | Carga la base (Excel o CSV), valida datos y permite registrar lotes con destinos, reglaje y motivo de rechazo. |
| Balance de masa | C2 | Concilia la masa por lote, separa datos medidos de estimados, calcula el costo neto, el ahorro de la meta, correlaciones y ANOVA. |
| Repositorio experimental | C3 | Matriz Box–Behnken de 15 corridas con valores físicos y orden aleatorio (vista para Ingeniería). |
| Validación y autorización | C6 | Evalúa las corridas pareadas (5 + 5 lotes, prueba t de Welch o Mann-Whitney) y los criterios de aceptación; la Jefatura libera o rechaza. |
| Bitácora | C7 | Registro de acciones por perfil de usuario. |

El **perfil de usuario** (barra lateral) limita los módulos visibles, como en la matriz de responsabilidades de la tesis.

## Datos

- `datos/lotes_demo.csv`: **datos sintéticos de demostración**. Los totales por familia coinciden con el caso
  (180 361 kg ingresados y 167 013 kg conformes), pero la distribución por lote y por mes es simulada.
  No deben presentarse como datos reales.
- `datos/doe_demo.csv`: corridas Box–Behnken simuladas con las funciones del ejercicio ilustrativo del Capítulo 3.
- `guia.py`: textos de capacitación (guía en la aplicación y manual en PDF).

Para trabajar con datos reales, elige "Subir mi base" en la barra lateral y carga el Excel de lotes. La aplicación reconoce
columnas como "Fecha", "Código de lote", "Familia", "Acero ingresado (kg)", "Producto conforme (kg)" y "Precio".
Puedes descargar la plantilla completa desde la barra lateral.

## Alcance

Es un sistema de apoyo a la decisión: no envía órdenes a la perfiladora. Los datos se guardan durante la sesión; para uso
permanente, la tesis prevé conectar la aplicación a PostgreSQL e InfluxDB (C2).
