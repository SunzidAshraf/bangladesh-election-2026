# Project report

`Bangladesh_Election_2026_Report.pdf` explains the whole project in plain words: data, methods, results, limits and a glossary.

To rebuild it after the analysis changes, run these in `source/`:

    python extra_results.py     (needs Spark: ../../analysis/requirements.txt)
    python make_figures.py      (needs geopandas)
    python build_report.py      (needs pymupdf and Microsoft Edge or Google Chrome)

The tables come from the result files. Numbers inside sentences are typed in `source/report.html`, so check them after a change.
