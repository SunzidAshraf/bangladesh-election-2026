# Data: sources, corrections and limits

## Sources

| Data | Source |
|---|---|
| Votes, turnout, polling centres | [Bangladesh Election Commission results portal](http://103.183.38.66:81/): 298 signed result sheets, marked preliminary |
| First version of the candidate and referendum tables | Collected in the original course project, which lists the Election Commission portal and [Dhaka Tribune's election pages](https://election.dhakatribune.com/) as sources |
| Census | [Bangladesh Bureau of Statistics, Population and Housing Census 2022](https://bbs.gov.bd/pages/static-pages/6922e073933eb65569e27220), district workbooks |
| Unions and wards in each seat | [Wikipedia's list of constituencies](https://en.wikipedia.org/wiki/List_of_constituencies_of_the_Jatiya_Sangsad), corrected with the polling-centre list |
| Boundaries | Bangladesh Bureau of Statistics through [OCHA, HDX](https://data.humdata.org/dataset/cod-ab-bgd), CC BY-IGO |

## What was corrected
- **Votes:** the first dataset had a wrong or missing winner in 16 seats. Votes and parties were read again from the signed sheets, and 295 of the 298 sheets add up exactly to the official totals.
- **Census:** the first dataset lacked 31 seats, used Satkhira's figures for Kushtia-1 and averaged areas without regard to their size. All 300 seats were calculated again.
- **Referendum:** five rows were left out, one empty and four unfinished counts. Dhaka-1 had Dhaka-13's figures.
- **Missing values:** they stay blank. The first version filled them with medians.

Details: [votes](../corrected-votes/NOTES.md), [census](../census-fix/NOTES.md), [map](../fixed-map/NOTES.md).

## Known limits
- **Shariatpur-3:** unverified. Its votes add up to about 27% less than the official total.
- **Shariatpur-2:** no signed seat sheet was found.
- **Tangail-7 and Narayanganj-2:** their signed sheets are 1% to 2% below the official total.
- **Jashore-1:** its sheet lacks one centre, so the later published votes are used. They match the total.
- **Chattogram-4:** the signed sheet is used, but Wikipedia says the Supreme Court withheld this result.
- **Referendum:** 186 of 300 seats, so it is not the national result. Only five seats could be compared with news reports.
- **Census:** three measures are blank in 59 seats, and housing is blank in Barguna-1 and 2.

## Raw files
The raw files are not in this repository. You only need them to run `prepare_data.py` or `census_seats.py`:

    raw-data/election/        bangladesh_election_data_local_fixed.csv, Election_Party_Dataset.csv,
                              Constituency_Voting_Stats.csv, Referendum_Dataset.csv, grand_df_enriched.csv
    raw-data/result-sheets/   seat_sheet_list.json, sherpur3_sheet_list.json
    raw-data/census/          one BBS workbook per district, such as Kushtia.xlsx

The two census scripts also need `pip install openpyxl`, and the map script needs `pip install geopandas`.
