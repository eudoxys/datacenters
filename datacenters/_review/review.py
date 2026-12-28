"""Review data center loads by BA, state, county, and year

Run from the repository root with

    marimo run datacenters/_review/review.py

See `datacenters/_review/README.md`.
"""

import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium", app_title="Data center review")


@app.cell
def _():
    import marimo as mo
    import pandas as pd
    import plotly.graph_objects as go
    from fips import Counties
    from datacenters import Datacenters
    return Counties, Datacenters, go, mo, pd


@app.cell
def _(mo):
    mo.md("""
    # Data center review

    Facilities in the `datacenters` inventory and their load in a year,
    selected by balancing area (BA), state, and county.

    BA is the `fips.Counties` `REGION` of the facility's county: a FERC
    market region (or the CA balancing authorities `IID` and `LADWP`),
    assigned by majority population. It is not an EIA-930 balancing
    authority.
    """)
    return


@app.cell
def _(Counties, Datacenters):
    # Facility locations do not depend on the year, and the latest inventory
    # has every facility of the earlier ones; read them once for the
    # selector choices
    _regions = Counties()[["FIPS","REGION"]].rename({"REGION":"BA"},axis=1)
    locations = Datacenters.facilities()[["FIPS","state","county"]]\
        .reset_index().merge(_regions,on="FIPS",how="left")
    _last = int(Datacenters.facilities()["Expected Completion Year"].max())
    years = [str(x) for x in range(Datacenters.FIRST_YEAR,_last+3)]
    return locations, years


@app.cell
def _(Datacenters, locations, mo, years):
    year = mo.ui.dropdown(options=years,value=str(Datacenters.VINTAGE),label="Year")
    ba = mo.ui.dropdown(options=["All"]+sorted(locations["BA"].unique()),
        value="All",label="BA")
    return ba, year


@app.cell
def _(ba, locations, mo):
    _rows = locations if ba.value == "All" else locations[locations["BA"]==ba.value]
    state = mo.ui.dropdown(options=["All"]+sorted(_rows["state"].unique()),
        value="All",label="State")
    return (state,)


@app.cell
def _(ba, locations, mo, state):
    _rows = locations if ba.value == "All" else locations[locations["BA"]==ba.value]
    _rows = _rows if state.value == "All" else _rows[_rows["state"]==state.value]
    county = mo.ui.dropdown(options=["All"]+sorted(_rows["county"].unique()),
        value="All",label="County")
    return (county,)


@app.cell
def _(ba, county, mo, state, year):
    mo.hstack([ba,state,county,year],justify="start",gap=2)
    return


@app.cell
def _(Counties, Datacenters, ba, county, state, year):
    _regions = Counties()[["FIPS","REGION"]].rename({"REGION":"BA"},axis=1)
    _data = Datacenters.facilities(int(year.value)).reset_index()\
        .merge(_regions,on="FIPS",how="left")
    for _key,_ui in [("BA",ba),("state",state),("county",county)]:
        if _ui.value != "All":
            _data = _data[_data[_key]==_ui.value]
    selected = _data.sort_values("elec_total_MW",ascending=False)\
        .set_index("Data Center")
    return (selected,)


@app.cell
def _(ba, county, mo, selected, state, year):
    _where = ", ".join(f"{x} {y.value}" for x,y in
        [("BA",ba),("state",state),("county",county)] if y.value != "All") \
        or "all BAs, states, and counties"
    if selected.empty:
        summary = mo.md(f"**{_where}, {year.value}**: no data centers.")
    else:
        _total = selected["elec_total_MW"].sum()
        _operational = selected["Category"].str.startswith("Operational")
        _op_MW = selected.loc[_operational,"elec_total_MW"].sum()
        _top = selected.index[0]
        _zero = int((selected["elec_total_MW"]<=0).sum())
        summary = mo.md(f"""
    ## Summary: {_where}, {year.value}

    | | |
    |---|---|
    | Facilities | {len(selected)} ({_operational.sum()} operational, {(~_operational).sum()} under construction) |
    | Counties | {selected[["state","county"]].drop_duplicates().shape[0]} |
    | States | {selected["state"].nunique()} |
    | Load | {_total:,.0f} MW |
    | Operational facilities | {_op_MW:,.0f} MW ({_op_MW/_total if _total else 0:.0%}) |
    | Under construction facilities | {_total-_op_MW:,.0f} MW |
    | Largest facility | {_top} ({selected.loc[_top,"Owner"]}), {selected["elec_total_MW"].iloc[0]:,.0f} MW ({selected["elec_total_MW"].iloc[0]/_total if _total else 0:.0%}) |
    | Facilities with no load in {year.value} | {_zero} |

    Load is reported power in the year with a load factor of 1.0
    (see `Datacenters.load_MW`).
    """)
    summary # pylint: disable=pointless-statement
    return


@app.cell
def _(selected):
    _columns = ["Owner","Category","BA","state","county","Location",
        "Current Power MW","Planned Final Power MW",
        "Expected Completion Year","elec_total_MW"]
    data = selected[_columns].rename({"BA":"BA (fips REGION)",
        "elec_total_MW":"Load MW"},axis=1)
    return (data,)


@app.cell
def _(go, mo, selected, year):
    # Categorical slots 1 and 2 of the dataviz reference palette
    _colors = {True:"#257de0",False:"#f47230"}
    _data = selected[selected["elec_total_MW"]>0]
    if _data.empty:
        plot = mo.md(f"No data center has load in {year.value}.")
    else:
        _share = _data["elec_total_MW"] / _data["elec_total_MW"].sum()
        _operational = _data["Category"].str.startswith("Operational")
        _figure = go.Figure(go.Pie(
            labels=_data.index,
            values=_data["elec_total_MW"],
            sort=False,
            direction="clockwise",
            marker={"colors":[_colors[x] for x in _operational],
                "line":{"color":"white","width":2}},
            # label only segments large enough to hold a label
            text=[x if y >= 0.04 else "" for x,y in zip(_data.index,_share)],
            textinfo="text",
            textposition="inside",
            insidetextorientation="radial",
            customdata=_data[["Owner","state","county"]].values,
            hovertemplate="<b>%{label}</b><br>%{customdata[0]}<br>"
                "%{customdata[2]}, %{customdata[1]}<br>"
                "%{value:,.0f} MW (%{percent})<extra></extra>",
            ))
        _figure.update_layout(showlegend=False,height=560,
            margin={"t":20,"b":20,"l":20,"r":20},
            uniformtext={"minsize":10,"mode":"hide"})
        _excluded = len(selected) - len(_data)
        plot = mo.vstack([
            mo.md(f"Each segment is one data center, sized by its load in"
                f" {year.value}. "
                f"<span style='color:#257de0'>&#9632;</span> operational "
                f"&nbsp; <span style='color:#f47230'>&#9632;</span> under"
                f" construction. Hover a segment for its name and load."
                + (f" {_excluded} {'facility' if _excluded == 1 else 'facilities'}"
                f" with no load in {year.value} not shown." if _excluded else "")),
            _figure,
            ])
    return (plot,)


@app.cell
def _(data, mo, plot):
    mo.ui.tabs({
        "Data": mo.ui.table(data,selection=None,page_size=20),
        "Plot": plot,
        })
    return


if __name__ == "__main__":
    app.run()
