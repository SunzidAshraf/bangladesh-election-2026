# Census figures for all 300 seats

Made on 25 December 2026 from the Bureau of Statistics (BBS) district workbooks, which are not in this repository (see `../docs/DATA.md`).

- `census_300_seats.csv`: the figures, with the same columns as `Socio_Economic_Data.csv` plus the seat number.
- `census_seats.py`: lists what belongs to each seat and does the sums. Run it to rebuild the file.
- `read_census.py`: reads the workbooks.

## Why they were recalculated
The original file lacked 31 seats and used Satkhira's figures for Kushtia-1. For the rest, it averaged every matching place equally, whatever its size, and estimated some figures from similar seats.

## Method
Counts are added up. Percentages are averaged by the number of people or homes they describe.
Whole upazilas follow `../fixed-map/area_to_seat.csv`. Shared upazilas and cities use only the seat's own unions or wards, listed in `census_seats.py`. These come from Wikipedia's seat descriptions, corrected where the Election Commission's polling-centre list disagrees. For example, Kamrangirchar votes in Dhaka-7 and Dhaka-10.

## Checks
- In all 64 districts, the seats add up to the exact number of men and women.
- The script stops if the parts of a shared upazila or city do not add up to its total.
- The reader gives the same figures as `Thana And Upazilla Joined Table.csv` in all 9,700 comparisons.

## Blank on purpose
- Organized learning, sanitation and financial inclusion in 59 seats: Barguna, Chandpur, Cox's Bazar, Cumilla, Lakshmipur, Mymensingh, Narayanganj, Narsingdi, Noakhali, Rangamati and Sunamganj. Their workbooks have no indicator figures. The old file had estimates for 42 of them.
- Housing in Barguna-1 and 2: the housing table in the Bureau's own file contains job figures.

In those 59 seats, electricity and clean fuel are shares of homes, not people. In upazilas with both, the typical difference is 0.1 and 0.3 points.

## Errors in the Bureau's files
The city rows for sanitation and clean fuel are wrong in Rajshahi, Barishal, Chattogram, Gazipur, Khulna and Sylhet. Rajshahi shows 11.5% sanitation, but its wards average 70.5%. These cities are added up from their wards.

## Limits
- Ward and union boundaries are those of the 2022 census. Any changed since then may differ slightly.
- `Extreme_Poverty_Pct` keeps its old name, but it is the share of kancha and jhupri homes.

## Change from the old file
For the 268 seats that had their own figures:

| Measure | Typical change (points) | 1 seat in 10 changed by more than |
|---|---|---|
| Aged 15 to 29 | 0.4 | 1.8 |
| Pucca homes | 2.8 | 11.3 |
| Kancha or jhupri homes | 3.7 | 15.1 |
| Clean fuel | 2.2 | 14.7 |
| Internet use | 1.7 | 6.7 |
