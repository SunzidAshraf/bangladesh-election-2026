"""Read the census tables this project needs from one BBS district workbook.

Tables are found by their headings, not their sheet names, because some
workbooks have tables under the wrong sheet name (Barguna, for example).
"""
import re

import openpyxl

TABLES = [  # first match wins
    ("sdg", r"participation in organi[sz]ed learning"),
    ("internet", r"internet user"),
    ("toilet", r"toilet facilities"),
    ("fuel", r"source of cooking"),
    ("water", r"source of drinking"),
    ("housing", r"semi-? ?pucca"),
    ("neet", r"aged 15-24.*(not|neet)"),
    ("people", r"hijra"),
    ("ages", r"0-4.*5-9.*10-14.*75-79"),
]
# \b, because some neighbourhoods have names like "Manthana".
AREA = re.compile(r"(\bUpazila|\bThana|Union|Paurashava|City Corporation)$|^Ward No|Cantonment", re.I)
SDG_CODES = {"Organized_Learning_Pct": "4.2.2", "Sanitation_Pct": "6.2.1 (a)", "Electricity_Pct": "7.1.1",
             "Clean_Fuel_Pct": "7.1.2", "NEET_Youth_Pct": "8.6.1", "Financial_Inclusion_Pct": "8.10.2",
             "Internet_Pct": "17.8.1"}


def number(cell):
    if isinstance(cell, (int, float)):
        return float(cell)
    try:
        return float(str(cell).replace(",", "").strip())
    except ValueError:
        return None


def split_row(row):
    """Return (codes before the name, name, values after it)."""
    for i, c in enumerate(row):
        first = i + 2 if len(row) > i + 1 and row[i + 1] is None else i + 1  # Cox's Bazar has an empty area column
        # The name is the text just before the figures; Barguna also has a text column among its codes.
        if (isinstance(c, str) and re.search(r"[A-Za-z]{3}", c) and len(row) > first + 2
                and all(number(x) is not None for x in row[first:first + 3])):
            return [str(x or "").strip() for x in row[:i]], " ".join(c.split()).replace("Monohardi", "Manohardi"), [number(x) for x in row[first:]]
    return None


def read_workbook(path):
    """{table: [(codes, parent upazila or thana, name, values), ...]} for upazilas, thanas, unions and wards."""
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    out = {}
    for sheet in book.worksheets:
        rows = sheet.iter_rows(values_only=True)
        head = [r for _, r in zip(range(10), rows)]
        text = " ".join(" ".join(str(c).split()) for r in head for c in r if c is not None).lower()
        table = next((t for t, p in TABLES if re.search(p, text)), None)
        if table is None or table in out:
            continue
        order = None
        if table == "sdg":
            # Column of each indicator, from its code; the first is the total where men and women are separate.
            order = {}
            for key, code in SDG_CODES.items():
                order[key] = next((i for r in head for i, c in enumerate(r)
                                   if code.replace(" ", "") in str(c or "").replace(" ", "").replace("\n", "")), None)
        found, parent, district = [], None, None
        for r in head[4:] + list(rows):
            s = split_row(r)
            if s is None or sum(v is not None for v in s[2]) < 3:
                continue
            codes, name, values = s
            if district is None and name not in ("Rural", "Urban") and not AREA.search(name):
                district = name
                found.append((codes, None, name, values if order is None else {k: number(r[i]) for k, i in order.items() if i is not None}))
                continue
            if not AREA.search(name):
                continue
            if re.search(r"(\bUpazila|\bThana|City Corporation)$", name, re.I):
                parent = name
            if order is not None:
                values = {k: number(r[i]) for k, i in order.items() if i is not None}
            found.append((codes, parent, name, values))
        out[table] = found
    book.close()
    return out
