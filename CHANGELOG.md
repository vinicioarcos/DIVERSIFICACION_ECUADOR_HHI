# CHANGELOG.md

## [0.1.2] - 2026-05-12
### Agregado
- Inicialización del repositorio Git local para publicar el proyecto en GitHub.
- Marcadores `.gitkeep` para conservar carpetas vacías de datos, código, resultados y presentación.

### Publicación
- Repositorio remoto configurado: `https://github.com/vinicioarcos/DIVERSIFICACION_ECUADOR_HHI`.

## [0.1.1] - 2026-05-12
### Agregado
- Modelo ARDL operativo en Python con seleccion de rezagos, diagnosticos, coeficientes de largo plazo y salidas reproducibles.
- Pruebas ADF/PP/KPSS en nivel y primera diferencia con clasificacion operativa I(0)/I(1)/posible I(2).
- Guia de ejecucion del modelo en `03_codigo/04_modelos/README_modelo.md`.
- Dependencias `arch` y `tabulate` para pruebas PP y reportes Markdown.

### Advertencias
- No se estiman resultados empiricos hasta construir `02_datos/processed/base_modelo_trimestral.csv` con datos reales trimestrales.

Todas las modificaciones importantes del proyecto deben registrarse aquí.

## [0.1.0] — 2026-05-12
### Agregado
- Estructura inicial del proyecto.
- Archivo README con tema, línea y estrategia.
- Archivo AGENTS.md con roles y reglas.
- Archivo CLAUDE.md para trabajo con Claude Code.
- Archivo CUADERNO_GENERAL.md como bitácora maestra.
- Archivo TASKS.md con fases de trabajo.
- Prompts iniciales para investigación, datos, IHH, econometría y redacción.

### Decisiones
- El paper de Siddiqui y Afzal (2022) será paper base conceptual-metodológico.
- Se replica/adapta el uso del HHI.
- DEA no será método principal.
- ARDL será el modelo principal si las variables son I(0)/I(1).
- VECM se usará solo si existe cointegración clara.

### Advertencias
- No usar datos anuales convertidos artificialmente a trimestres.
- No interpretar HHI como diversificación directa.
