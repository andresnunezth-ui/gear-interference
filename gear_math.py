"""
gear_math.py
Fórmulas de interferencia y relación de contacto para engranes rectos
de dientes de involuta, según las fórmulas vistas en clase (Elementos
de Máquina II).

Convenciones:
- phi_deg: ángulo de presión en GRADOS (14.5, 20, 25, etc.)
- k: 1.0 para dientes de profundidad completa (full-depth), 0.8 para stub
- m: relación de engranaje = NG / NP
- Pd: paso diametral (dientes / pulgada), sistema inglés
"""

import math


def min_pinion_teeth(m: float, phi_deg: float, k: float = 1.0) -> float:
    """
    Número MÍNIMO de dientes del piñón (N_P) para que, dada una relación
    de engranaje m = NG/NP, no exista interferencia.

    Formula ():
        NP = [2k / ((1+2m) sin^2(phi))] * (m + sqrt(m^2 + (1+2m) sin^2(phi)))
    """
    phi = math.radians(phi_deg)
    sin2 = math.sin(phi) ** 2
    factor = (2 * k) / ((1 + 2 * m) * sin2)
    raiz = math.sqrt(m ** 2 + (1 + 2 * m) * sin2)
    return factor * (m + raiz)


def max_gear_teeth(NP: float, phi_deg: float, k: float = 1.0) -> float:
    """
    Número MÁXIMO de dientes del engrane (N_G) que un piñón de NP dientes
    puede mover sin interferencia (forma equivalente de la misma fórmula,
    despejada para NG en vez de NP).

        NG = (NP^2 sin^2(phi) - 4k^2) / (4k - 2 NP sin^2(phi))

    Nota: cuando el denominador es <= 0, significa que NP ya superó el
    número mínimo para engranar con una cremallera (asíntota de la
    fórmula) — en ese caso el piñón puede engranar con CUALQUIER N_G,
    incluso una cremallera, sin interferencia. Se devuelve infinito.
    """
    phi = math.radians(phi_deg)
    sin2 = math.sin(phi) ** 2
    numerador = NP ** 2 * sin2 - 4 * k ** 2
    denominador = 4 * k - 2 * NP * sin2
    if denominador <= 0:
        return math.inf
    return numerador / denominador


def check_interference(NP: int, NG: int, phi_deg: float, k: float = 1.0) -> dict:
    """
    Evalúa si un par (NP, NG) presenta interferencia, usando el criterio
    de NG máximo permitido para ese NP.
    """
    NG_max = max_gear_teeth(NP, phi_deg, k)
    m = NG / NP
    NP_min = min_pinion_teeth(m, phi_deg, k)

    hay_interferencia = NG > NG_max  # NG_max = inf -> siempre False (correcto)

    return {
        "NP": NP,
        "NG": NG,
        "m": m,
        "phi_deg": phi_deg,
        "k": k,
        "NG_max_permitido": NG_max,
        "NP_min_requerido": NP_min,
        "hay_interferencia": hay_interferencia,
    }


def _pitch_geometry(NP: int, NG: int, unit: str, value: float, k: float = 1.0):
    """
    Calcula radios de paso, adendo y paso circular en las unidades
    correspondientes, según el sistema elegido.

    unit = "in"  -> value es el paso diametral Pd (dientes/in)
                    rp = NP/(2Pd), a = k/Pd, pc = pi/Pd   [resultado en in]

    unit = "mm"  -> value es el módulo m (mm)
                    rp = NP*m/2,  a = k*m,  pc = pi*m     [resultado en mm]
    """
    if unit == "in":
        Pd = value
        rp = NP / (2 * Pd)
        rg = NG / (2 * Pd)
        a = k / Pd
        pc = math.pi / Pd
    elif unit == "mm":
        modulo = value
        rp = NP * modulo / 2
        rg = NG * modulo / 2
        a = k * modulo
        pc = math.pi * modulo
    else:
        raise ValueError("unit debe ser 'in' o 'mm'")

    return rp, rg, a, pc


def contact_length(NP: int, NG: int, phi_deg: float, unit: str, value: float, k: float = 1.0) -> float:
    """
    Longitud de arco de contacto L_c (Imagen 3), en las unidades del
    sistema elegido (in si unit='in', mm si unit='mm'):

        Lc = sqrt((rp+ap)^2 - (rp cos phi)^2)
           + sqrt((rg+ag)^2 - (rg cos phi)^2)
           - c * sin(phi)
    """
    phi = math.radians(phi_deg)
    rp, rg, a, _ = _pitch_geometry(NP, NG, unit, value, k)
    c = rp + rg

    term1 = math.sqrt((rp + a) ** 2 - (rp * math.cos(phi)) ** 2)
    term2 = math.sqrt((rg + a) ** 2 - (rg * math.cos(phi)) ** 2)
    Lc = term1 + term2 - c * math.sin(phi)
    return Lc


def contact_ratio(NP: int, NG: int, phi_deg: float, unit: str, value: float, k: float = 1.0) -> float:
    """
    Relación de contacto m_p = Lc / pb,  con pb = pc * cos(phi).
    Es adimensional, por lo que el resultado es el mismo sin importar
    si se calculó en in o en mm (siempre que Lc y pc estén en la misma unidad).
    """
    phi = math.radians(phi_deg)
    Lc = contact_length(NP, NG, phi_deg, unit, value, k)
    _, _, _, pc = _pitch_geometry(NP, NG, unit, value, k)
    pb = pc * math.cos(phi)
    return Lc / pb


def full_analysis(NP: int, NG: int, phi_deg: float, unit: str, value: float, k: float = 1.0) -> dict:
    """
    Corre el análisis completo: interferencia + relación de contacto.

    unit: "in" -> value = Pd (paso diametral, dientes/in)
    unit: "mm" -> value = módulo (mm)
    """
    result = check_interference(NP, NG, phi_deg, k)
    Lc = contact_length(NP, NG, phi_deg, unit, value, k)
    mp = contact_ratio(NP, NG, phi_deg, unit, value, k)

    result["unit"] = unit
    result["Lc"] = Lc
    result["Lc_unidad"] = "in" if unit == "in" else "mm"
    result["mp"] = mp
    result["mp_aceptable"] = mp >= 1.2

    return result


# ---------------------------------------------------------------------
# Distancia entre centros variable
# ---------------------------------------------------------------------
#
# El criterio de interferencia (NP mínimo / NG máximo) es una propiedad
# geométrica de los dientes cortados, independiente de cómo se instalen
# los engranes. Pero si el sistema se instala SEPARADO respecto a la
# distancia estándar (C_std = rp + rg), el ángulo de presión OPERATIVO
# aumenta, y la relación de contacto m_p disminuye — hasta que en algún
# punto se pierde el contacto continuo (m_p < 1), aunque los dientes en
# sí no tengan interferencia. Aquí se calcula ese límite.


def _base_and_outside_radii(NP: int, NG: int, phi_deg: float, unit: str, value: float, k: float = 1.0):
    """Radios base (fijos) y radios de la circunferencia de adendo (fijos),
    que NO cambian aunque se modifique la distancia entre centros."""
    phi = math.radians(phi_deg)
    rp, rg, a, pc = _pitch_geometry(NP, NG, unit, value, k)
    rbP = rp * math.cos(phi)
    rbG = rg * math.cos(phi)
    RaP = rp + a
    RaG = rg + a
    C_std = rp + rg
    pb = pc * math.cos(phi)  # paso base, fijo
    return rbP, rbG, RaP, RaG, C_std, pb


def contact_ratio_at_center_distance(
    NP: int, NG: int, phi_deg: float, unit: str, value: float, k: float, delta_C: float
) -> dict:
    """
    Calcula el ángulo de presión operativo y la relación de contacto m_p
    cuando el sistema se instala separado una distancia adicional delta_C
    respecto a la distancia entre centros estándar (delta_C en las mismas
    unidades que 'value': in si unit='in', mm si unit='mm'; delta_C >= 0).
    """
    rbP, rbG, RaP, RaG, C_std, pb = _base_and_outside_radii(NP, NG, phi_deg, unit, value, k)

    C_new = C_std + delta_C
    cos_phi_op = (rbP + rbG) / C_new
    cos_phi_op = min(cos_phi_op, 1.0)  # por seguridad numérica
    phi_op = math.acos(cos_phi_op)

    Lc = math.sqrt(RaP ** 2 - rbP ** 2) + math.sqrt(RaG ** 2 - rbG ** 2) - C_new * math.sin(phi_op)
    mp = Lc / pb

    return {
        "delta_C": delta_C,
        "C_estandar": C_std,
        "C_nueva": C_new,
        "phi_operativo_deg": math.degrees(phi_op),
        "Lc": Lc,
        "mp": mp,
    }


def max_center_separation(
    NP: int, NG: int, phi_deg: float, unit: str, value: float, k: float, mp_threshold: float = 1.0
) -> float:
    """
    Encuentra, por bisección, la separación adicional MÁXIMA (delta_C >= 0)
    que se puede aplicar antes de que m_p caiga por debajo de mp_threshold
    (usa 1.0 para 'pérdida total de contacto continuo', o 1.2 para el
    límite recomendado en clase).
    """
    lo, hi = 0.0, None
    paso = _base_and_outside_radii(NP, NG, phi_deg, unit, value, k)[4]  # C_std como escala inicial
    hi = paso  # empieza probando separar hasta duplicar la distancia estándar

    # Expande 'hi' hasta encontrar un punto donde ya se perdió el contacto
    while contact_ratio_at_center_distance(NP, NG, phi_deg, unit, value, k, hi)["mp"] > mp_threshold:
        hi *= 2
        if hi > paso * 1000:  # límite de seguridad, evita loop infinito
            break

    # Bisección entre lo (mp >= threshold) y hi (mp < threshold)
    for _ in range(60):
        mid = (lo + hi) / 2
        mp_mid = contact_ratio_at_center_distance(NP, NG, phi_deg, unit, value, k, mid)["mp"]
        if mp_mid >= mp_threshold:
            lo = mid
        else:
            hi = mid

    return lo


if __name__ == "__main__":
    # --- Validación contra la Tabla 8-7 (phi = 20°, full-depth, k=1) ---
    # Fila NP=16 -> NG_max esperado = 101, ratio máximo = 6.31
    ng_calc = max_gear_teeth(NP=16, phi_deg=20, k=1.0)
    print(f"NG máximo para NP=16, phi=20°, k=1  ->  calculado={ng_calc:.2f}  (tabla: 101)")

    np_calc = min_pinion_teeth(m=101 / 16, phi_deg=20, k=1.0)
    print(f"NP mínimo para m=6.31, phi=20°, k=1  ->  calculado={np_calc:.2f}  (tabla: 16)")

    # Fila NP=13 -> NG_max esperado = 16, ratio máximo = 1.23
    ng_calc_2 = max_gear_teeth(NP=13, phi_deg=20, k=1.0)
    print(f"NG máximo para NP=13, phi=20°, k=1  ->  calculado={ng_calc_2:.2f}  (tabla: 16)")

    # --- Validación de conversión de unidades ---
    # Pd=8 in^-1 equivale a módulo = 25.4/8 = 3.175 mm. mp debe ser IGUAL
    # en ambos sistemas (es adimensional); Lc debe diferir por el factor 25.4.
    mp_in = contact_ratio(NP=20, NG=40, phi_deg=20, unit="in", value=8.0, k=1.0)
    mp_mm = contact_ratio(NP=20, NG=40, phi_deg=20, unit="mm", value=25.4 / 8.0, k=1.0)
    print(f"\nmp en pulgadas (Pd=8): {mp_in:.4f}")
    print(f"mp en mm (modulo=3.175): {mp_mm:.4f}  (deben coincidir)")

    Lc_in = contact_length(NP=20, NG=40, phi_deg=20, unit="in", value=8.0, k=1.0)
    Lc_mm = contact_length(NP=20, NG=40, phi_deg=20, unit="mm", value=25.4 / 8.0, k=1.0)
    print(f"Lc en in: {Lc_in:.5f}  |  Lc en mm: {Lc_mm:.5f}  |  Lc_in*25.4 = {Lc_in*25.4:.5f}")

    # --- Validación de distancia entre centros variable ---
    print("\n--- Separación de centros (NP=20, NG=40, phi=20°, modulo=3mm, k=1) ---")
    mp_estandar = contact_ratio(NP=20, NG=40, phi_deg=20, unit="mm", value=3.0, k=1.0)
    r0 = contact_ratio_at_center_distance(NP=20, NG=40, phi_deg=20, unit="mm", value=3.0, k=1.0, delta_C=0.0)
    print(f"mp estándar (formula original): {mp_estandar:.4f}")
    print(f"mp con delta_C=0 (formula generalizada): {r0['mp']:.4f}  (deben coincidir)")

    for dC in [0, 0.5, 1.0, 1.5, 2.0]:
        r = contact_ratio_at_center_distance(NP=20, NG=40, phi_deg=20, unit="mm", value=3.0, k=1.0, delta_C=dC)
        print(f"delta_C={dC:.2f} mm  ->  phi_operativo={r['phi_operativo_deg']:.2f}°   mp={r['mp']:.4f}")

    dc_max_12 = max_center_separation(NP=20, NG=40, phi_deg=20, unit="mm", value=3.0, k=1.0, mp_threshold=1.2)
    dc_max_10 = max_center_separation(NP=20, NG=40, phi_deg=20, unit="mm", value=3.0, k=1.0, mp_threshold=1.0)
    print(f"\nSeparación máxima para mp>=1.2: {dc_max_12:.4f} mm")
    print(f"Separación máxima para mp>=1.0: {dc_max_10:.4f} mm")
