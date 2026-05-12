# Modelo econometrico en Python

## Base requerida

Crear `02_datos/processed/base_modelo_trimestral.csv` con una columna temporal y variables trimestrales reales. Estructura minima sugerida:

| columna | descripcion |
|---|---|
| `trimestre` | Periodo trimestral, por ejemplo `2000Q1` o `2000-I` |
| `g_pib` | Crecimiento del PIB real, preferiblemente `100*diff(log(pib_real))` |
| `hhi` | Indice Herfindahl-Hirschman; mayor valor significa mayor concentracion |
| `fbkf_real_log` | Logaritmo de FBKF real, si existe serie trimestral |
| `oil_price_log` | Logaritmo del precio del petroleo |
| `apertura` | Ratio `(exportaciones + importaciones) / PIB` |

No incluir variables trimestralizadas artificialmente sin justificacion tecnica.

## Ejecucion

Desde la raiz del proyecto:

```powershell
python 03_codigo\04_modelos\pruebas_estacionariedad.py
python 03_codigo\04_modelos\modelo_ardl.py --y g_pib --x hhi,fbkf_real_log,oil_price_log,apertura --maxlag 4 --maxorder 4 --ic bic
```

Si la base final no contiene todos los controles, ajustar `--x`. Ejemplo:

```powershell
python 03_codigo\04_modelos\modelo_ardl.py --y g_pib --x hhi,apertura --maxlag 4 --maxorder 4 --ic bic
```

## Salidas

- `04_resultados/modelos/estacionariedad.csv`
- `04_resultados/modelos/estacionariedad.md`
- `04_resultados/modelos/ardl_resultados.txt`
- `04_resultados/modelos/ardl_diagnosticos.csv`
- `04_resultados/modelos/ardl_bounds_uecm.csv`
- `04_resultados/modelos/uecm_resultados.txt`
- `04_resultados/tablas/ardl_coeficientes.csv`
- `04_resultados/tablas/ardl_largo_plazo.csv`
- `04_resultados/figuras/ardl_observado_ajustado.png`
- `04_resultados/figuras/ardl_residuos.png`

## Regla de interpretacion

El ARDL solo debe interpretarse si ninguna variable es I(2). El archivo `ardl_bounds_uecm.csv` guarda el F reproducible del contraste de niveles rezagados, pero la decision de cointegracion debe contrastarse con valores criticos ARDL Bounds apropiados.
