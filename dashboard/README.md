# Dashboard

A Streamlit app with seven tabs: map, seat results, winners, referendum, data, charts and hypotheses.

## Run it
    pip install -r requirements.txt
    streamlit run app.py

The map needs an internet connection, because it loads the Leaflet library from unpkg.com.

## Rebuild the data
Everything the app needs is in `data/`. To rebuild it:

- `python prepare_data.py` makes the vote, referendum and census tables. It needs the raw files listed in `../docs/DATA.md`.
- `python ../fixed-map/build_map.py <boundary file>` makes the map.
- `python ../analysis/run_all.py` makes `data/analysis`, which the Hypotheses tab shows.
