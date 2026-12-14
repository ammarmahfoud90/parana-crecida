# ¿Cuánto aporta VV para revisar las detecciones de VH?

[Gráficos ampliados](radar-distributions.svg) · [Distribuciones conjuntas](radar-bins.json) · [Procesamiento](../scripts/radar_distributions.py) · [Ejecución](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49375227166)

**Mantener la máscara actual.** VV separa mejor las distribuciones en siete de ocho casos. Sin embargo, el corte adicional de VV elegido con otros años empeoró el IoU medio de 0,373 a 0,349 y aumentó el error absoluto medio de superficie de 80,66 a 92,75 km².

![Histogramas y dispersión por tramo y fecha](radar-distributions.svg)

## Qué se está comparando

Son los ocho casos del [análisis temporal](RADAR_TRIPLETS.md), con las mismas restricciones de cobertura y órbita. Se estudia solo el área que la máscara actual ya identificó como agua fuera del cauce permanente. FP significa detección exclusiva del radar y TP detección compartida con Sentinel-2. La referencia óptica puede equivocarse. La selección inicial por VH < −25 dB restringe la distribución de VH, así que este ensayo mide el aporte adicional de VV entre los positivos actuales. No estima qué banda sería mejor por sí sola en todo el territorio.

Cada histograma se normalizó por el área de su propia clase. El solapamiento es la suma de los mínimos de ambas fracciones en cada intervalo de 0,5 dB. Cero implica separación y uno distribuciones idénticas. No es una tasa de error. La media por caso fue **69,7 % para VH y 43,8 % para VV**.

## Prueba de transferencia entre años

Para cada año se eligió, con los otros dos, la regla que maximizaba el promedio de IoU por caso. Las opciones fueron conservar todas las detecciones o exigir además VV inferior a un corte de −32 a −10 dB en pasos de 0,5 dB. En empate se prefirió la opción menos restrictiva. Los píxeles descartados dejan de contar como detecciones. Los TP descartados pasan a ser omisiones y se mantienen las omisiones originales.

| Tramo | Fecha óptica | Solap. VH | Solap. VV | Corte VV (dB) | FP eliminados | TP perdidos | IoU inicial | IoU filtrado |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| posadas_ita_ibate | 2017-06-23 | 79,5 % | 83,6 % | -18,0 | 51,6 % | 36,8 % | 0,4096 | 0,2827 |
| ita_ibate_corrientes | 2017-06-23 | 70,5 % | 65,2 % | -18,0 | 56,8 % | 22,0 % | 0,3937 | 0,3491 |
| la_paz_parana | 2018-01-22 | 74,9 % | 45,8 % | -17,5 | 59,2 % | 6,6 % | 0,4919 | 0,4643 |
| parana_villa_constitucion | 2018-01-22 | 55,1 % | 45,9 % | -17,5 | 41,7 % | 2,6 % | 0,6171 | 0,6043 |
| posadas_ita_ibate | 2018-02-03 | 75,9 % | 34,5 % | -17,5 | 49,6 % | 3,1 % | 0,4071 | 0,4066 |
| posadas_ita_ibate | 2023-03-09 | 59,6 % | 32,0 % | -14,0 | 14,4 % | 3,9 % | 0,2025 | 0,2133 |
| corrientes_goya | 2023-03-12 | 91,6 % | 16,2 % | -14,0 | 3,2 % | 0,2 % | 0,1039 | 0,1061 |
| posadas_ita_ibate | 2023-03-29 | 50,8 % | 27,4 % | -14,0 | 8,8 % | 0,2 % | 0,3572 | 0,3676 |

- Se eliminó un 35,7 % de la superficie FP y se perdió un 9,4 % de la superficie TP en promedio por caso. Los porcentajes tienen denominadores distintos. En enero de 2018 había mucha más superficie TP que FP y una pérdida porcentual pequeña podía superar el área corregida.
- Solo mejoraron los tres casos de marzo de 2023. En Corrientes–Goya, aunque VV separó bien las clases, el corte de −14 dB aprendido con 2017 y 2018 eliminó apenas el 3,2 % del área FP.
- Como referencia exploratoria, exigir VV < −17 dB en todos los casos dio IoU 0,390 y error absoluto medio 82,82 km². El mejor IoU coexistió con mayor error de superficie que el original. Esta regla exige dos condiciones simultáneas y difiere de la suma VV + VH < −42 dB evaluada anteriormente.
- Se reutilizaron casos históricos ya analizados. Las fechas dentro de cada año están correlacionadas y los corredores se superponen. Los resultados no constituyen una validación independiente para todo el río. Antes de un cambio de producción conviene contrastar un modelo conjunto con la suma fija de bandas en eventos nuevos, incluyendo las omisiones.

## Reproducción

Desde la raíz, ejecutar `python scripts/plot_distributions.py` con los archivos archivados. Para repetir el cálculo en Earth Engine, usar `python -m scripts.radar_distributions` con credenciales y las dependencias del proyecto. La ejecución comprueba que cada superficie por clase coincida con el análisis temporal dentro de 0,01 km².

Cada registro de radar-bins.json contiene tramo, fecha óptica y una lista de celdas no vacías. Cada celda guarda [clase, índice VH, índice VV, área en m²]. Los códigos 1 y 3 indican FP y TP. El índice es la parte entera por defecto del doble del valor en dB. El límite inferior inclusivo del intervalo es el índice dividido por dos. Las áreas se redondean a 0,01 m². Ningún intervalo observado llegó a los límites de codificación.
