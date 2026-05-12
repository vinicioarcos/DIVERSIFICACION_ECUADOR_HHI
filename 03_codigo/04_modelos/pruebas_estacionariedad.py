"""Pruebas de estacionariedad para la base trimestral del modelo.

El script aplica ADF y KPSS en nivel y primera diferencia. La decision
reportada es operativa: ayuda a descartar variables I(2) antes de estimar
ARDL, pero debe revisarse junto con graficos, quiebres y criterio economico.
"""

from pathlib import Path
import warnings

import pandas as pd
from statsmodels.tsa.stattools import adfuller, kpss

try:
    from arch.unitroot import PhillipsPerron
except ImportError:  # pragma: no cover - depende del entorno local
    PhillipsPerron = None

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "02_datos" / "processed" / "base_modelo_trimestral.csv"
OUT = ROOT / "04_resultados" / "modelos" / "estacionariedad.csv"
OUT_MD = ROOT / "04_resultados" / "modelos" / "estacionariedad.md"

TIME_COLUMNS = {"trimestre", "fecha", "date", "periodo", "quarter"}


def adf_test(series):
    s = series.dropna()
    if len(s) < 12:
        raise ValueError("observaciones insuficientes para ADF")
    stat, pvalue, lags, nobs, crit, icbest = adfuller(s, autolag="AIC")
    return {"adf_stat": stat, "adf_pvalue": pvalue, "adf_lags": lags, "nobs": nobs}


def kpss_test(series):
    s = series.dropna()
    if len(s) < 12:
        raise ValueError("observaciones insuficientes para KPSS")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        stat, pvalue, lags, crit = kpss(s, regression="c", nlags="auto")
    return {"kpss_stat": stat, "kpss_pvalue": pvalue, "kpss_lags": lags}


def pp_test(series):
    if PhillipsPerron is None:
        return {"pp_stat": pd.NA, "pp_pvalue": pd.NA, "pp_lags": pd.NA, "pp_nota": "instalar paquete arch"}
    s = series.dropna()
    if len(s) < 12:
        raise ValueError("observaciones insuficientes para PP")
    pp = PhillipsPerron(s)
    return {"pp_stat": pp.stat, "pp_pvalue": pp.pvalue, "pp_lags": pp.lags, "pp_nota": ""}


def inferir_orden(row):
    adf_nivel = row.get("nivel_adf_pvalue")
    kpss_nivel = row.get("nivel_kpss_pvalue")
    adf_diff = row.get("diff1_adf_pvalue")
    kpss_diff = row.get("diff1_kpss_pvalue")

    nivel_estacionario = (
        pd.notna(adf_nivel)
        and pd.notna(kpss_nivel)
        and adf_nivel < 0.05
        and kpss_nivel > 0.05
    )
    diff_estacionaria = (
        pd.notna(adf_diff)
        and pd.notna(kpss_diff)
        and adf_diff < 0.05
        and kpss_diff > 0.05
    )

    if nivel_estacionario:
        return "I(0)"
    if diff_estacionaria:
        return "I(1)"
    return "indeterminado_o_posible_I(2)"


def evaluar_variable(nombre, serie):
    row = {"variable": nombre}

    nivel = {}
    nivel.update({f"nivel_{k}": v for k, v in adf_test(serie).items()})
    nivel.update({f"nivel_{k}": v for k, v in pp_test(serie).items()})
    nivel.update({f"nivel_{k}": v for k, v in kpss_test(serie).items()})
    row.update(nivel)

    diff1 = serie.diff()
    diff = {}
    diff.update({f"diff1_{k}": v for k, v in adf_test(diff1).items()})
    diff.update({f"diff1_{k}": v for k, v in pp_test(diff1).items()})
    diff.update({f"diff1_{k}": v for k, v in kpss_test(diff1).items()})
    row.update(diff)

    row["orden_sugerido"] = inferir_orden(row)
    return row


def main():
    if not DATA.exists():
        raise FileNotFoundError(f"No existe {DATA}.")

    df = pd.read_csv(DATA)
    rows = []
    for col in df.columns:
        if col.lower() in TIME_COLUMNS:
            continue
        try:
            serie = pd.to_numeric(df[col], errors="coerce")
            rows.append(evaluar_variable(col, serie))
        except Exception as exc:
            rows.append({"variable": col, "error": str(exc)})

    resultados = pd.DataFrame(rows)
    resultados.to_csv(OUT, index=False, encoding="utf-8")

    resumen = [
        "# Pruebas de estacionariedad",
        "",
        "Criterio operativo: ADF/PP rechazan raiz unitaria si p < 0.05; KPSS no rechaza estacionariedad si p > 0.05.",
        "Si una variable queda como `indeterminado_o_posible_I(2)`, no debe entrar al ARDL sin revision adicional.",
        "",
        resultados[["variable", "orden_sugerido"]].to_markdown(index=False),
        "",
    ]
    OUT_MD.write_text("\n".join(resumen), encoding="utf-8")
    print(f"Generado: {OUT}")
    print(f"Generado: {OUT_MD}")


if __name__ == "__main__":
    main()
