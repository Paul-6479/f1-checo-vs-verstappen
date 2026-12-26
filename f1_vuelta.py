"""
¿Dónde perdía tiempo Pérez contra Verstappen? Análisis de UNA clasificación.

Compara la mejor vuelta de dos pilotos en la última parte de la clasificación
(Q1, Q2 o Q3) en la que corrieron los dos, y separa la diferencia en curvas y rectas.
Uso:  python f1_vuelta.py
"""
from pathlib import Path

import fastf1                      # descarga los datos de la F1
import matplotlib.pyplot as plt    # hace las gráficas
import numpy as np                 # hace los cálculos
import pandas as pd                # tablas de datos

# ---------- LO ÚNICO QUE NECESITAS CAMBIAR ----------
ANIO, CARRERA, SESION = 2021, "Mexico", "Q"   # Q = clasificación, R = carrera
PILOTO_A, PILOTO_B = "VER", "PER"            # Verstappen contra Pérez (si sube, pierde PER)

# Forma A, por acelerador: "recta" = a fondo y sin freno. Todo lo demás es "curva".
ACELERADOR_A_FONDO = 99   # en %, desde aquí se considera "a fondo"
# Forma B, por la forma de la pista: "curva" = donde el trazado gira con un radio menor a este.
RADIO_CURVA = 400         # en m (a 300 km/h ya son unas 1.8 veces la gravedad de lado)
SUAVIZADO = 15            # en m, cuánto se suaviza el GPS para quitarle ruido
TOLERANCIA = 0.1          # en s, lo máximo que puede separarse la diferencia calculada de la oficial


def preparar_cache():
    """Guarda lo descargado en cache/ para no bajarlo otra vez en cada prueba."""
    Path("cache").mkdir(exist_ok=True)
    fastf1.Cache.configure(cache_dir="cache")


def mejor_vuelta(laps, piloto):
    """Mejor vuelta válida del piloto dentro de esas vueltas, o None si no tiene."""
    vuelta = laps.pick_drivers(piloto).pick_fastest()
    if vuelta is None or vuelta.empty or pd.isna(vuelta["LapTime"]):
        return None
    return vuelta


def vueltas_misma_parte(sesion, a, b):
    """Busca la última parte de la clasificación (Q3, si no Q2, si no Q1) en la que
    los dos pilotos tienen una vuelta válida. Así nunca se mezclan partes distintas.
    Devuelve (nombre de la parte, vuelta de A, vuelta de B)."""
    partes = sesion.laps.split_qualifying_sessions()
    for nombre, laps in reversed(list(zip(("Q1", "Q2", "Q3"), partes))):
        if laps is None:
            continue
        vuelta_a, vuelta_b = mejor_vuelta(laps, a), mejor_vuelta(laps, b)
        if vuelta_a is not None and vuelta_b is not None:
            return nombre, vuelta_a, vuelta_b
    raise ValueError(f"no hay ninguna parte de la clasificación con vuelta válida de {a} y {b}")


def datos_vuelta(vuelta):
    """Saca de una vuelta lo que necesitamos: distancia, tiempo, velocidad, acelerador y freno.

    get_telemetry junta velocidad y posición (más mediciones) y agrega puntos
    estimados justo en la salida y la meta, para que la vuelta quede completa.
    """
    tel = vuelta.get_telemetry().add_distance()
    if not tel["Speed"].max() > 0:
        raise ValueError(f"la telemetría de {vuelta['Driver']} viene vacía (velocidad 0 en toda la vuelta)")
    t = tel["Time"].dt.total_seconds().to_numpy()
    return {
        "dist": tel["Distance"].to_numpy(),
        "t": t - t[0],                                       # que el reloj empiece en 0
        "vel": tel["Speed"].to_numpy(),
        "acel": tel["Throttle"].to_numpy(dtype=float),       # 0 a 100 %
        "freno": tel["Brake"].to_numpy(dtype=float),         # 1 = frenando, 0 = no
        "x": tel["X"].to_numpy(dtype=float) / 10,            # posición en la pista; viene en
        "y": tel["Y"].to_numpy(dtype=float) / 10,            # décimas de metro, la pasamos a metros
        "total": vuelta["LapTime"].total_seconds(),
        "llanta": vuelta["Compound"],
        "inicio": vuelta["LapStartTime"],                    # cuándo empezó la vuelta en la sesión
        "fin": vuelta["Time"],                               # cuándo terminó
    }


def comparar(a, b, criterio="ambos", puntos=1000):
    """Pone las dos vueltas sobre los MISMOS puntos de la pista y las compara.

    Cada auto manda datos en momentos distintos, así que no se pueden restar directo.
    La distancia se calcula sumando velocidad y cada auto da un total un poco distinto,
    así que usamos "fracción de vuelta" (0 a 1) para que coincidan.

    criterio decide de quién es el acelerador que marca las rectas:
    "ambos" (los dos a fondo), "A" (solo el piloto A) o "B" (solo el piloto B).
    Devuelve: distancia, segundos que va perdiendo B, y si cada punto es recta.
    """
    fraccion = np.linspace(0, 1, puntos)

    def en_puntos(d, valores):
        # Valor de esa medición en cada punto de la pista
        return np.interp(fraccion, d["dist"] / d["dist"][-1], valores)

    # Positivo = B va más lento que A en ese punto
    dif = en_puntos(b, b["t"]) - en_puntos(a, a["t"])

    def a_fondo(d):
        return (en_puntos(d, d["acel"]) >= ACELERADOR_A_FONDO) & (en_puntos(d, d["freno"]) < 0.5)

    recta = {"ambos": a_fondo(a) & a_fondo(b), "A": a_fondo(a), "B": a_fondo(b)}[criterio]
    return fraccion * a["dist"][-1], dif, recta


def recta_por_forma(d, radio=RADIO_CURVA, puntos=1000):
    """Dice qué puntos de la pista son recta según cuánto gira el trazado (forma B).

    Usa la trayectoria de un solo auto, así la división es la misma para los dos pilotos.
    """
    # Trayectoria con un punto por metro, aproximadamente
    metros = int(d["dist"][-1])
    fraccion = np.linspace(0, 1, metros, endpoint=False)
    x, y = (np.interp(fraccion, d["dist"] / d["dist"][-1], d[eje]) for eje in ("x", "y"))

    # Suavizado: cada punto se promedia con sus vecinos, y los más cercanos pesan más.
    # La pista es un circuito cerrado, así que el final se une con el principio.
    vecinos = np.arange(-4 * SUAVIZADO, 4 * SUAVIZADO + 1)
    pesos = np.exp(-0.5 * (vecinos / SUAVIZADO) ** 2)
    pesos /= pesos.sum()

    def suavizar(v):
        return np.convolve(np.pad(v, 4 * SUAVIZADO, mode="wrap"), pesos, "valid")

    def pendiente(v):
        return (np.roll(v, -1) - np.roll(v, 1)) / 2

    x, y = suavizar(x), suavizar(y)
    # Curvatura = 1 / radio de giro: 0 en una recta y mayor entre más cerrada la curva
    dx, dy = pendiente(x), pendiente(y)
    curvatura = np.abs(dx * pendiente(dy) - dy * pendiente(dx)) / (dx ** 2 + dy ** 2) ** 1.5
    return np.interp(np.linspace(0, 1, puntos), fraccion, curvatura) < 1 / radio


def separar(dif, recta):
    """Reparte la diferencia total en lo perdido en curvas y lo perdido en rectas."""
    cambio = np.diff(dif)                    # lo que pierde B entre un punto y el siguiente
    en_recta = recta[:-1] & recta[1:]        # el pedacito es recta solo si sus dos puntas lo son
    return cambio[~en_recta].sum(), cambio[en_recta].sum()


def analizar(sesion, a=PILOTO_A, b=PILOTO_B):
    """Hace todo el análisis de una clasificación y devuelve los resultados."""
    parte, vuelta_a, vuelta_b = vueltas_misma_parte(sesion, a, b)
    da, db = datos_vuelta(vuelta_a), datos_vuelta(vuelta_b)
    dist, dif, recta = comparar(da, db)
    curvas, rectas = separar(dif, recta)

    # Misma cuenta con los otros dos criterios, para ver si la conclusión depende de eso
    sensibilidad = {}
    for criterio in ("A", "B"):
        _, _, recta_otra = comparar(da, db, criterio)
        sensibilidad[criterio] = separar(dif, recta_otra)

    # Forma B: la misma diferencia, pero repartida según la forma de la pista
    recta_forma = recta_por_forma(da)
    curvas_forma, rectas_forma = separar(dif, recta_forma)

    # Cuántos km de la vuelta son recta y cuántos curva (para comparar "por km")
    paso_km = np.diff(dist) / 1000
    en_recta = recta[:-1] & recta[1:]
    return {
        "parte": parte, "da": da, "db": db, "dist": dist, "dif": dif, "recta": recta,
        "oficial": db["total"] - da["total"],
        "calculada": dif[-1] - dif[0],
        "curvas": curvas, "rectas": rectas,
        "km_curva": paso_km[~en_recta].sum(), "km_recta": paso_km[en_recta].sum(),
        "sensibilidad": sensibilidad,
        "recta_forma": recta_forma, "curvas_forma": curvas_forma, "rectas_forma": rectas_forma,
        "km_curva_forma": paso_km[~(recta_forma[:-1] & recta_forma[1:])].sum(),
        "km_recta_forma": paso_km[recta_forma[:-1] & recta_forma[1:]].sum(),
    }


def main():
    preparar_cache()
    sesion = fastf1.get_session(ANIO, CARRERA, SESION)
    # Con los mensajes, FastF1 marca las vueltas anuladas durante la sesión y no las elige
    sesion.load(weather=False, messages=True)
    r = analizar(sesion)

    print(f"Parte de la clasificación usada: {r['parte']} "
          f"(llantas {PILOTO_A}: {r['da']['llanta']}, {PILOTO_B}: {r['db']['llanta']})")

    # Comprobación 1: la diferencia calculada debe parecerse a la oficial
    print(f"Diferencia oficial:   {r['oficial']:+.3f} s")
    print(f"Diferencia calculada: {r['calculada']:+.3f} s")
    # Se escribe con "not" para que un resultado vacío (nan) también active el aviso
    if not abs(r["oficial"] - r["calculada"]) <= TOLERANCIA:
        print(f"¡AVISO! Se separan más de {TOLERANCIA} s: no uses esta carrera hasta entender por qué.")

    # Comprobación 2: curvas + rectas debe dar la diferencia total
    print(f"Segundos que pierde {PILOTO_B}:")
    for nombre, curvas, rectas in (("por acelerador", r["curvas"], r["rectas"]),
                                   ("por forma de la pista", r["curvas_forma"], r["rectas_forma"])):
        print(f"  {nombre:<22} curvas {curvas:+.3f}  rectas {rectas:+.3f}  suma {curvas + rectas:+.3f}")

    # Arriba: velocidades. Abajo: diferencia acumulada. Lo sombreado son las rectas (forma B).
    da, db = r["da"], r["db"]
    fig, (g1, g2) = plt.subplots(2, 1, sharex=True, figsize=(11, 7))
    for g in (g1, g2):
        g.fill_between(r["dist"], 0, 1, where=r["recta_forma"], transform=g.get_xaxis_transform(),
                       color="#e6e5e0", linewidth=0)
    g1.plot(da["dist"], da["vel"], color="#2a78d6", linewidth=2, label=PILOTO_A)
    g1.plot(db["dist"], db["vel"], color="#eb6834", linewidth=2, label=PILOTO_B)
    g1.set_ylabel("Velocidad (km/h)")
    g1.legend(frameon=False)
    g2.plot(r["dist"], r["dif"], color="black", linewidth=2)
    g2.axhline(0, color="gray", linewidth=0.8)
    g2.set_ylabel(f"Segundos que pierde {PILOTO_B}\n(si sube, gana {PILOTO_A})")
    g2.set_xlabel("Distancia en la vuelta (m)   ·   sombreado = recta (por forma de la pista)")
    fig.suptitle(f"{CARRERA} {ANIO} ({r['parte']}): {PILOTO_A} contra {PILOTO_B}")
    fig.tight_layout()
    fig.savefig("comparacion.png", dpi=150)
    print("Gráfica guardada en comparacion.png")


if __name__ == "__main__":
    main()
