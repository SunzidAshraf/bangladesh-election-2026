# Corrected candidate votes

## The other 248 seats
`candidate_votes_248_seats.csv` holds every other seat with a signed sheet, read on 25 December 2026. `Old_Votes` and `Old_Party` show what the data said before.

- 245 seats add up exactly to the official total. Tangail-7 and Narayanganj-2 are 1% to 2% below it on the signed sheet itself. Jashore-1 keeps the later published votes, which match the total.
- Biggest fixes: Sherpur-2 (BNP won; two candidates were swapped), the runner-up in Sylhet-1, and Mymensingh-11. Several independents had been labelled as party candidates.
- Candidate names keep the old English spelling, except a few clear mistakes.
- Bangladesh Jatiya Party (BJP), with the cart symbol, and Bangladesh Jatiya Party, with the jackfruit symbol, are different parties.
- On some Dhaka sheets the printed party and symbol disagree. The symbol was followed.

## The first 49 seats

`candidate_votes_49_seats.csv` holds the seats with the largest errors in the first dataset. They were read first, on 25 December 2026.
`Source_File` names the signed result sheet by seat number. The sheets are on the Election Commission's results portal (see `../docs/DATA.md`).

- Every seat's votes add up exactly to the official valid-vote total.
- Votes include postal ballots. Do not divide them by the totals in `Constituency_Voting_Stats.csv`, which appear to leave postal ballots out.
- The sheets are marked preliminary, unofficial results. Cumilla-11 leaves out 3 suspended centres.
- `Name_Was_In_Old_Data = no` marks 74 candidates who were not listed for that seat in the old data. Most of their English spellings are transliterated from Bangla and may differ from other sources.
- Party names come from the sheets. The old data labelled some independents as Jatiya Party.
- Rangpur-1: Md. Manjum Ali (Jatiya Party, 0 votes in the old data) is not on the signed sheet, so this candidate is left out.

## Other seats
- Shariatpur-3: no seat sheet. Its old votes are about 27% short, more than the winning margin. Votes exist only on handwritten centre forms. Those forms carry private ID numbers, so they were not used.
- Shariatpur-2: no seat sheet. Its old votes are within 2% of the centre totals.
- Sherpur-3: voted on 9 April 2026. Its votes are in `candidate_votes_sherpur3.csv` and match the official total.
