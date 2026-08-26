import streamlit as st
import pandas as pd
from gear_math import (
    full_analysis,
    max_gear_teeth,
    min_pinion_teeth,
    contact_ratio_at_center_distance,
    max_center_separation,
)

st.set_page_config(page_title="Interferencia en Engranes", page_icon="⚙️", layout="centered")

st.title("⚙️ Análisis de Interferencia en Engranes")

st.markdown(
    "Ingresa los datos del par Piñón-Engrane para determinar si existe "
    "interferencia y calcular la relación de contacto."
)

# ---------------- Entradas ----------------
st.header("1. Datos de entrada")

sistema = st.radio(
    "Sistema de unidades",
    options=["Milímetros (módulo)", "Pulgadas (paso diametral)"],
    horizontal=True,
)
unit = "mm" if "Milímetros" in sistema else "in"

col1, col2 = st.columns(2)
with col1:
    NP = st.number_input("Número de dientes del piñón (N_P)", min_value=5, value=16, step=1)
    phi_deg = st.selectbox("Ángulo de presión (φ)", options=[14.5, 20.0, 25.0], index=1)
with col2:
    NG = st.number_input("Número de dientes del engrane (N_G)", min_value=5, value=40, step=1)
    if unit == "mm":
        value = st.number_input("Módulo m (mm)", min_value=0.1, value=3.0, step=0.5, format="%.2f")
    else:
        value = st.number_input("Paso diametral P_d (dientes/in)", min_value=1.0, value=8.0, step=0.5)

tipo_diente = st.radio(
    "Tipo de diente",
    options=["Profundidad completa (k = 1.0)", "Stub (k = 0.8)"],
    horizontal=True,
)
k = 1.0 if "1.0" in tipo_diente else 0.8

# ---------------- Cálculo ----------------
if st.button("Evaluar", type="primary"):
    resultado = full_analysis(NP=NP, NG=NG, phi_deg=phi_deg, unit=unit, value=value, k=k)

    st.header("2. Resultados")

    # --- Interferencia ---
    ng_max_str = "sin límite (puede engranar incluso con una cremallera)" if resultado["NG_max_permitido"] == float("inf") else f"{resultado['NG_max_permitido']:.1f}"

    if resultado["hay_interferencia"]:
        st.error(
            f"⚠️ **Hay interferencia.** Con N_P = {NP} dientes, el número "
            f"máximo de dientes permitido en el engrane es "
            f"**{ng_max_str}**, pero se ingresó N_G = {NG}."
        )
    else:
        st.success(
            f"✅ **No hay interferencia.** N_G = {NG} está dentro del límite "
            f"permitido (máximo: {ng_max_str})."
        )

    st.markdown(
        f"- Relación de engranaje **m = N_G/N_P = {resultado['m']:.3f}**\n"
        f"- N_P mínimo requerido para esta relación m: **{resultado['NP_min_requerido']:.2f}**"
    )

    st.divider()

    # --- Relación de contacto ---
    st.subheader("Relación de contacto (m_p)")
    mp = resultado["mp"]
    Lc = resultado["Lc"]

    c1, c2 = st.columns(2)
    c1.metric("Longitud de arco de contacto (L_c)", f"{Lc:.4f} {resultado['Lc_unidad']}")
    c2.metric("Relación de contacto (m_p)", f"{mp:.3f}")

    if resultado["mp_aceptable"]:
        st.success("✅ m_p ≥ 1.2 → se garantiza contacto continuo entre dientes.")
    else:
        st.warning(
            "⚠️ m_p < 1.2 → puede haber intermitencia en el contacto "
            "(riesgo de impacto/ruido en la transmisión)."
        )

    # --- Resumen técnico ---
    with st.expander("Ver detalle numérico completo"):
        st.json(resultado)

st.divider()

# ---------------- Sección 3: distancia entre centros variable ----------------
st.header("3. Variación de la distancia entre centros")

st.markdown(
    "Si el sistema se instala con una distancia entre dientes mayor"
    "que la ditancia entre centros estándar, el ángulo de presión operativo aumenta"
    "y la relación de contacto $m_p$ disminuye, hasta perder el contacto continuo."
)

unidad_label = "mm" if unit == "mm" else "in"

# Primero calculamos la separación máxima permitida para dar contexto al slider
try:
    dC_max_120 = max_center_separation(NP, NG, phi_deg, unit, value, k, mp_threshold=1.2)
    dC_max_100 = max_center_separation(NP, NG, phi_deg, unit, value, k, mp_threshold=1.0)
except Exception:
    dC_max_120 = dC_max_100 = None

if dC_max_100:
    delta_C = st.slider(
        f"Separación adicional respecto a la distancia estándar (Δ C, en {unidad_label})",
        min_value=0.0,
        max_value=round(dC_max_100 * 1.3, 4),
        value=0.0,
        step=round(dC_max_100 / 100, 5) if dC_max_100 > 0 else 0.01,
    )

    r = contact_ratio_at_center_distance(NP, NG, phi_deg, unit, value, k, delta_C)

    c1, c2, c3 = st.columns(3)
    c1.metric("Distancia centros + agregada", f"{r['C_nueva']:.4f} {unidad_label}")
    c2.metric("Ángulo de presión operativo", f"{r['phi_operativo_deg']:.2f}°")
    c3.metric("Relación de contacto (m_p)", f"{r['mp']:.3f}")

    if r["mp"] >= 1.2:
        st.success("✅ m_p ≥ 1.2 → contacto continuo garantizado en esta configuración.")
    elif r["mp"] >= 1.0:
        st.warning("⚠️ 1.0 ≤ m_p < 1.2 → contacto continuo, pero por debajo del margen recomendado.")
    else:
        st.error("❌ m_p < 1.0 → se pierde el contacto continuo entre dientes (engranaje intermitente).")

    st.markdown(
        f"**Separación máxima permitida:**\n"
        f"- Hasta **{dC_max_120:.4f} {unidad_label}** manteniendo m_p ≥ 1.2 (recomendado)\n"
        f"- Hasta **{dC_max_100:.4f} {unidad_label}** manteniendo m_p ≥ 1.0 (límite físico de contacto continuo)"
    )

    # --- Gráfico de mp vs. separación ---
    rango = [i * (dC_max_100 * 1.3 / 60) for i in range(61)]
    datos = [contact_ratio_at_center_distance(NP, NG, phi_deg, unit, value, k, dC)["mp"] for dC in rango]
    df = pd.DataFrame({f"Δ C ({unidad_label})": rango, "m_p": datos}).set_index(f"Δ C ({unidad_label})")
    st.line_chart(df)
else:
    st.info("Ajusta N_P, N_G, φ, unidad y k arriba para calcular este análisis.")

st.divider()
st.caption(
    "Basado en las fórmulas de N_P mínimo / N_G máximo (interferencia) y "
    "L_c, m_p (relación de contacto)."
)
