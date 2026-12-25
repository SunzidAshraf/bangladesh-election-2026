# Bangladesh Election 2026: votes, census and referendum

A seat-by-seat analysis of Bangladesh's 13th general election with Apache Spark, and a dashboard to explore it. The votes were checked against 298 signed result sheets, which corrected the winner in 16 seats.

**[Open the live dashboard](https://bangladesh-election-2026.streamlit.app)** (it may need a minute to wake up).

**[Read the full report](report/Bangladesh_Election_2026_Report.pdf)** (PDF, 43 pages, in plain words).

<img src="docs/dashboard-map.png" width="720" alt="Dashboard map of all 300 seats, coloured by winning party">

*The dashboard's map. Click a seat for every candidate, turnout, the referendum and census figures.*

## Main findings

- **Turnout follows the census.** In districts the model had not seen, census figures explained 64% of the differences in turnout. Turnout was lower in seats with more young people and more internet use.
- **The party vote mostly does not.** Census figures explained about 10% of the differences in the vote share of Jamaat-e-Islami and its allies.
- **The referendum followed the party vote, moderately.** The No vote was lower where Jamaat and its allies were stronger (r = -0.39, 186 seats).
- **Two of three earlier ideas did not hold up** on the corrected data. Border districts showed no clear lean to Jamaat, and the "poorest and richest seats" pattern is weak and appears only in the richest seats.
- **The BNP side's lead in seats did not come from narrow wins.** Its average winning margin was 21 points, against 11 for the Jamaat side.

The dashboard's Hypotheses tab answers all ten questions, including the ones where no clear link was found.

These are patterns between seats. They do not show how any group of people voted, or why.

<img src="docs/no-vote.png" width="620" alt="Scatter chart: seats where Jamaat and its allies were stronger had a lower No vote">

## Run the dashboard

Needs Python 3.11 or newer. The data is included.

```
python -m venv .venv
.venv\Scripts\activate          (Windows)
source .venv/bin/activate       (Mac or Linux)
pip install -r dashboard/requirements.txt
streamlit run dashboard/app.py
```

To rerun the Spark analysis you also need Java 17 or newer:

```
pip install -r analysis/requirements.txt
python analysis/run_all.py
```

## What is inside

| Folder | Contents |
|---|---|
| [`analysis`](analysis) | Six notebooks with Spark SQL and MLlib: seat table, exploration, models, hypotheses and seat groups |
| [`dashboard`](dashboard) | Streamlit app with a map of all 300 seats |
| [`corrected-votes`](corrected-votes/NOTES.md) | Votes and parties read from the signed sheets |
| [`census-fix`](census-fix/NOTES.md) | 2022 census figures calculated for all 300 seats |
| [`fixed-map`](fixed-map/NOTES.md) | Script that draws the seat map |
| [`report`](report) | The full report as a PDF, and the files that build it |
| [`docs/DATA.md`](docs/DATA.md) | Sources, corrections and known limits |

## How the results were checked

- 295 of the 298 signed sheets add up exactly to the official totals. The other three are explained in [the notes](docs/DATA.md#known-limits).
- Census figures add up to the exact population in all 64 districts.
- Models are scored on whole districts they have not seen, and compared with simple guesses. For example, the winner model is right in 78% of seats, but always guessing BNP is right in 74%.
- Intervals and p-values treat districts, not seats, as the independent units, because neighbouring seats are alike.
- The main model scores were checked again with scikit-learn.

## Limits

- Referendum figures cover 186 of 300 seats, and none in Rangpur division.
- The result sheets are preliminary. Shariatpur-3 could not be verified and is left out of the analysis.
- The data has no incomes. Brick homes stand in for wealth.
- On the map, the lines between seats that share a city or upazila are sketched.

## Credits and licence

The first version of this analysis was a team project at East West University by Md. Sadik Shahriar, Sunzid Ashraf Mahi and Abdullah Saleh Mahmud. After graduating, I (Sunzid) continued it alone: I redid the data checks and the analysis. The dashboard is entirely my own work.

The three original hypotheses come from the team's version, published as [Bangladesh-Election-2026-PySpark-Analytics](https://github.com/Sadik-Shahriar/Bangladesh-Election-2026-PySpark-Analytics) by Sadik Shahriar (code under the MIT licence).

The code here is under the [MIT licence](LICENSE). The data belongs to its [sources](docs/DATA.md). Map boundaries: Bangladesh Bureau of Statistics and OCHA, CC BY-IGO.
