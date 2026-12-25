"""Seat-by-seat predictions for the report: the same models and splits as notebook 3, saved to extra_results.json.

Run:  python extra_results.py      (needs the packages in ../../analysis/requirements.txt and Java 17 or newer)
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ANALYSIS = HERE.parent.parent / "analysis"
sys.path.insert(0, str(ANALYSIS))
import election as e  # noqa: E402

# Run the definitions of notebook 3 as they are, so the report cannot drift away from them.
cells = ["".join(c["source"]) for c in json.loads((ANALYSIS / "03_models.ipynb").read_text(encoding="utf-8"))["cells"] if c["cell_type"] == "code"]
setup = cells[0]
regressors = cells[1].split("rows, saved")[0]
classifiers = cells[3].split("def auc")[0]
space = {}
exec(setup + "\n" + regressors + "\n" + classifiers, space)
t, two, out_of_fold = space["t"], space["two"], space["out_of_fold"]

result = {"regression": [], "classification": [], "turnout": []}
for target, label in space["TARGETS"].items():
    df = t.assign(y=t[target].astype(float))
    folds = e.district_folds(df)
    for name in ("Census, linear", "Census, random forest"):
        p = out_of_fold(df, space["REGRESSORS"][name], folds)
        error = df["y"] - p
        result["regression"].append({"Target": label, "Model": name, "R2": 1 - (error ** 2).sum() / ((df["y"] - df["y"].mean()) ** 2).sum(),
                                     "RMSE": np.sqrt((error ** 2).mean()), "MAE": error.abs().mean()})
        if target == "Turnout_Pct" and "forest" in name:
            result["turnout"] = [{"Seat_No": int(a), "Constituency": b, "Division": c, "Actual": float(d), "Predicted": float(x)}
                                 for a, b, c, d, x in zip(df["Seat_No"], df["Constituency"], df["Division"], df["y"], p)]

folds = e.district_folds(two)
for name in ("Census, logistic", "Census, random forest"):
    p = out_of_fold(two, space["CLASSIFIERS"][name], folds, "probability")
    cut = np.array([two["y"][folds != k].mean() for k in folds])
    for rule, yes in (("50%", p > 0.5), ("training share", p > cut)):
        y = two["y"].to_numpy() == 1
        result["classification"].append({"Model": name, "Cut": rule, "TP": int((yes & y).sum()), "FP": int((yes & ~y).sum()),
                                         "FN": int((~yes & y).sum()), "TN": int((~yes & ~y).sum())})
space["spark"].stop()
(HERE / "extra_results.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in result.items() if k != "turnout"}, indent=1))
