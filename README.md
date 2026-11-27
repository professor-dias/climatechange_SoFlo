# Florida: Heating and Rising Seas

A one-page website with one year slider, from 1895 to 2222. One side shows how warm Florida gets. The other side shows how high the water rises.

## Three kinds of numbers

1. **Measured:** recorded by instruments.
2. **Projected:** published science scenarios.
3. **Illustrative:** our own extension of the last published trend. It is not a forecast.

## What is in this folder

- `index.html`: the website. All the chart data is inside it.
- `florida_inputs.csv`: every input the website uses, with its source. Check numbers here.
- `build.py`: turns the files in `raw/` into the CSV, then turns the CSV into the website.
- `template.html`: the page design.
- `raw/`: the downloaded source data.

## Rebuild the website

```bash
pip install -r requirements.txt
python3 build.py
```

The map and map tiles need an internet connection.

## Sources

1. Measured temperature: [NOAA NCEI Climate at a Glance](https://www.ncei.noaa.gov/access/monitoring/climate-at-a-glance/statewide/time-series), Florida statewide annual average, 1895–2025.
2. Projected temperature: LOCA CMIP5 weighted multi-model mean (RCP4.5 and RCP8.5), through RCC-ACIS GridData, to 2099.
3. Measured sea level: [NOAA CO-OPS](https://tidesandcurrents.noaa.gov/) monthly mean sea level at six gauges: Key West, Virginia Key, Naples, St. Petersburg, Fernandina Beach, and Pensacola.
4. Projected sea level: [NOAA 2022 Sea Level Rise Technical Report](https://oceanservice.noaa.gov/hazards/sealevelrise/sealevelrise-tech-report.html) (Sweet et al.), median values, to 2150.
5. Flood map layers: [NOAA Sea Level Rise Viewer](https://coast.noaa.gov/slr/), NOAA Office for Coastal Management.
6. Satellite imagery: USGS The National Map.

## Read this before using the numbers

1. The temperature projections use CMIP5, not the newer CMIP6.
2. We shifted the model temperatures by about −0.41°F to match the measured 1950–2005 average.
3. We drew straight lines between NOAA's published sea level years.
4. Everything after 2099 (temperature) and 2150 (sea level) is illustrative.
5. Sea level numbers are compared with about 2005. Map layers start from NOAA's current high-tide line.
6. The map stops at 10 feet.
7. City label and zoom positions were typed by hand.

## Map disclaimer

NOAA provides the flood layers "as is," without warranty. Use them only as a planning reference. Do not use them for navigation, permitting, or legal purposes. They show the scale of possible flooding, not exact locations.
