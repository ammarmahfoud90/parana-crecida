# Corrientes–Goya | ¿Dónde aparece agua solo en el radar?

**El suelo desnudo tuvo la mayor proporción de desacuerdo entre las coberturas terrestres. Los cultivos acumularon la mayor superficie entre las clases identificadas.** El orden suelo desnudo, cultivos y pastizales se repitió en las ocho ventanas. Esta comparación describe asociaciones. No demuestra que una cobertura cause una detección equivocada.

![Detección exclusiva del radar según cobertura previa y fecha](rates.svg)

[Mapas de confianza por cobertura, ángulo, conexión y repetición](../vh-confidence/README.md)

## Cómo interpretar los porcentajes

Fuera de la máscara permanente, se tomó la superficie donde Sentinel‑2 no indicó agua y se calculó qué proporción clasificó como agua Sentinel‑1. El denominador cambia con la clase. Las áreas suman observaciones de ocho fechas y pueden contar un lugar varias veces.

| Cobertura previa | Solo radar, km² acumulados | Proporción | Sin las tres fechas de 2020 |
|---|---:|---:|---:|
| Suelo desnudo | 103,1 | 40,8 % | 28,3 % |
| Cultivos | 447,2 | 19,4 % | 6,7 % |
| Pastizales | 392,4 | 2,9 % | 0,8 % |
| Vegetación inundada | 12,7 | 2,1 % | 1,9 % |

De los 1.780,6 km² acumulados de detección exclusiva del radar, 514,4 km² (28,9 %) quedaron con cobertura previa incierta. En agosto de 2020 fueron 369,2 de 802,7 km². Asignarlos al suelo desnudo sesgaría la interpretación. **SCL 5 en la fecha del contraste no identifica el uso previo del suelo.** Por ejemplo, 444,5 de los 447,2 km² exclusivos del radar sobre cultivos previos pertenecían a esa clase óptica no vegetada durante el cruce.

El patrón también aparece al separar la franja de 44° a menos de 45°. Dentro de ella las proporciones fueron 51,1 % en suelo desnudo, 25,3 % en cultivos y 3,8 % en pastizales. En el resto fueron 36,4 %, 9,7 % y 1,4 %. El ángulo cambia junto con la ubicación y las fechas disponibles. No se controlaron la humedad superficial, la rugosidad ni el estado de los cultivos.

## Qué agua podría perderse al endurecer el umbral

Aquí cambia el denominador. Entre los píxeles donde Sentinel‑2 sí indicó agua, el radar también la detectó en el **93,8 % dentro de la máscara permanente** y en el **59,4 % de las posibles apariciones recientes**. Estas últimas son detecciones ópticas fuera de la máscara permanente sobre áreas clasificadas antes como árboles, pastizales, cultivos, arbustos, construcciones o suelo desnudo. Son candidatas a agua temporal. Para confirmar la duración faltaría verificar su desaparición posterior. En la clase previa de vegetación inundada el radar omitió el 43,3 % del agua óptica fuera de la máscara permanente.

**Recomendación.** Mantener la serie actual y probar una marca de revisión en suelo desnudo y cultivos. Antes de retirar detecciones, contrastar los mismos lugares con imágenes ópticas anteriores y posteriores, tanto en bajante como en crecida. Incluir sitios donde ambos sensores indican agua para medir cuánto se perdería. Las dos fuentes ópticas comparten Sentinel‑2, por lo que conviene sumar evidencia independiente.

## Método y trazabilidad

Se seleccionaron seis bajantes y dos fechas de mayor altura con referencia óptica de los [cruces exploratorios](../vh-check/README.md) y la [prueba por ángulo](../vh-holdout/README.md). Se incluyeron anomalías conocidas, por lo que las proporciones no estiman la frecuencia histórica de error. Se mantuvieron el corredor, la mediana espacial VH, el umbral de −25 dB, HAND ≤ 10 m y el par óptico válido más cercano a ±3 días de cada pasada, con MNDWI > 0. Se separó el agua permanente con la [máscara JRC del proyecto](../../src/parana_crecida/floodwater.py), también para medir la coincidencia dentro de ella.

La cobertura antecedente es la moda de etiquetas de [Dynamic World V1](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1) en los 45 días anteriores al inicio de la búsqueda óptica, desde 48 hasta 4 días antes del inicio del ciclo inclusive. Se exigieron al menos dos observaciones válidas y el 60 % de votos. Estos criterios exploratorios miden estabilidad de etiquetas, no probabilidad de acierto. Se conserva la categoría incierta. La grilla de cálculo es la de 60 m nominales del proyecto. Una etiqueta de cobertura puede no representar todos los componentes del píxel.

La reducción agrupada exige que las bandas del cruce compartan píxeles válidos. Respecto de las sumas anteriores por bandas separadas, la diferencia absoluta máxima por fecha fue 0,84 km² en solo radar y 2,46 km² en coincidencia. La causa exacta de esas diferencias queda abierta. No se reescalaron los datos.

[Resumen](cover.csv) · [Por fecha](dates.csv) · [Por fecha y ángulo](angles.csv) · [Ejecución de Earth Engine](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49607050157)

En los CSV, `permanent` y `angle44` valen 1 dentro de la máscara o franja correspondiente. `neither`, `optical_only`, `radar_only` y `both` son km². `radar_only_scl5` es un subconjunto de `radar_only`. Las tasas dividen solo radar por el área sin agua óptica o por el área de radar según el encabezado. La última divide solo óptico por el total de agua óptica. Sin denominador se deja vacío.

El [flujo](../../.github/workflows/vh-cover.yml) ejecuta `python -m scripts.vh_cover AAAA-MM-DD` por cierre. Los JSON guardan pares de código y área. De izquierda a derecha, los seis dígitos con ceros iniciales representan máscara permanente, franja angular, etiqueta de cobertura (9 incierta), SCL 5, radar y óptico. Desde la raíz, ejecutar `python -m scripts.summarize_cover` y `python -m scripts.plot_cover` con Matplotlib para regenerar las tablas y la figura sin conexión.

Dynamic World V1 · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [Brown y colaboradores, 2022](https://doi.org/10.1038/s41597-022-01307-4). This dataset is produced for the Dynamic World Project by Google in partnership with National Geographic Society and the World Resources Institute. Contains modified Copernicus Sentinel data (2020–2026).
