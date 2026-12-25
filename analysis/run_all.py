"""Run every notebook in order and copy the results to the dashboard. Run: python run_all.py [number ...]"""
import shutil
import sys
import time
from pathlib import Path

import nbformat
from nbclient import NotebookClient

HERE = Path(__file__).resolve().parent
FOR_DASHBOARD = ["hypotheses.json", "hypothesis_1_wealth.csv", "hypothesis_2_youth.csv", "hypothesis_3_border.csv",
                 "hypotheses_more.json", "hypotheses_more_seats.csv", "hypothesis_9_independents.csv", "hypothesis_10_margins.csv",
                 "seat_shares.csv", "regression_scores.csv", "winner_scores.csv"]
chosen = sys.argv[1:]

for path in sorted(HERE.glob("0*.ipynb")):
    if chosen and path.name[:2] not in [n.zfill(2) for n in chosen]:
        continue
    start = time.time()
    notebook = nbformat.read(path, as_version=4)
    NotebookClient(notebook, timeout=900, kernel_name="python3", resources={"metadata": {"path": str(HERE)}}).execute()
    for cell in notebook.cells:  # drop Spark's start-up messages and run times
        cell.metadata.pop("execution", None)
        if cell.cell_type == "code":
            cell.outputs = [o for o in cell.outputs if o.get("name") != "stderr"]
    nbformat.write(notebook, path)
    print(f"{path.name}: {time.time() - start:.0f} s", flush=True)

target = HERE.parent / "dashboard" / "data" / "analysis"
target.mkdir(exist_ok=True)
for name in FOR_DASHBOARD:
    if (HERE / "output" / name).exists():
        shutil.copy2(HERE / "output" / name, target / name)
