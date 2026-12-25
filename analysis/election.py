"""Shared code for the election notebooks: Spark session, seat table, statistics and chart style."""
import json
import os
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "dashboard" / "data"
OUTPUT = HERE / "output"
FIGURES = OUTPUT / "figures"
SEAT_TABLE = OUTPUT / "seat_table.csv"
SEED = 2026

# Census measures that every seat has, except housing in Barguna-1 and 2.
FEATURES = {
    "Youth_Electorate_Pct": "Aged 15 to 29",
    "First_Time_Voter_Pct": "Aged 15 to 19",
    "Senior_Electorate_Pct": "Aged 60 and over",
    "Female_Pop_Pct": "Women",
    "Pucca_Pct": "Brick (pucca) homes",
    "Electricity_Pct": "Electricity",
    "Clean_Fuel_Pct": "Clean cooking fuel",
    "Internet_Pct": "Internet use",
    "NEET_Youth_Pct": "Youth not in work or school",
}
# These three are missing for 59 seats, so they are only used where a notebook says so.
PARTIAL_FEATURES = {
    "Organized_Learning_Pct": "Children in organised learning",
    "Sanitation_Pct": "Sanitation",
    "Financial_Inclusion_Pct": "Financial account",
}

BNP, JAMAAT, OTHER = "BNP_COALITION", "JAMAAT_REFORM", "INDEPENDENT_OTHER"
BLOC_NAMES = {BNP: "BNP and allies", JAMAAT: "Jamaat, NCP and allies", OTHER: "Others and independents"}
BLOC_COLORS = {BNP: "#2a78d6", JAMAAT: "#1baf7a", OTHER: "#898781"}
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e1e0d9"

# The 32 districts that touch India or Myanmar.
BORDER_DISTRICTS = {
    "Panchagarh", "Thakurgaon", "Dinajpur", "Nilphamari", "Lalmonirhat", "Kurigram", "Joypurhat", "Naogaon",
    "Chapai Nawabganj", "Rajshahi", "Kushtia", "Meherpur", "Chuadanga", "Jhenaidah", "Jashore", "Satkhira",
    "Sherpur", "Jamalpur", "Mymensingh", "Netrokona", "Sunamganj", "Sylhet", "Moulvibazar", "Habiganj",
    "Brahmanbaria", "Cumilla", "Feni", "Chattogram", "Khagrachari", "Rangamati", "Bandarban", "Cox's Bazar",
}


def get_spark():
    """Start Spark on this computer."""
    os.environ["PYSPARK_PYTHON"] = os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable
    from pyspark.sql import SparkSession

    spark = (
        SparkSession.builder.master("local[4]").appName("bangladesh-election-2026")
        .config("spark.driver.memory", "2g")
        .config("spark.driver.host", "127.0.0.1").config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.sql.shuffle.partitions", "4").config("spark.ui.enabled", "false")
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def read_csv(spark, path):
    # Not Path.as_uri(): Spark does not understand "%20" for the space in the folder name.
    return spark.read.csv("file:///" + Path(path).resolve().as_posix().lstrip("/"), header=True, inferSchema=True)


def seat_table():
    """The table notebook 1 builds, without Shariatpur-3, whose votes are incomplete."""
    df = pd.read_csv(SEAT_TABLE)
    return df[df["Constituency"] != "Shariatpur-3"].reset_index(drop=True)


# ---------- statistics ----------
# Seats in one district are alike, so 300 seats hold less information than 300 separate cases.
# Every interval and test below therefore resamples or shuffles whole districts.

def bootstrap(df, stat, n=2000, seed=SEED):
    """Estimate, 95% interval and two-sided p-value for stat(df), resampling whole districts."""
    rng = np.random.default_rng(seed)
    groups = [g.to_numpy() for _, g in df.reset_index(drop=True).groupby("District").groups.items()]
    data = df.reset_index(drop=True)
    draws = []
    for _ in range(n):
        rows = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        draws.append(stat(data.iloc[rows]))
    draws = np.array(draws, dtype=float)
    draws = draws[~np.isnan(draws)]
    low, high = np.percentile(draws, [2.5, 97.5])
    p = 2 * min((draws <= 0).mean(), (draws >= 0).mean())
    return {"estimate": float(stat(data)), "low": float(low), "high": float(high),
            "p": float(min(1, max(p, 1 / len(draws)))), "seats": len(data)}


def benjamini_hochberg(p):
    """Adjust p-values for testing many pairs at once."""
    p = np.asarray(p, dtype=float)
    order = np.argsort(p)
    scaled = p[order] * len(p) / np.arange(1, len(p) + 1)
    out = np.empty_like(p)
    out[order] = np.minimum(1, np.minimum.accumulate(scaled[::-1])[::-1])
    return out


def within(df, columns, group="Division"):
    """Subtract each division's average, to compare seats only with others in the same division."""
    return df[columns] - df.groupby(group)[columns].transform("mean")


def shuffle_districts(df, flag, outcome, by=None, n=5000, seed=SEED):
    """Difference in the average outcome between flagged and other districts' seats, with a permutation p-value.

    The flag belongs to districts, so districts are shuffled. With `by`, they are shuffled inside each group
    and the difference is the seat-weighted average of the differences inside the groups.
    """
    rng = np.random.default_rng(seed)
    districts = df.groupby("District").agg(flag=(flag, "first"), group=(by or flag, "first"))
    if not by:
        districts["group"] = 0
    names = {d: i for i, d in enumerate(districts.index)}
    seat = df["District"].map(names).to_numpy()
    y = df[outcome].to_numpy(dtype=float)
    group_codes = pd.factorize(districts["group"])[0]
    seat_group = group_codes[seat]

    def difference(flags):
        f = flags[seat]
        total = weight = 0
        for g in np.unique(seat_group):
            a, b = y[(seat_group == g) & f], y[(seat_group == g) & ~f]
            if len(a) and len(b):
                total += (a.mean() - b.mean()) * (len(a) + len(b))
                weight += len(a) + len(b)
        return total / weight

    flags = districts["flag"].to_numpy(dtype=bool)
    observed = difference(flags)
    extreme = 0
    for _ in range(n):
        shuffled = flags.copy()
        for g in np.unique(group_codes):
            where = np.flatnonzero(group_codes == g)
            shuffled[where] = rng.permutation(flags[where])
        extreme += abs(difference(shuffled)) >= abs(observed) - 1e-12
    return {"difference": float(observed), "p": (extreme + 1) / (n + 1)}


def district_folds(df, folds=5, seed=SEED):
    """Give every district to one fold, so a model is always tested on districts it has not seen."""
    rng = np.random.default_rng(seed)
    sizes = df["District"].value_counts()
    sizes = sizes.sample(frac=1, random_state=int(rng.integers(1e9))).sort_values(ascending=False, kind="stable")
    load, place = np.zeros(folds), {}
    for district, size in sizes.items():
        fold = int(rng.choice(np.flatnonzero(load == load.min())))
        place[district] = fold
        load[fold] += size
    return df["District"].map(place).to_numpy()


def random_folds(df, folds=5, seed=SEED):
    return np.random.default_rng(seed).permutation(np.arange(len(df)) % folds)


# ---------- results and charts ----------

def save_result(name, value):
    """Keep key numbers in output/, so the README and dashboard quote exactly what the code produced."""
    (OUTPUT / f"{name}.json").write_text(json.dumps(value, indent=1, default=float), encoding="utf-8")


def style():
    plt.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 160, "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb",
        "savefig.facecolor": "#fcfcfb", "font.size": 10.5, "axes.titlesize": 12.5, "axes.titleweight": "bold",
        "axes.titlelocation": "left", "axes.edgecolor": "#c3c2b7", "axes.labelcolor": MUTED, "text.color": INK,
        "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True, "legend.frameon": False,
    })


def save_figure(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES / f"{name}.png", bbox_inches="tight")
