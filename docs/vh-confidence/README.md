# Corrientes–Goya | Confianza experimental del radar

[Explorar los mapas en el sitio](https://ammarmahfoud90.github.io/parana-crecida/flood.html#confianza)

**Las seis superficies coinciden con la serie histórica** al conservar la grilla de origen y el peso de borde. No se modificaron las observaciones históricas ni el umbral. Las clases ayudan a priorizar la inspección. El 10 de noviembre de 2026 Sentinel‑2 detectó agua en 150,8 de los 194,0 km² comparables de confianza baja. Descartar automáticamente esa clase eliminaría agua corroborada por ambos sensores.

![Distribución espacial y porcentaje de superficie por clase](map.png)

## Resultados y mapas para QGIS

Cada fecha enlaza al GeoTIFF. Las tres últimas columnas muestran **coincidencia con agua óptica / cobertura óptica**, en porcentajes dentro de cada clase. Las áreas corresponden al radar fuera de la máscara permanente antes de comparar con Sentinel‑2.

| Cierre y GeoTIFF | Mapa anterior (km²) | Mapa corregido y serie (km²) | Baja | Media | Alta |
|---|---:|---:|---:|---:|---:|
| [25/08/2020](2020-08-25.tif) | 1.045,0 | 1.031,1 | 0,1 / 88,3 | 17,7 / 34,5 | 35,9 / 7,8 |
| [16/05/2021](2021-05-16.tif) | 64,3 | 54,2 | 14,1 / 22,4 | 46,9 / 29,5 | 58,5 / 72,4 |
| [16/09/2025](2025-09-16.tif) | 151,6 | 141,8 | 1,1 / 61,1 | 14,7 / 26,0 | 73,6 / 10,2 |
| [26/05/2026](2026-05-26.tif) | 128,4 | 119,1 | 9,1 / 99,7 | 32,6 / 99,5 | 84,3 / 99,6 |
| [17/10/2026](2026-10-17.tif) | 225,6 | 214,4 | 10,6 / 1,2 | 31,6 / 0,7 | 98,7 / 0,5 |
| [10/11/2026](2026-11-10.tif) | 1.403,2 | 1.388,9 | 77,8 / 39,1 | 91,6 / 39,5 | 95,0 / 79,2 |

La coincidencia aumentó de baja a media y de media a alta en las seis fechas. Solo tres tuvieron al menos 20 % de cobertura en cada clase y solo el 26 de mayo de 2026 superó el 40 % en las tres. El 17 de octubre apenas se pudieron comparar 1,8 km², por lo que sus porcentajes no permiten evaluar el corredor completo.

## Cómo se asignan las clases

Cada píxel con agua de radar fuera de la máscara permanente comienza en cero. El puntaje es una hipótesis fijada [antes de obtener los cruces](https://github.com/ammarmahfoud90/parana-crecida/commit/6875d65eb00db1ae8bb9ed037596d1e1549e41f9). Las clases ordenan detecciones para revisión. No son probabilidades calibradas ni niveles de alerta.

| Evidencia | Puntos |
|---|---:|
| Camino de agua de radar hasta agua permanente detectada a menos de 500 m del eje HydroRIVERS, admitiendo diagonales | +2 |
| Agua de radar en al menos uno de los dos ciclos previos de 12 días | +1 |
| Agua o vegetación inundada en la cobertura anterior | +1 |
| Cultivo o suelo desnudo en la cobertura anterior | −1 |
| Incidencia desde 44° inclusive hasta menos de 45° | −1 |

Con cero puntos o menos se asigna confianza baja, con un punto media y con dos o más alta. Las demás coberturas y los factores desconocidos suman cero. La repetición puede corresponder a un error persistente. La conexión es continuidad de píxeles de un mosaico de varias fechas y puede interrumpirse por vegetación o por el límite del recorte. No prueba circulación de agua ni origen fluvial.

Se conserva la detección VH inferior a −25 dB con mediana espacial, HAND de hasta 10 m y máscara permanente JRC del proyecto. Se usa la [cobertura previa](../vh-cover/README.md) de Dynamic World, con al menos dos observaciones y 60 % de votos en 45 días anteriores al período óptico. El ángulo corresponde al píxel central de la pasada. Las conexiones se calcularon en la grilla completa antes de excluir el agua permanente.

## Comprobación óptica

Para cada detección se buscó la imagen válida de Sentinel‑2 más cercana a la pasada de radar dentro de ±3 días, priorizando la fecha anterior en empates. Se usaron SCL 4 a 6, margen de 60 m y MNDWI > 0. La imagen de contraste no interviene en el puntaje. Dynamic World también utiliza Sentinel‑2, aunque con fechas anteriores. La coincidencia mide la proporción del radar comparable con agua óptica. No evalúa agua omitida por el radar. Las diferencias entre fechas, las nubes y la vegetación pueden afectar la comparación.

Los cierres de agosto de 2020 y noviembre de 2026 ya participaron en la exploración de factores. Las otras cuatro fechas quedaron fuera de esos cruces, aunque algunas corresponden a episodios relacionados. La selección no es aleatoria. Conviene evaluar otros tramos y eventos completos antes de considerar cambios en producción.

## Archivos y reproducción

Los GeoTIFF están en EPSG:4326. En QGIS usar valores únicos con 1 baja, 2 media y 3 alta. El valor 0 queda sin clasificar e incluye el agua permanente, superficies sin detección y zonas sin observación. No se debe interpretar como terreno seco.

La grilla usa la proyección de la máscara histórica a 60 m con su origen nativo, heredado de MERIT/Hydro. La primera versión partía de 0° de longitud y latitud. Desplazar la grilla cambia qué píxeles de radar y agua permanente coinciden. Para el 16/05/2021 la medición pasó de 64,339 a 54,244 km² al alinear las celdas. Al ponderar el recorte del corredor quedó en 54,181 km², igual a la reducción histórica a tres decimales.

El cálculo suma el área de Earth Engine para las celdas interiores. Dentro de los 160 m del borde recupera la contribución de cada píxel mediante el mismo reductor regional que la serie. Es una franja de cálculo, no una exclusión. El GeoTIFF guarda categorías. Para superficies exactas usar el CSV, ya que contar píxeles enteros en QGIS omite el peso de borde. El proceso se detiene si el total corregido difiere más de 0,001 km² de la reducción regional. [Control de las seis fechas](balance.csv).

Para regenerar las vistas del sitio ejecutar `python -m scripts.render_confidence` con Pillow y DejaVu Sans. Se dibuja la categoría más frecuente entre las detecciones de cada bloque de 5 × 5 píxeles. La tabla usa la resolución original.

[Tabla de áreas y cobertura](agreement.csv) · [Ejecución en Earth Engine](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49612926859) · [Código](../../scripts/vh_confidence.py)

El flujo ejecuta `python -m scripts.vh_confidence AAAA-MM-DD` con Earth Engine, SciPy y Rasterio. Cada JSON contiene la fecha de cierre, pares de código y área en km², y celdas de resumen. Las últimas tres cifras del código indican cobertura (9 incierta), clase y contraste óptico (0 sin par, 1 sin agua, 2 agua). La parte entera de dividir por 1000 contiene indicadores de conexión (8), repetición (4), franja angular (2) y falta de algún ciclo anterior (1). Las celdas guardan latitud sur y longitud oeste multiplicadas por 40 y las áreas baja, media y alta. Desde la raíz, `python -m scripts.summarize_confidence` y `python -m scripts.plot_confidence` regeneran la tabla y la figura sin conexión usando los JSON y Matplotlib.

[Dynamic World V1](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This dataset is produced for the Dynamic World Project by Google in partnership with National Geographic Society and the World Resources Institute. Contains modified Copernicus Sentinel data (2020–2026).
