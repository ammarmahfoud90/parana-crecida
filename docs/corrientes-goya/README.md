# Corrientes–Goya · Altura y superficie de agua abierta

[Ampliación 2016–2026 con el método VH](history/README.md) · Comparación entre episodios y cobertura del corredor.

**Las seis ventanas finales dominan el ajuste.** Entre las ventanas cerradas el 17 y el 29 de octubre de 2026, la superficie detectada fuera de la máscara de agua permanente pasó de 214,4 a 1.043,4 km². La altura media de Corrientes en días de adquisición pasó de 5,11 a 7,33 m. No hay puntos intermedios en esa franja durante el ascenso. La serie no permite fijar una altura de desborde.

![Las primeras 25 ventanas se agrupan por debajo de 170 km². Las cuatro mayores pertenecen a la misma crecida.](stage-area.svg)

[Datos por ventana](pairs.csv) · [Resultados](results.json) · [Insumos](inputs.json) · [Extracción validada](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49536364127)

## Cuánto cambia la relación

| Estación | r en 31 ventanas | Pendiente (km²/m) | r en las primeras 25 | Pendiente inicial (km²/m) | r entre cambios sucesivos |
|---|---:|---:|---:|---:|---:|
| Corrientes | 0,870 | 186,72 | 0,406 | 12,55 | 0,601 |
| Goya | 0,845 | 250,75 | 0,352 | 13,05 | 0,538 |

Se usó correlación de Pearson y pendiente por mínimos cuadrados con intercepto. Las diferencias sucesivas comparan cambios de altura con cambios de superficie en 30 intervalos. El recorte por fecha es una comprobación de sensibilidad posterior a la inspección. Al retirar la crecida también se reduce el rango de alturas. Las pendientes no sirven para convertir cualquier metro de ascenso en km². Ambas estaciones se comparan con la misma área del tramo, cada una con su propio cero.

## Fechas y desfase

Las 31 ventanas de 12 días cubren del 28/11/2025 al 04/12/2026. Se promediaron las alturas diarias del INA dando igual peso a cada fecha de adquisición distinta. El mosaico no asigna la misma superficie a cada fecha. Es una aproximación temporal. Hay 396 lecturas válidas por estación con días adicionales para los desplazamientos. Coincidieron las 360 lecturas comunes con el CSV público del 15/12/2026.

| Días que la altura antecede al radar | −6 | −3 | 0 | +3 | +6 |
|---|---:|---:|---:|---:|---:|
| Corrientes, r | 0,797 | 0,837 | 0,870 | 0,889 | 0,900 |
| Goya, r | 0,812 | 0,830 | 0,845 | 0,849 | 0,851 |

Los signos negativos usan alturas posteriores. Se conservaron las mismas ventanas en los cinco cálculos. El máximo está en el extremo ensayado. No se estimó un tiempo de propagación. La media de los 12 días da r de 0,873 y 0,847, respectivamente. Usar el día de cierre da 0,796 y 0,816. Para agua total y Goya al cierre se reproduce el 0,82 del sitio.

## Ascenso y descenso

Se clasificó cada ventana según la pendiente de sus 12 alturas diarias. Se usó un margen exploratorio de ±1 cm/día para considerar estable el nivel. Se emparejaron ascensos y descensos por menor diferencia de altura media, hasta 10 cm y sin reutilizar ventanas. Se obtuvieron seis pares en Corrientes y cuatro en Goya. Las diferencias medianas de superficie (bajante menos creciente) fueron +3,65 y +9,20 km². Hubo diferencias de ambos signos y los pares pueden pertenecer a eventos distintos. Ningún par alcanza la fase alta de la última crecida. No se puede afirmar histéresis.

**Próximo contraste.** Repetir con varias crecidas completas y reservar episodios enteros para evaluar la relación. Comparar ramas del mismo evento con alturas solapadas y controlar qué superficie observó el radar en cada pasada.

## Reproducibilidad

La variable principal es `flood_km2` de la [serie congelada](https://github.com/ammarmahfoud90/parana-crecida/blob/1233be4e185ed0fd550e5eaa6fd7b735d1bc90e8/site/data/floodwater.json), calculada con VH inferior a −25 dB y HAND de hasta 10 m. Puede incluir agua estacional y errores del sensor. La extensión inundada bajo vegetación sigue siendo incierta. Se mantuvieron separados los resultados del antiguo análisis VV.

Desde la raíz, con Python 3.12, se puede reproducir el corte con los comandos siguientes. El gráfico requiere Matplotlib.

```sh
python -m scripts.stage_response docs/corrientes-goya/inputs.json docs/corrientes-goya
python -m scripts.plot_stage_response
```

Para un corte nuevo, descargar el artefacto de [extracción](../../.github/workflows/stage-area.yml) y ejecutar `python -m scripts.stage_response stage-inputs.json salida`. La comparación con octubre de 2026 está fijada a este episodio. La extracción aplica el control de calidad del proyecto y omite valores sospechosos. Si falta una altura requerida se deja el campo vacío. El CSV incluye dos filas por ventana, una por escala. No sumar sus superficies.
