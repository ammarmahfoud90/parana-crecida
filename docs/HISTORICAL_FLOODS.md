# Validación histórica de VV + VH en el Paraná

[Datos de las 48 combinaciones](historical-floods.json) · [Código](../scripts/historical_floods.py) · [Ejecución en Earth Engine](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49368436115)

**Decisión.** Conservar la máscara publicada. La suma de VV y VH mejora la coincidencia espacial en los ocho pares con cobertura suficiente, pero el error de superficie empeora en dos. La evidencia sigue siendo escasa para cambiar todos los tramos.

## Diseño previo a la ejecución

Se fijaron dos ventanas de 12 días por episodio y seis tramos desde Posadas hasta Villa Constitución. Las ocho ventanas preceden a las del [experimento exploratorio](POLARIZATIONS.md). La separación es temporal. Los corredores se solapan y algunas imágenes se comparten entre tramos.

| Episodio | Finales de ventana | Contexto hidrológico |
|---|---|---|
| Junio de 2017 | 18 y 30 de junio | [INA, evolución en Corrientes y Goya](https://www.ina.gob.ar/archivos/alerta/hidro_21_06_2017.pdf) |
| Enero y febrero de 2018 | 1 y 13 de febrero | [Informe del INA difundido por el ICAA, alerta en Goya](https://www.corrienteshoy.com/info-general/situacion-hidrologica-de-los-rios-parana-y-uruguay.htm) |
| Junio de 2019 | 8 y 20 de junio | [INA, máximo mensual en Goya y descenso posterior](https://www.ina.gov.ar/archivos/alerta/Escenario2019julio.pdf) |
| Marzo de 2023 | 19 y 31 de marzo | [INA, onda de crecida ordinaria](https://www.ina.gov.ar/archivos/alerta/informe_complementario_2023-03-19.pdf) |

Las fechas dan contexto regional. La fase de la crecida puede variar entre tramos. Los niveles de los puertos no validan por sí solos la extensión del agua.

Se compararon VH < −25 dB y VV + VH < −42 dB (suma de valores en dB), ambos con HAND ≤ 10 m, fuera de la máscara de agua permanente del proyecto. La referencia fue Sentinel-2 con MNDWI > 0 y clases SCL 4 a 6. Se exigió coincidencia del día de radar entre métodos y hasta tres días de diferencia con la imagen óptica. El mosaico y el filtrado espacial pueden incluir observaciones de días cercanos.

Para cada ventana se dio prioridad a los días con al menos 60 % de cobertura óptica y se eligió el de mayor superficie comparable estimada a 200 m, con desempate por fecha más temprana. Se aplicó la misma selección a ambos métodos antes de calcular sus métricas. Este criterio difiere del piloto, que elegía el día más despejado. La evaluación principal exigió también 1.000 km² comunes fuera del agua permanente, medidos a 60 m. Cada par aporta igual peso. El IoU es la intersección dividida por la unión del agua detectada. El sesgo es el área de radar menos la óptica. El MAE promedia los valores absolutos de ese sesgo.

## Resultados principales

| Episodio | Pares | IoU VH | IoU VV + VH | MAE VH (km²) | MAE VV + VH (km²) |
|---|---:|---:|---:|---:|---:|
| 2017 | 2 | 0,401 | 0,449 | 33,69 | 29,48 |
| 2018 | 3 | 0,504 | 0,622 | 168,21 | 120,68 |
| 2019 | 0 | — | — | — | — |
| 2023 | 3 | 0,221 | 0,266 | 23,36 | 22,38 |
| **Total** | **8** | **0,372** | **0,445** | **80,26** | **61,02** |

| Tramo | Fecha óptica | Área común (km²) | IoU VH | IoU VV + VH | Sesgo VH (km²) | Sesgo VV + VH (km²) |
|---|---|---:|---:|---:|---:|---:|
| posadas_ita_ibate | 2017-06-23 | 5769,58 | 0,409 | 0,459 | -28,60 | -21,37 |
| ita_ibate_corrientes | 2017-06-23 | 4856,41 | 0,394 | 0,438 | -38,78 | -37,58 |
| la_paz_parana | 2018-01-22 | 3702,64 | 0,490 | 0,628 | -232,90 | -163,28 |
| parana_villa_constitucion | 2018-01-22 | 6312,37 | 0,616 | 0,703 | -268,48 | -196,58 |
| posadas_ita_ibate | 2018-02-03 | 1171,99 | 0,405 | 0,535 | -3,25 | -2,20 |
| posadas_ita_ibate | 2023-03-09 | 2887,66 | 0,202 | 0,259 | 39,03 | 22,47 |
| corrientes_goya | 2023-03-12 | 2172,35 | 0,104 | 0,153 | 30,28 | 42,59 |
| posadas_ita_ibate | 2023-03-29 | 2472,73 | 0,355 | 0,387 | 0,78 | 2,07 |

## Alcance y sensibilidad

- De 48 combinaciones, 8 fueron principales, 18 tuvieron cobertura limitada, 12 carecieron de superposición en las fechas seleccionadas, 7 no tuvieron imágenes ópticas, 2 no tuvieron radar dual y en 1 el IoU fue indefinido para un método.
- Sin 2018, el IoU medio pasó de 0,293 a 0,339 y el MAE de 27,49 a 25,22 km². Dos tramos del 22 de enero de 2018 explican gran parte del beneficio en superficie.
- En las 18 comparaciones limitadas el IoU pasó de 0,299 a 0,306, pero el MAE aumentó de 31,76 a 32,50 km². En las 26 con IoU definido para ambos métodos, mejoró el IoU en 21 y bajó el error absoluto en 13.
- Cuatro de los ocho pares principales corresponden a Posadas–Itá Ibaté. Goya–La Paz quedó sin resultados principales. No se ensayó el Delta. No corresponde extrapolar a todo el río ni interpretar las áreas como inundación total. El óptico también puede omitir agua bajo vegetación.
- Próxima prueba sugerida para Corrientes–Goya y Goya–La Paz: priorizar nuevos episodios con buena coincidencia temporal y revisar espacialmente los falsos positivos antes de decidir el cambio.
