"""
Florida climate website builder.

    python3 build.py

STEP 1  raw/ (NOAA downloads)  ->  florida_inputs.csv
STEP 2  florida_inputs.csv     ->  index.html

Step 2 reads ONLY the CSV, so every number on the website can be checked there.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
CSV = HERE / "florida_inputs.csv"

END_YEAR = 2222
M_TO_FT = 3.28084
CM_TO_FT = 0.0328084

GAUGES = {
    8724580: "Key West",
    8723214: "Virginia Key (Miami)",
    8725110: "Naples",
    8726520: "St. Petersburg",
    8720030: "Fernandina Beach",
    8729840: "Pensacola",
}

SRC_TEMP_OBS = "NOAA NCEI Climate at a Glance, Florida statewide annual average temperature"
SRC_TEMP_PROJ = "LOCA CMIP5 weighted multi-model mean, Florida state mean, via RCC-ACIS GridData"
SRC_SEA_OBS = "NOAA CO-OPS monthly mean sea level"
SRC_SEA_PROJ = "NOAA 2022 Sea Level Rise Technical Report (Sweet et al.), median (MED) values"

rows = []


def add(section, series, location, year, value, unit, data_type,
        source="", note="", raw_value="", raw_unit=""):
    rows.append(dict(section=section, series=series, location=location, year=year,
                     value=value, unit=unit, data_type=data_type,
                     raw_value=raw_value, raw_unit=raw_unit, source=source, note=note))


# ---------------------------------------------------------------- HEAT
def build_heat():
    obs = pd.read_csv(RAW / "ncei" / "florida_annual_tavg.csv", comment="#")
    obs["year"] = obs["Date"].astype(str).str[:4].astype(int)
    obs = obs.set_index("year")["Value"]
    for year, v in obs.items():
        add("heat", "observed", "Florida", year, round(float(v), 2), "deg F", "measured",
            SRC_TEMP_OBS, raw_value=v, raw_unit="deg F")

    add("heat", "baseline_1901_1960", "Florida", "", round(float(obs.loc[1901:1960].mean()), 2),
        "deg F", "calculated", SRC_TEMP_OBS, "Average of measured 1901-1960")

    for key, series in [("rcp45", "lower"), ("rcp85", "higher")]:
        data = json.loads((RAW / "acis" / f"{key}.json").read_text())["data"]
        model = pd.Series({int(y): float(d["FL"]) for y, d in data})
        # Line the model up with the measured record over their shared history.
        offset = float(obs.loc[1950:2005].mean() - model.loc[1950:2005].mean())
        adjusted = model + offset
        for year in range(2006, 2100):
            add("heat", series, "Florida", year, round(float(adjusted[year]), 2), "deg F",
                "projected", SRC_TEMP_PROJ,
                f"{key.upper()}; model value {offset:+.3f} deg F to match measured 1950-2005 average",
                raw_value=round(float(model[year]), 4), raw_unit="deg F")

        slope = float(np.polyfit(np.arange(2070, 2100), adjusted.loc[2070:2099], 1)[0])
        for year in range(2100, END_YEAR + 1):
            add("heat", series, "Florida", year,
                round(float(adjusted[2099] + slope * (year - 2099)), 2), "deg F",
                "illustrative", "Our extension, NOT a published projection",
                f"{key.upper()} 2099 value plus its 2070-2099 straight-line rate ({slope:.4f} deg F/yr)")


# ---------------------------------------------------------------- SEA, measured
def build_sea_observed():
    station_series = {}
    for sid, name in GAUGES.items():
        data = json.loads((RAW / "coops" / f"{sid}.json").read_text())["data"]
        df = pd.DataFrame(data)
        df["MSL"] = pd.to_numeric(df["MSL"], errors="coerce")
        df["year"] = df["year"].astype(int)
        g = df.dropna(subset=["MSL"]).groupby("year")["MSL"]
        annual = g.mean()[g.count() >= 10]              # need 10+ months in a year
        base_years = annual.loc[1996:2014]              # 19 years centred on 2005
        base = float(base_years.mean())
        rise = (annual - base) * M_TO_FT
        station_series[name] = rise
        for year, v in rise.items():
            add("sea_station", "observed", name, year, round(float(v), 3), "ft vs ~2005",
                "measured", f"{SRC_SEA_OBS}, station {sid}",
                f"Minus 1996-2014 average ({base:.4f} m, {len(base_years)} yrs), converted to feet",
                raw_value=round(float(annual[year]), 4), raw_unit="m vs station MSL datum")

    table = pd.DataFrame(station_series).sort_index()
    for year, r in table.iterrows():
        n = int(r.count())
        if n >= 2:
            add("sea", "observed", "Florida average", year, round(float(r.mean()), 3),
                "ft vs ~2005", "measured", SRC_SEA_OBS, f"Average of {n} of 6 tide gauges")


# ---------------------------------------------------------------- SEA, projected
def build_sea_projected():
    path = RAW / "slr2022" / "unzipped" / "SLR_TF U.S. Sea Level Projections.csv"
    raw = pd.read_csv(path, header=None, low_memory=False)
    header_row = raw.index[raw[0] == "PSMSL Site"][0]
    table = raw.iloc[header_row + 1:].copy()
    table.columns = raw.iloc[header_row]
    table["NOAA ID"] = pd.to_numeric(table["NOAA ID"], errors="coerce")

    years = [2005, 2020] + list(range(2030, 2151, 10))
    scenarios = {"0.3 - MED": "low", "0.5 - MED": "intermediate_low",
                 "1.0 - MED": "intermediate", "1.5 - MED": "intermediate_high",
                 "2.0 - MED": "high"}

    for label, series in scenarios.items():
        per_station = []
        for sid, name in GAUGES.items():
            match = table[(table["NOAA ID"] == sid) & (table["Scenario"] == label)]
            if len(match) != 1:
                raise ValueError(f"Expected one row for {name} {label}, found {len(match)}")
            cm = np.array([float(match[f"RSL{y} (cm)"].iloc[0]) for y in years])
            per_station.append(cm)
            for year, v in zip(years, cm):
                add("sea_station", series, name, year, round(float(v * CM_TO_FT), 3),
                    "ft vs ~2005", "projected", SRC_SEA_PROJ, f"Scenario '{label}'",
                    raw_value=v, raw_unit="cm")

        mean_ft = np.mean(per_station, axis=0) * CM_TO_FT
        for year in range(2005, 2151):
            kind = "projected" if year in years else "interpolated"
            add("sea", series, "Florida average", year,
                round(float(np.interp(year, years, mean_ft)), 3), "ft vs ~2005", kind,
                SRC_SEA_PROJ,
                "Average of 6 gauges" if kind == "projected"
                else "Straight line between NOAA's published years")

        rate = (mean_ft[-1] - mean_ft[-2]) / 10.0       # 2140-2150
        for year in range(2151, END_YEAR + 1):
            add("sea", series, "Florida average", year,
                round(float(mean_ft[-1] + rate * (year - 2150)), 3), "ft vs ~2005",
                "illustrative", "Our extension, NOT a NOAA projection",
                f"2150 value plus the 2140-2150 rate ({rate:.4f} ft/yr)")


# ---------------------------------------------------------------- MAP settings
def build_map_inputs():
    cities = {"Jacksonville": (30.332, -81.656), "Tampa": (27.951, -82.457),
              "Orlando": (28.538, -81.379), "Miami": (25.762, -80.192),
              "Key West": (24.555, -81.780)}
    for name, (lat, lon) in cities.items():
        note = "Approximate city centre, typed by hand (not from NOAA)"
        add("map", "city_lat", name, "", lat, "degrees", "map label", note=note)
        add("map", "city_lon", name, "", lon, "degrees", "map label", note=note)
    views = {"All Florida": (27.2, -83.3, 5.75), "Miami": (25.78, -80.22, 10.5),
             "Florida Keys": (24.75, -81.2, 9), "Everglades": (25.5, -80.95, 9),
             "Tampa Bay": (27.85, -82.55, 10), "Jacksonville": (30.35, -81.55, 10)}
    for name, (lat, lon, zoom) in views.items():
        for key, v, unit in [("view_lat", lat, "degrees"), ("view_lon", lon, "degrees"),
                             ("view_zoom", zoom, "zoom level")]:
            add("map", key, name, "", v, unit, "setting", note="Zoom button, chosen by hand")
    add("map", "slider_end_year", "Florida", "", END_YEAR, "year", "setting", note="Project setting")
    add("map", "base_map_url", "Florida", "",
        "https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}",
        "url", "live map layer", "USGS The National Map")
    add("map", "flood_layer_url", "Florida", "",
        "https://coast.noaa.gov/arcgis/rest/services/dc_slr/slr_{level}ft/MapServer/tile/{z}/{y}/{x}",
        "url", "live map layer", "NOAA Office for Coastal Management, Sea Level Rise Viewer")
    add("map", "flood_layer_max", "Florida", "", 10, "ft", "setting",
        "NOAA Sea Level Rise Viewer", "Highest level NOAA maps; layers step by 0.5 ft")


# ---------------------------------------------------------------- STEP 2
def build_html():
    df = pd.read_csv(CSV, dtype=str, keep_default_na=False)

    def series(section, name):
        part = df[(df.section == section) & (df.series == name) & (df.year != "")]
        return [[int(r.year), float(r.value), r.data_type] for r in part.itertuples()]

    def one(section, name):
        return df[(df.section == section) & (df.series == name)].value.iloc[0]

    cities = []
    for name in df[df.series == "city_lat"].location:
        pick = df[df.location == name].set_index("series").value
        cities.append([name, float(pick["city_lat"]), float(pick["city_lon"])])

    places = []
    for name in df[df.series == "view_lat"].location:
        pick = df[(df.location == name) & df.series.str.startswith("view_")].set_index("series").value
        places.append([name, [float(pick["view_lat"]), float(pick["view_lon"])], float(pick["view_zoom"])])

    payload = {
        "places": places,
        "endYear": int(one("map", "slider_end_year")),
        "baseUrl": one("map", "base_map_url"),
        "heat": {k: series("heat", k) for k in ["observed", "lower", "higher"]},
        "sea": {k: series("sea", k) for k in ["observed", "low", "intermediate", "high"]},
        "tempBaseline": float(one("heat", "baseline_1901_1960")),
        "floodUrl": one("map", "flood_layer_url"),
        "floodMax": float(one("map", "flood_layer_max")),
        "cities": cities,
    }
    template = (HERE / "template.html").read_text()
    (HERE / "index.html").write_text(
        template.replace("/*__DATA__*/null", json.dumps(payload, separators=(",", ":"))))


if __name__ == "__main__":
    build_heat()
    build_sea_observed()
    build_sea_projected()
    build_map_inputs()
    pd.DataFrame(rows).to_csv(CSV, index=False)
    print(f"Wrote {CSV.name}: {len(rows):,} rows")
    build_html()
    print("Wrote index.html")
