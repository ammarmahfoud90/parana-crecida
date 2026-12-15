# Corrientes–Goya | ¿Conviene cambiar el umbral del radar?

**Mantendría −25 dB como valor publicado.** El desacuerdo extremo de agosto de 2020 reaparece en la bajante de 2021. Un corte más exigente ayuda en ambos casos, pero deja sin detectar parte del agua que los dos sensores reconocían en la crecida de 2026.

![Cobertura óptica, detecciones exclusivas del radar y coincidencia según el umbral VH](comparison.svg)

[Prueba posterior en fechas nuevas con reglas por altura y ángulo](../vh-holdout/README.md)

## Dónde se repite el problema

- **Agosto de 2020.** De los 809,8 km² comparables, 802,5 km² aparecieron solo en radar. El 99,3 % de esa discrepancia se clasificó como superficie no vegetada (SCL 5) y el 95,5 % se ubicó en la franja angular de 44° a menos de 45°. Este cruce conjunto de pasadas difiere en 0,5 km² de los 810,3 km² del [desglose anterior por ángulo](../august-2020/README.md). La diferencia exacta queda sin atribuir. Ambos métodos reproducen los 1.031,1 km² originales y dan un 99,1 % de desacuerdo en la parte comparable.
- **Septiembre de 2021.** El 92,3 % de lo comparable apareció solo en radar, con cobertura óptica del 98,4 %. La clase SCL 5 representó el 80,5 % del desacuerdo. La franja de 44° a menos de 45° concentró el el 56,5 %. Excluirla por completo también retiraría 8,0 de los 15,7 km² coincidentes.
- **Febrero de 2018.** Al cierre del 13, el 81,1 % apareció solo en radar. Apenas el 3,6 % de esa discrepancia correspondió a SCL 5. La referencia cubrió el 28,2 % de lo detectado. Conviene revisar las imágenes de este caso por separado antes de atribuirle el mecanismo de 2020.

## Qué se gana y qué se pierde

Cambio de −25 a −26 dB en las ventanas con al menos 20 % de cobertura óptica. Ambas columnas de superficie muestran km² retirados por el corte más exigente.

| Cierre | Solo radar retirado | Coincidencia perdida | IoU a −25 dB | IoU a −26 dB |
|---|---:|---:|---:|---:|
| 13/02/2018 | 2,9 | 5,2 | 17,5 % | 15,8 % |
| 27/05/2019 | 3,2 | 8,0 | 56,7 % | 52,1 % |
| 20/06/2019 | 15,0 | 14,2 | 56,8 % | 54,7 % |
| 30/10/2019 | 17,7 | 2,5 | 23,6 % | 26,3 % |
| 25/08/2020 | 321,1 | 0,9 | 0,9 % | 1,3 % |
| 01/09/2021 | 114,3 | 3,7 | 6,9 % | 10,6 % |
| 11/08/2025 | 26,4 | 7,7 | 32,7 % | 33,3 % |
| 03/03/2026 | 17,5 | 4,1 | 36,5 % | 38,9 % |
| 10/11/2026 | 15,5 | 44,7 | 62,1 % | 58,3 % |

En las cinco ventanas con Corrientes por debajo de 2 m, −26 dB mejora la coincidencia sobre la unión (IoU). En las cuatro con más de 5 m y cobertura óptica de al menos 20 %, la empeora. La dirección del cambio se mantiene al exigir 40 % de cobertura, con cuatro ventanas bajas y dos altas. Usamos estos límites de cobertura para explorar la sensibilidad de la comparación.

**El umbral por sí solo deja gran parte del problema sin resolver.** Hasta con −28 dB en agosto de 2020 quedaron 108,4 km² exclusivos de radar y solo 3,8 km² coincidentes. En noviembre de 2026, pasar a −26 dB eliminó casi tres veces más superficie coincidente que superficie exclusiva de radar.

**Próxima prueba.** Evaluar en otros años una regla provisional de −26 dB cuando Corrientes esté por debajo de 2 m y −25 dB en el resto. Mantener una serie paralela de diagnóstico con el corte fijo para evitar confundir cambios del algoritmo con cambios del río. Si se utiliza la altura para clasificar el agua, la correlación posterior con esa misma altura dejaría de ser una validación independiente.

## Alcance de la comparación

Se seleccionaron ventanas de 12 días de la [serie de Corrientes–Goya](../corrientes-goya/history/corridor.csv) con estado `ok`. Para 2019–2026 se buscó en cada año la mayor superficie a menos de 2 m en Corrientes y la mayor a más de 5 m, cuando había registros válidos. Se añadió el 29/10/2026 por la similitud de superficie con agosto de 2020. Después de encontrar una ventana sin referencia útil en junio de 2019 se incorporaron los dos ciclos vecinos y dos de aguas altas de febrero de 2018. Los intervalos de altura sirven para elegir contrastes y no representan umbrales oficiales. El muestreo favorece superficies grandes. Las ventanas cercanas de una misma crecida no son réplicas independientes.

El [cálculo](../../scripts/vh_check.py) conserva el mosaico VH de Sentinel‑1, la mediana espacial, la máscara de agua permanente y el límite HAND de 10 m de la [serie original](../../src/parana_crecida/floodwater.py). En cada píxel se usa la fecha UTC de la imagen central previa al filtro. Para esa pasada se toma la observación válida de Sentinel‑2 SR Harmonized más cercana dentro de ±3 días, priorizando la anterior en empates. Se aplicó el [mismo filtro óptico](../../scripts/august_2020.py) de clases SCL 4 a 6 y borde de 60 m. Agua óptica significa MNDWI > 0. Cada corte usa VH estrictamente menor que el umbral y la misma referencia dentro de cada ciclo.

**Cómo leer los resultados**

- La cobertura mide la fracción del radar a −25 dB con referencia óptica. `paired_km2` abarca todo el dominio comparable, incluidos los píxeles donde ninguno detecta agua.
- `both`, `radar_only` y `optical_only` son km² en que ambos detectan agua o solo lo hace el sensor indicado. El desacuerdo mostrado en las barras divide solo radar por las detecciones radar comparables. El complemento de la sensibilidad (`recall_pct`) mide qué fracción del agua óptica se pierde.
- La intersección sobre la unión (IoU) divide la coincidencia por la suma de las tres áreas. Así penaliza tanto las detecciones exclusivas del radar como las omisiones respecto del óptico. Los cocientes sin denominador quedan vacíos.
- Los JSON incluyen, para −25 dB, el área total del radar fuera de la máscara permanente (`radar`), la parte exclusiva de radar con SCL 5 (`bare`), con |MNDWI| ≤ 0,1 (`near`) o con ángulo entre 44° y menos de 45° (`angle44`), y la coincidente en esa franja angular (`tp44`). Son atributos que pueden superponerse. SCL y MNDWI proceden de la misma imagen.
- Las nubes, las fechas distintas, el agua bajo vegetación y el recorte espacial de la referencia limitan la interpretación. Un desacuerdo entre sensores no identifica por sí solo cuál se equivocó. Ninguna métrica mide directamente inundación de origen fluvial.

## Reproducción

El [flujo de GitHub](../../.github/workflows/vh-check.yml) ejecuta `python -m scripts.vh_check AAAA-MM-DD` con la fecha de cierre y acceso a Earth Engine. Los [resultados de las doce ventanas](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49550413027) se conservan aquí en archivos JSON por fecha. Desde la raíz, `python -m scripts.summarize_vh` regenera [la tabla completa](comparison.csv) y `python -m scripts.plot_vh` genera [la figura](comparison.svg) con Matplotlib. Ambos pasos funcionan sin conexión.
