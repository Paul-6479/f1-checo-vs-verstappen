"""
¿Qué tan firme es la conclusión? Pone a prueba los números de resultados_2022.csv.

1. ¿El resultado depende de una sola carrera (Monza)?
2. ¿Podría salir la misma ventaja por pura casualidad?
3. ¿Cambia si los autos se alinean por posición GPS y no por distancia calculada?
Uso:  python robustez.py   (después de correr temporada.py)
"""
import logging

import fastf1
import numpy as np
import pandas as pd

from f1_vuelta import (ANIO, PILOTO_A, PILOTO_B, comparar, datos_vuelta, preparar_cache,
                       separar, vueltas_misma_parte)


def alinear_por_gps(vuelta_a, vuelta_b, puntos=6000, ventana=90, suavizado=51):
    """Corrige la distancia de B para que coincida con el lugar real de la pista donde iba A.

    Para cada punto de B busca el punto más cercano de la trayectoria de A, sin alejarse
    más de 1.5 % de la vuelta (así no salta a otra parte de la pista que pase cerca).
    """
    a, b = datos_vuelta(vuelta_a), datos_vuelta(vuelta_b)
    g = np.linspace(0, 1, puntos)
    fraccion_a, fraccion_b = a["dist"] / a["dist"][-1], b["dist"] / b["dist"][-1]
    tel_a, tel_b = vuelta_a.get_telemetry(), vuelta_b.get_telemetry()
    ax, ay = (np.interp(g, fraccion_a, tel_a[eje]) for eje in ("X", "Y"))
    bx, by = (np.interp(g, fraccion_b, tel_b[eje]) for eje in ("X", "Y"))

    corregida = np.empty(puntos)
    for i in range(puntos):
        desde, hasta = max(0, i - ventana), min(puntos, i + ventana + 1)
        lejania = (ax[desde:hasta] - bx[i]) ** 2 + (ay[desde:hasta] - by[i]) ** 2
        corregida[i] = g[desde + np.argmin(lejania)]

    # La salida y la meta quedan fijas, el auto nunca retrocede y se suavizan los saltos del GPS
    corregida[0], corregida[-1] = 0, 1
    corregida = np.maximum.accumulate(corregida)
    corregida = np.convolve(np.pad(corregida, suavizado // 2, mode="edge"),
                            np.ones(suavizado) / suavizado, "valid")
    corregida[0], corregida[-1] = 0, 1
    b["dist"] = np.interp(fraccion_b, g, corregida)
    return a, b


def main():
    tabla = pd.read_csv(f"resultados_{ANIO}.csv")
    validas = tabla[tabla["motivo_descarte"].isna()].reset_index(drop=True)
    curvas, rectas = validas["curvas"], validas["rectas"]
    print(f"Todas ({len(validas)}):  curvas {curvas.sum():+.3f} s, rectas {rectas.sum():+.3f} s")
    print(f"Carrera típica (mediana):  curvas {curvas.median():+.3f} s, rectas {rectas.median():+.3f} s")

    # Prueba 1: quitar Monza, la carrera con más diferencia en rectas
    sin_monza = validas["carrera"] != "Italian Grand Prix"
    print(f"Sin Monza:  curvas {curvas[sin_monza].sum():+.3f} s, rectas {rectas[sin_monza].sum():+.3f} s")

    # Prueba 2: se inventan 20 000 temporadas sorteando estas mismas carreras (con repetición)
    # y se mira cuánto varía la ventaja de las rectas. Si el rango incluye 0, puede ser casualidad.
    ventaja = (rectas - curvas).to_numpy()
    azar = np.random.default_rng(0)   # semilla fija: siempre da el mismo resultado
    sorteos = ventaja[azar.integers(0, len(ventaja), (20000, len(ventaja)))].mean(axis=1)
    bajo, alto = np.percentile(sorteos, [2.5, 97.5])
    print(f"Rectas menos curvas, por carrera: {ventaja.mean():+.3f} s  (rango del 95 %: {bajo:+.3f} a {alto:+.3f})")

    # Prueba 3: repetir la cuenta alineando por GPS
    preparar_cache()
    fastf1.set_log_level(logging.ERROR)
    filas = []
    for ronda in validas["ronda"]:
        sesion = fastf1.get_session(ANIO, int(ronda), "Q")
        sesion.load(weather=False, messages=False)
        _, vuelta_a, vuelta_b = vueltas_misma_parte(sesion, PILOTO_A, PILOTO_B)
        a, b = alinear_por_gps(vuelta_a, vuelta_b)
        _, dif, recta = comparar(a, b)
        filas.append(separar(dif, recta))
    gps = pd.DataFrame(filas, columns=["curvas_gps", "rectas_gps"])
    print(f"Alineado por GPS:  curvas {gps['curvas_gps'].sum():+.3f} s, rectas {gps['rectas_gps'].sum():+.3f} s")
    print(f"Cambio típico por carrera al usar GPS: {(gps['curvas_gps'] - curvas).abs().median():.3f} s")
    mismo = ((gps["rectas_gps"] > gps["curvas_gps"]) == (rectas > curvas)).sum()
    print(f"Carreras donde los dos métodos coinciden en qué pesa más: {mismo} de {len(validas)}")


if __name__ == "__main__":
    main()
