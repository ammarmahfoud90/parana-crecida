# Corrientes–Goya | Prueba del umbral por altura y ángulo

**Mantener −25 dB en la serie publicada.** Cuando Corrientes estuvo por debajo de 2 m, aplicar −26 dB solo entre 44° y menos de 45° de incidencia mejoró la coincidencia con Sentinel‑2 en siete de ocho ventanas nuevas. El cambio mediano fue pequeño, **+0,27 puntos porcentuales**. En tres de las siete mejoras el cambio fue inferior a 0,15 puntos. La evidencia alcanza para estudiar la franja y todavía es débil para reemplazar la serie histórica.

![Cambios en la intersección sobre la unión para ocho bajantes](changes.svg)

[Análisis posterior por cobertura del suelo y ángulo](../vh-cover/README.md)

## Qué cambia en bajante

| Ajuste frente a −25 dB | Mejoró / empeoró | Cambio mediano de IoU | Solo radar retirado | Coincidencia perdida |
|---|---:|---:|---:|---:|
| −26 dB en todo el corredor | 4 / 4 | −0,85 puntos | 418,1 km² | 52,1 km² |
| −26 dB en la franja angular | 7 / 1 | +0,27 puntos | 218,0 km² | 5,0 km² |

Las ocho ventanas tuvieron entre 46 % y 96 % de cobertura óptica. En seis de ellas la regla combinada superó a la que usa solo la altura. Restringir el ajuste protegió la mayor parte de la coincidencia, aunque dejó más detecciones exclusivas del radar.

- **27/04/2020.** El ajuste localizado elevó la IoU de 26,17 % a 31,50 %. Retiró 56,5 km² exclusivos del radar y 0,54 km² coincidentes.
- **17/11/2020.** Retiró 140,4 km² exclusivos del radar, pero quedaron 321,6 km² sin confirmación óptica. La IoU apenas llegó al 5,94 %.
- **16/01/2021.** La IoU cayó de 15,11 % a 15,04 %. En esta fecha resultó más favorable endurecer el umbral en todo el corredor.

Entre las dos fechas de 2020 se concentra el 90,3 % de la superficie exclusiva del radar retirada por la regla combinada. Sin esas fechas, la mediana del cambio de IoU en las seis restantes es +0,11 puntos. El número de mejoras por sí solo exagera el alcance práctico del ajuste.

## ¿Hace falta condicionar el ajuste a la altura?

La regla combinada mantiene el umbral original por encima de 2 m. Para comprobar si esa restricción ayuda, también se calculó qué pasaría al ajustar la franja angular con cualquier altura.

Los dos controles iniciales tuvieron 0 % y 7,4 % de cobertura óptica. Por ese motivo se incorporaron [cuatro ventanas adicionales](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49605390730) sin modificar las reglas. El 14/04/2018 tampoco tuvo referencia. Los tres controles restantes alcanzaron el 20 % de cobertura.

| Cierre | Corrientes | Cobertura | Cambio de IoU al ajustar solo por ángulo |
|---|---:|---:|---:|
| 02/07/2019 | 4,86 m | 45,4 % | 0,00 puntos, sin detecciones comparables en la franja |
| 09/12/2025 | 3,00 m | 86,0 % | +0,73 puntos |
| 22/11/2026 | 6,34 m | 37,3 % | +0,07 puntos |

**La altura de 2 m como condición sigue sin respaldo suficiente.** Con el mínimo de 40 % queda un solo control informativo dentro de la franja. Además, el caso de noviembre de 2026 pertenece a la crecida ya estudiada. Conviene mantener la altura como referencia independiente y estudiar sectores fijos observados con distintos ángulos y coberturas del suelo antes de cambiar el algoritmo. Usar la altura para clasificar y luego validar con esa misma altura introduciría circularidad.

## Diseño de la prueba

Antes de calcular las coincidencias se fijaron [diez ventanas de 12 días y las reglas](https://github.com/ammarmahfoud90/parana-crecida/commit/d8d9b195edbfd80c15bf4c769abc286b2f6df061). Se eligieron ocho bajantes de distintas fechas y dos controles con alturas intermedias en la [serie histórica](../corrientes-goya/history/corridor.csv). Luego se agregaron los cuatro controles indicados arriba. Ninguna ventana se superpone con las [doce exploratorias](../vh-check/README.md). El 27/03/2026 está a solo dos ciclos del 03/03/2026. Varias fechas pertenecen a una bajante prolongada. La separación es temporal y parcial, sin garantía de independencia entre episodios. Los dos controles iniciales sirven para comprobar la activación de la regla, sin validar su comportamiento en crecidas extremas.

| Política | Altura media de Corrientes < 2 m | Desde 2 m |
|---|---|---|
| Fija (`fixed`) | −25 dB | −25 dB |
| Por altura (`stage`) | −26 dB | −25 dB |
| Combinada (`joint`) | −26 dB solo en la franja | −25 dB |
| Por ángulo (`angle`) | −26 dB solo en la franja | −26 dB solo en la franja |

La franja cubre ángulos de incidencia de Sentinel‑1 desde 44° inclusive hasta 45° exclusive. Fuera de ella, o si falta el ángulo, las reglas angulares mantienen −25 dB. Se exige VH estrictamente menor al corte. La altura corresponde a los días de adquisición. Los 2 m constituyen una hipótesis de trabajo. Las reglas combinada y angular son idénticas en las ocho bajantes. Allí solo se puede medir qué aporta restringir el ajuste a una franja frente a aplicarlo en todo el corredor.

Se mantuvieron la mediana espacial, HAND ≤ 10 m y la exclusión del agua permanente. Para cada píxel se buscó Sentinel‑2 válido a ±3 días de la pasada del píxel central de radar, con preferencia por la fecha anterior en empates, SCL 4 a 6, margen de 60 m y MNDWI > 0 como referencia de agua. El ángulo, la ubicación y el tipo de superficie varían juntos. Las comparaciones no permiten atribuir la discrepancia al ángulo como causa física.

**Lectura de las cifras.** La cobertura indica qué porcentaje del radar a −25 dB pudo contrastarse. La IoU es el área coincidente dividida por la unión de los dos sensores, sobre los mismos píxeles válidos para cada regla. Una IoU mayor indica más coincidencia. La referencia óptica también puede equivocarse. Se conservan fechas con poca cobertura en el archivo y se comparan los resultados con los dos mínimos explorados anteriormente, 20 % y 40 %. Cada fecha pesa igual en la mediana. Las sumas de área entre fechas pueden contar el mismo lugar varias veces.

## Datos y reproducción

[Resultados por regla](comparison.csv) · [Sensibilidad a la cobertura](sensitivity.csv) · [Extracción en Earth Engine](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49604529052)

Para repetir la extracción con acceso a Earth Engine, ejecutar manualmente [el flujo](../../.github/workflows/vh-holdout.yml) o `python -m scripts.vh_holdout AAAA-MM-DD` con cada fecha de cierre. Los JSON archivados en este directorio permiten regenerar ambos CSV sin conexión con `python -m scripts.summarize_holdout` desde la raíz del repositorio. La figura se reproduce con `python -m scripts.plot_holdout` y Matplotlib.

Los campos de área están en km². En los JSON, `radar` es la superficie original, `paired` el dominio comparable, `optical` el agua óptica y `zone` el área de radar comparable en la franja. Los sufijos `tp`, `fp` y `fn` representan coincidencia, solo radar y solo óptico. En los CSV, `delta_pp` mide el cambio de IoU en puntos porcentuales frente a la regla fija. `lost_both` y `removed_radar_only` miden cuánto se retira de la coincidencia y de la detección exclusiva del radar, respectivamente. Los porcentajes sin denominador se dejan vacíos.
