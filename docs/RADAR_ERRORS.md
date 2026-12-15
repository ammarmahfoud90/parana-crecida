# Dónde difieren Sentinel-1 y Sentinel-2 en el Paraná

[Mapa ampliado](radar-errors.svg) · [Celdas para QGIS](radar-errors.csv) · [Diagnóstico por clase](radar-diagnostics.json) · [Ejecución](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49370133755)

**El umbral VH explica casi todas las omisiones de enero de 2018 en el algoritmo.** El filtro de relieve por sí solo explica menos del 0,05 % en cada uno de los dos tramos. En marzo de 2023, las detecciones exclusivas del radar se concentran en superficies clasificadas como no vegetadas. Esto indica dónde inspeccionar imágenes y probar correcciones. No identifica por sí solo la causa física.

![Desacuerdos en ocho comparaciones](radar-errors.svg)

## Lectura de los mapas

Son los ocho casos principales del [ensayo histórico](HISTORICAL_FLOODS.md). Se excluyó el agua permanente. La referencia es MNDWI > 0 de Sentinel-2. Un falso positivo (FP) es agua según el radar y tierra según esa referencia. Un falso negativo (FN) es el caso inverso. Los dos sensores pueden equivocarse. Los puntos muestran km² por celda de 0,1°, calculados a 60 m sobre el área común. La posición representa el centro de la celda, no un píxel individual. Cada panel usa la fecha óptica. Los corredores pueden solaparse y las fechas se repiten. No se deben sumar como superficie del río.

En QGIS, importar el CSV como texto delimitado por comas, X = lon, Y = lat, EPSG:4326. Filtrar por tramo y fecha_s2. Las columnas fp_vh y fn_vh corresponden al mapa. Las columnas fp_vv_vh y fn_vv_vh corresponden a la suma de bandas con umbral −42 dB. Todas las áreas son km². Para tasas locales, dividir por area_km2 y revisar la cobertura antes de interpretar celdas pequeñas.

## Tres comprobaciones

1. **La Paz–Paraná y Paraná–Villa Constitución, 22 de enero de 2018.** El radar omitió 243,87 y 278,78 km², respectivamente. Solo 0,064 y 0,128 km² habrían pasado el umbral VH y fueron bloqueados exclusivamente por HAND > 10 m. Las demás omisiones tenían VH ≥ −25 dB. En el 80,3 % y 71,4 % de lo omitido, la clase óptica SCL 6 también indica agua. Ambas clasificaciones ópticas comparten sensor. El desfase dominante fue un día. Con VV + VH las omisiones bajaron a 174,86 y 210,65 km².
2. **Posadas–Itá Ibaté, 9 de marzo de 2023.** De 56,96 km² detectados solo por radar, el 91,5 % corresponde a SCL 5 (superficie no vegetada), frente al 29,6 % del área que ambos métodos clasificaron como no agua. El 85,2 % de los FP quedó a 2 dB o menos del corte. Casi toda la comparación corresponde al mismo día UTC. La combinación redujo los FP a 39,60 km².
3. **Corrientes–Goya, 12 de marzo de 2023.** De 40,70 km² detectados solo por radar, el 95,5 % corresponde a SCL 5 frente al 38,6 % de los negativos coincidentes. El 88,2 % quedó a 2 dB o menos del corte. El desfase fue de tres días. Con VV + VH los FP aumentaron a 48,94 km² aunque los FN bajaron de 10,43 a 6,35 km². El IoU puede mejorar al mismo tiempo que empeora la superficie estimada.

## Hipótesis y límites

Las superficies lisas pueden devolver poca energía al radar. El agua con oleaje puede devolver más. SCL 5 no determina rugosidad, humedad, cultivo ni material. No se midieron viento ni estado superficial. Hay que inspeccionar imágenes de alta resolución y la evolución temporal en las celdas marcadas antes de atribuir mecanismos. Evitar descartar toda la clase SCL 5 o relajar HAND de forma generalizada.

Los diagnósticos por clase se expresan en km². Las columnas de cada fila pueden superponerse. near_vh indica ±2 dB alrededor de −25 dB, near_optical indica |MNDWI| ≤ 0,1, hand_block_only requiere VH < −25 dB y HAND > 10 m. lag_0 a lag_3 son días UTC absolutos del píxel central antes del filtro espacial. Los bordes con máscaras parciales pueden causar pequeñas diferencias entre subtotales. blend_water indica cuánto de cada clase se marcaría como agua con la combinación fija.

[Clasificación SCL de Sentinel-2](https://custom-scripts.sentinel-hub.com/custom-scripts/sentinel-2/scene-classification/) · [Código del diagnóstico](../scripts/radar_errors.py)

Para reproducir, ejecutar `python -m scripts.radar_errors` con el entorno de Earth Engine del proyecto. El script verifica áreas FP y FN de ambos algoritmos contra el archivo histórico con una tolerancia de 0,02 km² por tramo y fecha.

## Errores por cobertura

En [Superficie](https://ammarmahfoud90.github.io/parana-crecida/flood.html), elegí el tramo, la fecha óptica histórica y la clasificación. La fecha histórica se mantiene separada del ciclo reciente. Los [datos por clase](../site/data/radar_cover.json) guardan áreas en km² en el orden código, TN, FP, FN, TP. La referencia es MNDWI > 0 en la parte válida de cada par fuera del agua permanente. Se conserva la grilla de evaluación de 60 m y el desfase máximo de tres días.

- La tasa de falsa detección es FP / (TN + FP). Responde qué fracción del área sin agua según el óptico clasificó el radar como agua. La comisión usa otro denominador, FP / (TP + FP).
- La tasa de omisión es FN / (TP + FN). Mide qué fracción del agua óptica quedó fuera de la máscara radar.
- La diferencia de área es FP − FN. Dos errores grandes pueden compensarse. Revisá también las bases en km² antes de interpretar porcentajes.

### Clase de escena el día de la comparación

El [archivo de diagnósticos](radar-diagnostics.json) separa vegetación, superficies sin vegetación y agua mediante [SCL](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED). En los ocho pares la tasa de falsa detección fue mayor sobre SCL 5 que sobre SCL 4. En Corrientes–Goya el 12 de marzo de 2023 fue del 4,55 % frente al 0,06 %. Las áreas de referencia sin agua fueron 854,9 y 1296,5 km² respectivamente. SCL y MNDWI usan la misma imagen y pueden discrepar. Una clase de escena no identifica por sí sola el uso del suelo.

### Cobertura anterior a la ventana

Para cada píxel se toma una etiqueta por día UTC disponible de [Dynamic World](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1) en los 90 días anteriores al inicio de la ventana radar. Se combinan mediante mosaico las teselas de un mismo día. Se exige una mayoría estricta y al menos tres días con etiqueta. El código 9 conserva las áreas sin mayoría o sin suficientes días. Las clases 0–8 siguen el catálogo. Es una descripción previa elegida para este análisis. Puede incluir agua estacional o una fase previa de la crecida. El producto también depende de Sentinel-2.

**Resultados por episodio**

- El 9 de marzo de 2023, en Posadas–Itá Ibaté, los pastos concentraron 32,98 de los 56,96 km² exclusivos del radar. La tasa de falsa detección fue 2,66 % en pastos y 3,91 % en cultivos. El 12 de marzo en Corrientes–Goya fueron 19,64 de 40,70 km² y tasas de 2,45 % y 3,76 %, respectivamente. Estas comparaciones se refieren a esas dos clases. Las clases minoritarias pueden tener tasas mayores con muy pocos píxeles.
- El 22 de enero de 2018, el 88,7 % del área omitida en La Paz–Paraná y el 84,8 % en Paraná–Villa Constitución ya tenía agua como clase predominante en los días previos. Conviene revisar la señal VH y el desfase en esas áreas antes de atribuir las omisiones al monte inundado. La máscara de agua permanente y la mayoría de los 90 días previos usan definiciones distintas.
- En junio de 2017 el 85,6 % de Posadas–Itá Ibaté y el 100 % de Itá Ibaté–Corrientes quedaron indeterminados. Se conservan para mostrar la falta de información. No son adecuados para generalizar por cobertura.

Los casos corresponden a cinco tramos con fechas repetidas. Las proporciones son descriptivas. La distribución de coberturas, el desfase, la mezcla de píxeles y la respuesta del índice óptico pueden explicar parte de las diferencias. No se ajustó el umbral de producción.

Para reproducir el cruce, ejecutar `RADAR_PRIOR_COVER=1 python -m scripts.radar_errors` en el entorno Earth Engine del proyecto. Cada caso debe reproducir el área común, los FP, FN y TP históricos con una tolerancia de 0,02 km². La [corrida](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49470801246) guarda la matriz en `prior-cover.json`.

[Dynamic World, CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This dataset is produced for the Dynamic World Project by Google in partnership with National Geographic Society and the World Resources Institute. Se agregaron etiquetas diarias y se calcularon superficies por clase.

[Comparación de omisiones, señal VH/VV y viento horario por pasada](RADAR_WIND.md)
