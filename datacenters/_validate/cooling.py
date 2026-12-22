"""Validation of the cooling model against Google's published campus PUE

Run as a notebook with `marimo run datacenters/_validate/cooling.py`, or as
a script with `python3 datacenters/_validate/cooling.py [WEATHER]`, where
`WEATHER` is `reference` or an NSRDB year (default: the latest NSRDB year,
which needs an NSRDB key). The script writes `cooling_results.csv` next to
this file (gitignored) and prints the comparison. See `README.md`.
"""

import marimo

__generated_with = "0.10.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import os
    import sys
    import pandas as pd
    from datacenters import Datacenters, cooling
    folder = os.path.dirname(os.path.abspath(__file__))
    return Datacenters, cooling, folder, os, pd, sys


@app.cell
def _(cooling, sys):
    _arg = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else None
    weather = None if _arg is None else ("reference" if _arg == "reference" else int(_arg))
    year = 2026
    label = (f"NSRDB {cooling.default_year(year)}" if weather is None
        else "reference AMY2018" if weather == "reference" else f"NSRDB {weather}")
    return label, weather, year


@app.cell
def _(Datacenters, cooling, folder, os, pd, weather, year):
    reference = pd.read_csv(os.path.join(folder,"google_pue_2025.csv"))
    facilities = Datacenters.facilities(year,weather=False)
    rows = []
    for _, ref in reference.iterrows():
        f = facilities.loc[ref["Data Center"]]
        model = cooling.Cooling(f["state"],f["county"],year,weather=weather,
            cooling=f["cooling"],peak_pue=f["peak_pue"],operator=f["operator"])
        quarters = model["pue"].groupby(model.index.quarter).mean()
        rows.append({
            "Campus": ref["Campus"],
            "Data Center": ref["Data Center"],
            "cooling": f["cooling"],
            "cooling_from": f["cooling_from"],
            **{f"Q{q}": round(float(quarters[q]),3) for q in range(1,5)},
            "annual": round(float(model["pue"].mean()),3),
            "TTM": ref["TTM"],
            "error": round(float(model["pue"].mean()) - ref["TTM"],3),
            "swing": round(float(quarters.max() - quarters.min()),3),
            "swing_reported": round(float(ref[["Q1","Q2","Q3","Q4"]].max()
                - ref[["Q1","Q2","Q3","Q4"]].min()),3),
            })
    results = pd.DataFrame(rows).set_index("Campus")
    return (results,)


@app.cell
def _(label, results):
    summary = {
        "weather": label,
        "campuses": len(results),
        "bias": round(float(results["error"].mean()),3),
        "mean absolute error": round(float(results["error"].abs().mean()),3),
        "modeled swing (mean)": round(float(results["swing"].mean()),3),
        "reported swing (mean)": round(float(results["swing_reported"].mean()),3),
        }
    return (summary,)


@app.cell
def _(folder, os, results, summary):
    results.to_csv(os.path.join(folder,"cooling_results.csv"))
    print(summary)
    print(results[["Data Center","cooling","annual","TTM","error","swing","swing_reported"]]
        .to_string())
    return


if __name__ == "__main__":
    app.run()
