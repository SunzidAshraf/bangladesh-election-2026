"""Fill report.html with tables from the result files and print it to ../Bangladesh_Election_2026_Report.pdf.

Run:  python build_report.py      (needs pandas, pymupdf and Microsoft Edge or Google Chrome)
"""
import html
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import fitz
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT, DATA = ROOT / "analysis" / "output", ROOT / "dashboard" / "data"
PDF = HERE.parent / "Bangladesh_Election_2026_Report.pdf"
BROWSERS = [Path(p) for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Google\Chrome\Application\chrome.exe")]

seats, census = pd.read_csv(DATA / "seats.csv"), pd.read_csv(DATA / "census.csv")
t = pd.read_csv(OUT / "seat_table.csv")
h = json.loads((OUT / "hypotheses.json").read_text(encoding="utf-8"))
extra = json.loads((HERE / "extra_results.json").read_text(encoding="utf-8"))
minus = lambda s: s.replace("-", "\u2212")


def num(x, d=1, sign=False):
    return minus(f"{round(x, d) + 0.0:{'+' if sign else ''},.{d}f}")


def p_value(p):
    return "under 0.001" if p < 0.001 else f"{p:.3f}" if p < 0.1 else f"{p:.2f}"


def table(head, rows, numeric=(), css=""):
    cell = lambda tag, i, x: f"<{tag}{' class=n' if i in numeric else ''}>{x}</{tag}>"
    return (f"<table class='{css}'><thead><tr>" + "".join(cell("th", i, x) for i, x in enumerate(head)) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(cell("td", i, x) for i, x in enumerate(r)) + "</tr>" for r in rows) + "</tbody></table>")


def tests(rows, digits, unit):
    return table(["Test", unit, "95% interval", "p-value", "Seats"],
                 [[n, num(h[k]["estimate"], digits, True), f"{num(h[k]['low'], digits, True)} to {num(h[k]['high'], digits, True)}", p_value(h[k]["p"]), h[k]["seats"]] for n, k in rows], (1, 2, 3, 4))


T = {}
checks = seats["Vote_Check"].value_counts()
explain = {"Read from the signed sheet": "Votes read from the sheet, sum exactly right",
           "Signed sheet, 1% to 2% below the official total": "Tangail-7 and Narayanganj-2",
           "Matches the official total": "Jashore-1: its sheet lacks one centre, so the later published votes are used",
           "No official seat sheet": "Shariatpur-2: older votes, within 2% of the centre totals",
           "Unverified: votes are missing": "Shariatpur-3: left out of the analysis"}
T["checks"] = table(["Seats", "Result of the check", "Details"], [[checks[k], k, v] for k, v in explain.items()], (0,))

old = [("Sirajganj-1", "Md. Abdul Aziz (BNP)"), ("Sirajganj-2", "Md. Abdul Aziz (BNP)"), ("Sirajganj-6", "Md. Amirul Islam Khan (BNP)"), ("Pabna-4", "M. A. Muhit (BNP)"),
       ("Jashore-6", "Gazi Enamul Haque (J)"), ("Bagerhat-2", "Md. Mashirur Rahman Khan (J)"), ("Khulna-2", "Sheikh Manjurul Haque (J)"), ("Khulna-4", "Rakibul Islam (BNP)"),
       ("Sherpur-2", "Md. Golam Kibria (J)"), ("Sherpur-3", "No votes in the data"), ("Mymensingh-3", "Ahmed Taiebur Rahman (independent)"), ("Mymensingh-5", "Md. Matiur Rahman Akand (J)"),
       ("Dhaka-12", "Saiful Haque (Revolutionary Workers Party)"), ("Moulvibazar-2", "Nasir Uddin Ahmed (BNP)"), ("Chattogram-5", "Mohammad Aslam Chowdhury (BNP)"), ("Chattogram-9", "Mir Mohammad Helal Uddin (BNP)")]
short = {"Bangladesh Nationalist Party": "BNP", "Bangladesh Jamaat-e-Islami": "J"}
by_name = seats.set_index("Constituency")
rows = []
for seat, before in old:
    r = by_name.loc[seat]
    party = short[r["Winning_Party"]]
    changed = f"({party})" not in before
    rows.append([f"<b>{seat}</b>" if changed else seat, before, f"{r['Winner']} ({'<b>' + party + '</b>' if changed else party})", f"{r['Winner_Votes']:,}"])
assert sum("<b>" in r[0] for r in rows) == 6 and len(rows) == 16
T["winners"] = table(["Seat", "Winner in the first data", "Winner on the signed sheet", "Votes"], rows, (3,), "tight")

wins = seats["Winning_Party"].value_counts()
votes = pd.read_csv(DATA / "candidates.csv").groupby("Party_Name")["Votes"].sum()
T["parties"] = table(["Party", "Seats", "Votes", "Share of votes"], [[p.replace("Independent Candidate", "Independents"), n, f"{votes[p]:,}", f"{100 * votes[p] / votes.sum():.1f}%"] for p, n in wins.items()], (1, 2, 3))

d = t[t["Constituency"] != "Shariatpur-3"]
rows = []
for name, x in d.groupby("Division"):
    c = x["Coalition"].value_counts()
    rows.append([name, *(f"{x[k].mean():.1f}%" for k in ("Turnout_Pct", "BNP_Side_Share", "Jamaat_Side_Share")), *(c.get(k, 0) for k in ("BNP_COALITION", "JAMAAT_REFORM", "INDEPENDENT_OTHER"))])
T["divisions"] = table(["Division", "Turnout", "BNP-side share", "Jamaat-side share", "BNP side won", "Jamaat side won", "Others won"], rows, range(1, 7))

q = pd.read_csv(OUT / "correlations.csv")
label = {"Turnout_Pct": "Turnout", "Jamaat_Side_Share": "Jamaat-side share", "NO_Pct": "No vote"}
keep = q[q["Holds up"]]
assert len(keep) == 4 and len(q) == 27
T["holds"] = table(["Outcome", "Census measure", "r, whole country", "r, inside divisions"], [[label[r["outcome"]], r["Measure"], num(r["r"], 2), num(r["r_inside"], 2)] for _, r in keep.iterrows()], (2, 3))
T["correlations"] = table(["Outcome", "Measure", "Seats", "r", "95% interval", "p", "r inside", "p inside", "Holds up"],
                          [[label[r["outcome"]], r["Measure"], r["seats"], num(r["r"], 2), f"{num(r['low'], 2)} to {num(r['high'], 2)}", f"{r['p_adjusted']:.3f}", num(r["r_inside"], 2), f"{r['p_inside_adjusted']:.3f}", "<b>Yes</b>" if r["Holds up"] else "No"] for _, r in q.iterrows()], range(2, 8), "tight")

guess = {r["Target"]: r["Error of guessing the average"] for _, r in pd.read_csv(OUT / "regression_scores.csv").iterrows()}
published = pd.read_csv(OUT / "regression_scores.csv").query("Test == 'Whole districts'").set_index(["Target", "Model"])["R2"]
for r in extra["regression"]:
    assert abs(published[r["Target"], r["Model"]] - r["R2"]) < 1e-6
T["regression"] = table(["What is predicted", "Model", "R²", "Typical error (MAE)", "RMSE", "Error of guessing the average"],
                        [[r["Target"], r["Model"], num(r["R2"], 2), f"{r['MAE']:.1f}", f"{r['RMSE']:.1f}", f"{guess[r['Target']]:.1f}"] for r in extra["regression"]], range(2, 6))

w = pd.read_csv(OUT / "winner_scores.csv").query("Test == 'Whole districts'")
T["winner"] = table(["Model", "AUC", "95% interval", "Accuracy", "Always guess BNP", "Balanced accuracy"],
                    [[r["Model"], f"{r['AUC']:.2f}", f"{r['Low']:.2f} to {r['High']:.2f}", f"{r['Accuracy at 50%']:.1%}", f"{r['Always guess BNP']:.1%}", f"{r['Balanced accuracy']:.1%}"] for _, r in w.iterrows()], range(1, 6))
rows = []
for r in extra["classification"]:
    if "forest" in r["Model"]:
        a, b, c, e = r["TP"], r["FP"], r["FN"], r["TN"]
        assert a + c == 77 and b + e == 214
        precision, recall = a / (a + b), a / (a + c)
        rows.append(["Say Jamaat side above a 50% chance" if r["Cut"] == "50%" else "Say it above the average chance, about 26%", f"{a} of 77", b, f"{(a + e) / 291:.1%}", f"{precision:.0%}", f"{recall:.0%}", f"{2 * precision * recall / (precision + recall):.2f}"])
T["confusion"] = table(["Rule", "Jamaat-side seats found", "BNP-side seats wrongly called Jamaat side", "Accuracy", "Precision", "Recall", "F1"], rows, range(1, 7))

g = json.loads((OUT / "seat_groups.json").read_text(encoding="utf-8"))
T["choice"] = table(["Groups", "Silhouette", "Stability", "Seats in the smallest group"], [[f"<b>{r['Groups']}</b>" if r["Groups"] == 3 else r["Groups"], f"{r['Silhouette']:.2f}", f"{r['Stability']:.2f}", r["Smallest group"]] for r in g["choice"]], range(4))
kinds = t.merge(pd.read_csv(OUT / "seat_groups.csv")[["Seat_No", "Kind"]], on="Seat_No")
order = [r["Kind"] for r in g["votes"]]
names = {"Youth_Electorate_Pct": "Aged 15 to 29", "Senior_Electorate_Pct": "Aged 60 and over", "Pucca_Pct": "Brick homes", "Clean_Fuel_Pct": "Clean cooking fuel", "Internet_Pct": "Internet use"}
rows = [["Seats", *(r["Seats"] for r in g["votes"])]]
rows += [[n, *(f"{kinds.loc[kinds['Kind'] == k, c].mean():.1f}%" for k in order)] for c, n in names.items()]
rows += [[f"<b>{n}</b>", *(f"<b>{r[c]:.1f}%</b>" for r in g["votes"])] for c, n in (("Turnout_Pct", "Turnout"), ("Jamaat_Side_Share", "Jamaat-side share"), ("BNP_Side_Share", "BNP-side share"))]
rows += [["Won by the BNP side", *(r["BNP_side_wins"] for r in g["votes"])], ["Won by the Jamaat side", *(r["Jamaat_side_wins"] for r in g["votes"])]]
T["kinds"] = table(["", *order], rows, (1, 2, 3))

T["wealth"] = tests([("Poorest fifth, whole country", "wealth_poorest"), ("Poorest fifth, inside divisions", "wealth_poorest_inside"), ("Richest fifth, whole country", "wealth_richest"), ("Richest fifth, inside divisions", "wealth_richest_inside")], 1, "Points above the middle")
T["youth"] = tests([("Index and No vote", "youth_no"), ("The same, inside divisions", "youth_no_inside"), ("Without Gopalganj and the hill districts", "youth_no_without_special"), ("Internet use alone, inside divisions", "internet_no_inside"), ("Aged 15 to 29 alone, inside divisions", "young_no_inside")], 2, "Correlation (r)")
T["party"] = tests([("Jamaat-side share and No vote", "party_no"), ("The same, inside divisions", "party_no_inside"), ("Without Gopalganj and the hill districts", "party_no_without_special")], 2, "Correlation (r)")
b = h["border"]
T["border"] = table(["Jamaat side", "Border districts", "Interior districts", "Gap in points", "p-value", "Gap inside divisions", "p-value"],
                    [[n, f"{b[k]['border']:.1f}%", f"{b[k]['interior']:.1f}%", num(b[k]["all"]["difference"], 1, True), p_value(b[k]["all"]["p"]), num(b[k]["inside"]["difference"], 1, True), p_value(b[k]["inside"]["p"])] for n, k in (("Average vote share", "vote_share"), ("Seats won", "win_rate"))], range(1, 7))
m = h["no_vote_model"]
T["novote"] = table(["Measure", "Change in No vote", "95% interval", "p-value"], [[n, num(m[k]["estimate"], 1, True), f"{num(m[k]['low'], 1, True)} to {num(m[k]['high'], 1, True)}", p_value(m[k]["p"])] for n, k in (("Jamaat-side vote share", "Jamaat_Side_Share"), ("Internet use", "Internet_Pct"), ("Aged 15 to 29", "Youth_Electorate_Pct"), ("Electricity", "Electricity_Pct"))], (1, 2, 3))

v = json.loads((OUT / "hypotheses_more.json").read_text(encoding="utf-8"))
link = lambda k: ("Correlation (r)", num(v[k]["all"]["estimate"], 2, True), num(v[k]["inside"]["estimate"], 2, True), p_value(v[k]["p_adjusted"]))
split, wins10 = v["independents"], v["narrow_wins"]
T["more"] = table(["Question", "What is measured", "Whole country", "Inside divisions", "p-value", "Answer"],
                  [["Did closer contests bring more people to vote?", *link("closeness"), "No clear link"],
                   ["Did higher turnout go with the Jamaat side?", *link("turnout_side"), "Only because of regions"],
                   ["Did seats with more jobless youth favour the Jamaat side?", *link("jobless_youth"), "No clear link"],
                   ["Which side lost more votes to independents?", "BNP side&rsquo;s loss above its normal part, per 100 votes", "", num(split["independents"]["estimate"], 0, True), p_value(split["p_adjusted"]), "Neither, for its size"],
                   ["Did the BNP side&rsquo;s lead in seats come from narrow wins?", "BNP side&rsquo;s average margin minus the Jamaat side&rsquo;s, in points", num(wins10["all"]["estimate"], 1, True), num(wins10["inside"]["estimate"], 1, True), p_value(wins10["p_adjusted"]), "<b>No, its wins were larger</b>"]], (2, 3, 4))

measures = [("Youth_Electorate_Pct", "Aged 15 to 29"), ("First_Time_Voter_Pct", "Aged 15 to 19"), ("Senior_Electorate_Pct", "Aged 60 and over"), ("Female_Pop_Pct", "Women, share of all people"), ("Pucca_Pct", "Brick (pucca) homes"),
            ("Electricity_Pct", "Electricity"), ("Clean_Fuel_Pct", "Clean cooking fuel"), ("Internet_Pct", "Internet use"), ("NEET_Youth_Pct", "Youth not in work or school"),
            ("Organized_Learning_Pct", "Children in organised learning"), ("Sanitation_Pct", "Sanitation"), ("Financial_Inclusion_Pct", "Financial account"), ("Kancha_Jhupri_Pct", "Kancha and jhupri homes")]
T["measures"] = table(["Measure", "Column", "Lowest", "Middle", "Highest", "Seats with data"], [[n, f"<code>{c}</code>", *(f"{v:.1f}%" for v in (census[c].min(), census[c].median(), census[c].max())), census[c].notna().sum()] for c, n in measures], range(2, 6))

page = (HERE / "report.html").read_text(encoding="utf-8")
wanted = set(re.findall(r"<!--TABLE:(\w+)-->", page))
assert wanted == set(T), wanted ^ set(T)
page = re.sub(r"<!--TABLE:(\w+)-->", lambda x: T[x[1]], page)

# Number the headings and collect them for the contents page.
toc, main_no, sub_no, appendix = [], 0, 0, False


def heading(match):
    global main_no, sub_no, appendix
    level, attributes, text = match[1], match[2], match[3]
    if level == "1":
        appendix, sub_no = "app" in attributes, 0
        main_no += not appendix
        title = text if appendix else f"{main_no}&ensp;{text}"
    else:
        sub_no += 1
        title = f"{main_no}.{sub_no}&ensp;{text}"
    key = f"s{len(toc)}"
    toc.append((int(level), key, title))
    return f'<h{level}{attributes} id="{key}">{title}</h{level}>'


page = re.sub(r"<h([12])([^>]*)>(.*?)</h\1>", heading, page)


def contents(pages):
    return "<div class='cols'>" + "".join(f'<a class="l{a}" href="#{k}"><span>{n}</span><i></i><span>{pages.get(k, "00")}</span></a>' for a, k, n in toc) + "</div>"


def print_pdf(text, target):
    source = HERE / "_print.html"
    source.write_text(text, encoding="utf-8")
    browser = next(b for b in BROWSERS if b.exists())
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
            subprocess.run([str(browser), "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={profile}", "--no-pdf-header-footer",
                            "--generate-pdf-document-outline", f"--print-to-pdf={target}", source.as_uri()], check=True, capture_output=True, timeout=90)
    finally:
        source.unlink()


plain = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()
pages = {}
for attempt in range(3):  # the page numbers in the contents come from the printed file
    print_pdf(page.replace("<!--TOC-->", contents(pages)), PDF)
    document = fitz.open(PDF)
    outline = [(plain(title), number) for level, title, number in document.get_toc() if level < 3]
    count = len(document)
    document.close()
    # The browser writes some outline titles twice, so compare only how they start.
    assert len(outline) == len(toc) and all(a[0].startswith(plain(b[2])) for a, b in zip(outline, toc)), "headings and outline differ"
    found = {k: number for (_, k, _), (_, number) in zip(toc, outline)}
    if found == pages:
        break
    pages = found
else:
    sys.exit("page numbers did not settle")
document = fitz.open(PDF)
document.set_toc([[a, plain(n), pages[k]] for a, k, n in toc])
document.set_metadata({"title": "Bangladesh Election 2026: Votes, Census and Referendum", "author": "Sunzid Ashraf Mahi"})
clean = PDF.with_suffix(".tmp")
document.save(clean, garbage=3, deflate=True)
document.close()
clean.replace(PDF)
print(count, "pages,", PDF.stat().st_size // 1024, "KB")
