# Corrientes–Goya · ¿Ayuda la historia de cada píxel a detectar agua?

**La suma directa de VV y VH obtuvo el mejor resultado medio en las diez ventanas principales.** Exigir una caída de señal respecto de la historia reciente eliminó mucha agua que también aparecía en Sentinel-2. La recurrencia ayudó a recuperarla, aunque con resultados inferiores a usar la suma directa. Mantener la producción sin cambios y validar C en otros tramos antes de decidir una sustitución.

| Método | IoU | Precisión | Sensibilidad | Sesgo (km²) | Error absoluto medio (km²) |
|---|---:|---:|---:|---:|---:|
| A · VH actual | 40,22 % | 60,17 % | 56,66 % | +1,28 | 33,11 |
| C · VV + VH | 43,54 % | 64,15 % | 58,86 % | −5,06 | 26,62 |
| E · C con caída de señal | 24,46 % | 55,48 % | 32,75 % | −44,40 | 59,36 |
| F · E con recuperación por recurrencia | 42,33 % | 64,51 % | 56,69 % | −9,54 | 28,17 |
| G · F con ampliación por anomalía fuerte | 38,79 % | 55,49 % | 58,57 % | +15,29 | 39,29 |

![Cambio del IoU por fecha frente a C](cambios.svg)

## Lectura del resultado

C supera a A en IoU en las diez ventanas principales y reduce el error absoluto de superficie en seis. Al excluir una fecha por turno, la ventaja media de C en IoU queda entre 3,11 y 3,51 puntos y la reducción del error entre 5,14 y 7,73 km². La subestimación media de C es mayor en valor absoluto que el sesgo de A. Un buen saldo neto puede ocultar compensaciones entre zonas.

Por ventana, E retira en promedio 30,98 km² señalados como agua por Sentinel-2 y 8,37 km² señalados como secos. F repone respectivamente 28,33 y 6,53 km². G agrega 2,26 km² coincidentes y 22,57 km² que el óptico no clasifica como agua. Una superficie que ya era oscura en el historial puede seguir cubierta de agua sin una nueva caída. El ensayo tampoco demuestra que todas las anomalías correspondan a cambios de agua.

El 22/10/2025 y el 25/07/2026 la cobertura óptica útil fue 29,1 % y 13,0 %. Incluyendo ambos, C sigue primero con IoU medio de 43,72 %. En junio y julio de 2025 solo 56,9 % y 41,9 % del área comparable tenían cuatro días históricos. Al restringir el análisis principal a las otras ocho ventanas con al menos 90 % de historial, el IoU medio es 45,50 % para C y 43,98 % para F.

## Controles históricos

| Cierre | Área comparable (km²) | Agua óptica (km²) | IoU de A | IoU de C | IoU de E | IoU de F | IoU de G |
|---|---:|---:|---:|---:|---:|---:|---:|
| 25/08/2020 | 3.357,84 | 10,29 | 0,89 % | 0,70 % | 0,35 % | 0,70 % | 0,49 % |
| 10/11/2026 | 6.089,02 | 850,88 | 62,14 % | 61,97 % | 56,55 % | 61,44 % | 66,91 % |

En agosto de 2020 incluso E conserva 943,57 km² detectados solo por radar frente a los 996,35 de C. Es decir, la mayoría de estos desacuerdos sobrevive al filtro. G amplía el error absoluto a 1.405,93 km². La superficie emparejada de agosto difiere del ensayo ABCD previo (3.326,25 km²). No se pudo aislar la causa de esa diferencia. Comparar las reglas dentro de esta ejecución, donde comparten huella. La referencia óptica de agosto cubre solo 39,04 % del dominio común.

En noviembre de 2026 G reduce el error absoluto de 201,49 km² con A a 130,01 km². La ganancia en una crecida conocida sirve para formular otra prueba. No justifica usar G en todas las crecidas, ni elegir retrospectivamente una regla según su resultado.

## Cómo leer el ensayo

[Reglas fijadas antes de obtener los resultados](https://github.com/ammarmahfoud90/parana-crecida/blob/faa8d73a30a804b008e2010097cac16a6480a6e9/docs/temporal-protocol.md) · [Código de Earth Engine](../../scripts/trial_time.py) · [Ejecución](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49720164221)

La pregunta es si la evolución de la señal de un mismo píxel permite separar mejor el agua de las superficies oscuras. Se usaron doce ventanas de 12 días en Corrientes–Goya distintas de las del ensayo ABCD. Agosto de 2020 y noviembre de 2026 son controles históricos y quedan fuera del promedio de evaluación. Fechas separadas pueden pertenecer al mismo evento hidrológico. La comparación es exploratoria y no demuestra exactitud de campo.

Los métodos comparten HAND ≤10 m, exclusión del agua permanente y disponibilidad de VH, VV y ángulo. La referencia es MNDWI > 0 en observaciones utilizables de Sentinel-2, detrás o delante de cada pasada radar por un máximo de tres días. Las superficies se calcularon con ponderación de área a escala nominal de 60 m. La cobertura se calcula sobre todo el dominio común de radar. El análisis principal exige al menos 40 % de cobertura óptica por fecha. El análisis ampliado incluye cualquier fecha de evaluación con área comparable. Como sensibilidad posterior se muestra historial90, un subconjunto del análisis principal con historial suficiente en al menos 90 % de la superficie emparejada. Cada fecha pesa igual. El error de superficie se refiere solo al dominio comparable, que cambia entre fechas.

### Reglas

- **A** usa VH < −25 dB, como el método publicado, restringido al área común.
- **C** exige VH + VV < −42 dB.
- **E** filtra C. Para cada píxel, se toma la órbita relativa de la pasada usada por el mosaico actual y se calcula la mediana por polarización entre los días 180 y 37 previos al inicio de la ventana. Se requiere una caída media de al menos 2 dB respecto de ambas medianas. Si hay menos de cuatro días válidos de historial se conserva la decisión de C.
- **F** recupera las detecciones de C que E descartó si la suma fue inferior a −42 dB en al menos dos días distintos de la misma órbita en los 36 días previos al inicio. Esto indica recurrencia y no permite estimar una duración continua.
- **G** añade a F los píxeles con historial suficiente que cumplen suma < −39 dB y caída media ≥3 dB. Los insumos temporales de radar son estrictamente anteriores al ciclo actual.

### Reproducción

Ejecutar `python resumen.py`, `python grafico.py` y `python -m unittest -q` en esta carpeta, con la biblioteca estándar de Python 3. Los insumos se extrajeron de las líneas TIME5 de los registros de GitHub Actions. El reprocesamiento satelital requiere acceso a Earth Engine.

- [areas.json](areas.json) contiene áreas en km². full es el área elegible con VH, common exige el par de polarizaciones y paired incorpora la referencia óptica. history y recent miden disponibilidad de cuatro días históricos y dos recientes en la parte comparable. repeat indica recurrencia de la señal oscura y fallback indica el área de C con historial insuficiente.
- [fechas.csv](fechas.csv) y [medias.csv](medias.csv) expresan métricas como fracciones entre 0 y 1 y superficies en km². IoU es intersección sobre unión. Precisión y sensibilidad dividen la intersección por agua radar y óptica respectivamente. Sesgo es superficie radar menos óptica. El error absoluto se calcula antes de promediar. Las razones sin denominador quedan vacías.
- [diferencias.csv](diferencias.csv) contiene diferencias entre métodos y los extremos del promedio al quitar una fecha por turno. No son intervalos de confianza.
- [cambios.csv](cambios.csv) separa el área que se retira o agrega en cada paso según lo que indicaba el óptico.

Fuentes del procesamiento: Copernicus Sentinel-1 y Sentinel-2, MERIT Hydro, JRC Global Surface Water, geometría y rutinas del proyecto Paraná.
