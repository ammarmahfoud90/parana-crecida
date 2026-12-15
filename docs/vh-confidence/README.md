# Corrientes–Goya | Confianza experimental del radar

**La clasificación ayuda a decidir dónde revisar imágenes. Descartar la clase baja eliminaría agua corroborada por ambos sensores.** El 10 de noviembre de 2026 el óptico indicó agua en 152,0 de los 194,8 km² comparables de esa clase. El 25 de agosto de 2020 apenas lo hizo en 0,8 de 781,3 km².

![Distribución espacial y porcentaje de superficie por clase](map.png)

## Resultados y mapas para QGIS

Cada fecha enlaza al GeoTIFF. Las columnas de confianza muestran **coincidencia con agua óptica / cobertura óptica** dentro de la clase, ambas en porcentaje. Por ejemplo, 50,5 / 9,1 significa que solo pudo contrastarse el 9,1 % de esa clase y la mitad de esa parte coincidió. Los km² son detecciones fuera de la máscara permanente antes de comparar con Sentinel‑2.

| Cierre y GeoTIFF | Serie original (km²) | Mapa (km²) | Baja | Media | Alta |
|---|---:|---:|---:|---:|---:|
| [25/08/2020](2020-08-25.tif) | 1.031,1 | 1.045,0 | 0,1 / 88,2 | 19,4 / 34,9 | 50,5 / 9,1 |
| [16/05/2021](2021-05-16.tif) | 54,2 | 64,3 | 10,9 / 21,1 | 52,9 / 31,8 | 67,3 / 71,4 |
| [16/09/2025](2025-09-16.tif) | 141,8 | 151,6 | 1,1 / 61,7 | 15,2 / 25,8 | 79,2 / 13,1 |
| [26/05/2026](2026-05-26.tif) | 119,1 | 128,4 | 8,7 / 99,8 | 33,8 / 99,5 | 85,7 / 99,6 |
| [17/10/2026](2026-10-17.tif) | 214,4 | 225,6 | 11,3 / 1,1 | 36,1 / 0,6 | 97,7 / 0,6 |
| [10/11/2026](2026-11-10.tif) | 1.388,9 | 1.403,2 | 78,0 / 39,2 | 91,7 / 39,6 | 94,9 / 79,0 |

El orden baja, media y alta se mantuvo en la superficie comparable de las seis fechas. Solo tres fechas alcanzaron al menos 20 % de cobertura en cada clase y solo el 26 de mayo de 2026 superó el 40 % en las tres. **El 17 de octubre no permite sacar conclusiones sobre el corredor**, con apenas 1,8 km² comparables en total. En mayo de 2021 la grilla supera en aproximadamente 19 % a la serie original. Reconciliar ambos cálculos es prioritario antes de publicar superficies por clase.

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

La grilla geográfica tiene un paso de 60 m nominales en el ecuador. Se calculó el área por latitud en WGS84. La clasificación usa celdas binarias por centro de píxel y la serie publicada utiliza una reducción regional de Earth Engine. Las diferencias exactas no se han aislado. Se conservan ambas mediciones sin reescalar.

[Tabla de áreas y cobertura](agreement.csv) · [Ejecución en Earth Engine](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49608675157) · [Código](../../scripts/vh_confidence.py)

El flujo ejecuta `python -m scripts.vh_confidence AAAA-MM-DD` con Earth Engine, SciPy y Rasterio. Cada JSON contiene la fecha de cierre, pares de código y área en km², y celdas de resumen. Las últimas tres cifras del código indican cobertura (9 incierta), clase y contraste óptico (0 sin par, 1 sin agua, 2 agua). La parte entera de dividir por 1000 contiene indicadores de conexión (8), repetición (4), franja angular (2) y falta de algún ciclo anterior (1). Las celdas guardan latitud sur y longitud oeste multiplicadas por 40 y las áreas baja, media y alta. Desde la raíz, `python -m scripts.summarize_confidence` y `python -m scripts.plot_confidence` regeneran la tabla y la figura sin conexión usando los JSON y Matplotlib.

[Dynamic World V1](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This dataset is produced for the Dynamic World Project by Google in partnership with National Geographic Society and the World Resources Institute. Contains modified Copernicus Sentinel data (2020–2026).
