"""
¿Qué tan firme es la conclusión? Pone a prueba los números de resultados_2022.csv.

1. ¿El resultado depende de una sola carrera (Monza)?
2. ¿Podría salir la misma ventaja por pura casualidad?
3. ¿Cambia si los autos se alinean por posición GPS y no por distancia calculada?
4. ¿Coincide con los tiempos oficiales a media vuelta, al final de los sectores 1 y 2?
Uso:  python robustez.py   (después de correr temporada.py)
"""
import logging

import fastf1
import numpy as np
import pandas as pd

from f1_vuelta import (PILOTO_A, PILOTO_B, RADIO_CURVA, TOLERANCIA, comparar, datos_vuelta, mejor_vuelta,
                       preparar_cache, recta_por_forma, separar, vueltas_misma_parte)
from temporada import ANIO


TERCEROS = ("LEC", "SAI", "NOR", "ALO", "HAM", "RUS", "OCO", "BOT", "MAG", "GAS")
CUANTOS_TERCEROS = 4


def alinear_por_gps(a, b, puntos=6000, ventana=90, suavizado=51):
    """Devuelve los datos de B con la distancia corregida, usando la posición GPS.

    Corrige la distancia de B para que coincida con el lugar real de la pista donde iba A.

    Para cada punto de B busca el punto más cercano de la trayectoria de A, sin alejarse
    más de 1.5 % de la vuelta (así no salta a otra parte de la pista que pase cerca).
    """
    b = dict(b)   # copia, para no modificar los datos originales
    g = np.linspace(0, 1, puntos)
    fraccion_a, fraccion_b = a["dist"] / a["dist"][-1], b["dist"] / b["dist"][-1]
    ax, ay = (np.interp(g, fraccion_a, a[eje]) for eje in ("x", "y"))
    bx, by = (np.interp(g, fraccion_b, b[eje]) for eje in ("x", "y"))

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
    return b


def vueltas_neutrales(sesion, parte, tiempo_limite):
    """Datos de hasta 4 pilotos ajenos a la comparación, en la misma parte de la clasificación.

    Hacen de árbitro en la forma B. Si las curvas se marcan con el GPS de VER o de PER, el ruido
    de ese GPS entra a la vez en los límites de la curva y en su tiempo, y sesga el resultado.
    """
    laps = sesion.laps.split_qualifying_sessions()[("Q1", "Q2", "Q3").index(parte)]
    terceros = []
    for piloto in TERCEROS:
        vuelta = mejor_vuelta(laps, piloto)
        # Se saltan las vueltas lentas: esas no siguen el trazado normal
        if vuelta is None or vuelta["LapTime"].total_seconds() > tiempo_limite:
            continue
        try:
            terceros.append(datos_vuelta(vuelta))
        except ValueError:   # telemetría vacía
            continue
        if len(terceros) == CUANTOS_TERCEROS:
            break
    return terceros


def error_sectores(vuelta_a, vuelta_b, a, b):
    """Diferencia calculada menos la oficial al final de los sectores 1 y 2.

    Es más exigente que comparar el total: en la meta cuadra casi por construcción, aquí no.
    """
    dist, dif, _ = comparar(a, b, puntos=6000)
    errores, oficial_a, oficial_b = [], 0, 0
    for sector in ("Sector1Time", "Sector2Time"):
        oficial_a += vuelta_a[sector].total_seconds()
        oficial_b += vuelta_b[sector].total_seconds()
        lugar = np.interp(oficial_a, a["t"], a["dist"])   # en qué metro termina el sector
        errores.append(np.interp(lugar, dist, dif) - (oficial_b - oficial_a))
    return errores


def rango(valores, sorteos):
    """Rango del 95 % del promedio por carrera. Si incluye el 0, puede ser casualidad."""
    return np.percentile(np.asarray(valores)[sorteos].mean(axis=1), [2.5, 97.5])


def main():
    tabla = pd.read_csv(f"resultados_{ANIO}.csv")
    validas = tabla[tabla["motivo_descarte"].isna()].reset_index(drop=True)

    # Prueba 3 (se calcula primero porque necesita los datos): repetir la cuenta alineando por GPS
    preparar_cache()
    fastf1.set_log_level(logging.ERROR)
    filas, sectores = [], []
    for ronda in validas["ronda"]:
        sesion = fastf1.get_session(ANIO, int(ronda), "Q")
        sesion.load(weather=False, messages=True)   # los mensajes marcan las vueltas anuladas
        parte, vuelta_a, vuelta_b = vueltas_misma_parte(sesion, PILOTO_A, PILOTO_B)
        a, b = datos_vuelta(vuelta_a), datos_vuelta(vuelta_b)
        sectores.append(error_sectores(vuelta_a, vuelta_b, a, b))
        _, dif, recta = comparar(a, alinear_por_gps(a, b))
        fila = dict(zip(("curvas", "rectas"), separar(dif, recta)))

        # Forma B: VER y PER se alinean con cada tercero, que también marca las curvas, y se promedia.
        # También se prueba con otros límites de giro.
        terceros = vueltas_neutrales(sesion, parte, a["total"] * 1.03)
        difs = [comparar(alinear_por_gps(t, a), alinear_por_gps(t, b))[1] for t in terceros]
        for radio in (200, RADIO_CURVA, 800):
            partes = [separar(d, recta_por_forma(t, radio)) for d, t in zip(difs, terceros)]
            fila[f"curvas_{radio}"], fila[f"rectas_{radio}"] = np.mean(partes, axis=0)
        filas.append(fila)
    gps = pd.DataFrame(filas)
    gps["curvas_forma"], gps["rectas_forma"] = gps[f"curvas_{RADIO_CURVA}"], gps[f"rectas_{RADIO_CURVA}"]

    # Prueba 4: tiempos oficiales de sector
    sectores = np.abs(sectores)
    peor = sectores.max(axis=1)
    fallan = peor > TOLERANCIA
    print(f"Error al final de los sectores 1 y 2: típico {np.median(sectores):.3f} s, máximo {peor.max():.3f} s")
    for carrera, error in zip(validas["carrera"][fallan], peor[fallan]):
        print(f"  pasa de {TOLERANCIA} s: {carrera} ({error:.3f} s)")

    azar = np.random.default_rng(0)   # semilla fija: siempre da el mismo resultado
    sorteos = azar.integers(0, len(validas), (20000, len(validas)))
    bajo, alto = rango(validas["calculada"], sorteos)
    print(f"Pierde en total, por carrera: {validas['calculada'].mean():+.3f} s  (rango del 95 %: {bajo:+.3f} a {alto:+.3f}), "
          f"más lento en {(validas['calculada'] > 0).sum()} de {len(validas)}")
    for nombre, fin in (("A. Por acelerador", ""), ("B. Por forma de la pista", "_forma")):
        curvas, rectas = validas[f"curvas{fin}"], validas[f"rectas{fin}"]
        print(f"\n{nombre} ({len(validas)} carreras):  curvas {curvas.sum():+.3f} s, rectas {rectas.sum():+.3f} s")
        print(f"  Carrera típica (mediana):  curvas {curvas.median():+.3f} s, rectas {rectas.median():+.3f} s")

        for que, valores in (("curvas", curvas), ("rectas", rectas)):
            bajo, alto = rango(valores, sorteos)
            print(f"  Pierde en {que}, por carrera: {valores.mean():+.3f} s  (rango del 95 %: {bajo:+.3f} a {alto:+.3f})")
        print(f"  Sin las que fallan en sectores:  curvas {curvas[~fallan].sum():+.3f} s, "
              f"rectas {rectas[~fallan].sum():+.3f} s")

        # Prueba 1: quitar Monza, la carrera con más diferencia en rectas
        sin_monza = validas["carrera"] != "Italian Grand Prix"
        print(f"  Sin Monza:  curvas {curvas[sin_monza].sum():+.3f} s, rectas {rectas[sin_monza].sum():+.3f} s")

        # Prueba 2: se inventan 20 000 temporadas sorteando estas mismas carreras (con repetición)
        # y se mira cuánto varía la ventaja de las rectas. Si el rango incluye 0, puede ser casualidad.
        ventaja = (rectas - curvas).to_numpy()
        bajo, alto = rango(ventaja, sorteos)
        print(f"  Rectas menos curvas, por carrera: {ventaja.mean():+.3f} s  (rango del 95 %: {bajo:+.3f} a {alto:+.3f})")

        ventaja_gps = (gps[f"rectas{fin}"] - gps[f"curvas{fin}"]).to_numpy()
        bajo_gps, alto_gps = rango(ventaja_gps, sorteos)
        curvas_gps, rectas_gps = gps[f"curvas{fin}"], gps[f"rectas{fin}"]
        print(f"  Alineado por GPS:  curvas {curvas_gps.sum():+.3f} s, rectas {rectas_gps.sum():+.3f} s  "
              f"(rectas menos curvas: {bajo_gps:+.3f} a {alto_gps:+.3f} por carrera)")
        for que, valores in (("curvas", curvas_gps), ("rectas", rectas_gps)):
            bajo, alto = rango(valores, sorteos)
            print(f"  Por GPS pierde en {que}, por carrera: {valores.mean():+.3f} s  (rango del 95 %: {bajo:+.3f} a {alto:+.3f})")
        print(f"  Cambio típico por carrera al usar GPS: {(curvas_gps - curvas).abs().median():.3f} s")
        mismo = ((rectas_gps > curvas_gps) == (rectas > curvas)).sum()
        print(f"  Carreras donde los dos métodos coinciden en qué pesa más: {mismo} de {len(validas)}")

    print("\nForma B con otros límites de giro (alineado por GPS):")
    for radio in (200, RADIO_CURVA, 800):
        print(f"  radio menor a {radio} m:  curvas {gps[f'curvas_{radio}'].sum():+.3f} s, "
              f"rectas {gps[f'rectas_{radio}'].sum():+.3f} s")


if __name__ == "__main__":
    main()
