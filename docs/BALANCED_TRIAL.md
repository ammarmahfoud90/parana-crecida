# Paraná | Muestreo balanceado y umbrales de Random Forest

[Resultados completos](balanced-trial.json) · [Tabla por tramo](balanced-trial.csv) · [Código](../scripts/balanced_trial.py) · [Ejecución en Earth Engine](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49422418305)

**Recomendación.** Mantener el sitio sin cambios. El bosque con muestreo original y corte 0,50 es el candidato para evaluar superficie. La mejora respecto de la suma fija varió entre ventanas y el [primer ensayo](RF_TRIAL.md) favoreció la suma. El balanceo 1:1 empeoró el resultado con ambos cortes ensayados frente a la suma.

## Prueba temporal en 2026

Cada uno de los 19 pares tramo–ventana pesa lo mismo. Los seis métodos usan el mismo conjunto de píxeles a 60 m fuera del agua permanente. La referencia óptica es MNDWI > 0 de Sentinel-2 sobre píxeles despejados. La precisión y la sensibilidad miden el acuerdo con esa referencia. Los errores en km² se refieren a la superficie comparable de cada par. El sesgo es el área estimada menos la óptica. El MAE es el promedio del error absoluto.

| Método y corte | IoU | Precisión | Sensibilidad | Sesgo km² | MAE km² |
|---|---:|---:|---:|---:|---:|
| VH actual | 0,321 | 0,481 | 0,517 | 5,27 | 17,70 |
| Suma VV + VH | 0,364 | 0,550 | 0,546 | -0,32 | 18,04 |
| Bosque original · 0,50 | 0,377 | 0,576 | 0,538 | -3,72 | 13,24 |
| Bosque original · 0,70 | 0,383 | 0,701 | 0,473 | -17,56 | 20,30 |
| Bosque balanceado · 0,50 | 0,132 | 0,140 | 0,792 | 298,91 | 298,91 |
| Bosque balanceado · 0,95 | 0,350 | 0,516 | 0,559 | 5,22 | 22,54 |

La combinación fija exige VV + VH < −42 dB y HAND ≤ 10 m. El método actual exige VH < −25 dB y HAND ≤ 10 m. El bosque original con corte 0,50 superó a la suma en IoU en 13 de 19 comparaciones y redujo el error absoluto en 9 de 19. Su menor MAE se explica por el tamaño de las mejoras, especialmente en marzo.

### Error absoluto medio por ventana, en km²

| Fin de ventana | Pares | VH | Suma | Original 0,50 | Original 0,70 | Balanceado 0,50 | Balanceado 0,95 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2026-01-26 | 6 | 5,02 | 4,23 | 4,98 | 8,31 | 207,66 | 6,04 |
| 2026-03-15 | 6 | 28,68 | 25,94 | 14,34 | 7,58 | 378,23 | 37,36 |
| 2026-06-19 | 3 | 5,48 | 9,58 | 10,66 | 20,08 | 406,43 | 10,34 |
| 2026-10-05 | 4 | 29,43 | 33,23 | 25,89 | 57,52 | 236,18 | 34,22 |

Con corte 0,50, el balanceo elevó el área media de agua coincidente de 24,48 a 37,34 km². Los falsos positivos aumentaron de 18,91 a 308,68 km² por par. Al elevar el corte balanceado a 0,95, bajaron a 27,46 km². En el bosque original el corte 0,70 redujo los falsos positivos a 9,09 km², pero las omisiones aumentaron de 22,63 a 26,65 km².

## Diseño

1. **Entrenamiento de 2017 a 2024.** Se repitieron los 15 casos del primer ensayo. La muestra original incluyó 710 observaciones de agua entre 16.784. La estratificada incluyó 600 de agua y 600 de tierra por caso, 18.000 en total. Cambiaron la proporción de clases, la selección de píxeles y el tamaño de la muestra. El ensayo evalúa ese conjunto de cambios.
2. **Modelo.** Dos bosques de 100 árboles con los mismos parámetros y ocho variables del primer ensayo, incluidos los cambios de VV y VH en 24 días hacia atrás. La salida MULTIPROBABILITY de la clase 1 se usó como puntuación de agua. Los cortes representan votos y no probabilidades de inundación calibradas. El bosque original se volvió a entrenar y se aplicó la regla de voto ≥ 0,50, que puede diferir de la decisión categórica anterior en empates.
3. **Ajuste con julio y noviembre de 2025.** Once de doce pares alcanzaron 1.000 km². Se maximizó el IoU medio para cada bosque entre 19 cortes de 0,05 a 0,95. Los resultados fueron 0,70 y 0,95, con IoU de ajuste de 0,348 y 0,304. El segundo llegó al extremo superior de la búsqueda. No se conoce el óptimo fuera de la grilla. Los cortes se fijaron antes de evaluar 2026.
4. **Prueba.** Cuatro ventanas de doce días en seis tramos entre Posadas y Villa Constitución. Se excluyeron cinco pares con menos del 60 % de cobertura óptica. Los 19 restantes superaron 1.000 km² comunes. Las ventanas no comparten las fechas de entrenamiento ni ajuste del bosque. Los tramos sí se repiten y los corredores se solapan. Las 19 comparaciones no representan 19 crecidas independientes. El método VH de referencia se había ajustado con datos de octubre de 2026.
5. **Alcance.** Los resultados son retrospectivos, sin verificación de campo ni validación espacial externa. El promedio de superficie óptica en las áreas comunes fue de 47,11 km² por par. Una nueva evaluación en crecidas extensas debería mantener fijos los cortes y separar los resultados por magnitud de la superficie observada.

## Reproducción

Ejecutar `python -m scripts.balanced_trial` desde el repositorio con Earth Engine autenticado. El JSON contiene los tamaños de las muestras, curvas de ajuste y resultados por par. Las filas de entrenamiento registran tramo, fin, total original, agua original, total balanceado y agua balanceada. Las curvas de ajuste siguen orden ascendente de corte. Los sufijos tuned indican los cortes elegidos con 2025. El CSV contiene las 114 evaluaciones con suficiente cobertura.
