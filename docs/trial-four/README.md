# Cuatro métodos de detección de agua fuera de la máscara permanente
Corrientes–Goya · 16 de diciembre de 2026

**Seguir probando la suma VV + VH (C) en otros tramos y conservar A en producción.** C mejora la ubicación del agua en 9 de 10 ventanas principales. El beneficio en la medición de la superficie es menos consistente. La regla D logra el IoU más alto, pero añade 0,33 puntos porcentuales frente a C y empeora el error absoluto en 8 de 10 ventanas frente a C.

| Método | IoU medio | Precisión | Sensibilidad | Sesgo medio (km²) | Error absoluto medio (km²) |
|---|---:|---:|---:|---:|---:|
| A · VH actual | 40,74 % | 64,43 % | 53,49 % | −22,99 | 44,42 |
| B · Ajuste angular | 41,61 % | 67,62 % | 52,58 % | −31,72 | 44,28 |
| C · VV + VH | 43,11 % | 67,58 % | 54,81 % | −26,59 | 40,66 |
| D · Suma, ángulo y cobertura previa | 43,44 % | 68,39 % | 54,79 % | −27,66 | 40,99 |

### ¿Qué cambia al retirar una fecha?

La mejora media de IoU de C frente a A varía entre 2,09 y 2,78 puntos porcentuales al retirar una de las diez ventanas. Si se admiten también el 23 de agosto de 2025 y el 7 de junio de 2026, con solo 21,0 % y 24,1 % de cobertura, el IoU medio pasa de 41,50 % a 44,29 %.

C reduce el error absoluto medio de superficie un 8,5 %, pero solo mejora en cuatro ventanas. El 6 de julio de 2025 el error baja de 104,60 a 65,40 km². Sin ese caso, C empeora el error medio en 0,18 km² frente a A. Un sesgo medio más negativo también indica mayor subestimación neta según la referencia. Estas áreas describen la parte comparable de un corredor regional. No extrapolar los errores a parcelas.

### Controles históricos

El 25 de agosto de 2020 la referencia óptica identificó 10,12 km² de agua en 3.326,25 km² comparables. El área detectada solo por radar fue 793,84 km² con A, 496,23 con B, 986,85 con C y 868,42 con D. El IoU quedó por debajo de 1,3 % en los cuatro. La combinación de polarizaciones agravó el desacuerdo más extremo. La huella dual restringe la superficie, por lo que se deben comparar estas cuatro filas entre sí y no restar cifras de otros análisis.

El 10 de noviembre de 2026 el IoU varió entre 61,97 % y 62,41 %. Los cuatro métodos subestimaron la superficie óptica en más de 200 km² sobre el área común. Ninguno resolvió simultáneamente los dos extremos. El próximo ensayo debería reservar bajantes y crecidas en otros tramos y controlar los desacuerdos extremos antes de considerar cualquier cambio operativo.

## Cómo se hizo

[Protocolo congelado antes de ver las métricas](https://github.com/ammarmahfoud90/parana-crecida/blob/bc6f858e2b1f80781c9d2d385446e9e172c13ffc/docs/trial-four.md) · [Ejecución en Earth Engine mediante GitHub Actions](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49710080688)

Se eligieron doce ventanas de doce días separadas en el tiempo para cubrir distintas alturas entre mayo de 2025 y diciembre de 2026. Los controles de agosto de 2020 y noviembre de 2026 se usaron en trabajos anteriores y quedan fuera de los promedios de evaluación. No se presupone independencia hidrológica entre ventanas del mismo evento ni se extrapolan los resultados a todo el Paraná.

Todos los métodos comparten la misma superficie del tramo, fuera de la máscara permanente, con HAND ≤10 m, VV, VH y ángulo válidos. La evaluación requiere Sentinel-2 utilizable a ±3 días de la adquisición radar correspondiente. Se compara con MNDWI > 0 después de filtrar con SCL. Las diferencias pueden incluir variación real del agua y errores ópticos. No se usaron observaciones de campo. No se aplicó el filtro de publicación por tramo.

1. A reproduce VH < −25 dB en la superficie común.
2. B cambia a −26 dB solo con ángulo desde 44° hasta menos de 45°.
3. C usa VH + VV < −42 dB.
4. D parte de C y exige VH + VV < −45 dB en esa banda angular sobre cultivos o suelo descubierto. La cobertura previa se calcula con la moda de Dynamic World de 45 días, dejando tres días de separación con el inicio, con al menos dos observaciones y un 60 % de votos. Ante cobertura incierta se conserva C. Es una regla fija experimental.

El dominio primario exige al menos 40 % de cobertura óptica del área común de análisis. En el diagnóstico anterior se calculó cobertura sobre las detecciones positivas de A. Aquí se cambió el denominador para evitar favorecer una regla particular. Cada ventana tiene el mismo peso. La superficie comparable varía por fecha.

## Archivos reproducibles

- [areas.json](areas.json) contiene los agregados en km² de los registros TRIAL4 por cierre. full es el área elegible de VH, common el dominio dual, paired el área comparable, reference el agua óptica y risk la zona donde D aplica el umbral más estricto.
- [fechas.csv](fechas.csv) y [medias.csv](medias.csv) contienen fracciones de 0 a 1 y áreas en km². IoU divide la intersección por la unión. Precisión divide la intersección por el área del método y sensibilidad por el área de agua óptica. Sesgo es área radar menos óptica. El error absoluto se toma antes de promediar. Un denominador nulo deja una celda vacía.
- [diferencias.csv](diferencias.csv) compara las mismas fechas. Los extremos sin_una_min y sin_una_max son los promedios al retirar por turno una fecha. No son intervalos de confianza.
- Ejecutar `python resumen.py` y `python -m unittest -q` desde esta carpeta con Python 3. Para regenerar los insumos se requiere acceso a Earth Engine. El flujo está aislado del sitio.

Fuentes: Sentinel-1 y Sentinel-2 de Copernicus, MERIT Hydro, JRC Global Surface Water y Dynamic World (Google y National Geographic Society con World Resources Institute, CC BY 4.0). Código y geometría del proyecto Paraná.
