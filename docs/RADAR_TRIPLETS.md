# Paraná | ¿Sirve observar el radar antes y después?

[Curvas ampliadas](radar-triplets.svg) · [Datos por clase](radar-triplets.json) · [Código](../scripts/radar_triplets.py) · [Ejecución](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49372217307)

**No descartar automáticamente los píxeles que ya eran oscuros.** En los ocho pares, esa condición fue más frecuente donde ambos sensores indicaron agua que donde solo la indicó el radar. La clasificación actual se mantiene.

![Curvas por tramo, fecha óptica y polarización](radar-triplets.svg)

## Qué se midió

Se retomaron los ocho casos del [diagnóstico de errores](RADAR_ERRORS.md), fuera del agua permanente. Se conservaron píxeles con observaciones duales a −24, 0 y +24 días UTC, con la misma órbita relativa y sentido de paso en el centro del píxel. El día 0 corresponde a la pasada que aporta el píxel al mosaico, a lo sumo tres días antes o después de Sentinel-2. El filtrado espacial puede incorporar vecinos de otras pasadas. Las fechas laterales no garantizan condiciones previas al inicio ni posteriores al fin de una crecida.

Los grupos se definen en el día 0. FP indica agua solo según VH y TP agua según VH y el MNDWI óptico. Se usa VH < −25 dB para definir señal oscura. Los porcentajes se calculan dentro de cada clase y caso. Las cifras en dB son medias espaciales de dB ponderadas por área. No representan la conversión a dB de la potencia media.

| Tramo | Fecha óptica | FP oscuros antes | TP oscuros antes | FP oscuros solo al centro | TP oscuros solo al centro | IoU original | IoU sin oscuros previos |
|---|---|---:|---:|---:|---:|---:|---:|
| Posadas – Itá Ibaté | 2017-06-23 | 75,2 % | 80,8 % | 19,0 % | 7,9 % | 0,410 | 0,090 |
| Itá Ibaté – Corrientes | 2017-06-23 | 70,5 % | 91,4 % | 18,4 % | 4,2 % | 0,394 | 0,040 |
| La Paz – Paraná | 2018-01-22 | 18,7 % | 74,0 % | 57,5 % | 10,3 % | 0,492 | 0,129 |
| Paraná – Villa Constitución | 2018-01-22 | 33,1 % | 87,0 % | 57,9 % | 6,2 % | 0,617 | 0,081 |
| Posadas – Itá Ibaté | 2018-02-03 | 48,8 % | 74,9 % | 42,6 % | 12,9 % | 0,407 | 0,105 |
| Posadas – Itá Ibaté | 2023-03-09 | 32,6 % | 48,9 % | 62,1 % | 33,8 % | 0,203 | 0,129 |
| Corrientes – Goya | 2023-03-12 | 30,5 % | 42,0 % | 57,1 % | 28,0 % | 0,104 | 0,077 |
| Posadas – Itá Ibaté | 2023-03-29 | 7,4 % | 73,1 % | 82,9 % | 11,7 % | 0,357 | 0,099 |

## Pruebas sobre el área común

Se conservó aproximadamente entre el 99,7 % y el 100 % de la superficie de cada comparación. Una razón de 1,00001 refleja diferencias numéricas de borde entre reducciones. Los resultados se promedian por caso, sin sumar superficies solapadas. Los filtros se aplican únicamente a detecciones de la máscara actual. Un TP eliminado pasa a FN. El IoU se recalcula como TP retenidos / (TP originales + FN originales + FP retenidos).

| Filtro exploratorio | IoU medio | Casos con mejora |
|---|---:|---:|
| Actual, sin filtro adicional | 0,373 | — |
| Descartar píxeles oscuros 24 días antes | 0,094 | 0/8 |
| Exigir una caída de VH de al menos 3 dB desde la pasada previa | 0,073 | 0/8 |
| Descartar píxeles oscuros solo en el centro | 0,370 | 3/8 |

El último filtro requiere conocer la pasada futura. Mejoró los tres casos de marzo de 2023 y empeoró los otros cinco. El resultado depende del episodio y de la cantidad de agua correctamente identificada que se pierde. La selección de los positivos ya exige VH oscuro al centro, por lo que un mínimo en la curva no demuestra un cambio hidrológico.

## Una señal para investigar

El 12 de marzo de 2023 en Corrientes–Goya los promedios centrales de VH fueron −25,97 dB en FP y −25,94 dB en TP. En VV fueron −17,35 y −23,18 dB. La media VV de los TP fue más negativa en los ocho casos. Las medias no describen el solapamiento entre píxeles. La combinación fija de bandas ya ensayada [aumentó los FP en este mismo caso](RADAR_ERRORS.md). Conviene contrastar distribuciones y tasas de error antes de establecer otro corte.

## Diccionario de datos

En el JSON, area se expresa en km², vh y vv en dB. Los sufijos before, center y after corresponden a −24, 0 y +24 días. Las demás variables por clase son fracciones del área. dark_both exige oscuridad en ambas fechas laterales, all_dark en las tres y only_center_dark solo en el día 0. drop_3db requiere una caída de al menos 3 dB desde la fecha previa y dip_3db exige además recuperación de al menos 3 dB en la posterior. Las clases tn y fn representan negativos coincidentes y agua solo óptica. coverage divide la superficie de las tres pasadas por la superficie histórica del caso.

Reproducir con `python -m scripts.radar_triplets` desde la raíz con Earth Engine autenticado. Este análisis reutiliza observaciones conocidas y no constituye una validación nueva.
