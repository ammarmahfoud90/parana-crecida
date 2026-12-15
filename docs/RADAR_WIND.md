# Viento y omisiones de Sentinel-1 en el Paraná

**En esta muestra el viento regional no explica de manera consistente las omisiones.** En tres de nueve grupos comparables la pendiente de omisión fue positiva. En seis fue negativa. Los grupos corresponden a ocho pares históricos y varios comparten la misma pasada. No se puede deducir que el viento mejore la detección.

En la pasada del 21 de enero de 2018 a las 09 UTC, comparada con Sentinel-2 del día 22, los dos tramos respondieron en sentido opuesto.

| Tramo | Viento a 10 m (m/s) | Agua óptica (km²) | Omisión |
|---|---:|---:|---:|
| La Paz–Paraná | 0 a <1 | 212,64 | 57,03 % |
| La Paz–Paraná | 1 a <2 | 276,21 | 44,38 % |
| Paraná–Villa Constitución | 1 a <2 | 549,24 | 37,09 % |
| Paraná–Villa Constitución | 2 a <3 | 193,06 | 38,82 % |

Se muestran las clases de al menos 5 km² en esa hora. Incluso con vientos inferiores a 2 m/s hubo omisiones importantes. El resultado orienta la próxima revisión hacia la geometría de adquisición y la comparación de las mismas zonas en diferentes pasadas.

## Sensibilidad de las pendientes

Cada columna mide el cambio por un intervalo de 1 m/s. Las omisiones se expresan en puntos porcentuales y las señales en dB. El mínimo de superficie se aplica al denominador de cada columna por separado.

| Selección | Omisión total | Omisión del subgrupo | VH del subgrupo | VV del subgrupo |
|---|---:|---:|---:|---:|
| Todas las clases comparables | −5,58 | −5,02 | −0,34 | +0,33 |
| Mínimo 1 km² | −5,60 | −5,13 | −0,35 | +0,33 |
| Mínimo 5 km² | −5,59 | −4,98 | −0,33 | +0,35 |
| Sin el 22 de enero de 2018, sin mínimo | −8,54 | −8,02 | −0,55 | −0,10 |

Con el mínimo de 5 km² solo quedan cuatro grupos comparables. La pendiente de VV cambia de signo al retirar enero de 2018. Ese comportamiento impide usar VV como evidencia firme de oleaje en estos episodios.

**Control de bordes.** La [corrida de Earth Engine](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49472171177) conserva 1564,785 km² de agua óptica sumados entre comparaciones, con repeticiones espaciales. Para evitar mezclar etiquetas horarias en bordes de escenas se usó una máscara binaria al asignar la pasada. Al revisar el día UTC resultante, cinco filas sumaban 0,236 km² con más de tres días de desfase. Se conservan en el archivo para auditar los totales y se excluyen de la tabla del sitio y de las pendientes.

## Cómo se hizo la comparación

1. Se mantuvieron los [ocho pares históricos](RADAR_ERRORS.md) de cinco tramos, la referencia MNDWI > 0, la exclusión de agua permanente, la grilla de 60 m y el desfase máximo de tres días. La omisión es el área de agua óptica sin detección radar dividida por el área de agua óptica.
2. A cada píxel central del mosaico VH se le asignó la hora UTC más cercana al inicio de la escena Sentinel-1. Se usó la velocidad a 10 m de [ERA5-Land](https://developers.google.com/earth-engine/datasets/catalog/ECMWF_ERA5_LAND_HOURLY), calculada como √(u² + v²) en la celda del reanálisis, de unos 11 km. Las clases de 1 m/s incluyen el límite inferior y excluyen el superior. El registro de viento representa una celda regional. Muchos píxeles comparten el mismo viento.
3. El subgrupo de agua con mayor acuerdo óptico requiere SCL 6, MNDWI > 0,1, HAND ≤ 10 m y coincidencia de las marcas temporales de los mosaicos VH y dual. Las dos clasificaciones ópticas proceden de la misma imagen. Este filtro de sensibilidad no aporta validación independiente.
4. Se estima una pendiente descriptiva ponderada por área, con intercepto propio por tramo, fecha óptica y hora radar UTC. Se centra la clase de velocidad respecto de su media ponderada dentro de cada grupo. Se divide la suma de productos entre velocidad centrada y área omitida por la suma de cuadrados de velocidad centrada ponderada por área óptica. Se aplica el mismo cálculo a las medias en dB de VH y VV en el subgrupo. Solo contribuyen grupos con dos o más clases de viento. La variación es espacial dentro de la pasada y puede reflejar diferencias de superficie y geometría.
5. Se repite al exigir al menos 1 o 5 km² por clase y al retirar el episodio de enero de 2018. Son controles exploratorios de sensibilidad. Las pasadas compartidas, la dependencia espacial y los pocos episodios impiden interpretar los píxeles como réplicas independientes.

## Qué queda sin medir

El [viento puede modificar la señal radar sobre el agua](https://ntrs.nasa.gov/citations/20210021450). Faltan mediciones de oleaje y rugosidad, dirección del viento respecto de la pasada, longitud de agua libre en la dirección del viento y control por ángulo de incidencia. VH interviene directamente en el umbral de −25 dB. VV aporta otra observación de la misma escena y tampoco mide la rugosidad de forma directa. El umbral de producción se conserva.

## Reproducción

Ejecutar `python -m scripts.radar_wind` en el entorno Earth Engine del proyecto. El flujo verifica las horas contra el catálogo de escenas y comprueba que el agua óptica y las omisiones reproduzcan los valores históricos con tolerancia de 0,02 km² por caso. En [los datos archivados](../site/data/radar_wind.json), las cuatro áreas se expresan en km². Las tres sumas finales se dividen por el área del subgrupo para recuperar las medias de VH, VV y desfase absoluto. Ejecutar `python -m scripts.wind_summary` para recalcular las pendientes, el número de pendientes positivas y el total comparable.

Datos derivados de Copernicus Climate Change Service (C3S), [ERA5-Land hourly data from 1950 to present](https://doi.org/10.24381/cds.e2161bac). El análisis y sus conclusiones son responsabilidad del proyecto.
