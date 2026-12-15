# Corrientes–Goya | ¿Qué detectó el radar en agosto de 2020?

**La interpretación de 1.031,1 km² como inundación fluvial resulta poco defendible.** La mayor parte de la superficie que pudimos comparar con Sentinel‑2 corresponde a detecciones exclusivas del radar sobre superficies que el clasificador óptico marcó como no vegetadas. El desacuerdo se concentra en la franja oriental. No contamos con observaciones de campo que permitan atribuirlo a un tipo de suelo o a un mecanismo físico específico.

![Comparación de agua coincidente, detección exclusiva del radar y falta de referencia óptica en la franja Corrientes–Goya](map.svg)

[Comparación posterior con otras once ventanas y cinco umbrales de radar](../vh-check/README.md)

## Qué se pudo contrastar

En la [serie histórica](../corrientes-goya/history/corridor.csv), la superficie fuera de la máscara permanente pasó de 439,9 km² al 1 de agosto a 664,8 al 13 y 1.031,1 al 25. Bajó a 637,9 al 6 de septiembre. La altura media de Corrientes en los días de adquisición del tercer ciclo fue 1,55 m y la de Goya fue 1,48 m.

**Dos cálculos de superficie.** Para analizar la continuidad se reconstruyó una grilla binaria de 60 m nominales. Dio 1.045,0 km² fuera de la máscara permanente, 13,9 km² más que la serie histórica (+1,35 %). Volver a sumar en esa grilla con los pesos de la máscara y el área de píxel de Earth Engine reprodujo 1.045,0. La [revisión posterior](../vh-confidence/README.md) identificó un origen de grilla diferente y el efecto de las celdas de borde. El mapa corregido reproduce los 1.031,1 km² de la serie. Las tablas siguientes corresponden a la grilla, sin reescalar. El dato histórico permanece intacto.

| Desfase máximo | Radar con referencia (km²) | Coincidencia en agua (km²) | Solo radar (km²) | Radar sin referencia (km²) |
|---|---:|---:|---:|---:|
| Mismo día | 25,5 | 0,0 | 25,5 | 1.019,5 |
| 1 día | 25,5 | 0,0 | 25,5 | 1.019,5 |
| 3 días | 814,9 | 9,8 | 805,1 | 230,2 |
| 5 días | 976,3 | 56,3 | 920,0 | 68,8 |

Con ±3 días se pudo evaluar el 78,0 % de las detecciones de radar. Dentro de esa parte, el **98,8 %** no coincidió con agua óptica. Solo 0,98 km² de los 805,1 km² de desacuerdo quedaron cerca del corte óptico (|MNDWI| ≤ 0,1). La clase SCL 5 abarcó 799,2 km², el 99,3 % del desacuerdo. SCL y MNDWI proceden de la misma imagen. El área detectada exclusivamente por Sentinel‑2 fue 4,0 km².

La comparación a ±3 días cubrió solo el sector de la pasada del 21. Las escenas del 15 no aportaron detecciones externas finales en este mosaico. Permitir ±5 días agregó parte de la pasada del 14 y el desacuerdo bajó al 94,2 % de lo emparejado. Las tolerancias se superponen. Los 9,8 km² de coincidencia no constituyen una estimación del total inundado.

## Lluvia y conexión

Durante los 30 días previos a la ventana, IMERG estimó 14,61 mm en promedio en el corredor. El mayor acumulado diario medio fue de 7,11 mm el 24 de julio. Entre el 14 y el 21 de agosto las medias diarias redondeadas fueron de 0,00 mm. Los 0,54 mm del ciclo corresponden al 24 y 25, después de las tres pasadas. La lluvia local contemporánea tiene poco respaldo como explicación del salto.

De los 1.045,0 km², 35,6 km² tuvieron continuidad visible con el cauce usando cuatro vecinos y 37,3 km² con ocho (3,6 %). De los 805,1 km² exclusivos del radar, 799,6 km² carecían de ese camino incluso aceptando diagonales. La falta de continuidad visible, por sí sola, no prueba que una superficie esté seca.



## Ángulo de incidencia

Al repetir el cruce a ±3 días con la reducción regional de producción, la suma por ángulo reprodujo **1.031,1 km²**. Se pudieron contrastar **810,3 km²** (78,6 %). Sentinel‑2 indicó agua en 7,3 km² y no la indicó en **803,0 km²** (99,1 % de lo comparable). Quedaron 220,8 km² sin referencia. El resultado coincide en lo sustancial con la grilla del mapa.

De esos 803,0 km², **766,5 km²** corresponden a la pasada del 21 con ángulos de 44° a menos de 45°. Esa franja también aportó la mayor superficie comparable. Para tener en cuenta su tamaño, dentro de la clase óptica no vegetada (SCL 5) con MNDWI ≤ 0, el radar indicó agua en el 27,7 % de la superficie entre 44° y 45°, frente al 10,0 % entre 45° y 46°. Entre 43° y 44° fue el 37,9 %, sobre apenas 11,1 km² de esa clase. Son sectores distintos. El ángulo, la cobertura del terreno y la ubicación varían juntos, de modo que este episodio no permite aislar una causa.

**Recomendación.** Conservar el dato y marcar el episodio para revisión. Antes de modificar el umbral de VH, comparar los mismos sectores en otras pasadas con distinto ángulo, altura hidrométrica similar y referencia óptica cercana. Evaluar también qué agua real se perdería con el cambio.

## Cómo se midió

- **Radar.** Se usó el mismo método de la [serie histórica](../corrientes-goya/history/README.md) con Sentinel‑1 GRD, mosaico del 14 al 25 de agosto inclusive, mediana espacial, VH inferior a −25 dB y HAND de hasta 10 m. Se descontó la misma máscara permanente de JRC. El área se sumó en una grilla geográfica con paso de 60 m en el ecuador, corrigiendo por latitud en WGS84. El recorte por centro de píxel puede diferir del peso fraccionario en los bordes del cálculo histórico.
- **Referencia óptica.** Se asignó el día UTC de la escena VH del píxel central antes del filtro. Se buscó el día válido más cercano en [Sentinel‑2 SR Harmonized](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED) entre el 9 y el 26 de agosto. En caso de empate se eligió el día anterior. Se admitieron las clases SCL 4–6, retirando un borde de 60 m alrededor de píxeles excluidos. Se promedió B3 a la grilla de B11 y se exigió MNDWI > 0 con denominador positivo. La selección por cercanía no depende de si el índice detectó agua.
- **Continuidad espacial.** Se etiquetaron componentes de agua radar dentro del corredor antes de retirar el agua permanente. Se consideró conectado un componente que toca agua radar permanente a menos de 500 m del eje HydroRIVERS. Se compararon cuatro y ocho vecinos. Un camino de píxeles de diferentes fechas puede unir zonas que nunca estuvieron simultáneamente conectadas. Vegetación, puentes, cauces angostos y el borde del dominio pueden cortar un camino real. La prueba no mide circulación, dirección del flujo ni conexión subterránea.
- **Lluvia.** Se usó [GPM IMERG V07](https://developers.google.com/earth-engine/datasets/catalog/NASA_GPM_L3_IMERG_V07) sobre el corredor, con acumulación de tasas de media hora en UTC. Se verificaron 48 imágenes por día en el total de cada intervalo. Las medias diarias se redondearon a 0,01 mm. La grilla de aproximadamente 11 km no resuelve cada bajo ni descarta lluvia localizada o aportes desde fuera del corredor.

## Datos y reproducción

[Totales](areas.csv) · [Cruces por desfase, conexión y pasada](pairs.csv) · [Celdas geográficas](cells.csv) · [Lluvia diaria](daily.csv) · [Percentiles espaciales de lluvia](rain.csv)

Las áreas están expresadas en km². En la tabla de cruces, cada tolerancia acumula los días incluidos. Para cada tolerancia, `all` es el total, `linked` y `other` separan la continuidad con ocho vecinos, y 14, 15 y 21 separan las pasadas. No sumar los distintos desgloses. `tp`, `fp` y `fn` indican acuerdo en agua, solo radar y solo óptico. `near_fp` indica solo radar con |MNDWI| ≤ 0,1. En las celdas, `south` y `west` son los límites inferior y occidental en grados, con paso 0,05° y referencia EPSG:4326.

El [flujo de GitHub](../../.github/workflows/august-2020.yml) ejecuta `python -m scripts.august_2020 rain` y `python -m scripts.august_2020 optical` mediante Earth Engine. Con los dos artefactos JSON en la raíz, ejecutar `python -m scripts.archive_august_2020` y después `python -m scripts.plot_august_2020` con Matplotlib instalado.


[Control de pesos](weighted.csv) · [Ángulos](angles.csv) · [Ejecución de óptica y lluvia](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49547253483) · [Ejecución por ángulo](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49548749885)

Para reproducir el desglose, ejecutar `python -m scripts.august_angle` en el mismo entorno. El archivo `angle.json` contiene la cabecera, las filas del CSV y el total regional de control. El código 2144 indica el día 21 y un ángulo desde 44° hasta menos de 45°. `paired` incluye toda la superficie comparable fuera de la máscara permanente, incluso los negativos de ambos sensores. `tn_scl5` indica los negativos de ambos con SCL 5.
