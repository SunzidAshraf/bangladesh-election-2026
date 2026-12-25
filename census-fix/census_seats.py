"""Work out 2022 census figures for all 300 seats from the Bureau of Statistics workbooks.

Run:  python census_seats.py        (takes about a minute)
Writes census_300_seats.csv, with the same columns as the original Socio_Economic_Data.csv.
"""
import csv
import re
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from read_census import read_workbook

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BBS = ROOT / "raw-data" / "census"  # one workbook per district, see ../docs/DATA.md
AREAS = ROOT / "fixed-map" / "area_to_seat.csv"  # which upazilas and cities vote in which seat

# Where the workbook or the census spells a name differently from the map.
BOOKS = {
    "Barguna": "Borguna", "Brahmanbaria": "Brahmmanbaria", "Chandpur": "Chadpur", "Chapainababganj": "Chapainawabganj",
    "Cox's Bazar": "Cox_s Bazar", "Jhalokati": "Jhalkhathi", "Moulvibazar": "Maulvibazar", "Netrakona": "Netrokona",
    "Noakhali": "Noahkhali",
}
NAMES = {
    "Bagharpara": "Bagherpara", "Atowari": "Atwari", "Tentulia": "Tetulia",
    "Nesarabad (Swarupkathi)": "Nesarabad", "Barishal Sadar (Kotwali)": "Barishal Sadar",
}
REST = None  # every union and town not listed for the other seats

# Upazilas shared by two or more seats: the unions and towns that vote in each.
UNIONS = {
    "Ranishankail": {"Thakurgaon-2": ["Dharmagar", "Kashipur"], "Thakurgaon-3": REST},
    "Sirajganj Sadar": {"Sirajganj-1": ["Bagbati", "Chhongachha", "Mechhra", "Ratankandi"], "Sirajganj-2": REST},
    "Chuadanga Sadar": {"Chuadanga-2": ["Begumpur", "Garaitupi", "Nehalpur", "Titudaha"], "Chuadanga-1": REST},
    "Jhenaidah Sadar": {"Jhenaidah-4": ["Fursandi", "Ghorshal", "Maharajpur", "Naldanga"], "Jhenaidah-2": REST},
    "Jashore Sadar": {"Jashore-4": ["Basundia"], "Jashore-3": REST},
    "Magura Sadar": {"Magura-2": ["Berail Palita", "Gopalgram", "Kuchiamora", "Shatrujitpur"], "Magura-1": REST},
    "Narail Sadar": {
        "Narail-1": ["Bhadrabila", "Bichhali", "Kalora", "Sheikhhati", "Shingasholpur"], "Narail-2": REST},
    "Dighalia": {"Khulna-3": ["Arangghata", "Jogipol"], "Khulna-4": REST},
    "Manikganj Sadar": {"Manikganj-2": ["Bhararia", "Hatipara", "Putail"], "Manikganj-3": REST},
    "Keraniganj": {"Dhaka-3": ["Aganagar", "Jinjira", "Konda", "Shubhadhya", "Tegharia"], "Dhaka-2": REST},
    "Savar": {
        "Dhaka-2": ["Amin Bazar", "Bhakurta", "Tentuljhora"], "Dhaka-14": ["Bangaon", "Kaundia"], "Dhaka-19": REST},
    "Gazipur Sadar": {
        "Gazipur-2": ["Gazipur Cantonment"], "Gazipur-3": ["Bhawalgar", "Mirzapur", "Pirujali"], "Gazipur-5": ["Baria"]},
    "Narsingdi Sadar": {"Narsingdi-2": ["Amdia", "Meherpara", "Panchdona"], "Narsingdi-1": REST},
    "Kashiani": {
        "Gopalganj-2": ["Bethuri", "Fukra", "Hatiara", "Nijamkandi", "Orakandi", "Puishur", "Singa"], "Gopalganj-1": REST},
    "Madaripur Sadar": {
        "Madaripur-3": ["Ghatmajhi", "Jhaudi", "Kendua", "Khoajpur", "Mustafapur"], "Madaripur-2": REST},
    "Bhedarganj": {
        "Shariatpur-3": ["Bhedarganj Paurashava", "Chhaygaon", "Mahishar", "Narayanpur", "Rambhadrapur"],
        "Shariatpur-2": REST},
    "Bijoynagar": {"Brahmanbaria-2": ["Budhanti", "Chandura"], "Brahmanbaria-3": REST},
    "Sonaimuri": {"Noakhali-2": ["Ambarnagar", "Barogaon", "Nateshwar"], "Noakhali-1": REST},
    "Noakhali Sadar": {"Noakhali-5": ["Ashwadia", "Neazpur"], "Noakhali-4": REST},
    "Lakshmipur Sadar": {
        "Lakshmipur-2": ["Bashikpur", "Char Ramani", "Char Ruhita", "Dakkhin Hamchadi", "Dalalbazar", "Parbatinagar",
                         "Shakchar", "Tumchar", "Uttar Hamchadi"],
        "Lakshmipur-3": REST},
    "Satkania": {
        "Chattogram-14": ["Bazalia", "Dharmapur", "Kaliaish", "Keochia", "Khagaria", "Purangar"], "Chattogram-15": REST},
}


def r(*pairs):
    """r((1, 3), (7, 7)) means wards 1, 2, 3 and 7."""
    return {n for a, b in pairs for n in range(a, b + 1)}


# Cities shared by two or more seats: the wards that vote in each. The census wards of 2022 are used.
WARDS = {
    "Rangpur City Corporation": {"Rangpur-1": r((1, 9)), "Rangpur-3": r((10, 33))},
    "Khulna City Corporation": {"Khulna-2": r((16, 31)), "Khulna-3": r((1, 15))},
    "Narayanganj City Corporation": {"Narayanganj-3": r((1, 10)), "Narayanganj-5": r((11, 27))},
    "Gazipur City Corporation": {
        "Gazipur-1": r((1, 18)), "Gazipur-2": r((19, 39), (43, 57)), "Gazipur-5": r((40, 42))},
    "Chattogram City Corporation": {
        "Chattogram-4": r((9, 10)), "Chattogram-5": r((1, 2)), "Chattogram-8": r((3, 7)),
        "Chattogram-9": r((15, 23), (31, 35)), "Chattogram-10": r((8, 8), (11, 14), (24, 26)),
        "Chattogram-11": r((27, 30), (36, 41))},
    "Dhaka South City Corporation": {
        "Dhaka-4": r((47, 47), (51, 54), (58, 61)), "Dhaka-5": r((48, 50), (62, 70)), "Dhaka-6": r((34, 34), (37, 46)),
        "Dhaka-7": r((23, 33), (35, 36), (56, 57)), "Dhaka-8": r((8, 13), (19, 21)), "Dhaka-9": r((1, 7), (71, 75)),
        "Dhaka-10": r((14, 18), (22, 22), (55, 55))},
    # Ward 98 is the cantonment.
    "Dhaka North City Corporation": {
        "Dhaka-11": r((21, 23), (37, 42)), "Dhaka-12": r((24, 27), (35, 36)), "Dhaka-13": r((28, 34)),
        "Dhaka-14": r((7, 12)), "Dhaka-15": r((4, 4), (13, 14), (16, 16)), "Dhaka-16": r((2, 3), (5, 6)),
        "Dhaka-17": r((15, 15), (18, 20), (98, 98)), "Dhaka-18": r((1, 1), (17, 17), (43, 54))},
    # The part of the city south of the river that votes in Sylhet-3 joined it after the census,
    # so the census still counts it in Dakkhin Surma Upazila.
    "Sylhet City Corporation": {"Sylhet-1": r((1, 27)), "Sylhet-3": set()},
}
EXTRA = {("Rangpur City Corporation", "Cantonment"): "Rangpur-3"}  # an army area listed beside the wards


def split_upazila(rows, area, seats):
    """The unions and towns of a shared upazila, by seat. Stops if they do not add up to the upazila."""
    parent = f"{area} Upazila"
    size = {n: v[0] for _, p, n, v in rows if p == parent and n != parent and not n.startswith("Ward")}
    size.pop("Rajendrapur Cantonment", None)  # the same people as "Gazipur Cantonment"
    size.pop("Cantonment Area", None)  # part of "Jashore Cantonment"
    if sum(size.values()) != pick(rows, parent, parent)[0]:
        raise ValueError(f"{parent}: its parts add up to {sum(size.values())}, not {pick(rows, parent, parent)[0]}")
    full = {s: None if v is REST else [n if n in size else f"{n} Union" for n in v] for s, v in seats.items()}
    listed = [n for v in full.values() if v for n in v]
    if set(listed) - set(size) or len(listed) != len(set(listed)):
        raise ValueError(f"{parent}: wrong names {set(listed) - set(size)}")
    left = [n for n in size if n not in listed]
    if left and REST not in seats.values():
        raise ValueError(f"{parent}: in no seat: {left}")
    return {s: [(parent, left if v is None else v)] for s, v in full.items()}


def split_city(rows, city, seats):
    """The wards of a shared city, by seat. Stops if they do not add up to the city."""
    start = next(i for i, x in enumerate(rows) if x[2] == city)
    parts, total = defaultdict(list), 0
    for _, thana, name, v in rows[start + 1:]:
        if name.endswith(("Upazila", "City Corporation")):
            break
        ward = re.match(r"Ward No\.? *(\d+)", name)
        if not ward and (city, name) not in EXTRA:
            continue
        seat = EXTRA.get((city, name)) or next(s for s, w in seats.items() if int(ward[1]) in w)
        parts[seat].append((thana, [name]))
        total += v[0]
    if total != rows[start][3][0]:
        raise ValueError(f"{city}: its wards add up to {total}, not {rows[start][3][0]}")
    return parts


COLUMNS = [
    "Youth_Electorate_Pct", "Senior_Electorate_Pct", "First_Time_Voter_Pct", "Male_Pop", "Female_Pop",
    "Female_to_Male_Ratio", "Female_Pop_Pct", "Pucca_Pct", "Semi_Pucca_Pct", "Kancha_Pct", "Jhupri_Pct",
    "Extreme_Poverty_Pct", "Wealth_Polarization_Index", "Organized_Learning_Pct", "Sanitation_Pct",
    "Electricity_Pct", "Clean_Fuel_Pct", "NEET_Youth_Pct", "Financial_Inclusion_Pct", "Internet_Pct",
]


def pick(rows, parent, name):
    """The one row for a union or ward inside an upazila, or for the upazila itself."""
    hits = [v for _, p, n, v in rows if n == name and (p == parent or name == parent)]
    return hits[0] if hits else None


def work_out(tables, parts):
    """Add up counts, and average percentages weighted by the people or homes they describe."""
    places = [(p, n) for p, names in parts for n in (names or [p])]
    ages = [pick(tables["ages"], *x) for x in places]
    people = [pick(tables["people"], *x) for x in places]
    homes = [pick(tables["housing"], *x) for x in places]
    fuel = [pick(tables["fuel"], *x) for x in places]
    for i, p in enumerate(people):
        if p and p[1] == 0:  # nobody lives in an ordinary home there, so the home tables leave it out
            homes[i], fuel[i] = homes[i] or [0] * 6, fuel[i] or [0] * 13
    for table in (ages, people, homes, fuel):
        missing = [x for x, v in zip(places, table) if v is None]
        if missing:
            raise LookupError(f"not in the workbook: {missing}")

    total = sum(a[0] for a in ages)
    adults = total - sum(sum(a[1:4]) for a in ages)
    male, female = sum(p[5] for p in people), sum(p[6] for p in people)

    def average(values, weights):
        if any(v is None for v in values):
            return None
        return sum(v * w for v, w in zip(values, weights)) / sum(weights)

    home_count = [f[0] for f in fuel]
    pucca = semi = kancha = jhupri = None
    # The Bureau's own Barguna file has job figures in the housing table, so check the four types add up to 100%.
    if all(abs(sum(h[2:6]) - 100) < 1 or not n for h, n in zip(homes, home_count)):
        pucca, semi, kancha, jhupri = (average([h[i] for h in homes], home_count) for i in (2, 3, 4, 5))
    everyone = [a[0] for a in ages]
    weights = {
        "Organized_Learning_Pct": [a[1] for a in ages], "NEET_Youth_Pct": [a[4] + a[5] for a in ages],
        "Internet_Pct": [a[0] - a[1] for a in ages], "Financial_Inclusion_Pct": [a[0] - sum(a[1:4]) for a in ages],
        "Sanitation_Pct": everyone, "Electricity_Pct": everyone, "Clean_Fuel_Pct": everyone,
    }
    sdg = [pick(tables.get("sdg", []), *x) or {} for x in places]
    result = {k: average([s.get(k) for s in sdg], w) for k, w in weights.items()}

    def fill(key, table, value, w):
        if result[key] is None and table in tables:
            rows = [pick(tables[table], *x) for x in places]
            if all(r is not None for r in rows):
                result[key] = average([value(r) for r in rows], w)

    # Workbooks without the indicator sheet: the main tables hold these four. The other three stay empty.
    fill("NEET_Youth_Pct", "neet", lambda r: r[0], weights["NEET_Youth_Pct"])
    fill("Internet_Pct", "internet", lambda r: r[6], weights["Internet_Pct"])
    fill("Electricity_Pct", "fuel", lambda r: r[12], home_count)
    fill("Clean_Fuel_Pct", "fuel", lambda r: sum(r[7:11]), home_count)
    result.update({
        "Youth_Electorate_Pct": 100 * sum(sum(a[4:7]) for a in ages) / adults,
        "Senior_Electorate_Pct": 100 * sum(sum(a[13:18]) for a in ages) / adults,
        "First_Time_Voter_Pct": 100 * sum(a[4] for a in ages) / adults,
        "Male_Pop": male, "Female_Pop": female, "Female_to_Male_Ratio": 100 * female / male,
        "Female_Pop_Pct": 100 * female / (male + female),
        "Pucca_Pct": pucca, "Semi_Pucca_Pct": semi, "Kancha_Pct": kancha, "Jhupri_Pct": jhupri,
        "Extreme_Poverty_Pct": None if pucca is None else kancha + jhupri,
        "Wealth_Polarization_Index": None if pucca is None else pucca / (kancha + jhupri + 0.01),
    })
    return result


def load(name):
    return read_workbook(BBS / f"{name}.xlsx")


def district_seats(job):
    """Every seat in one district: {seat number: (seat, places, figures)}."""
    district, areas = job
    tables = load(BOOKS.get(district, district))
    places, names = defaultdict(list), {}
    for area in dict.fromkeys(a["Area"] for a in areas):
        seats = {a["Constituency"].replace("- ", "-"): int(a["Seat_No"]) for a in areas if a["Area"] == area}
        names.update({no: s for s, no in seats.items()})
        if area in UNIONS or area in WARDS:
            plan, split = (UNIONS, split_upazila) if area in UNIONS else (WARDS, split_city)
            if set(plan[area]) != set(seats):
                raise ValueError(f"{area}: the map has {set(seats)}")
            for seat, parts in split(tables["ages"], area, plan[area]).items():
                places[seats[seat]] += parts
        elif len(seats) == 1:
            seat, no = next(iter(seats.items()))
            if not area.endswith("City Corporation"):
                places[no].append((f"{NAMES.get(area, area)} Upazila", None))
            elif tables.get("sdg"):
                # The Bureau's indicator table has wrong city rows for sanitation and clean fuel, so add up the wards.
                places[no] += split_city(tables["ages"], area, {seat: r((1, 99))})[seat]
            else:
                places[no].append((area, None))
        else:
            raise ValueError(f"{area} is shared but has no list")
    return {no: (names[no], parts, work_out(tables, parts)) for no, parts in places.items()}


def main():
    by_district = defaultdict(list)
    with open(AREAS, encoding="utf-8-sig", newline="") as f:
        for a in csv.DictReader(f):
            by_district[a["District"]].append(a)
    done = {}
    with ProcessPoolExecutor(5) as pool:
        for seats in pool.map(district_seats, by_district.items()):
            done.update(seats)
    if sorted(done) != list(range(1, 301)):
        raise ValueError(f"{len(done)} seats, not 300")
    with open(HERE / "census_300_seats.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Seat_No", "Constituency", *COLUMNS])
        for no, (name, _, figures) in sorted(done.items()):
            w.writerow([no, name, *("" if figures[c] is None else round(figures[c], 2) for c in COLUMNS)])
    print("seats written:", len(done))


if __name__ == "__main__":
    main()
