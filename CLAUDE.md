# Proyecto: ¿Dónde perdía tiempo Checo contra Verstappen?

## Pregunta que quiero responder
En las clasificaciones de 2022, ¿Pérez (PER) perdía más tiempo contra
Verstappen (VER) en las curvas o en las rectas?

(Antes era 2023. Se cambió a 2022 porque los datos de 2023 piden cuenta de F1:
el servidor oficial responde 401 y el mirror de FastF1 responde 404. Los de 2022
sí están en el mirror sin cuenta.)

El proyecto termina cuando pueda contestar esto con números y una gráfica.
Nada de dashboards ni páginas web.

## Cómo quiero que trabajes conmigo
- Soy estudiante y quiero aprender: explica qué haces y por qué, breve y sin tecnicismos.
- Haz un solo paso a la vez. Al terminar, detente y espera mi visto bueno.
- Antes de escribir código, dime tu plan en máximo 5 líneas.
- Comenta todo el código en español.
- Las decisiones de análisis (por ejemplo, qué cuenta como "curva") las tomo yo:
  dame 2 opciones con ventajas y desventajas.
- No inventes datos. Si algo no se descarga, muéstrame el error.

## Datos técnicos
- Python 3.12 con el entorno `~/.venvs/f1` (fuera del proyecto, por iCloud). Librerías: fastf1, matplotlib, numpy, pandas.
- Punto de partida: `f1_vuelta.py` (compara la mejor vuelta de dos pilotos).
  Ya probado con datos reales. `temporada.py` lo repite en todas las carreras y
  `robustez.py` revisa qué tan firme es la conclusión.
- Decisiones tomadas: se reportan dos formas de separar. A: recta = los dos con
  acelerador ≥99 % y sin freno. B: curva = radio de giro menor a 400 m. Se compara
  la última parte de la clasificación en común; se descarta la carrera si alguno usó
  llantas de lluvia en la clasificación. Por eso Singapur queda fuera: la pista se
  estaba secando y las vueltas no son comparables (detalle en el README).
- Austria se descarta porque los comisarios anularon los tiempos de Q3 de Pérez después de
  la sesión. `messages=True` no detecta eso: hay que comparar con los tiempos oficiales.
- Los datos descargados van en `cache/`. No subir `cache/` ni `.venv/` a GitHub.
- La distancia se calcula a partir de la velocidad, así que es aproximada.
- Conclusión: no se puede decir si pesan más curvas o rectas; depende de la forma de
  separar y de alinear los autos (tabla en el README).

## Comprobaciones obligatorias
- La diferencia calculada debe parecerse a la oficial. Si se separan más de
  0.1 s, avísame y no uses esa carrera hasta entender por qué.
- El total cuadra casi por construcción. La prueba exigente son los sectores
  (`robustez.py`): Miami y Japón pasan de 0.1 s; se dejaron y está en el README.
- La suma de curvas + rectas debe dar la diferencia total.
- Compara vueltas de la misma parte de la clasificación (Q1, Q2 o Q3):
  la pista cambia y compararlas mezcladas sería injusto.
- Si se descarta una carrera (lluvia, choque, sin tiempo), anota el motivo.

## Etapas
1. [x] Correr `f1_vuelta.py` con datos reales
2. [x] Cambiar a PER contra VER en una carrera
3. [x] Separar curvas y rectas
4. [x] Repetir en 5 carreras y luego en toda la temporada
5. [x] Gráfica final y conclusión
6. [x] README y subir a GitHub (público, licencia MIT)
