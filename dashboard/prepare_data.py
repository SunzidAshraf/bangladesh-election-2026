"""Build the dashboard's data files from the raw data and the corrections.

Run from anywhere:  python prepare_data.py
It reads ../raw-data (not in the repository, see ../docs/DATA.md), ../corrected-votes and ../census-fix, and writes ./data.
The map is drawn separately by ../fixed-map/build_map.py.
"""
import collections
import csv
import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OLD = ROOT / "raw-data" / "election"
OUT = HERE / "data"

DIVISIONS = {"Barisal": "Barishal", "Chittagong": "Chattogram"}
PARTIES = {"Jatiya Samajtantrik Dal": "Jatiya Samajtantrik Dal (JSD)"}
JATIYA_LOGO = "1702196200.png"  # the source also used this logo for some independents
NO_SHEET = {"Shariatpur-2", "Shariatpur-3"}
UNKNOWN = "Party not recorded"
JASHORE_1 = 85  # its signed sheet lacks one centre, so the later published votes are used

# Alliances as published for the 2026 election. Islami Andolan Bangladesh left the Jamaat-led one in January 2026.
BNP_SIDE = {
    "Bangladesh Nationalist Party", "Gono Odhikar Parishad", "National People's Party", "Ganosanhati Andolan",
    "Nationalist Democratic Movement", "Revolutionary Workers Party of Bangladesh",
    "Jamiat Ulema-e-Islam Bangladesh", "Bangladesh Jatiya Party (BJP)",
}
JAMAAT_SIDE = {
    "Bangladesh Jamaat-e-Islami", "National Citizen Party", "Bangladesh Khelafat Majlish", "Khelafat Majlis",
    "Amar Bangladesh Party", "Bangladesh Labour Party", "Bangladesh Khelafat Andolan",
    "Bangladesh Liberal Democratic Party", "Bangladesh Nezame Islam Party", "Bangladesh Development Party",
    "Jatiya Ganotantrik Party (JAGPA)",
}


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(name, rows):
    with open(OUT / name, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def number(text):
    return int(float(re.sub(r"[^\d.]", "", str(text)) or 0))


def tidy(name):
    """'Narayanganj- 1' -> 'Narayanganj-1', 'Barisal-3' -> 'Barishal-3'."""
    return re.sub(r"\s*-\s*", "-", name).replace("Barisal", "Barishal")


def enriched(columns, seat_rows, referendum_rows, census):
    """Rebuild grand_df_enriched.csv: one row per seat, same columns and formulas, nothing filled in."""
    ref = {r["Seat_No"]: r for r in referendum_rows}
    rows = []
    for s in seat_rows:
        no, c = s["Seat_No"], census[s["Seat_No"]]

        def num(k):
            return float(c[k]) if c[k] != "" else None

        def calc(f, *keys):
            values = [num(k) for k in keys]
            return "" if None in values else round(f(*values), 4)

        party, total = s["Winning_Party"], s["Candidate_Votes_Total"]
        row = {k: c[k] for k in columns if k in c} | {
            "Constituency": s["Constituency"], "Winning_Party": party, "Winner_Name": s["Winner"],
            "Winner_Votes": s["Winner_Votes"], "RunnerUp_Votes": s["Winner_Votes"] - s["Margin_Votes"],
            "Voter_Turnout_Pct": s["Turnout_Pct"], "Total_Valid_Votes": s["Valid_Votes"],
            "Total_Registered_Voters": s["Registered_Voters"],
            "YES_Pct": ref.get(no, {}).get("YES_Pct", ""), "NO_Pct": ref.get(no, {}).get("NO_Pct", ""),
            "Coalition": "BNP_COALITION" if party in BNP_SIDE else "JAMAAT_REFORM" if party in JAMAAT_SIDE else "INDEPENDENT_OTHER",
            "Winner_Vote_Share_Pct": round(100 * s["Winner_Votes"] / total, 2), "Victory_Margin_Pct": s["Margin_Pct"],
            "Digital_Youth_Index": calc(lambda a, b: a * b, "Internet_Pct", "Youth_Electorate_Pct"),
            "Urban_Proxy": calc(lambda a, b: a * b / 100, "Pucca_Pct", "Clean_Fuel_Pct"),
            "WPI_Log": calc(math.log1p, "Wealth_Polarization_Index"),
            "Infrastructure_Composite": calc(lambda *v: sum(v) / 3, "Electricity_Pct", "Sanitation_Pct", "Clean_Fuel_Pct"),
            "Deprivation_Index": calc(lambda a, b: (a + b) / 2, "NEET_Youth_Pct", "Extreme_Poverty_Pct"),
        }
        assert set(row) == set(columns), set(row) ^ set(columns)
        rows.append({"Seat_No": no, **{k: row[k] for k in columns}, "Vote_Check": s["Vote_Check"]})
    return rows


def main():
    OUT.mkdir(exist_ok=True)
    full = read(OLD / "bangladesh_election_data_local_fixed.csv")
    with_party = read(OLD / "Election_Party_Dataset.csv")
    fixed = read(ROOT / "corrected-votes" / "candidate_votes_49_seats.csv")
    fixed += read(ROOT / "corrected-votes" / "candidate_votes_sherpur3.csv")
    fixed += read(ROOT / "corrected-votes" / "candidate_votes_248_seats.csv")
    stats = {r["Constituency"]: r for r in read(OLD / "Constituency_Voting_Stats.csv")}
    referendum = {r["Constituency"]: r for r in read(OLD / "Referendum_Dataset.csv")}
    census = {int(r["Seat_No"]): r for r in read(ROOT / "census-fix" / "census_300_seats.csv")}
    official = {}
    for name in ("seat_sheet_list.json", "sherpur3_sheet_list.json"):
        with open(ROOT / "raw-data" / "result-sheets" / name, encoding="utf-8") as f:
            for r in json.load(f):
                official[int(r["constituency_id"])] = r

    seats = {int(float(r["Seat_No"])): (r["Constituency"], r["Division"]) for r in with_party}
    signed = collections.defaultdict(list)
    for r in fixed:
        signed[int(r["Seat_No"])].append((r["Candidate_Name"], r["Party_Name"], int(r["Candidate_Votes"])))

    # Which party each logo stands for: learned from the signed sheets, then the old labels.
    known = collections.defaultdict(set)
    for r in fixed:
        known[r["Constituency"], r["Candidate_Name"]].add(r["Party_Name"])
    old_party = {(r["Constituency"], r["Candidate_Name"]): r["Party_Name"] for r in with_party}
    from_sheet, from_old = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for r in full:
        key, logo = (r["Constituency"], r["Candidate_Name"]), r["Candidate_Party_File"]
        if len(known[key]) == 1:
            from_sheet[logo][next(iter(known[key]))] += 1
        if key in old_party:
            from_old[logo][old_party[key]] += 1

    def party_of(logo):
        votes = from_old[logo] or from_sheet[logo]
        party = votes.most_common(1)[0][0] if votes else UNKNOWN
        return PARTIES.get(party, party)

    listed = collections.defaultdict(list)
    seen = set()
    for r in full:
        key = (r["Constituency"], r["Candidate_Name"], r["Candidate_Votes"], r["Candidate_Party_File"])
        if key in seen:
            continue
        seen.add(key)
        listed[r["Constituency"]].append(
            (r["Candidate_Name"], party_of(r["Candidate_Party_File"]), number(r["Candidate_Votes"]), r["Candidate_Party_File"])
        )

    candidate_rows, seat_rows, referendum_rows, census_rows = [], [], [], []
    for no in sorted(seats):
        raw, division = seats[no]
        name = tidy(raw)
        rows = [(*r, "") for r in signed.get(no, [])] or listed[raw]
        rows = sorted(rows, key=lambda r: -r[2])
        total = sum(r[2] for r in rows)
        sheet = official.get(no)
        if sheet:
            valid, invalid, voters = (int(sheet[k]) for k in ("clear_total_vote", "cancel_total_vote", "total_voters"))
        else:
            s = stats[raw]
            valid, invalid, voters = (number(s[k]) for k in ("Total_Valid_Votes", "Total_Invalid_Votes", "Total_Registered_Voters"))
        if raw == "Shariatpur-3":
            check = "Unverified: votes are missing"
        elif raw in NO_SHEET:
            check = "No official seat sheet"
        elif no == JASHORE_1:
            check = "Matches the official total"
        elif total == valid:
            check = "Read from the signed sheet"
        else:
            check = "Signed sheet, 1% to 2% below the official total"
        if check.startswith(("Read", "Matches")):
            assert total == valid, (name, total, valid)
        if check.startswith("Signed"):
            assert 0 < valid - total < 0.02 * valid, (name, total, valid)
        for cand, party, votes, logo in rows:
            candidate_rows.append({
                "Seat_No": no, "Constituency": name, "Candidate_Name": cand, "Party_Name": party, "Votes": votes,
                "Vote_Share_Pct": round(100 * votes / total, 2),
                "Party_Uncertain": "yes" if logo == JATIYA_LOGO else "no",
            })
        seat_rows.append({
            "Seat_No": no, "Constituency": name, "Division": DIVISIONS.get(division, division),
            "Winner": rows[0][0], "Winning_Party": rows[0][1], "Winner_Votes": rows[0][2],
            "Runner_Up": rows[1][0], "Runner_Up_Party": rows[1][1], "Margin_Votes": rows[0][2] - rows[1][2],
            "Margin_Pct": round(100 * (rows[0][2] - rows[1][2]) / total, 2),
            "Registered_Voters": voters, "Valid_Votes": valid, "Invalid_Votes": invalid, "Votes_Cast": valid + invalid,
            "Turnout_Pct": round(100 * (valid + invalid) / voters, 2), "Vote_Check": check,
            "Candidate_Votes_Total": total,
        })
        # Everyone voted in both, so a referendum count far below the votes cast is an unfinished count.
        # Panchagarh-2 is 0; Dhaka-5, 6, 14 and 18 are 6% to 62%. Every other seat is above 80%.
        if raw in referendum and float(referendum[raw]["Total_Ref_Votes"] or 0) > 0.7 * (valid + invalid):
            referendum_rows.append({"Seat_No": no, **referendum[raw], "Constituency": name})
        row = census[no]
        r = {k: v for k, v in row.items() if k != "Extreme_Poverty_Pct"}
        r["Kancha_Jhupri_Pct"] = row["Extreme_Poverty_Pct"]  # the old name; it is housing, not income
        census_rows.append({**r, "Seat_No": no, "Constituency": name})

    old_columns = list(read(OLD / "grand_df_enriched.csv")[0])
    write("grand_df_enriched.csv", enriched(old_columns, seat_rows, referendum_rows, census))
    write("candidates.csv", candidate_rows)
    write("seats.csv", [{k: v for k, v in r.items() if k != "Candidate_Votes_Total"} for r in seat_rows])
    write("referendum.csv", referendum_rows)
    write("census.csv", census_rows)

    print("seats", len(seat_rows), "candidates", len(candidate_rows), "referendum", len(referendum_rows),
          "census", len(census_rows))
    print(collections.Counter(r["Winning_Party"] for r in seat_rows).most_common())
    print(collections.Counter(r["Vote_Check"] for r in seat_rows))
    print("party not recorded", sum(r["Party_Name"] == UNKNOWN for r in candidate_rows))


if __name__ == "__main__":
    main()
