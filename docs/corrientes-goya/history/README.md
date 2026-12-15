# Corrientes–Goya | Altura y superficie de agua abierta, 2016–2026

**La relación lineal del último año no se sostiene con la misma intensidad en el registro largo.** En Corrientes el coeficiente de Pearson baja de 0,87 en el [piloto de 31 ventanas](../README.md) a 0,55 en 206 ventanas emparejadas. Las 31 forman parte de las 206. La superficie es la que Sentinel-1 clasificó como agua fuera de la máscara permanente. Incluye posibles detecciones erróneas y agua desconectada del río.

![Altura de Corrientes, superficie del corredor y zona fija en tres paneles](history.svg)

[Corredor completo](corridor.csv) · [Zona fija](fixed68.csv) · [Alturas diarias INA](daily.csv) · [Resultados por año y episodio](summary.json)

## ¿Sirve un único valor de km² por metro?

| Estación | r histórico | Pendiente descriptiva (km²/m) | r hasta septiembre de 2026 | r entre cambios consecutivos |
|---|---:|---:|---:|---:|
| Corrientes | 0,545 | 114,25 | 0,507 | 0,153 |
| Goya | 0,526 | 126,34 | 0,494 | 0,105 |

Las diferencias entre ventanas contiguas se calcularon solo para 196 pares separados por 12 días. La relación entre cambios es mucho más débil que entre niveles. Las dos estaciones se comparan con la misma superficie y cada una tiene su propio cero.

Como prueba retrospectiva, se ajustó una recta con las 175 ventanas emparejadas anteriores al piloto y se estimaron las 31 del piloto. El error absoluto medio fue **277,5 km² en Corrientes y 284,2 km² en Goya**. Usar siempre la mediana de las 175 áreas dio 267,6 km². La recta tampoco mejora esa referencia sencilla. En dos ventanas de Corrientes y una de Goya se excedió la altura máxima del ajuste. El piloto ya se conocía al diseñar la comparación. No es una validación prospectiva.

## Un caso para revisar

[Diagnóstico de agosto de 2020 con mapa, comparación óptica, continuidad y lluvia](../../august-2020/README.md)

La ventana del 14 al 25 de agosto de 2020 tuvo 1.031,1 km² fuera de la máscara permanente con 1,55 m en Corrientes. El 29 de octubre de 2026 la cifra fue 1.043,4 km² con 7,33 m. La semejanza de superficie con alturas tan distintas justifica revisar primero las imágenes de 2020, la coincidencia con agua óptica, la lluvia local y la conexión con el cauce. El dato se mantuvo en el cálculo. Una discrepancia con la escala no demuestra un error del sensor.

## Cobertura y dos series separadas

Se evaluaron 332 ventanas completas de 12 días del 08/01/2016 al 04/12/2026 sobre la grilla del piloto. La extracción de [alturas INA](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49542806115) recuperó 3.992 lecturas por estación entre el 15/12/2015 y el 14/12/2026, con días adicionales para los desfases. Se aplicó el validador del proyecto y se omitieron lecturas sospechosas. En el archivo diario, si ninguna estación tiene lectura, la fecha está ausente.

| Dominio | Sin escenas | Cobertura inferior a 95 % con escenas | Aptas para área | Con altura en todas las fechas de adquisición por estación |
|---|---:|---:|---:|---:|
| Corredor de 9.474 km² | 19 | 104 | 209 | 206 |
| Zona fija de 3.759 km² | 36 | 4 | 292 | 288 |

- **[Corredor](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49542506195)**. Se reprodujeron los 31 totales, superficies externas y fechas de adquisición del piloto. Entre los cierres del 11/01/2022 y del 19/05/2025 inclusive no se alcanzó el mínimo. En 2022–2024 las escenas VH disponibles corresponden a la órbita relativa 68 y cubren aproximadamente el 39 % del tramo cuando hay observaciones.
- **[Zona fija](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49543066233)**. Se tomó como referencia la huella válida de la órbita 68 del 7 al 18 de enero de 2023, dentro del hueco. Se usó solo esa órbita durante todo el período y se exigió cubrir el 95 % de la huella. Se recuperaron 86 ventanas emparejadas de 2022–2024 para esta zona. Las dos series se superponen y no se suman.
- **Comparación en 188 ventanas comunes**. En Corrientes, r es 0,568 para el corredor y −0,169 para la zona fija. En Goya, 0,553 y −0,177. Cambian el dominio, la composición de las pasadas y en ocasiones las fechas de adquisición. La comparación no aísla el efecto de la órbita. El 25/08/2020 la zona fija registró 838,1 km² y el 29/10/2026 registró 137,8 km². No se extrapolaron esos valores al tramo entero.

## Episodios, tiempos e incertidumbre

Se agruparon días de Corrientes al menos tan altos como el percentil 90 del período (5,076 m), separando episodios cuando transcurrieron más de 30 días entre excedencias. Es un criterio exploratorio y carece de significado oficial. A cada ventana se asignó el sexto día contado desde su fin, es decir, el cierre menos cinco días. Se distinguieron 11 episodios, 7 con alguna ventana emparejada en el corredor. El primero y el último tocan los límites temporales del análisis. Hay como máximo cuatro ventanas por episodio en el corredor. Con el criterio del piloto (±10 cm entre subida y bajada) solo se encontró un par en Corrientes y ninguno en Goya dentro del mismo episodio. No alcanza para estimar histéresis.

Se promediaron las alturas de los días de adquisición distintos sin ponderar por superficie. Si falta algún día requerido, no se imputa. Al usar −6, −3, 0, +3 y +6 días sobre las mismas 201 ventanas, la mayor r de ambas escalas aparece en cero y los valores son próximos. Un signo positivo usa alturas anteriores. Estos compuestos no permiten identificar con precisión el tiempo de propagación.

Se usó la máscara actual de Sentinel-1 VH inferior a −25 dB y HAND de hasta 10 m a 60 m, con cobertura a 200 m y exclusión del agua permanente según JRC. La definición incorpora el año 2021 aun en ventanas anteriores, de modo que el estudio es retrospectivo. Como control adicional, al retirar ventanas con detección del cauce inferior al 90 % de la mediana histórica de cada dominio, quedan 167 pares del corredor y r baja a 0,452 en Corrientes y 0,420 en Goya. Esta sensibilidad no sustituye el contraste con una referencia óptica.

## Cómo reproducirlo

Desde la raíz con Python 3.12, ejecutar `python -m scripts.history_response` para regenerar los dos CSV y el resumen. Para la figura, instalar Matplotlib y ejecutar `python -m scripts.plot_history_response`. Los insumos satelitales [del corredor](grid.jsonl) y [de la zona fija](fixed68.jsonl) incluyen las observaciones parciales para auditar el descarte. Solo los CSV aplican el filtro antes de mostrar áreas. Las filas sin área válida quedan vacías en las columnas de superficie.

Para repetir la medición en Earth Engine, usar [el flujo de extracción](../../../.github/workflows/history-grid.yml) con los dominios `full` y `fixed68` por separado. Cada ejecución entrega cuatro partes JSONL intercaladas. Concatenar y ordenar cada conjunto por `end`. El archivo de [alturas](../../../.github/workflows/stage-area.yml) contiene las series 26261 y 26265 en el campo `stages`. Los datos remotos pueden revisarse posteriormente.
