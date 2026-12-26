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

from f1_vuelta import ANIO, PILOTO_A, PILOTO_B, TOLERANCIA, analizar, preparar_cache

LLANTAS_LLUVIA = ["INTERMEDIATE", "WET"]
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
            "curvas_criterio_VER": np.nan, "rectas_criterio_VER": np.nan,
            "curvas_criterio_PER": np.nan, "rectas_criterio_PER": np.nan, "motivo_descarte": ""}
    try:
        sesion = fastf1.get_session(ANIO, ronda, "Q")
        sesion.load(messages=False)
        fila["motivo_descarte"] = motivo_llantas(sesion)
        if fila["motivo_descarte"]:
            return fila
        r = analizar(sesion)
    except Exception as error:
        # No inventamos datos: si algo falla se anota el error tal cual
        fila["motivo_descarte"] = f"sin datos: {type(error).__name__}: {error}"
        return fila

    fila.update({k: r[k] for k in ("parte", "oficial", "calculada", "curvas", "rectas", "km_curva", "km_recta")})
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
    """Barras por carrera: lo que pierde PER en curvas y en rectas, más el promedio."""
    azul, naranja, tinta, tinta_suave = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e"
    fig, (g1, g2) = plt.subplots(1, 2, figsize=(13, 8.5), width_ratios=[3, 1.1], facecolor="#fcfcfb")

    # Izquierda: una pareja de barras por carrera (la primera carrera arriba)
    y = np.arange(len(validas))[::-1]
    alto = 0.38
    g1.barh(y + alto / 2, validas["curvas"], height=alto - 0.04, color=azul, label="Curvas")
    g1.barh(y - alto / 2, validas["rectas"], height=alto - 0.04, color=naranja, label="Rectas")
    etiquetas = [f"{c}  ({p})" for c, p in zip(validas["carrera"].str.replace(" Grand Prix", ""), validas["parte"])]
    g1.set_yticks(y, etiquetas)
    g1.set_xlabel(f"Segundos que pierde {PILOTO_B} contra {PILOTO_A}  (negativo = {PILOTO_B} gana)")
    g1.legend(frameon=False, loc="lower right")
    g1.set_title("Por carrera", loc="left", color=tinta_suave)

    # Derecha: promedio por carrera, con su número escrito
    prom = [validas["curvas"].mean(), validas["rectas"].mean()]
    barras = g2.bar([0, 1], prom, color=[azul, naranja], width=0.6)
    g2.set_xticks([0, 1], ["Curvas", "Rectas"])
    for barra, valor in zip(barras, prom):
        g2.text(barra.get_x() + barra.get_width() / 2, valor, f"{valor:+.3f} s",
                ha="center", va="bottom" if valor >= 0 else "top", color=tinta)
    g2.set_ylabel("Segundos por carrera (promedio)")
    g2.set_title(f"Promedio ({len(validas)} carreras)", loc="left", color=tinta_suave)

    # Ejes discretos: sin marco de arriba/derecha, cuadrícula tenue, línea del cero marcada
    for g, eje in ((g1, "x"), (g2, "y")):
        g.set_facecolor("#fcfcfb")
        for lado in ("top", "right"):
            g.spines[lado].set_visible(False)
        g.grid(axis=eje, color="#e6e5e0", linewidth=0.8)
        g.set_axisbelow(True)
        g.tick_params(colors=tinta_suave, length=0)
    g1.axvline(0, color=tinta_suave, linewidth=1)
    g2.axhline(0, color=tinta_suave, linewidth=1)

    fig.suptitle(f"Clasificaciones {ANIO}: ¿dónde perdía tiempo {PILOTO_B} contra {PILOTO_A}?",
                 x=0.02, ha="left", fontsize=15, weight="bold", color=tinta)
    fig.text(0.02, 0.01, "Recta = los dos pilotos con acelerador ≥99 % y sin freno; todo lo demás es curva. "
             "Mejor vuelta de cada uno en la última parte de la clasificación en común.",
             fontsize=9, color=tinta_suave)
    fig.tight_layout(rect=(0, 0.03, 1, 0.96))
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
            f"{fila['parte']}  total {fila['calculada']:+.3f}  curvas {fila['curvas']:+.3f}  rectas {fila['rectas']:+.3f}"
        print(f"{fila['ronda']:2d} {fila['carrera']:<28} {estado}", flush=True)

    tabla = pd.DataFrame(filas)
    tabla.to_csv(f"resultados_{ANIO}.csv", index=False, float_format="%.3f")
    validas = tabla[tabla["motivo_descarte"] == ""]
    print(f"\nTabla guardada en resultados_{ANIO}.csv  ({len(validas)} válidas de {len(tabla)})")
    if validas.empty:
        return

    # Conclusión con números
    print(f"\nPérdida total de {PILOTO_B} en las {len(validas)} carreras válidas:")
    print(f"  curvas {validas['curvas'].sum():+.3f} s  |  rectas {validas['rectas'].sum():+.3f} s  |  "
          f"total {validas['calculada'].sum():+.3f} s")
    print(f"  por carrera (promedio): curvas {validas['curvas'].mean():+.3f} s, rectas {validas['rectas'].mean():+.3f} s")
    print(f"  por km de pista: curvas {validas['curvas'].sum() / validas['km_curva'].sum():+.4f} s/km, "
          f"rectas {validas['rectas'].sum() / validas['km_recta'].sum():+.4f} s/km")
    mas_rectas = (validas["rectas"] > validas["curvas"]).sum()
    print(f"  carreras donde perdió más en rectas: {mas_rectas} de {len(validas)}")
    print(f"  carreras con parte distinta de Q3: {(validas['parte'] != 'Q3').sum()}")
    print("Sensibilidad (¿cambia si las rectas las marca un solo piloto?):")
    for quien in ("VER", "PER"):
        print(f"  criterio solo {quien}: curvas {validas[f'curvas_criterio_{quien}'].sum():+.3f} s, "
              f"rectas {validas[f'rectas_criterio_{quien}'].sum():+.3f} s")
    grafica(validas)


if __name__ == "__main__":
    main()
