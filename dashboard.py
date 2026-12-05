import json
import os
import pandas as pd
import streamlit as st

LOG_FILE = "logs/trazas_agente.jsonl"

st.set_page_config(page_title="SodiAssist v2.0 — Observabilidad", layout="wide")
st.title("📊 Observabilidad y Trazabilidad — SodiAssist v2.0")
st.caption("Monitoreo de latencia, consistencia, errores y uso de herramientas (Evaluación Parcial N°3)")


def cargar_logs(path: str) -> pd.DataFrame:
    if not os.path.exists(path):
        return pd.DataFrame()
    filas = []
    with open(path, "r", encoding="utf-8") as f:
        for linea in f:
            linea = linea.strip()
            if linea:
                filas.append(json.loads(linea))
    if not filas:
        return pd.DataFrame()
    df = pd.DataFrame(filas)
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    return df


df = cargar_logs(LOG_FILE)

if df.empty:
    st.warning(
        f"No se encontraron registros en `{LOG_FILE}`. "
        "Ejecuta primero el agente instrumentado para generar trazas."
    )
    st.stop()

# Filtros laterales
st.sidebar.header("Filtros")
clientes = ["Todos"] + sorted(df["cliente_id"].dropna().unique().tolist())
cliente_sel = st.sidebar.selectbox("Cliente", clientes)

prioridades = ["Todas"] + sorted(df["prioridad_plan"].dropna().unique().tolist())
prio_sel = st.sidebar.selectbox("Prioridad del Plan", prioridades)

solo_errores = st.sidebar.checkbox("Solo turnos con error", value=False)

filtrado = df.copy()
if cliente_sel != "Todos":
    filtrado = filtrado[filtrado["cliente_id"] == cliente_sel]
if prio_sel != "Todas":
    filtrado = filtrado[filtrado["prioridad_plan"] == prio_sel]
if solo_errores:
    filtrado = filtrado[filtrado["hubo_error"] == True]

# KPIs principales
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Interacciones", len(filtrado))
c2.metric("Latencia Prom. (s)", f"{filtrado['latencia_total_s'].mean():.2f}s")
c3.metric("Tasa de Error", f"{(filtrado['tasa_error'].mean() * 100):.1f}%")
c4.metric("Consistencia Plan/Tools", f"{(filtrado['consistente'].mean() * 100):.1f}%")
c5.metric("Resolución OK", f"{(filtrado['resuelto_ok'].mean() * 100):.1f}%")

st.divider()

# Gráficos
col_izq, col_der = st.columns(2)

with col_izq:
    st.subheader("Latencia por Interacción (Total vs. Sin Espera de Cuota)")
    chart_lat = filtrado.set_index("timestamp")[["latencia_total_s", "latencia_sin_espera_s"]].dropna()
    st.line_chart(chart_lat)

with col_der:
    st.subheader("Distribución por Prioridad de Plan")
    st.bar_chart(filtrado["prioridad_plan"].value_counts())

# Uso de herramientas
st.subheader("Frecuencia de Invocación de Herramientas")
tools_expl = filtrado.explode("tools_invocadas")
tools_counts = tools_expl["tools_invocadas"].dropna().value_counts()
if not tools_counts.empty:
    st.bar_chart(tools_counts)
else:
    st.info("Aún no hay herramientas registradas en el filtro actual.")

# Tabla de trazabilidad detallada
st.subheader("Registro de Trazabilidad (Logs)")
columnas_visibles = [
    "timestamp",
    "thread_id",
    "cliente_id",
    "prioridad_plan",
    "latencia_total_s",
    "num_tools",
    "tools_invocadas",
    "consistente",
    "hubo_error",
    "detalle_error",
    "mensaje_usuario",
    "respuesta_preview",
]
st.dataframe(filtrado[columnas_visibles], use_container_width=True)