# ¿Dónde perdía tiempo Checo contra Verstappen?

En las clasificaciones de 2022, ¿Pérez (PER) perdía más tiempo contra Verstappen (VER)
en las curvas o en las rectas?

## Conclusión

En 2022, Pérez fue, en promedio, 0.3 segundos más lento que Verstappen en las clasificaciones.
Perdió tiempo en las rectas. En las curvas también sumó tiempo perdido, pero ese dato no es firme.
Analicé 15 carreras, pero con esta telemetría no puedo determinar dónde perdió más: el resultado depende de cómo se defina "curva" y de cómo se
alineen los datos de los dos autos.

La diferencia total coincidió con la oficial en las 15 carreras. Al revisar por sectores, dos
superaron mi límite de 0.1 s: Miami (0.183 s) y Japón (0.106 s). Algunas decisiones se tomaron
después de ver resultados: descarté Singapur porque la pista se estaba secando y las vueltas no eran
comparables, y agregué la segunda forma de separar las curvas cuando ya conocía el resultado de la
primera. Por eso presento las dos. También descarté Austria al revisar el proyecto ya publicado,
porque los comisarios anularon todos los tiempos de Q3 de Pérez.

El análisis mide al auto y al piloto juntos, así que no puedo afirmar que la diferencia sea culpa
del piloto. Tampoco sé si los dos autos tenían la misma configuración y las mismas mejoras en cada
carrera. Además, cuatro carreras pesan mucho: Italia, Hungría, Bélgica y Países Bajos suman el 71 %
del tiempo perdido.

## Resultados

Pérez perdió 4.589 s en total en las 15 carreras válidas (0.306 s por carrera) y fue más lento en 12
de ellas. Así se reparten
según cómo se midan:

![Gráfica final](grafica_final.png)

| Forma de separar | Alineando los autos por | Curvas | Rectas | Pesa más |
|---|---|---|---|---|
| A. Acelerador | distancia calculada | +1.487 s | +3.102 s | Rectas |
| A. Acelerador | GPS | +1.846 s | +2.743 s | Rectas |
| B. Forma de la pista | distancia calculada | +3.056 s | +1.533 s | Curvas |
| B. Forma de la pista | GPS | +1.963 s | +2.626 s | Rectas, por poco |

- **En las cuatro cuentas la ventaja puede ser casualidad.** El rango del 95 % de "rectas menos
  curvas" incluye el cero en todas. La más cercana a ser firme es B con distancia calculada
  (−0.214 a +0.025 s por carrera).
- **Lo que sí es firme** (el rango del 95 % no incluye el cero en ninguna de las cuatro cuentas):
  - Pérez fue más lento en total: 0.306 s por carrera, con un rango de 0.136 a 0.485 s. El total es
    el mismo en las cuatro cuentas.
  - Pérez perdió tiempo en las rectas: entre 0.102 y 0.207 s por carrera, según la cuenta. Eso no
    significa que perdiera más ahí que en las curvas.

| Rango del 95 %, segundos por carrera | Curvas | Rectas |
|---|---|---|
| A, distancia calculada | −0.010 a +0.211 | +0.081 a +0.348 |
| A, GPS | −0.044 a +0.295 | +0.064 a +0.309 |
| B, distancia calculada | +0.088 a +0.319 | +0.019 a +0.207 |
| B, GPS | −0.076 a +0.343 | +0.037 a +0.315 |

- **La alineación parece explicar buena parte del desacuerdo entre A y B.** En curvas, la separación
  entre las dos formas baja de 1.569 s con distancia calculada a 0.117 s con GPS. Es un indicio, no una
  prueba: en B con GPS también cambia quién marca las curvas (otros 4 pilotos en lugar de Verstappen),
  así que no se puede atribuir la baja solo a la alineación.
- **Monza es la excepción clara:** perdió 0.900 s, la mayor parte en rectas con las dos formas.

### Por qué A y B no coinciden

A y B no coinciden porque definen "curva" de dos maneras distintas. A se fija en el pedal: si los dos
pilotos van a fondo y sin frenar, es recta; si uno o los dos no van a fondo, es curva. B se fija en la
forma de la pista: si el trazado gira lo suficiente, es curva, sin importar qué hagan los pilotos.

Por ejemplo, si los dos toman a fondo una curva rápida, A la cuenta como recta y B como curva. Al
frenar al final de una recta pasa lo contrario: A la cuenta como curva y B como recta. El tiempo
perdido es el mismo, solo cambia de columna. Ninguna es la correcta: A describe mejor lo que hace el
piloto y B, cómo es la pista.

Pero la definición no parece ser toda la explicación: al alinear los autos por GPS, los totales de A y
B casi coinciden, así que parte del desacuerdo podría venir de la distancia calculada.

## Cómo se hizo

1. Se toma la mejor vuelta de cada piloto en la última parte de la clasificación (Q3, Q2 o Q1)
   en la que ambos tienen tiempo. Solo Hungría usa Q2; las demás usan Q3.
2. Se ponen las dos vueltas sobre los mismos puntos de la pista y se restan los tiempos.
3. La diferencia se reparte de dos formas:
   - **A. Por acelerador:** recta = los dos con el acelerador al 99 % o más y sin frenar. Curva =
     todo lo demás, incluidas la frenada y la salida.
   - **B. Por forma de la pista:** curva = donde el trazado gira con un radio menor a 400 m, según
     el GPS. Recta = todo lo demás, incluida la frenada en línea recta. De las 259 curvas numeradas
     oficiales, 247 caen en zona de curva y las demás quedan a 55 m o menos de una.

El límite de 400 m se fijó antes de ver los resultados.

Una carrera solo cuenta si la diferencia calculada queda a menos de 0.1 s de la oficial y si
curvas + rectas da el total.

## Carreras descartadas

| Carrera | Motivo |
|---|---|
| Emilia Romaña, Canadá, Gran Bretaña, Singapur, São Paulo | Usaron llantas de lluvia en la clasificación |
| Ciudad de México | La telemetría de Pérez viene vacía |
| Austria | Los comisarios anularon todos los tiempos de Q3 de Pérez |

### Vueltas anuladas

Los tres scripts leen los mensajes de dirección de carrera (`messages=True`), y así no eligen
las vueltas anuladas durante la sesión. La anulación de Austria se decidió después y **no sale en esos
mensajes**, así que está escrita a mano en `temporada.py`. Se nota en los resultados oficiales: Pérez
aparece sin tiempo en Q3 y en el puesto 13.

Hay más vueltas anuladas de los dos pilotos (Emilia Romaña, Miami, España, Mónaco, Canadá, Hungría y
Abu Dabi), pero ninguna era la que se compara. En las 15 carreras válidas, la mejor vuelta de cada uno
coincide con su tiempo oficial.

### Por qué Singapur queda fuera

Las dos mejores vueltas fueron con llantas de seco y sin lluvia, así que merece explicación.
(En São Paulo también usaron llantas de seco, pero el sensor marcó lluvia durante las vueltas.)

- **La pista se estaba secando.** Q1 y Q2 se corrieron con intermedias y Q3 con blandas. En Q3,
  Pérez bajó de 1:53.755 a 1:51.747 y luego a 1:49.434: unos 2 s por intento.
- **Las vueltas no son comparables.** La mejor de Verstappen (1:51.395) es de su penúltimo intento.
  En el último iba más rápido que Pérez en los dos primeros sectores (70.226 s contra 70.395 s),
  pero perdió casi 4 s en el tercero y no mejoró.
- **La diferencia mide el momento, no el manejo.** Pérez sale 1.961 s más rápido, sobre todo porque
  su vuelta se hizo con la pista más seca.

Con la forma A, incluirla no cambia qué pesa más: las rectas ganarían por más, +2.776 s contra
−0.148 s en curvas.

## Limitaciones

- **El dato de una sola carrera es poco confiable.** La distancia se calcula a partir de la
  velocidad. Al alinear por GPS, lo perdido en curvas cambia unos 0.19 s por carrera (mediana) con
  las dos formas. Qué pesa más solo se mantiene en 10 de 15 carreras con A y en 9 de 15 con B.
- **Los límites de cada curva importan mucho.** Ahí los autos frenan o aceleran fuerte, y mover el
  límite unos metros cambia el reparto. Con GPS, la forma B da de 1.703 s (radio de 200 m) a
  3.123 s (800 m) en curvas.
- **El GPS usa pilotos neutrales en la forma B.** Si las curvas se marcan con el GPS de VER o de PER,
  el ruido de ese GPS sesga el resultado. Por eso se marcan con otros 4 pilotos y se promedia.
- **Dos carreras fallan a media vuelta.** Al final de los sectores 1 y 2 el error típico es de
  0.027 s, pero Miami y Japón pasan de 0.1 s. Se quedaron en el análisis porque sin ellas cada forma
  apunta a lo mismo: A da 1.189 s en curvas y 2.950 s en rectas; B, 2.559 s y 1.580 s.
- **Son pocas carreras.** Con 15 solo se detectarían con confianza ventajas de unos 0.2 a 0.3 s
  por carrera o más. Que no se vea una diferencia no prueba que no exista.
- **Se usa una sola vuelta por piloto.** Un error pequeño cuenta como si fuera su ritmo normal.
- **Perder en la recta no siempre es culpa de la recta.** Quien sale más lento de una curva
  arrastra esa desventaja por toda la recta. También influyen el alerón y el rebufo, que no se
  midieron.
- En la forma A, las curvas que se hacen a fondo cuentan como recta.
- La diferencia total cuadra casi por construcción, porque FastF1 estima los puntos de salida y
  meta. Esa comprobación detecta datos rotos, no errores en el reparto entre curvas y rectas.
- El plan original era 2023, pero esos datos piden una cuenta de F1.

## Cómo repetirlo

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python f1_vuelta.py      # una carrera
python temporada.py      # toda la temporada 2022
python temporada.py 5    # solo las primeras 5 carreras
python robustez.py       # qué tan firme es la conclusión (después de temporada.py)
```

Probado con Python 3.12. La primera vez descarga los datos en `cache/` y tarda unos minutos.

Para ver otra carrera, cambia `ANIO`, `CARRERA`, `PILOTO_A` y `PILOTO_B` al inicio de
`f1_vuelta.py`. Ojo: `temporada.py` y `robustez.py` también usan esos dos pilotos, pero su año está
aparte, en `temporada.py`. Sin cuenta de F1 pude descargar 2021 y 2022, pero no 2023.

Si aparecen avisos de `No F1 account credentials` o `429 Too Many Requests`, no son graves mientras
salgan los resultados: FastF1 usa la copia de respaldo o lo ya descargado.

## Archivos

| Archivo | Qué es |
|---|---|
| `f1_vuelta.py` | Analiza una carrera. Tiene los cálculos que usan los demás |
| `temporada.py` | Repite el análisis en toda la temporada y descarta carreras |
| `robustez.py` | Pone a prueba la conclusión: sin Monza, azar, GPS y sectores |
| `resultados_2022.csv` | Una fila por carrera, con el motivo si se descartó |
| `grafica_final.png` | Curvas y rectas por carrera, con las dos formas |
| `comparacion.png` | Ejemplo de una sola carrera: Monza 2022, donde Pérez perdió 0.900 s. Arriba, la velocidad de los dos; abajo, el tiempo que va perdiendo. Lo sombreado son las rectas según la forma B |
| `*_primeras_5.*` | Prueba con las primeras 5 carreras |

### Columnas de `resultados_2022.csv`

Los tiempos son segundos que pierde Pérez; si son negativos, Pérez fue más rápido.

| Columna | Significado |
|---|---|
| `ronda`, `carrera` | Número y nombre de la carrera |
| `parte` | Parte de la clasificación que se comparó (Q1, Q2 o Q3) |
| `oficial`, `calculada` | Diferencia según los tiempos oficiales y según el programa |
| `curvas`, `rectas` | Reparto con la forma A |
| `curvas_forma`, `rectas_forma` | Reparto con la forma B |
| `km_curva`, `km_recta`, `km_curva_forma`, `km_recta_forma` | Kilómetros de cada zona, en cada forma |
| `*_criterio_VER`, `*_criterio_PER` | Forma A usando el acelerador de un solo piloto |
| `motivo_descarte` | Por qué no cuenta la carrera; vacío si es válida |

Tres datos de este README salieron de revisiones puntuales que no están en los scripts: el conteo de
curvas oficiales (247 de 259), los totales si se incluyera Singapur y la comparación de cada vuelta con
su tiempo oficial.

Datos: [FastF1](https://docs.fastf1.dev/). Proyecto de estudiante, sin relación con la Fórmula 1.

## Licencia

[MIT](LICENSE) para el código y los textos. Los datos de la F1 no son míos y no están cubiertos.
