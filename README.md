# ¿Dónde perdía tiempo Checo contra Verstappen?

En las clasificaciones de 2022, ¿Pérez (PER) perdía más tiempo contra Verstappen (VER)
en las curvas o en las rectas?

## Respuesta corta

**En total perdió más en las rectas, pero la ventaja no es concluyente.** En 16 carreras
válidas perdió 5.009 s: 3.183 s en rectas (64 %) y 1.826 s en curvas (36 %).

![Gráfica final](grafica_final.png)

| | Curvas | Rectas |
|---|---|---|
| Total de 16 carreras | +1.826 s | +3.183 s |
| Promedio por carrera | +0.114 s | +0.199 s |
| Carrera típica (mediana) | +0.144 s | +0.144 s |
| Por km de pista | +0.068 s/km | +0.056 s/km |
| Total sin Monza | +1.840 s | +2.269 s |

Por qué no es concluyente:

- **Monza pesa mucho.** Ahí perdió 0.914 s en rectas. Sin esa carrera la ventaja baja de
  1.36 s a 0.43 s.
- **La carrera típica sale empatada**, y perdió más en rectas en 10 de 16.
- **Hay más recta que curva.** Por kilómetro perdió un poco más en las curvas.
- **Puede ser casualidad.** Rectas menos curvas da +0.085 s por carrera, con un rango del 95 %
  de −0.073 a +0.256 s. Ese rango incluye el cero.

## Cómo se hizo

1. Se toma la mejor vuelta de cada piloto en la última parte de la clasificación (Q3, Q2 o Q1)
   en la que ambos tienen tiempo. Solo Hungría usa Q2; las demás usan Q3.
2. Se ponen las dos vueltas sobre los mismos puntos de la pista y se restan los tiempos.
3. **Recta** = los dos con el acelerador al 99 % o más y sin frenar. **Curva** = todo lo demás,
   incluidas la frenada y la salida.

Una carrera solo cuenta si la diferencia calculada queda a menos de 0.1 s de la oficial y si
curvas + rectas da el total.

## Carreras descartadas

| Carrera | Motivo |
|---|---|
| Emilia Romaña, Canadá, Gran Bretaña, Singapur, São Paulo | Usaron llantas de lluvia en la clasificación |
| Ciudad de México | La telemetría de Pérez viene vacía |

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

Dejarla fuera no cambia qué pesa más. Si se incluyera, las rectas ganarían por más: +2.857 s
contra +0.191 s en curvas.

## Limitaciones

- **El dato de una sola carrera es poco confiable.** La distancia se calcula a partir de la
  velocidad. Al alinear los autos por GPS, las curvas de cada carrera cambian 0.182 s (mediana), y
  los dos métodos solo coinciden en qué pesa más en 10 de 16. El total de la temporada sí se
  mantiene: +2.011 s en curvas y +2.998 s en rectas.
- **Perder en la recta no siempre es culpa de la recta.** Quien sale más lento de una curva
  arrastra esa desventaja por toda la recta. También influyen el alerón y el rebufo, que no se
  midieron.
- Las curvas que se hacen a fondo cuentan como recta.
- La diferencia total cuadra casi por construcción, porque FastF1 estima los puntos de salida y
  meta. Esa comprobación detecta datos rotos, no errores en el reparto entre curvas y rectas.
- El plan original era 2023, pero esos datos piden una cuenta de F1.

## Cómo repetirlo

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python f1_vuelta.py    # una carrera (Monza)   -> comparacion.png
python temporada.py    # toda la temporada     -> resultados_2022.csv y grafica_final.png
python robustez.py     # qué tan firme es la conclusión
```

La primera vez descarga los datos en `cache/`; después es más rápido.

Datos: [FastF1](https://docs.fastf1.dev/). Proyecto de estudiante, sin relación con la Fórmula 1.
