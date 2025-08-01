import streamlit as st
import pandas as pd
import time
import json
import os
from datetime import datetime, timedelta
import math

#===========================
# CONFIGURACIÓN INICIAL
#===========================
st.set_page_config(page_title="Control de Tiempo Diario", layout="centered")
os.makedirs("registros", exist_ok=True)
PROYECTOS_FILE = "proyectos.json"

#===========================
# FUNCIONES AUXILIARES
#===========================

def cargar_proyectos():
    if os.path.exists(PROYECTOS_FILE):
        with open(PROYECTOS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    else:
        return []

def guardar_proyectos(lista):
    with open(PROYECTOS_FILE, "w", encoding="utf-8") as f:
        json.dump(lista, f, indent=2, ensure_ascii=False)

def cargar_csv_fecha(fecha_str):
    path = f"registros/tiempo_{fecha_str}.csv"
    if os.path.exists(path):
        return pd.read_csv(path)
    else:
        return pd.DataFrame(columns=["Proyecto", "Tiempo (h)"])

def guardar_csv_fecha(df, fecha_str):
    path = f"registros/tiempo_{fecha_str}.csv"
    df.to_csv(path, index=False)

#===========================
# SESSION STATE
#===========================
if 'start_time' not in st.session_state:
    st.session_state.start_time = None
if 'proyecto_activo' not in st.session_state:
    st.session_state.proyecto_activo = ""
if 'fecha_actual' not in st.session_state:
    st.session_state.fecha_actual = datetime.now().strftime("%Y-%m-%d")

proyectos = cargar_proyectos()

#===========================
# SELECCIÓN DE FECHA
#===========================
st.title("🕒 Control de Tiempo por Proyecto")
st.caption("Registra tus horas de trabajo y guarda cada día automáticamente.")
fecha_sel = st.date_input("📅 Selecciona la fecha", datetime.strptime(st.session_state.fecha_actual, "%Y-%m-%d"))
fecha_str = fecha_sel.strftime("%Y-%m-%d")
st.session_state.fecha_actual = fecha_str

df = cargar_csv_fecha(fecha_str)

#===========================
# SECCIÓN MANUAL
#===========================
st.header("📝 Añadir con slider")

col1, col2 = st.columns([2, 1])
with col1:
    proyecto_sel = st.selectbox("Selecciona un proyecto", sorted(proyectos + ["➕ Nuevo proyecto"]))
with col2:
    if proyecto_sel == "➕ Nuevo proyecto":
        nuevo_proyecto = st.text_input("Nombre del nuevo proyecto")
        if nuevo_proyecto:
            if nuevo_proyecto not in proyectos:
                proyectos.append(nuevo_proyecto)
                guardar_proyectos(proyectos)
            proyecto_sel = nuevo_proyecto

tiempo_slider = st.slider("Tiempo dedicado (en horas)", 0.0, 4.0, 0.25, step=0.25)
if st.button("➕ Añadir tiempo"):
    if proyecto_sel:
        if proyecto_sel in df["Proyecto"].values:
            df.loc[df["Proyecto"] == proyecto_sel, "Tiempo (h)"] += tiempo_slider
        else:
            df.loc[len(df)] = [proyecto_sel, tiempo_slider]
        guardar_csv_fecha(df, fecha_str)
        st.success(f"Se han añadido {tiempo_slider}h a {proyecto_sel}")

#===========================
# SECCIÓN CRONÓMETRO
#===========================
st.header("⏱️ Control Start/Stop")

col1, col2 = st.columns(2)
with col1:
    proyecto_crono = st.selectbox("Proyecto para cronómetro", sorted(proyectos), key="crono_select")
with col2:
    if st.button("▶️ Iniciar"):
        st.session_state.start_time = time.time()
        st.session_state.proyecto_activo = proyecto_crono
        st.success(f"Cronómetro iniciado para {proyecto_crono}")

if st.session_state.start_time:
    elapsed = time.time() - st.session_state.start_time
    st.info(f"Tiempo en curso: {int(elapsed // 60)} min {int(elapsed % 60)} s")

if st.button("⏹️ Parar"):
    if st.session_state.start_time:
        elapsed = time.time() - st.session_state.start_time
        minutos = elapsed / 60
        tiempo_cuarto_horas = math.ceil(minutos / 15) * 0.25
        st.success(f"Se han registrado {tiempo_cuarto_horas:.2f}h en {st.session_state.proyecto_activo}")

        if st.session_state.proyecto_activo in df["Proyecto"].values:
            df.loc[df["Proyecto"] == st.session_state.proyecto_activo, "Tiempo (h)"] += tiempo_cuarto_horas
        else:
            df.loc[len(df)] = [st.session_state.proyecto_activo, tiempo_cuarto_horas]

        guardar_csv_fecha(df, fecha_str)

        # Reset
        st.session_state.start_time = None
        st.session_state.proyecto_activo = ""
    else:
        st.warning("No hay cronómetro activo.")

#===========================
# TABLA Y VALIDACIÓN
#===========================
st.header("📊 Resumen del día")
st.dataframe(df.style.format({"Tiempo (h)": "{:.2f}"}), use_container_width=True)

total_horas = df["Tiempo (h)"].sum()
st.markdown(f"**Total registrado:** `{total_horas:.2f} h` / `7.00 h`")

if abs(total_horas - 7.0) < 0.01:
    st.success("🎯 Día completo: 7 horas exactas")
elif total_horas < 7.0:
    st.warning(f"⚠️ Faltan {7.0 - total_horas:.2f} h para completar el día")
else:
    st.error(f"⛔ Exceso de {total_horas - 7.0:.2f} h. Revisa el reparto")

#===========================
# EXPORTAR CSV
#===========================
st.download_button(
    label="⬇️ Descargar CSV del día",
    data=df.to_csv(index=False).encode("utf-8"),
    file_name=f"tiempo_{fecha_str}.csv",
    mime="text/csv"
)


