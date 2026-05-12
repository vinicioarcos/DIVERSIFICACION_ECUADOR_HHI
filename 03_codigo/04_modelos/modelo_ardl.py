"""Modelo ARDL para el paper de diversificacion productiva en Ecuador.

Entrada esperada:
- 02_datos/processed/base_modelo_trimestral.csv
- Una columna temporal: trimestre, fecha, date, periodo o quarter.
- Variable dependiente sugerida: g_pib.
- Regresores sugeridos: hhi y controles trimestrales disponibles.

El script no inventa datos ni coeficientes. Si la base no existe o faltan
columnas, se detiene con un mensaje explicito.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.diagnostic import (
    acorr_breusch_godfrey,
    breaks_cusumolsresid,
    het_breuschpagan,
)
from statsmodels.tsa.ardl import UECM, ardl_select_order

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "02_datos" / "processed" / "base_modelo_trimestral.csv"
OUT_DIR = ROOT / "04_resultados" / "modelos"
FIG_DIR = ROOT / "04_resultados" / "figuras"
TABLE_DIR = ROOT / "04_resultados" / "tablas"

DEFAULT_Y = "g_pib"
DEFAULT_X = ["hhi", "fbkf_real_log", "oil_price_log", "apertura"]
TIME_COLUMNS = ["trimestre", "fecha", "date", "periodo", "quarter"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Estimar modelo ARDL trimestral.")
    parser.add_argument("--data", type=Path, default=DATA, help="Ruta CSV de la base del modelo.")
    parser.add_argument("--y", default=DEFAULT_Y, help="Variable dependiente.")
    parser.add_argument(
        "--x",
        default=",".join(DEFAULT_X),
        help="Regresores separados por coma. Ejemplo: hhi,fbkf_real_log,apertura",
    )
    parser.add_argument("--maxlag", type=int, default=4, help="Maximo rezago de la dependiente.")
    parser.add_argument("--maxorder", type=int, default=4, help="Maximo rezago de regresores.")
    parser.add_argument("--ic", choices=["aic", "bic"], default="bic", help="Criterio de seleccion.")
    parser.add_argument("--trend", choices=["n", "c", "ct", "ctt"], default="c", help="Tendencia deterministica.")
    parser.add_argument("--min-obs", type=int, default=40, help="Minimo de observaciones utiles.")
    return parser.parse_args()


def normalizar_trimestre(value):
    if pd.isna(value):
        return pd.NaT
    text = str(value).strip()
    roman = {"I": "1", "II": "2", "III": "3", "IV": "4"}
    match = re.match(r"^(\d{4})[-\s]?([IVX]+)$", text, flags=re.IGNORECASE)
    if match:
        year, q = match.groups()
        return pd.Period(f"{year}Q{roman.get(q.upper(), q)}", freq="Q").to_timestamp()
    match = re.match(r"^(\d{4})Q([1-4])$", text, flags=re.IGNORECASE)
    if match:
        return pd.Period(text.upper(), freq="Q").to_timestamp()
    return pd.to_datetime(text, errors="coerce")


def cargar_base(path: Path, y_col: str, x_cols: list[str], min_obs: int) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"No existe {path}. Primero construya la base del modelo con datos reales.")

    df = pd.read_csv(path)
    time_col = next((col for col in TIME_COLUMNS if col in df.columns), None)
    required = [y_col, *x_cols]
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise ValueError(f"Faltan columnas en la base: {missing}. Columnas disponibles: {list(df.columns)}")

    work = df[[time_col, *required]].copy() if time_col else df[required].copy()
    if time_col:
        work[time_col] = work[time_col].map(normalizar_trimestre)
        work = work.sort_values(time_col).set_index(time_col)

    for col in required:
        work[col] = pd.to_numeric(work[col], errors="coerce")
    work = work.replace([np.inf, -np.inf], np.nan).dropna()

    if len(work) < min_obs:
        raise ValueError(f"Observaciones utiles insuficientes: {len(work)}. Minimo configurado: {min_obs}.")
    return work


def seleccionar_y_estimar(df: pd.DataFrame, y_col: str, x_cols: list[str], args: argparse.Namespace):
    seleccion = ardl_select_order(
        endog=df[y_col],
        maxlag=args.maxlag,
        exog=df[x_cols],
        maxorder=args.maxorder,
        trend=args.trend,
        ic=args.ic,
        missing="drop",
    )
    modelo = seleccion.model
    resultado = modelo.fit()
    return seleccion, resultado


def long_run_coefficients(resultado, y_col: str, x_cols: list[str]) -> pd.DataFrame:
    params = resultado.params
    ar_sum = sum(value for name, value in params.items() if re.fullmatch(rf"{re.escape(y_col)}\.L\d+", name))
    denominator = 1 - ar_sum
    rows = []
    for x_col in x_cols:
        x_sum = sum(value for name, value in params.items() if re.fullmatch(rf"{re.escape(x_col)}\.L\d+", name))
        rows.append(
            {
                "variable": x_col,
                "suma_coeficientes_rezagados": x_sum,
                "denominador_1_menos_suma_ar": denominator,
                "coeficiente_largo_plazo": x_sum / denominator if denominator != 0 else np.nan,
            }
        )
    return pd.DataFrame(rows)


def diagnosticos(resultado) -> pd.DataFrame:
    rows = []
    resid = pd.Series(resultado.resid).dropna()
    jb = stats.jarque_bera(resid)
    rows.append({"prueba": "Jarque-Bera normalidad", "estadistico": jb.statistic, "p_value": jb.pvalue})

    try:
        bg = acorr_breusch_godfrey(resultado, nlags=4)
        rows.append({"prueba": "Breusch-Godfrey autocorrelacion LM(4)", "estadistico": bg[0], "p_value": bg[1]})
    except Exception as exc:
        rows.append({"prueba": "Breusch-Godfrey autocorrelacion LM(4)", "error": str(exc)})

    try:
        bp = het_breuschpagan(resultado.resid, resultado.model._x)
        rows.append({"prueba": "Breusch-Pagan heterocedasticidad", "estadistico": bp[0], "p_value": bp[1]})
    except Exception as exc:
        rows.append({"prueba": "Breusch-Pagan heterocedasticidad", "error": str(exc)})

    try:
        cusum = breaks_cusumolsresid(resid, ddof=len(resultado.params))
        rows.append({"prueba": "CUSUM estabilidad", "estadistico": cusum[0], "p_value": cusum[1]})
    except Exception as exc:
        rows.append({"prueba": "CUSUM estabilidad", "error": str(exc)})

    return pd.DataFrame(rows)


def bounds_test_aproximado(df: pd.DataFrame, y_col: str, x_cols: list[str], seleccion, trend: str):
    """Contraste F de niveles rezagados en UECM.

    statsmodels 0.14.6 no expone tablas criticas Pesaran-Shin-Smith. Por eso
    se guarda el F estadistico reproducible, pero la decision de cointegracion
    debe compararse con valores criticos apropiados en el manuscrito.
    """
    ardl_model = seleccion.model
    if not ardl_model.dl_lags:
        uecm = None
        table = pd.DataFrame(
            [
                {
                    "prueba": "Bounds/UECM",
                    "error": "El criterio de seleccion eligio un ARDL sin regresores dinamicos; no procede UECM/Bounds.",
                }
            ]
        )
        return uecm, table

    lags = max(ardl_model.ar_lags) if ardl_model.ar_lags else 1
    order = {name: max(lag_list) for name, lag_list in ardl_model.dl_lags.items() if lag_list}
    if not order:
        uecm = None
        table = pd.DataFrame(
            [
                {
                    "prueba": "Bounds/UECM",
                    "error": "No hay rezagos de regresores seleccionados; no procede UECM/Bounds.",
                }
            ]
        )
        return uecm, table

    uecm = UECM(df[y_col], lags=lags, exog=df[x_cols], order=order, trend=trend, missing="drop").fit()

    level_terms = [f"{y_col}.L1", *[f"{col}.L1" for col in x_cols]]
    available = [term for term in level_terms if term in uecm.params.index]
    if not available:
        return uecm, pd.DataFrame([{"prueba": "Bounds/UECM", "error": "No hay terminos de nivel rezagados disponibles."}])

    restriction = " = 0, ".join(available) + " = 0"
    ftest = uecm.f_test(restriction)
    table = pd.DataFrame(
        [
            {
                "prueba": "F niveles rezagados UECM",
                "restriccion": restriction,
                "f_stat": float(ftest.fvalue),
                "p_value_asintotico": float(ftest.pvalue),
                "nota": "No sustituye los valores criticos ARDL Bounds de Pesaran-Shin-Smith.",
            }
        ]
    )
    return uecm, table


def guardar_graficos(df: pd.DataFrame, y_col: str, resultado):
    fitted = pd.Series(resultado.fittedvalues, index=df.index[-len(resultado.fittedvalues) :])
    resid = pd.Series(resultado.resid, index=df.index[-len(resultado.resid) :])

    fig, ax = plt.subplots(figsize=(10, 5))
    df[y_col].loc[fitted.index].plot(ax=ax, label="Observado")
    fitted.plot(ax=ax, label="Ajustado")
    ax.set_title("ARDL: observado vs ajustado")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG_DIR / "ardl_observado_ajustado.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 4))
    resid.plot(ax=ax)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_title("Residuos del ARDL")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "ardl_residuos.png", dpi=160)
    plt.close(fig)


def main():
    args = parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    TABLE_DIR.mkdir(parents=True, exist_ok=True)

    x_cols = [col.strip() for col in args.x.split(",") if col.strip()]
    df = cargar_base(args.data, args.y, x_cols, args.min_obs)
    seleccion, resultado = seleccionar_y_estimar(df, args.y, x_cols, args)
    uecm, bounds = bounds_test_aproximado(df, args.y, x_cols, seleccion, args.trend)

    summary_path = OUT_DIR / "ardl_resultados.txt"
    params_path = TABLE_DIR / "ardl_coeficientes.csv"
    lr_path = TABLE_DIR / "ardl_largo_plazo.csv"
    diag_path = OUT_DIR / "ardl_diagnosticos.csv"
    bounds_path = OUT_DIR / "ardl_bounds_uecm.csv"
    uecm_path = OUT_DIR / "uecm_resultados.txt"
    meta_path = OUT_DIR / "ardl_metadata.json"

    summary_path.write_text(str(resultado.summary()), encoding="utf-8")
    if uecm is not None:
        uecm_path.write_text(str(uecm.summary()), encoding="utf-8")
    else:
        uecm_path.write_text("UECM no estimado. Revise ardl_bounds_uecm.csv.\n", encoding="utf-8")
    resultado.params.rename("coeficiente").to_frame().to_csv(params_path, encoding="utf-8")
    long_run_coefficients(resultado, args.y, x_cols).to_csv(lr_path, index=False, encoding="utf-8")
    diagnosticos(resultado).to_csv(diag_path, index=False, encoding="utf-8")
    bounds.to_csv(bounds_path, index=False, encoding="utf-8")
    guardar_graficos(df, args.y, resultado)

    metadata = {
        "data": str(args.data),
        "dependiente": args.y,
        "regresores": x_cols,
        "observaciones_utiles": int(len(df)),
        "maxlag": args.maxlag,
        "maxorder": args.maxorder,
        "criterio": args.ic,
        "trend": args.trend,
        "modelo_seleccionado": str(seleccion.model),
        "nota": "Verificar que ninguna variable sea I(2) antes de interpretar ARDL/Bounds.",
    }
    meta_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Generado: {summary_path}")
    print(f"Generado: {params_path}")
    print(f"Generado: {lr_path}")
    print(f"Generado: {diag_path}")
    print(f"Generado: {bounds_path}")
    print(f"Generado: {uecm_path}")
    print(f"Generado: {meta_path}")


if __name__ == "__main__":
    main()
