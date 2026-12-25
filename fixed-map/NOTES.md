# Map of the 300 seats

`build_map.py` draws the dashboard's map, `../dashboard/data/seats_map.geojson`.

- **229 seats** are made of whole upazilas or cities, so their outlines are official ones, simplified by about 150 m.
- **71 seats** share one of 29 upazilas or cities with another seat. No openly licensed dividing lines were found, so each shared area is split half-way between the seats' rough centre points. **Those straight lines are a sketch, not real boundaries.** The least accurate are in Dhaka city.

## Files
- `area_to_seat.csv`: which seat each upazila or city votes in, from the Election Commission's list of 42,776 polling centres.
- `shared_area_points.csv`: rough centre point of each seat inside the shared areas, rounded to about 1 km.

## Limits
- Areas include rivers, so do not use them for population density.
- Gazipur-2: its two cantonment centres in Gazipur Sadar are not drawn.

## Licence
Boundaries: Bangladesh Bureau of Statistics through OCHA, HDX dataset [`cod-ab-bgd`](https://data.humdata.org/dataset/cod-ab-bgd), CC BY-IGO. They were joined into seats, simplified and split as described above.
