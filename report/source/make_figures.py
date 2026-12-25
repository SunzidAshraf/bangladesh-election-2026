"""Extra charts for the report. The others come straight from ../../analysis/output/figures.

Run:  python make_figures.py      (needs matplotlib, pandas and geopandas)
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "analysis"))
sys.dont_write_bytecode = True
import election as e  # noqa: E402

e.FIGURES = HERE / "figures"
e.style()
OUT = ROOT / "analysis" / "output"
t = pd.read_csv(OUT / "seat_table.csv")
candidates = pd.read_csv(e.DATA / "candidates.csv")
shapes = gpd.read_file(e.DATA / "seats_map.geojson").rename(columns={"seat": "Seat_No"}).to_crs(32646)
shapes = shapes.merge(t[["Seat_No", "Constituency", "Coalition", "Turnout_Pct"]], on="Seat_No")
shapes = shapes.merge(pd.read_csv(OUT / "seat_groups.csv")[["Seat_No", "Kind"]], on="Seat_No", how="left")
line = {"edgecolor": "#fcfcfb", "linewidth": 0.35}


def bare(ax, title):
    ax.set_axis_off()
    ax.set_title(title, loc="left")


# 1. Who won
fig, ax = plt.subplots(figsize=(6.4, 7.6))
shapes.plot(ax=ax, color=shapes["Coalition"].map(e.BLOC_COLORS), **line)
bare(ax, "")
counts = t["Coalition"].value_counts()
ax.legend(handles=[Patch(color=e.BLOC_COLORS[b], label=f"{e.BLOC_NAMES[b]}: {counts[b]} seats") for b in e.BLOC_COLORS],
          loc="lower left", bbox_to_anchor=(0, 0.02), fontsize=10.5)
e.save_figure(fig, "map_winners")

# 2. Turnout and kinds of seats
fig, axes = plt.subplots(1, 2, figsize=(11, 6.8))
blues = LinearSegmentedColormap.from_list("blues", ["#dcebfb", "#2a78d6", "#0b2f5c"])
ok = shapes[shapes["Constituency"] != "Shariatpur-3"]
shapes.plot(ax=axes[0], color="#d9d8d2", **line)
ok.plot(ax=axes[0], column="Turnout_Pct", cmap=blues, vmin=37, vmax=79, **line)
bare(axes[0], "Turnout")
bar = fig.colorbar(plt.cm.ScalarMappable(cmap=blues, norm=plt.Normalize(37, 79)), ax=axes[0], orientation="horizontal", fraction=0.035, pad=0.01, aspect=28)
bar.set_label("Turnout (%)")
bar.outline.set_visible(False)
kinds = {"Older rural": "#1baf7a", "Younger, mostly east": "#2a78d6", "Urban": "#eb6834"}
shapes.plot(ax=axes[1], color=shapes["Kind"].map(kinds).fillna("#d9d8d2"), **line)
bare(axes[1], "Kinds of seats")
n = shapes["Kind"].value_counts()
axes[1].legend(handles=[Patch(color=c, label=f"{k} ({n[k]})") for k, c in kinds.items()] + [Patch(color="#d9d8d2", label="Not grouped (3)")],
               loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=2, fontsize=9.5)
fig.tight_layout()
e.save_figure(fig, "maps_turnout_kinds")

# 3. Votes against seats
names = {"Bangladesh Nationalist Party": "BNP", "Bangladesh Jamaat-e-Islami": "Jamaat-e-Islami", "National Citizen Party": "National Citizen Party"}
votes = candidates.groupby(candidates["Party_Name"].map(names).fillna("Everyone else"))["Votes"].sum()
seats = t["Winning_Party"].map(names).fillna("Everyone else").value_counts()
order = ["BNP", "Jamaat-e-Islami", "National Citizen Party", "Everyone else"]
v, s = 100 * votes[order] / votes.sum(), 100 * seats[order] / 300
fig, ax = plt.subplots(figsize=(8.4, 3.5))
y = np.arange(4)[::-1]
for shift, d, color, label in ((0.18, v, "#9ec5f4", "Share of votes"), (-0.18, s, "#2a78d6", "Share of seats")):
    ax.barh(y + shift, d, height=0.32, color=color, label=label)
    for yy, x in zip(y, d):
        ax.text(x + 0.8, yy + shift, f"{x:.1f}%", va="center", fontsize=9.5)
ax.set_yticks(y, order)
ax.set_xlim(0, 80)
ax.set_xlabel("%")
ax.grid(axis="y", visible=False)
ax.legend(loc="lower right")
e.save_figure(fig, "votes_and_seats")

# 4. One correlation as a picture
x = t[t["Constituency"] != "Shariatpur-3"]
fig, axes = plt.subplots(1, 2, figsize=(11, 4.1), sharey=True)
for ax, column, label in ((axes[0], "Youth_Electorate_Pct", "Aged 15 to 29 (% of people aged 15 and over)"), (axes[1], "Electricity_Pct", "Homes or people with electricity (%)")):
    ax.scatter(x[column], x["Turnout_Pct"], s=26, color="#2a78d6", edgecolor="#fcfcfb", linewidth=0.6)
    k = np.polyfit(x[column], x["Turnout_Pct"], 1)
    ends = np.array([x[column].min(), x[column].max()])
    ax.plot(ends, np.polyval(k, ends), color=e.INK, linewidth=1.5)
    ax.set_xlabel(label)
    ax.set_title(f"r = {x[column].corr(x['Turnout_Pct']) + 0:.2f}".replace('-0.00', '0.00'))
axes[0].set_ylabel("Turnout (%)")
fig.tight_layout()
e.save_figure(fig, "reading_correlation")

# 5. Predicted against real turnout
p = pd.DataFrame(json.loads((HERE / "extra_results.json").read_text(encoding="utf-8"))["turnout"])
p["Miss"] = p["Actual"] - p["Predicted"]
fig, ax = plt.subplots(figsize=(6.6, 5.6))
ax.plot([36, 80], [36, 80], color=e.INK, linewidth=1.2)
ax.scatter(p["Predicted"], p["Actual"], s=30, color="#2a78d6", edgecolor="#fcfcfb", linewidth=0.6)
for _, r in p.loc[p["Miss"].abs().nlargest(5).index].iterrows():
    ax.annotate(r["Constituency"], (r["Predicted"], r["Actual"]), xytext=(6, -3), textcoords="offset points", fontsize=9, color=e.MUTED)
ax.text(77.5, 79.5, "perfect", fontsize=9, color=e.MUTED, ha="right")
ax.set_xlim(36, 82)
ax.set_ylim(36, 82)
ax.set_xlabel("Turnout the model predicted (%)")
ax.set_ylabel("Real turnout (%)")
e.save_figure(fig, "predicted_turnout")

ref = x.dropna(subset=["NO_Pct"])
print("referendum seats by winner", ref["Coalition"].value_counts().to_dict())
print("sd of Jamaat-side share in referendum seats", round(ref["Jamaat_Side_Share"].std(), 1), "internet", round(ref["Internet_Pct"].std(), 1))
print(p.loc[p["Miss"].abs().nlargest(6).index].round(1).to_string())
print("within 5 points", (p["Miss"].abs() <= 5).sum(), "within 10", (p["Miss"].abs() <= 10).sum(), len(p))
print(p[p["Constituency"].eq("Dhaka-12")].round(1).to_string())
print(v.round(1).to_dict(), s.round(1).to_dict())
