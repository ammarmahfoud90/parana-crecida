# Paraná | Desempeño según la extensión del agua observada

**Random Forest fue el mejor candidato cuando la fracción de agua fue baja.** Para fracciones más altas, la diferencia entre los dos métodos de umbral depende de cómo se agrupen las observaciones. Una regla híbrida que podía aplicarse sin imágenes ópticas obtuvo un error mayor que los tres métodos fijos. Se mantiene la web sin cambios.

[105 resultados por modelo y caso](magnitude.csv) · [Análisis reproducible](../scripts/magnitude.py) · [Primer ensayo](RF_TRIAL.md) · [Segundo ensayo](BALANCED_TRIAL.md)

## Qué significa extensión

El numerador es la superficie de agua abierta identificada por Sentinel-2 fuera de la máscara permanente. El denominador es la superficie común evaluable fuera de esa máscara. El porcentaje describe la porción observada de cada corredor. No permite clasificar la severidad de una crecida, su caudal o su período de retorno.

Se tomaron los 16 y 19 casos principales de los dos ensayos archivados. Los 35 pares tramo–ventana corresponden a siete ventanas de 2026 en seis tramos entre Posadas y Villa Constitución. Dentro de cada par los tres métodos comparten la misma referencia y superficie. Cada par pesa igual. Los corredores se solapan y varios tramos comparten fecha.

Los cortes son los terciles de la muestra (interpolación lineal inclusiva), redondeados aquí. Son descriptivos y requieren la referencia óptica. No deben usarse para elegir un método en operación.

## Resultados principales

El error absoluto medio (MAE) mide diferencias de superficie en km² por par. El IoU mide coincidencia espacial entre cero y uno. Una mejor estimación de superficie puede coexistir con peor localización del agua.

| Fracción óptica | Pares | Ventanas | MAE VH | MAE VV + VH | MAE RF | IoU VH | IoU VV + VH | IoU RF |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Baja, <1,104 % | 12 | 4 | 18,23 | 15,29 | **8,72** | 0,301 | 0,338 | **0,360** |
| Media, 1,104 a <2,511 % | 11 | 6 | **30,16** | 30,36 | 32,05 | 0,368 | 0,414 | **0,416** |
| Alta, ≥2,511 % | 12 | 4 | **126,00** | 126,07 | 138,47 | 0,397 | **0,420** | 0,400 |

En el grupo bajo los tres métodos sobreestimaron la superficie en promedio. El sesgo firmado de RF fue +6,37 km², frente a +13,74 para la suma y +16,93 para VH. En el alto los tres subestimaron en promedio, con sesgos de −138,47, −126,07 y −111,25 km² respectivamente. El incremento del error absoluto con la extensión no implica por sí mismo peor coincidencia espacial.

## Sensibilidad

- **Al retirar una ventana completa por vez**, RF mantuvo el menor MAE en el grupo bajo en 7 de 7 repeticiones, tanto con límites fijos como recalculados. Con límites fijos, en el grupo alto ganó VH cinco veces y la suma dos. En el medio los recuentos fueron los mismos, pero al recalcular cortes la suma ganó cuatro y VH tres. Son comparaciones de sensibilidad, sin prueba de significación.
- **Diciembre** aportó seis de los doce pares altos. Al excluir la ventana terminada el 4 de diciembre y conservar los límites, el MAE de ese grupo fue 47,47 km² para VH, 45,18 para la suma y 47,58 para RF.
- **Por km² de agua óptica**, los terciles fueron 33,52 y 133,16 km². El tamaño de la superficie evaluada varía entre tramos. Al cambiar el criterio de agrupación también cambia la composición de los grupos.

| Superficie óptica | Pares | MAE VH | MAE VV + VH | MAE RF |
|---|---:|---:|---:|---:|
| Baja | 12 | 9,34 | 6,84 | **4,93** |
| Media | 11 | 32,54 | 33,89 | **27,66** |
| Alta | 12 | 132,71 | **131,28** | 146,28 |

## Prueba de una regla híbrida

Para cada ventana se retiraron todos sus tramos. Con las seis restantes se calcularon terciles de la fracción de agua estimada por la suma VV + VH. En cada tercil se eligió el método de menor MAE. En la ventana retirada se usó solo la fracción estimada por radar para decidir qué resultado tomar. La selección recayó 22 veces en RF, nueve en VH y cuatro en la suma. Esta prueba evalúa una regla exploratoria con datos ya conocidos. No constituye una validación externa nueva.

| Método | MAE km² | IoU medio |
|---|---:|---:|
| VH actual | 58,93 | 0,355 |
| VV + VH | **58,01** | 0,390 |
| RF original | 60,54 | **0,391** |
| Híbrido | 62,66 | 0,381 |

La regla híbrida aumentó el MAE un 8,0 % respecto de la suma. Se descarta esta regla. Antes de adoptar un método único, conviene contrastar VH y la suma con observaciones nuevas agrupadas por nivel hidrométrico local, manteniendo separadas las fases de ascenso y descenso.

## Límites de la comparación

VH usa −25 dB y la suma −42 dB, ambos con HAND ≤10 m. RF agrupa el bosque original de salida categórica del primer ensayo y el bosque con muestreo original y voto ≥0,50 del segundo. Usan el mismo diseño y recuentos de entrenamiento, pero la decisión en empates podría diferir. Once de doce observaciones bajas proceden del segundo ensayo y diez de doce altas del primero. La magnitud no se puede aislar por completo del efecto de fecha y ensayo. Las variantes balanceadas y ajustadas carecen de resultados en el primer ensayo y se excluyeron del cruce.

Ejecutar `python -m scripts.magnitude` desde la raíz. La salida relative expresa el error absoluto como porcentaje del área común. El CSV identifica la elección híbrida con elegido_hibrido = 1 en una fila por par. Las comprobaciones se encuentran en [test_magnitude.py](../tests/test_magnitude.py).
