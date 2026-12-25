# Election analysis with Spark

Bangladesh's 2026 election and referendum, analysed seat by seat with the 2022 census. It runs on a normal computer with PySpark.

## Main findings
- **Turnout follows the census.** In districts the model had not seen, a random forest explained 64% of the differences in turnout. Turnout was lower in seats with more young people and more internet use.
- **The party vote mostly does not.** Census figures explained about 10% of the differences in the Jamaat side's vote share.
- **The referendum followed the party vote, moderately.** The No vote was lower where the Jamaat side was stronger (r = -0.39 across 186 seats).
- **Border districts did not favour the Jamaat side.** The earlier version said they did. Its border list was wrong and 16 winners were later corrected.
- **The BNP side's lead in seats did not come from narrow wins.** Its average winning margin was 21 points, against 11 for the Jamaat side.

These are patterns between seats. They do not show how any group of people voted, or why.

## Notebooks
| | |
|---|---|
| `01_build_seat_table` | Spark SQL: winners, margins and alliance shares from 2,031 candidate rows, joined to the census and referendum |
| `02_explore` | Correlations, across the country and inside divisions |
| `03_models` | Spark MLlib: turnout, vote share and winning alliance, tested on unseen districts |
| `04_hypotheses` | The three original hypotheses and one new one |
| `05_seat_groups` | K-means groups of seats, and how each voted |
| `06_more_hypotheses` | Five more questions: close contests, turnout and party, jobless youth, independents and narrow wins |

`election.py` holds the shared code. Charts and result tables are saved in `output/`.

## Run it
You need Python 3.11 or newer and Java 17 or newer. It was run with Python 3.14, Java 26 and Spark 4.3.

    pip install -r requirements.txt
    python run_all.py

This reruns all six notebooks in a few minutes and copies the results to the dashboard. Spark's warnings about `winutils` and `openblas` are harmless.

## How the tests were made fair
- Seats in one district are alike, so intervals and p-values resample or shuffle whole districts.
- Models are scored on whole districts they have not seen, and compared with simple guesses.
- Missing values are filled from the training seats only. Nothing is filled in the seat table itself.
- The main scores were checked separately with scikit-learn and came out nearly the same.

## Limits
- Referendum figures cover 186 seats: none in Rangpur, 3 in Sylhet and 7 in Rajshahi.
- Shariatpur-3 is left out because its votes are incomplete.
- Brick homes stand in for wealth. The data has no incomes.
- Results come from preliminary sheets. See `../corrected-votes/NOTES.md`.
- Model scores move by a few points with a different split of the districts.

## Credit
The hypotheses and the first version of this analysis come from
[Bangladesh-Election-2026-PySpark-Analytics](https://github.com/Sadik-Shahriar/Bangladesh-Election-2026-PySpark-Analytics)
(code under the MIT licence, © Sadik Shahriar), a team project by Md. Sadik Shahriar, Sunzid Ashraf Mahi
and Abdullah Saleh Mahmud. Sunzid later rewrote the code here alone.
