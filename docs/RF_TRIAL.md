# Paraná | Primera evaluación temporal de Random Forest

[Resultados de las 24 comparaciones](rf-trial.json) · [Código](../scripts/rf_trial.py) · [Ejecución de Earth Engine](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49378976029)

**Decisión.** Mantener el algoritmo publicado y usar la suma VV + VH como referencia para nuevos ensayos. En la muestra principal el bosque tuvo mayor IoU que la combinación fija en 2 de 16 pares, y menor error absoluto de superficie en 5 de 16. La suma tuvo mayor IoU que el método actual en 13 casos, aunque en la última ventana no lo superó en promedio.

## Resultados sobre la misma superficie fuera del agua permanente

| Método | IoU | Precisión | Sensibilidad | Sesgo (km²) | Error absoluto medio (km²) |
|---|---:|---:|---:|---:|---:|
| VH < −25 dB y HAND ≤ 10 m | 0,396 | 0,743 | 0,475 | −95,71 | 107,88 |
| VV + VH < −42 dB y HAND ≤ 10 m | 0,421 | 0,777 | 0,489 | −104,63 | 105,47 |
| Random Forest | 0,408 | 0,780 | 0,468 | −116,69 | 116,71 |

Cada par tramo–ventana tiene igual peso. La referencia es agua óptica según Sentinel-2 (MNDWI > 0), sujeta a errores. El sesgo es el área estimada menos la óptica. Un signo negativo indica subestimación respecto de esa referencia. Se calcularon las métricas a 60 m con áreas de píxel sobre observaciones comunes. No sumar los tramos porque se superponen.

| Fin de ventana | Pares | IoU actual | IoU suma | IoU bosque | Error actual (km²) | Error suma (km²) | Error bosque (km²) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 20/04/2026 | 4 | 0,372 | 0,414 | 0,407 | 63,98 | 57,42 | 56,12 |
| 30/08/2026 | 6 | 0,355 | 0,395 | 0,391 | 40,50 | 36,02 | 44,46 |
| 04/12/2026 | 6 | 0,453 | 0,453 | 0,426 | 204,53 | 206,95 | 229,36 |

El 28 de noviembre, fecha óptica de la última ventana, el bosque subestimó el área en los seis tramos. En Goya–La Paz la referencia indicó 1.019,89 km², frente a 561,58 km² del bosque. Al excluir la última ventana, el IoU medio de la suma fue 0,403 y el del bosque 0,397.

## Diseño y límites

- Se fijaron 15 pares de entrenamiento de 2017, 2018, 2023 y 2024. Muestreo aleatorio de hasta 1.200 píxeles por par, con 16.784 muestras en total y 710 de agua (4,23 %). Sin balanceo. Esta baja proporción es una hipótesis para estudiar la subestimación.
- Se utilizó el clasificador smileRandomForest de Earth Engine con 100 árboles, 3 variables por división, mínimo de 4 muestras por hoja, fracción de muestreo de 0,65, máximo de 128 nodos y semilla 173. Entradas: VH, VV, suma, diferencia VV menos VH, HAND, pendiente de MERIT Hydro y cambios de VH y VV respecto de 24 días antes. No se utilizó una pasada posterior. El bosque recibe HAND como variable continua.
- La referencia óptica se usa como etiqueta y para determinar dónde evaluar. Se exige una diferencia de hasta tres días con el radar central. La pasada anterior requiere igual órbita relativa y sentido de paso. Se excluye el agua permanente con la definición histórica del proyecto, que incorpora datos hasta 2021. El ensayo es retrospectivo.
- Se reservaron seis tramos por cada una de cuatro ventanas de doce días. La elección del día óptico prioriza 60 % de cobertura y luego la superficie común aproximada a 200 m. La selección final exige 1.000 km² comunes a 60 m, disponibles también en la pasada previa, e IoU definido para los tres métodos. La estimación preliminar y la superficie final difieren mucho en varios casos y no son intercambiables. Conviene revisar la selección del día con la máscara temporal completa en un ensayo posterior.
- Seis pares quedaron sin superficie común, uno tuvo cobertura limitada y uno IoU indefinido. Septiembre de 2025 quedó fuera por completo. Los 16 pares restantes corresponden a tres ventanas de 2026, no a 16 crecidas independientes. Las fechas del ensayo están separadas del entrenamiento del bosque. Los tramos se repiten y el umbral VH del proyecto se había calibrado en octubre de 2026, por lo que diciembre puede compartir condiciones hidrológicas con esa calibración.
- Antes de ajustar más parámetros, evaluar en nuevos episodios si una selección distinta del umbral de probabilidad o un muestreo estratificado recuperan agua omitida sin elevar demasiado los falsos positivos. Reservar esas nuevas fechas antes del ajuste.

## Detalle de la muestra principal

| Tramo | Fecha óptica | Área común km² | IoU VH | IoU suma | IoU bosque | Sesgo bosque km² |
|---|---|---:|---:|---:|---:|---:|
| corrientes_goya | 2026-04-10 | 4547,0 | 0,487 | 0,520 | 0,511 | -31,4 |
| goya_la_paz | 2026-04-10 | 5822,8 | 0,346 | 0,390 | 0,380 | -56,9 |
| la_paz_parana | 2026-04-10 | 4233,8 | 0,305 | 0,356 | 0,355 | -58,4 |
| parana_villa_constitucion | 2026-04-10 | 6779,2 | 0,348 | 0,389 | 0,381 | -77,8 |
| posadas_ita_ibate | 2026-08-25 | 2476,9 | 0,217 | 0,286 | 0,329 | 0,2 |
| ita_ibate_corrientes | 2026-08-23 | 4293,9 | 0,333 | 0,350 | 0,355 | -24,2 |
| corrientes_goya | 2026-08-23 | 6640,0 | 0,471 | 0,504 | 0,489 | -53,2 |
| goya_la_paz | 2026-08-23 | 5134,4 | 0,321 | 0,355 | 0,332 | -68,8 |
| la_paz_parana | 2026-08-23 | 3437,0 | 0,373 | 0,402 | 0,370 | -68,8 |
| parana_villa_constitucion | 2026-08-23 | 6774,7 | 0,413 | 0,474 | 0,470 | -51,6 |
| posadas_ita_ibate | 2026-11-28 | 2656,5 | 0,264 | 0,241 | 0,238 | -216,0 |
| ita_ibate_corrientes | 2026-11-28 | 4662,1 | 0,423 | 0,419 | 0,414 | -244,2 |
| corrientes_goya | 2026-11-28 | 6669,2 | 0,524 | 0,546 | 0,514 | -312,3 |
| goya_la_paz | 2026-11-28 | 5574,8 | 0,476 | 0,504 | 0,465 | -458,3 |
| la_paz_parana | 2026-11-28 | 2051,6 | 0,323 | 0,370 | 0,310 | -37,8 |
| parana_villa_constitucion | 2026-11-28 | 1805,1 | 0,710 | 0,639 | 0,615 | -107,6 |

Ejecutar `python -m scripts.rf_trial` con el entorno de Earth Engine del proyecto. El modelo se entrena en memoria. El archivo JSON conserva recuentos de entrenamiento y métricas, no los pesos del modelo. Cada registro de entrenamiento contiene la clave del tramo, fin de ventana, número de muestras y número de muestras de agua.
