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
