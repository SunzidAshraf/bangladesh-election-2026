"""Draw the 300 seats from openly licensed government boundaries.

Run:  python build_map.py bgd_admin3.geojson
Get that file from https://data.humdata.org/dataset/cod-ab-bgd (Bangladesh Bureau of Statistics, CC BY-IGO).

Most seats are whole upazilas or cities, so their outlines are real. 29 areas are shared by several seats and
have no published dividing lines under an open licence. Those are split half-way between the seats' rough centre
points in shared_area_points.csv, so the lines inside them are only a sketch.
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import geopandas as gpd
import shapely
from shapely.geometry import MultiPoint, Point, mapping
from shapely.ops import voronoi_diagram

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "dashboard" / "data" / "seats_map.geojson"
METRES = 32646  # UTM zone 46N
TOLERANCE = 300  # simplifies outlines by about 150 m


def read(name):
    with open(HERE / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main(source):
    seats_of, name = defaultdict(set), {}
    for r in read("area_to_seat.csv"):
        seats_of[r["BBS_Code"]].add(int(r["Seat_No"]))
        name[int(r["Seat_No"])] = r["Constituency"]
    points = {(r["BBS_Code"], int(r["Seat_No"])): (float(r["Lon"]), float(r["Lat"])) for r in read("shared_area_points.csv")}

    areas = gpd.read_file(source).to_crs(METRES)
    areas = areas.set_index("adm3_pcode")[["geometry"]]
    assert set(areas.index) == set(seats_of), "areas and polling-centre list differ"
    areas["geometry"] = shapely.coverage_simplify(areas.geometry.to_numpy(), TOLERANCE)

    parts, shared = defaultdict(list), set()
    for area, shape in areas.geometry.items():
        seats = sorted(seats_of[area])
        if len(seats) == 1:
            parts[seats[0]].append(shape)
            continue
        shared.update(seats)
        spots = gpd.GeoSeries([Point(points[area, s]) for s in seats], crs=4326).to_crs(METRES)
        cells = voronoi_diagram(MultiPoint(list(spots)), envelope=shape.buffer(50_000))
        for seat, spot in zip(seats, spots):
            cell = next(c for c in cells.geoms if c.contains(spot))
            parts[seat].append(cell.intersection(shape))

    numbers = sorted(parts)
    assert numbers == list(range(1, 301))
    merged = gpd.GeoSeries([shapely.union_all(parts[n], grid_size=0.5) for n in numbers], index=numbers, crs=METRES)
    total, overlap = areas.geometry.area.sum(), merged.area.sum()
    assert abs(total - overlap) / total < 1e-4, "seats overlap or leave gaps"
    features = []
    for n, shape in merged.to_crs(4326).items():
        shape = shapely.set_precision(shape, 1e-5)
        features.append({"type": "Feature", "properties": {"seat": n, "approx": n in shared}, "geometry": mapping(shape)})
    OUT.write_text(json.dumps({"type": "FeatureCollection", "features": features}, separators=(",", ":")), encoding="utf-8")
    print(len(features), "seats,", len(shared), "with a sketched line;", OUT.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main(sys.argv[1])
