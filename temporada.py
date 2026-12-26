"""
Repite el análisis de f1_vuelta.py en todas las clasificaciones de la temporada.

Guarda una fila por carrera en resultados_2022.csv (con el motivo si se descarta),
imprime la conclusión y hace la gráfica final grafica_final.png.
Uso:  python temporada.py        (toda la temporada)
      python temporada.py 5      (solo las primeras 5 carreras)
"""
import logging
import sys

import fastf1
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from f1_vuelta import PILOTO_A, PILOTO_B, RADIO_CURVA, TOLERANCIA, analizar, preparar_cache

ANIO = 2022   # temporada del proyecto (no depende de la carrera elegida en f1_vuelta.py)
LLANTAS_LLUVIA = ["INTERMEDIATE", "WET"]
# Tiempos anulados después de la sesión. No salen en los mensajes de dirección de carrera, así que
# messages=True no los detecta: en los resultados oficiales Pérez aparece sin tiempo en Q3.
ANULADAS_DESPUES = {11: "anulada: los comisarios anularon todos los tiempos de Q3 de Pérez"}
MARGEN_CLIMA = pd.Timedelta(minutes=2)   # el clima se mide ~1 vez por minuto, así que damos margen


def motivo_llantas(sesion):
    """Devuelve el motivo si alguno de los dos usó llantas de lluvia en la clasificación.

    Se revisa toda la sesión y no solo la mejor vuelta: si la pista se está secando,
    mejora segundos de una vuelta a otra y gana quien pasa más tarde, no quien maneja mejor.
    """
    laps = sesion.laps.pick_drivers([PILOTO_A, PILOTO_B])
    usadas = [llanta for llanta in LLANTAS_LLUVIA if (laps["Compound"] == llanta).any()]
    return f"lluvia: usaron llantas {' y '.join(usadas)} en la clasificación" if usadas else ""


def motivo_sensor(sesion, r):
    """Devuelve el motivo si el sensor marcó lluvia durante las vueltas, o "" si no."""
    clima = sesion.weather_data
    inicio = min(r["da"]["inicio"], r["db"]["inicio"]) - MARGEN_CLIMA
    fin = max(r["da"]["fin"], r["db"]["fin"]) + MARGEN_CLIMA
    ventana = clima[(clima["Time"] >= inicio) & (clima["Time"] <= fin)]
    if ventana["Rainfall"].any():
        return "lluvia: el sensor de la pista marcó lluvia durante las vueltas"
    return ""


def analizar_carrera(ronda, nombre):
    """Analiza una clasificación y devuelve su fila para la tabla."""
    fila = {"ronda": ronda, "carrera": nombre, "parte": "", "oficial": np.nan, "calculada": np.nan,
            "curvas": np.nan, "rectas": np.nan, "km_curva": np.nan, "km_recta": np.nan,
            "curvas_forma": np.nan, "rectas_forma": np.nan, "km_curva_forma": np.nan, "km_recta_forma": np.nan,
            "curvas_criterio_VER": np.nan, "rectas_criterio_VER": np.nan,
            "curvas_criterio_PER": np.nan, "rectas_criterio_PER": np.nan, "motivo_descarte": ""}
    if ronda in ANULADAS_DESPUES:
        fila["motivo_descarte"] = ANULADAS_DESPUES[ronda]
        return fila
    try:
        sesion = fastf1.get_session(ANIO, ronda, "Q")
        # Con los mensajes, FastF1 marca las vueltas anuladas durante la sesión y no las elige
        sesion.load(messages=True)
        fila["motivo_descarte"] = motivo_llantas(sesion)
        if fila["motivo_descarte"]:
            return fila
        r = analizar(sesion)
    except Exception as error:
        # No inventamos datos: si algo falla se anota el error tal cual
        fila["motivo_descarte"] = f"sin datos: {type(error).__name__}: {error}"
        return fila

    fila.update({k: r[k] for k in ("parte", "oficial", "calculada", "curvas", "rectas", "km_curva", "km_recta",
                                 "curvas_forma", "rectas_forma", "km_curva_forma", "km_recta_forma")})
    fila["curvas_criterio_VER"], fila["rectas_criterio_VER"] = r["sensibilidad"]["A"]
    fila["curvas_criterio_PER"], fila["rectas_criterio_PER"] = r["sensibilidad"]["B"]

    # Comprobaciones obligatorias. Si alguna falla, la carrera se descarta con su motivo.
    separacion = abs(r["oficial"] - r["calculada"])
    # Se escriben con "not" para que un resultado vacío (nan) también se descarte
    if not separacion <= TOLERANCIA:
        fila["motivo_descarte"] = f"la diferencia calculada se separa {separacion:.3f} s de la oficial"
    elif not abs(r["curvas"] + r["rectas"] - r["calculada"]) <= 0.001:
        fila["motivo_descarte"] = "curvas + rectas no da la diferencia total"
    else:
        fila["motivo_descarte"] = motivo_sensor(sesion, r)
    return fila


def grafica(validas, archivo="grafica_final.png"):
    """Barras por carrera con las dos formas de separar curvas y rectas, lado a lado."""
    azul, naranja, tinta, tinta_suave = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e"
    fig, ejes = plt.subplots(1, 2, figsize=(13, 8.5), sharex=True, sharey=True, facecolor="#fcfcfb")
    y = np.arange(len(validas))[::-1]   # la primera carrera arriba
    alto = 0.38
    for g, titulo, fin in ((ejes[0], "A. Por acelerador", ""), (ejes[1], "B. Por forma de la pista", "_forma")):
        curvas, rectas = validas[f"curvas{fin}"], validas[f"rectas{fin}"]
        g.barh(y + alto / 2, curvas, height=alto - 0.04, color=azul, label="Curvas")
        g.barh(y - alto / 2, rectas, height=alto - 0.04, color=naranja, label="Rectas")
        g.set_title(f"{titulo}\nTotal: curvas {curvas.sum():+.2f} s, rectas {rectas.sum():+.2f} s",
                    loc="left", color=tinta, fontsize=12)
        g.set_xlabel(f"Segundos que pierde {PILOTO_B}  (negativo = {PILOTO_B} gana)")
        g.axvline(0, color=tinta_suave, linewidth=1)
        # Ejes discretos: sin marco de arriba/derecha y cuadrícula tenue
        g.set_facecolor("#fcfcfb")
        for lado in ("top", "right"):
            g.spines[lado].set_visible(False)
        g.grid(axis="x", color="#e6e5e0", linewidth=0.8)
        g.set_axisbelow(True)
        g.tick_params(colors=tinta_suave, length=0)
    etiquetas = [f"{c}  ({p})" for c, p in zip(validas["carrera"].str.replace(" Grand Prix", ""), validas["parte"])]
    ejes[0].set_yticks(y, etiquetas)
    ejes[1].legend(frameon=False, loc="lower right")

    fig.suptitle(f"Clasificaciones {ANIO}: dónde perdía tiempo {PILOTO_B} contra {PILOTO_A} "
                 "depende de qué se llame curva", x=0.02, ha="left", fontsize=15, weight="bold", color=tinta)
    fig.text(0.02, 0.01, "A: recta = los dos con acelerador ≥99 % y sin freno.   "
             f"B: curva = donde la pista gira con radio menor a {RADIO_CURVA} m.   "
             "Mejor vuelta de cada uno en la última parte de la clasificación en común.",
             fontsize=9, color=tinta_suave)
    fig.tight_layout(rect=(0, 0.03, 1, 0.97))
    fig.savefig(archivo, dpi=150)
    print(f"Gráfica guardada en {archivo}")


def main():
    preparar_cache()
    fastf1.set_log_level(logging.ERROR)   # solo errores, para que se lea la tabla
    cuantas = int(sys.argv[1]) if len(sys.argv) > 1 else None

    calendario = fastf1.get_event_schedule(ANIO, include_testing=False)
    filas = []
    for _, evento in calendario.head(cuantas).iterrows():
        fila = analizar_carrera(int(evento["RoundNumber"]), evento["EventName"])
        filas.append(fila)
        estado = f"DESCARTADA ({fila['motivo_descarte']})" if fila["motivo_descarte"] else \
            f"{fila['parte']}  total {fila['calculada']:+.3f}  A: curvas {fila['curvas']:+.3f} rectas {fila['rectas']:+.3f}" \
            f"  B: curvas {fila['curvas_forma']:+.3f} rectas {fila['rectas_forma']:+.3f}"
        print(f"{fila['ronda']:2d} {fila['carrera']:<28} {estado}", flush=True)

    tabla = pd.DataFrame(filas)
    # Una corrida parcial usa otro nombre, para no borrar los resultados de toda la temporada
    parcial = f"_primeras_{cuantas}" if cuantas else ""
    tabla.to_csv(f"resultados_{ANIO}{parcial}.csv", index=False, float_format="%.3f")
    validas = tabla[tabla["motivo_descarte"] == ""]
    print(f"\nTabla guardada en resultados_{ANIO}{parcial}.csv  ({len(validas)} válidas de {len(tabla)})")
    if validas.empty:
        return

    # Conclusión con números
    print(f"\n{PILOTO_B} perdió {validas['calculada'].sum():+.3f} s en las {len(validas)} carreras válidas:")
    for nombre, fin in (("A. Por acelerador", ""), ("B. Por forma de la pista", "_forma")):
        curvas, rectas = validas[f"curvas{fin}"], validas[f"rectas{fin}"]
        print(f"{nombre}:  curvas {curvas.sum():+.3f} s  |  rectas {rectas.sum():+.3f} s")
        print(f"  por carrera (promedio): curvas {curvas.mean():+.3f} s, rectas {rectas.mean():+.3f} s")
        print(f"  por km de pista: curvas {curvas.sum() / validas[f'km_curva{fin}'].sum():+.4f} s/km, "
              f"rectas {rectas.sum() / validas[f'km_recta{fin}'].sum():+.4f} s/km")
        print(f"  carreras donde perdió más en rectas: {(rectas > curvas).sum()} de {len(validas)}")
    print(f"  carreras con parte distinta de Q3: {(validas['parte'] != 'Q3').sum()}")
    print("Sensibilidad de la forma A (¿cambia si las rectas las marca un solo piloto?):")
    for quien in ("VER", "PER"):
        print(f"  criterio solo {quien}: curvas {validas[f'curvas_criterio_{quien}'].sum():+.3f} s, "
              f"rectas {validas[f'rectas_criterio_{quien}'].sum():+.3f} s")
    grafica(validas, f"grafica_final{parcial}.png")


if __name__ == "__main__":
    main()
