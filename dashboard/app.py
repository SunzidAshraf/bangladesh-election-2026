import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
ANALYSIS = DATA / "analysis"  # written by ../analysis/run_all.py

BNP, JAMAAT, NCP = "Bangladesh Nationalist Party", "Bangladesh Jamaat-e-Islami", "National Citizen Party"
PARTY_COLORS = {BNP: "#338ced", JAMAAT: "#00a888", NCP: "#e76624"}
OTHER_COLOR = "#8a8a8a"
UNVERIFIED = "Unverified: votes are missing"

FEATURES = {
    "Turnout_Pct": "Turnout",
    "Margin_Pct": "Winning margin",
    "YES_Pct": "Referendum Yes",
    "Youth_Electorate_Pct": "Aged 15 to 29",
    "Kancha_Jhupri_Pct": "Kancha or jhupri homes",
    "Pucca_Pct": "Pucca homes",
    "Internet_Pct": "Internet use",
    "Electricity_Pct": "Electricity",
    "Organized_Learning_Pct": "Organized learning",
    "Financial_Inclusion_Pct": "Financial inclusion",
}

st.set_page_config(layout="wide", page_title="Election Dashboard", page_icon="🗳️", initial_sidebar_state="collapsed")


def files_stamp():
    """Changes when the data or the map page changes, so an update never shows an old saved copy."""
    return max(f.stat().st_mtime_ns for f in [HERE / "map.html", *DATA.iterdir()])


@st.cache_data(show_spinner="Loading election data...", max_entries=1)
def load(stamp):
    seats, candidates, referendum, census = (
        pd.read_csv(DATA / f"{name}.csv") for name in ("seats", "candidates", "referendum", "census")
    )
    joined = seats.merge(referendum[["Seat_No", "YES_Pct", "NO_Pct"]], on="Seat_No", how="left").merge(
        census.drop(columns="Constituency"), on="Seat_No", how="left"
    )
    return seats, candidates, referendum, census, joined


@st.cache_data(show_spinner="Drawing the map...", max_entries=1)
def map_page(stamp):
    _, candidates, _, _, joined = load(stamp)
    geo = json.loads((DATA / "seats_map.geojson").read_text(encoding="utf-8"))
    approx = {f["properties"]["seat"]: f["properties"]["approx"] for f in geo["features"]}
    by_seat = {
        no: g[["Candidate_Name", "Party_Name", "Votes"]].values.tolist() for no, g in candidates.groupby("Seat_No")
    }
    info = {}
    for r in joined.to_dict("records"):
        no = r["Seat_No"]
        census = [r[c] for c in ("Youth_Electorate_Pct", "Kancha_Jhupri_Pct", "Electricity_Pct", "Internet_Pct")]
        info[no] = {
            "name": r["Constituency"], "winner": r["Winner"], "party": r["Winning_Party"], "votes": r["Winner_Votes"],
            "check": r["Vote_Check"], "unverified": r["Vote_Check"] == UNVERIFIED, "approx": approx[no],
            "candidates": by_seat[no], "turnout": r["Turnout_Pct"], "cast": r["Votes_Cast"],
            "valid": r["Valid_Votes"], "invalid": r["Invalid_Votes"],
            "ref": None if pd.isna(r["YES_Pct"]) else [r["YES_Pct"], r["NO_Pct"]],
            "census": None if pd.isna(census[0]) else [None if pd.isna(v) else v for v in census],
        }
    payload = json.dumps({"geo": geo, "seats": info, "colors": PARTY_COLORS, "other": OTHER_COLOR}, allow_nan=False)
    page = (HERE / "map.html").read_text(encoding="utf-8")
    return page.replace("__DATA__", payload.replace("<", "\\u003c"))


def party_color(party):
    return PARTY_COLORS.get(party, OTHER_COLOR)


def table(df, **kwargs):
    st.dataframe(df, width="stretch", hide_index=True, **kwargs)


if not (DATA / "seats.csv").exists():
    st.error("The data files are missing. Run `python prepare_data.py` first.")
    st.stop()

seats, candidates, referendum, census, joined = load(files_stamp())

st.title("Bangladesh 13th General Election Dashboard")
st.caption("300 seats. Voting was on 12 February 2026, except Sherpur-3, which voted on 9 April 2026.")

tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "🗺️ 1. Interactive Map", "🔍 2. Constituency Results", "🏆 3. Overall Winners",
    "⚖️ 4. Referendum", "📁 5. Data", "📊 6. Data Analysis", "🧪 7. Hypotheses",
])

with tab1:
    st.caption("Hover over a seat for its winner. Click it for every candidate, turnout, the referendum and census figures.")
    st.iframe(map_page(files_stamp()), height=702)
    st.caption("In 71 seats that share an upazila or city, the straight lines between seats are sketched, not real boundaries.")

with tab2:
    st.header("Constituency results")
    col1, col2 = st.columns(2)
    division = col1.selectbox("Division", ["All divisions"] + sorted(seats["Division"].unique()))
    options = seats if division == "All divisions" else seats[seats["Division"] == division]
    names = dict(zip(options["Seat_No"], options["Constituency"]))
    seat_no = col2.selectbox(
        "Constituency", list(names), index=None, placeholder="Type or choose a seat",
        format_func=lambda n: f"{names[n]} (Seat {n})",
    )
    if seat_no is None:
        st.info("Choose a constituency to see its full result.")
    else:
        r = joined.set_index("Seat_No").loc[seat_no]
        st.subheader(f"Winner: {r['Winner']}")
        st.write(f"{r['Winning_Party']}, ahead of {r['Runner_Up']} ({r['Runner_Up_Party']})")
        a, b, c, d = st.columns(4)
        a.metric("Winner's votes", f"{r['Winner_Votes']:,}")
        b.metric("Turnout", f"{r['Turnout_Pct']:.1f}%")
        c.metric("Valid votes", f"{r['Valid_Votes']:,}")
        d.metric("Referendum Yes", "No data" if pd.isna(r["YES_Pct"]) else f"{r['YES_Pct']:.1f}%")
        if r["Vote_Check"] == UNVERIFIED:
            st.warning("This result is unverified. Its votes add up to far less than the official total, "
                       "and the gap is bigger than the winning margin.")
        else:
            st.caption(f"Vote check: {r['Vote_Check']}.")
        rows = candidates[candidates["Seat_No"] == seat_no]
        shown = rows.assign(Party_Name=rows["Party_Name"] + rows["Party_Uncertain"].map({"yes": " (or independent)", "no": ""}))
        table(
            shown[["Candidate_Name", "Party_Name", "Votes", "Vote_Share_Pct"]],
            column_config={
                "Candidate_Name": "Candidate", "Party_Name": "Party",
                "Votes": st.column_config.NumberColumn(format="localized"),
                "Vote_Share_Pct": st.column_config.ProgressColumn("Vote share", format="%.1f%%", min_value=0, max_value=100),
            },
        )

with tab3:
    st.header("Overall winners")
    wins = seats["Winning_Party"].value_counts().rename_axis("Party").reset_index(name="Seats")
    wins["Color"] = wins["Party"].map(party_color)
    a, b, c, d = st.columns(4)
    a.metric("BNP", int((seats["Winning_Party"] == BNP).sum()))
    b.metric("Jamaat-e-Islami", int((seats["Winning_Party"] == JAMAAT).sum()))
    c.metric("National Citizen Party", int((seats["Winning_Party"] == NCP).sum()))
    d.metric("Others and independents", int((~seats["Winning_Party"].isin(PARTY_COLORS)).sum()))
    bars = alt.Chart(wins).encode(
        y=alt.Y("Party:N", sort="-x", title=None, axis=alt.Axis(labelLimit=320, ticks=False, domain=False)),
        x=alt.X("Seats:Q", title="Seats won"),
        tooltip=["Party:N", "Seats:Q"],
    )
    st.altair_chart(
        bars.mark_bar(size=16, cornerRadiusEnd=4).encode(color=alt.Color("Color:N", scale=None))
        + bars.mark_text(align="left", dx=6, color="#efefef").encode(text="Seats:Q"),
        width="stretch", height=max(260, 30 * len(wins)),
    )
    st.caption("Includes Shariatpur-3, whose result is unverified.")

    st.subheader("Seats by division")
    split = seats.assign(Group=seats["Winning_Party"].where(seats["Winning_Party"].isin(PARTY_COLORS), "Others and independents"))
    order = [*PARTY_COLORS, "Others and independents"]
    counts = split.pivot_table(index="Division", columns="Group", values="Seat_No", aggfunc="count", fill_value=0)
    counts = counts.reindex(columns=order, fill_value=0)
    counts["Total"] = counts.sum(axis=1)
    table(counts.reset_index())

    st.subheader("Closest seats")
    close = seats[seats["Vote_Check"] != UNVERIFIED].nsmallest(10, "Margin_Votes")
    table(close[["Constituency", "Winner", "Winning_Party", "Runner_Up", "Runner_Up_Party", "Margin_Votes"]],
          column_config={"Winning_Party": "Party", "Runner_Up": "Runner-up", "Runner_Up_Party": "Runner-up's party",
                         "Margin_Votes": st.column_config.NumberColumn("Margin", format="localized")})

with tab4:
    st.header("Referendum results")
    st.warning(f"These figures cover {len(referendum)} of the 300 seats. They are not the national result.")
    yes, no = int(referendum["YES_Votes"].sum()), int(referendum["NO_Votes"].sum())
    a, b, c = st.columns(3)
    a.metric("Valid referendum votes", f"{yes + no:,}")
    b.metric("Yes", f"{yes / (yes + no):.1%}", help=f"{yes:,} votes")
    c.metric("No", f"{no / (yes + no):.1%}", help=f"{no:,} votes")
    st.subheader("Yes vote in each seat")
    ref = joined.dropna(subset=["YES_Pct"])
    st.altair_chart(
        alt.Chart(ref).mark_bar(color="#338ced", cornerRadiusEnd=3, binSpacing=2).encode(
            x=alt.X("YES_Pct:Q", bin=alt.Bin(step=5), title="Yes vote (%)"),
            y=alt.Y("count():Q", title="Seats"),
            tooltip=[alt.Tooltip("YES_Pct:Q", bin=alt.Bin(step=5), title="Yes vote (%)"), alt.Tooltip("count():Q", title="Seats")],
        ),
        width="stretch", height=300,
    )
    st.subheader("Every seat with data")
    table(ref.sort_values("YES_Pct")[["Constituency", "Division", "YES_Pct", "NO_Pct", "Winning_Party"]],
          column_config={"YES_Pct": st.column_config.NumberColumn("Yes %", format="%.1f"),
                         "NO_Pct": st.column_config.NumberColumn("No %", format="%.1f"), "Winning_Party": "Seat won by"})

with tab5:
    st.header("Data")
    sets = {"Seat results": seats, "Candidates": candidates, "Referendum": referendum, "Census 2022": census,
            "Merged analysis table": pd.read_csv(DATA / "grand_df_enriched.csv")}
    choice = st.selectbox("Dataset", list(sets))
    st.caption(f"{len(sets[choice]):,} rows")
    table(sets[choice])
    st.subheader("How the votes were checked")
    checks = seats["Vote_Check"].value_counts().rename_axis("Check").reset_index(name="Seats")
    table(checks)
    st.markdown(
        "- **Votes and parties:** read from the signed result sheets, except in Jashore-1, Shariatpur-2 and Shariatpur-3. "
        "The sheets are preliminary results.\n"
        "- **Merged analysis table:** `grand_df_enriched.csv` rebuilt from the corrected data. *Extreme_Poverty_Pct* is its old "
        "name for the share of kancha and jhupri homes.\n"
        "- **Turnout:** counts postal votes, except in Shariatpur-2 and Shariatpur-3.\n"
        "- **Map:** 71 seats share an upazila or city with another seat. The lines between those seats are sketched, not real boundaries.\n"
        "- **Census:** all 300 seats are calculated from the 2022 census tables. Seats that share an upazila or city use only "
        "their own unions or wards. Blanks are figures that the census files do not have."
    )

with tab6:
    st.header("Data analysis")
    ready = joined[joined["Vote_Check"] != UNVERIFIED].rename(columns=FEATURES)
    view = st.radio("View", ["Compare two measures", "Distributions", "Correlations"], horizontal=True)
    measures = list(FEATURES.values())
    if view == "Compare two measures":
        a, b = st.columns(2)
        x = a.selectbox("Across", measures, index=measures.index("Internet use"))
        y = b.selectbox("Up", measures, index=measures.index("Turnout"))
        if x == y:
            st.info("Choose two different measures.")
        else:
            data = ready.dropna(subset=[x, y])
            data = data.assign(Group=data["Winning_Party"].where(data["Winning_Party"].isin(PARTY_COLORS), "Others and independents"))
            st.altair_chart(
                alt.Chart(data).mark_circle(size=70, opacity=0.85, stroke="#0e1117", strokeWidth=1).encode(
                    x=alt.X(f"{x}:Q", title=f"{x} (%)", scale=alt.Scale(zero=False)),
                    y=alt.Y(f"{y}:Q", title=f"{y} (%)", scale=alt.Scale(zero=False)),
                    color=alt.Color("Group:N", title="Seat won by", scale=alt.Scale(
                        domain=[*PARTY_COLORS, "Others and independents"], range=[*PARTY_COLORS.values(), OTHER_COLOR]),
                        legend=alt.Legend(orient="top", labelLimit=300)),
                    tooltip=["Constituency:N", "Winning_Party:N", alt.Tooltip(f"{x}:Q", format=".1f"), alt.Tooltip(f"{y}:Q", format=".1f")],
                ),
                width="stretch", height=460,
            )
            st.caption(f"Correlation r = {data[x].corr(data[y]):.2f} across {len(data)} seats. This does not show that one causes the other.")
    elif view == "Distributions":
        m = st.selectbox("Measure", measures)
        data = ready.dropna(subset=[m])
        st.altair_chart(
            alt.Chart(data).mark_bar(color="#338ced", cornerRadiusEnd=3, binSpacing=2).encode(
                x=alt.X(f"{m}:Q", bin=alt.Bin(maxbins=20), title=f"{m} (%)"), y=alt.Y("count():Q", title="Seats"),
                tooltip=[alt.Tooltip(f"{m}:Q", bin=alt.Bin(maxbins=20)), alt.Tooltip("count():Q", title="Seats")],
            ),
            width="stretch", height=380,
        )
        st.caption(f"{len(data)} seats. Median {data[m].median():.1f}%, lowest {data[m].min():.1f}%, highest {data[m].max():.1f}%.")
    else:
        corr = ready[measures].corr().round(2)
        cells = corr.rename_axis("a").reset_index().melt("a", var_name="b", value_name="r")
        grid = alt.Chart(cells).encode(
            x=alt.X("b:N", sort=measures, title=None, axis=alt.Axis(labelAngle=-40, labelLimit=200, labelOverlap=False)),
            y=alt.Y("a:N", sort=measures, title=None, axis=alt.Axis(labelLimit=200)),
            tooltip=[alt.Tooltip("a:N", title="Measure"), alt.Tooltip("b:N", title="with"), alt.Tooltip("r:Q", format=".2f")],
        )
        st.altair_chart(
            grid.mark_rect(stroke="#0e1117", strokeWidth=2).encode(color=alt.Color(
                "r:Q", title="r", scale=alt.Scale(domain=[-1, 0, 1], range=["#dc3c3d", "#383838", "#338ced"])))
            + grid.mark_text(color="#ffffff", fontSize=12).encode(text=alt.Text("r:Q", format=".2f")),
            width="stretch", height=520,
        )
        st.caption("Each pair uses only the seats that have both figures: up to 299, and fewer for the referendum "
                   "and some census measures.")

with tab7:
    st.header("Hypotheses")
    st.markdown("Tested in the Spark notebooks on the corrected votes. Shariatpur-3 is left out. These patterns describe seats, "
                "not individual voters, and do not show causes.")
    found = json.loads((ANALYSIS / "hypotheses.json").read_text(encoding="utf-8"))
    more = json.loads((ANALYSIS / "hypotheses_more.json").read_text(encoding="utf-8"))
    questions = {
        "1. Did the Jamaat side do best in the poorest and richest seats?": "Only partly, and weakly",
        "2. Did young, less connected seats vote No?": "Weak link, from internet use and not age",
        "3. Did border districts favour the Jamaat side?": "No clear difference",
        "4. Did the No vote follow the party vote?": "Yes, moderately",
        "5. Can the census predict the vote?": "Turnout yes, party vote hardly",
        "6. Did closer contests bring more people to vote?": "No clear link",
        "7. Did higher turnout go with one side?": "Only because of regions",
        "8. Did seats with more jobless youth favour the Jamaat and NCP side?": "No clear link",
        "9. Which side lost more votes to independents?": "Neither, for its size",
        "10. Did the BNP side's lead in seats come from narrow wins?": "No, its wins were larger",
    }
    st.markdown("| Question | Short answer |\n|---|---|\n" + "\n".join(f"| {q} | {a} |" for q, a in questions.items()))
    pick = st.selectbox("Choose a question for its chart and explanation", list(questions))
    number = int(pick.split(".")[0])
    if number == 1:
        poor, rich = found["wealth_poorest_inside"], found["wealth_richest_inside"]
        st.markdown(
            "**Answer: only partly, and weakly.** The poorest tenth stands out mainly because many of its seats are in Khulna and "
            f"Rangpur. Compared with seats in the same division, the poorest fifth is only {poor['estimate']:.1f} points above "
            f"the middle, which could be chance. The richest fifth is {rich['estimate']:.1f} points above it (95% interval "
            f"{rich['low']:.1f} to {rich['high']:.1f}).")
        base = alt.Chart(pd.read_csv(ANALYSIS / "hypothesis_1_wealth.csv")).encode(
            x=alt.X("Tenth:O", title="Seats in ten equal groups, from fewest to most brick (pucca) homes", axis=alt.Axis(labelAngle=0)),
            tooltip=[alt.Tooltip("Tenth:O", title="Group"), "Seats:Q", alt.Tooltip("Brick_Homes:Q", title="Middle seat's brick homes (%)", format=".1f"),
                     alt.Tooltip("Jamaat_Side_Share:Q", title="Jamaat-side share (%)", format=".1f"),
                     alt.Tooltip("Low:Q", format=".1f"), alt.Tooltip("High:Q", format=".1f")],
        )
        share = alt.Y("Jamaat_Side_Share:Q", title="Jamaat-side vote share (%)", scale=alt.Scale(domain=[0, 60]))
        st.altair_chart(
            base.mark_rule(color="#00a888", strokeWidth=2).encode(y=alt.Y("Low:Q", title="Jamaat-side vote share (%)"), y2="High:Q")
            + base.mark_line(color="#00a888", strokeWidth=2).encode(y=share)
            + base.mark_circle(color="#00a888", size=110, opacity=1).encode(y=share),
            width="stretch", height=380,
        )
        st.caption("Upright lines are 95% intervals. The Jamaat side is Jamaat-e-Islami, the National Citizen Party and their allies.")
    elif number == 2:
        plain, inside, without = found["youth_no"], found["youth_no_inside"], found["youth_no_without_special"]
        net, young = found["internet_no_inside"], found["young_no_inside"]
        st.markdown(
            f"**Answer: a weak link, and it is about internet, not age.** The index and the No vote move together only slightly "
            f"(r = {plain['estimate']:.2f}). Without Gopalganj and the hill districts it could be chance "
            f"(r = {without['estimate']:.2f}). Inside divisions it is a little clearer (r = {inside['estimate']:.2f}), but that comes from "
            f"internet use (r = {net['estimate']:.2f}). The share of young people alone shows no clear link (r = {young['estimate']:.2f}).")
        data = pd.read_csv(ANALYSIS / "hypothesis_2_youth.csv")
        data["Place"] = data["District"].isin(["Gopalganj", "Rangamati", "Khagrachari", "Bandarban"]).map(
            {True: "Gopalganj and the hill districts", False: "Other seats"})
        points = alt.Chart(data).encode(
            x=alt.X("Unconnected_Youth:Q", title="Young people without internet (index)", scale=alt.Scale(zero=False)),
            y=alt.Y("NO_Pct:Q", title="No vote (%)", scale=alt.Scale(zero=False)),
        )
        st.altair_chart(
            points.mark_point(filled=True, size=70, opacity=0.9).encode(
                color=alt.Color("Place:N", title=None, scale=alt.Scale(domain=["Other seats", "Gopalganj and the hill districts"], range=["#338ced", "#e76624"]),
                                legend=alt.Legend(orient="top", labelLimit=300)),
                shape=alt.Shape("Place:N", scale=alt.Scale(domain=["Other seats", "Gopalganj and the hill districts"], range=["circle", "diamond"])),
                tooltip=["Constituency:N", "Division:N", alt.Tooltip("NO_Pct:Q", title="No (%)", format=".1f")])
            + points.transform_regression("Unconnected_Youth", "NO_Pct").mark_line(color="#efefef", strokeWidth=2),
            width="stretch", height=420,
        )
        st.caption(f"{len(data)} seats with referendum figures. None are in Rangpur, and few are in Rajshahi and Sylhet.")
    elif number == 3:
        votes, wins3 = found["border"]["vote_share"], found["border"]["win_rate"]
        st.markdown(
            f"**Answer: no.** The Jamaat side averaged {votes['border']:.1f}% in border districts and {votes['interior']:.1f}% elsewhere. "
            f"It won {wins3['border']:.0f}% of border seats and {wins3['interior']:.0f}% of others, a gap that could easily be chance "
            f"(p = {wins3['all']['p']:.2f}). Khulna and Rajshahi lean one way, and Rangpur and Chattogram the other.")
        data = pd.read_csv(ANALYSIS / "hypothesis_3_border.csv")
        order3 = data.assign(m=data[["Interior", "Border"]].mean(axis=1)).sort_values("m", ascending=False)["Division"].tolist()
        long = data.melt("Division", ["Interior", "Border"], "Districts", "Share").dropna()
        dots = alt.Chart(long).encode(y=alt.Y("Division:N", sort=order3, title=None))
        st.altair_chart(
            dots.mark_line(color="#666666", strokeWidth=2).encode(
                x=alt.X("Share:Q", title="Average Jamaat-side vote share (%)", scale=alt.Scale(domain=[20, 60])), detail="Division:N")
            + dots.mark_point(filled=True, size=130, opacity=1).encode(
                x="Share:Q",
                color=alt.Color("Districts:N", title="Districts", scale=alt.Scale(domain=["Border", "Interior"], range=["#00a888", "#a0a0a0"]), legend=alt.Legend(orient="top")),
                shape=alt.Shape("Districts:N", scale=alt.Scale(domain=["Border", "Interior"], range=["diamond", "circle"])),
                tooltip=["Division:N", "Districts:N", alt.Tooltip("Share:Q", title="Jamaat-side share (%)", format=".1f")]),
            width="stretch", height=380,
        )
        st.caption("Border means the 32 districts that touch India or Myanmar. The old list included some that do not, such as Natore and Khulna.")
    elif number == 4:
        plain, inside = found["party_no"], found["party_no_inside"]
        st.markdown(
            f"**Answer: yes, moderately.** This is the clearest referendum pattern: the No vote was lower where the Jamaat side was stronger "
            f"(r = {plain['estimate']:.2f}, 95% interval {plain['low']:.2f} to {plain['high']:.2f}), also inside divisions "
            f"(r = {inside['estimate']:.2f}). BNP won all {len(found['no_majority_seats'])} seats with a No majority, "
            "but most BNP seats still voted Yes.")
        data = joined.dropna(subset=["NO_Pct"]).merge(pd.read_csv(ANALYSIS / "seat_shares.csv"), on="Seat_No")
        sides = ["BNP and allies", "Jamaat, NCP and allies", "Others and independents"]
        st.altair_chart(
            alt.Chart(data).mark_point(filled=True, size=70, opacity=0.9).encode(
                x=alt.X("Jamaat_Side_Share:Q", title="Jamaat-side vote share (%)"), y=alt.Y("NO_Pct:Q", title="No vote (%)"),
                color=alt.Color("Side:N", title="Seat won by", scale=alt.Scale(domain=sides, range=["#338ced", "#00a888", "#a0a0a0"]),
                                legend=alt.Legend(orient="top", labelLimit=300)),
                shape=alt.Shape("Side:N", scale=alt.Scale(domain=sides, range=["circle", "diamond", "square"])),
                tooltip=["Constituency:N", "Winning_Party:N", alt.Tooltip("Jamaat_Side_Share:Q", title="Jamaat-side share (%)", format=".1f"),
                         alt.Tooltip("NO_Pct:Q", title="No (%)", format=".1f")]),
            width="stretch", height=440,
        )
        st.caption(f"{len(data)} seats with referendum figures.")
    elif number == 5:
        scores = pd.read_csv(ANALYSIS / "regression_scores.csv")
        winner = pd.read_csv(ANALYSIS / "winner_scores.csv").query("Test == 'Whole districts'").set_index("Model")
        hidden = scores[scores["Test"] == "Whole districts"]
        best = hidden.set_index(["Target", "Model"])["R2"]
        forest = winner.loc["Census, random forest"]
        st.markdown(
            f"**Answer: turnout yes, party vote hardly.** In districts the model had never seen, census figures explained "
            f"{best['Turnout', 'Census, random forest']:.0%} of the differences in turnout, but only "
            f"{best['Jamaat-side vote share', 'Census, linear']:.0%} of the differences in the Jamaat side's vote share.")
        st.altair_chart(
            alt.Chart(hidden).mark_bar(size=16, cornerRadiusEnd=4, color="#338ced").encode(
                y=alt.Y("Model:N", sort=hidden["Model"].unique().tolist(), title=None, axis=alt.Axis(labelLimit=260)),
                x=alt.X("R2:Q", title="Share of the differences explained", axis=alt.Axis(format="%")),
                tooltip=["Target:N", "Model:N", alt.Tooltip("R2:Q", title="Explained", format=".0%"), alt.Tooltip("Typical error:Q", title="Typical error (points)", format=".1f")],
            ).properties(width=420, height=150).facet(column=alt.Column("Target:N", title=None, sort=["Turnout"]))
        )
        st.markdown(
            f"**Which alliance won:** the census forest's AUC is {forest['AUC']:.2f} (95% interval {forest['Low']:.2f} to {forest['High']:.2f}), "
            f"where 0.5 is a coin toss. It is right in {forest['Accuracy at 50%']:.0%} of seats, against {forest['Always guess BNP']:.0%} "
            "for always guessing BNP.")
    elif number in (6, 7, 8):
        margin, turnout, jobless, jamaat = "Winning margin (points)", "Turnout (%)", "Youth not in work or school (%)", "Jamaat-side vote share (%)"
        key, x, y, x_title, y_title, color = {
            6: ("closeness", "Margin_Pct", "Turnout_Pct", margin, turnout, "#338ced"),
            7: ("turnout_side", "Turnout_Pct", "Jamaat_Side_Share", turnout, jamaat, "#00a888"),
            8: ("jobless_youth", "NEET_Youth_Pct", "Jamaat_Side_Share", jobless, jamaat, "#00a888"),
        }[number]
        plain, inside = more[key]["all"], more[key]["inside"]
        st.markdown({
            6: f"**Answer: no clear link.** People may vote more when the result looks close. Turnout was slightly higher in closer seats "
               f"(r = {plain['estimate']:.2f}), but this could be chance. Among seats in the same division the link disappears (r = {inside['estimate']:.2f}).",
            7: f"**Answer: only because of regions.** Seats with higher turnout gave the Jamaat side a larger share (r = {plain['estimate']:.2f}). "
               f"But Khulna, Rajshahi and Rangpur had both high turnout and more Jamaat-side votes. Among seats in the same division there is no "
               f"link (r = {inside['estimate']:.2f}), so there is no sign that high turnout itself helped either side.",
            8: f"**Answer: no clear link.** The 2024 protests began over government jobs, so these seats might have leaned to the Jamaat and NCP side. "
               f"They did not (r = {plain['estimate']:.2f}, and {inside['estimate']:.2f} inside divisions). Both could be chance.",
        }[number])
        points = alt.Chart(pd.read_csv(ANALYSIS / "hypotheses_more_seats.csv")).encode(
            x=alt.X(f"{x}:Q", title=x_title, scale=alt.Scale(zero=False)), y=alt.Y(f"{y}:Q", title=y_title, scale=alt.Scale(zero=False)))
        st.altair_chart(
            points.mark_circle(size=70, opacity=0.85, color=color, stroke="#0e1117", strokeWidth=1).encode(
                tooltip=["Constituency:N", "Division:N", alt.Tooltip(f"{x}:Q", title=x_title, format=".1f"), alt.Tooltip(f"{y}:Q", title=y_title, format=".1f")])
            + points.transform_regression(x, y).mark_line(color="#efefef", strokeWidth=2),
            width="stretch", height=420,
        )
        st.caption(f"{plain['seats']} seats." + (" The census count includes young women who run a home, so it is wider than unemployment." if number == 8 else ""))
    else:
        sides = ["BNP side", "Jamaat side"]
        if number == 9:
            split = more["independents"]
            paid = split["normal"] + split["independents"]["estimate"]
            st.markdown(
                f"**Answer: neither, for its size.** Comparing seats in the same division, of every 100 votes that went to independents, about {paid:.0f} "
                f"were missing from the BNP side and {100 - paid:.0f} from the Jamaat side. The BNP side normally gets {split['normal']:.0f} of every "
                "100 votes for the two sides, so both lost about their normal part.")
            data = pd.read_csv(ANALYSIS / "hypothesis_9_independents.csv").rename(columns={"BNP_side": sides[0], "Jamaat_side": sides[1]})
            group, x_title, y_title = "Independents", "Vote share of independents in the seat", "Average vote share (%)"
            note = "The data does not say which independents had left a party."
        else:
            wins10 = more["narrow_wins"]
            st.markdown(
                f"**Answer: no.** The BNP side's wins were larger: {wins10['bnp_margin']:.0f} points on average, against {wins10['jamaat_margin']:.0f} for the "
                f"Jamaat side. It won {wins10['bnp_close']} of its {wins10['bnp_seats']} seats by under 5 points. Without them it would still have "
                f"{wins10['bnp_seats'] - wins10['bnp_close']} seats, and a majority needs 151.")
            data = pd.read_csv(ANALYSIS / "hypothesis_10_margins.csv")
            data["Seats"] = data[sides].sum(axis=1)
            data[sides] = 100 * data[sides] / data[sides].sum()
            group, x_title, y_title = "Margin", "Winning margin (points)", "Share of the side's wins (%)"
            note = f"{wins10['bnp_seats']} seats won by the BNP side and {wins10['jamaat_seats']} by the Jamaat side. Shariatpur-3 is left out."
        long = data.melt([group, "Seats"], sides, "Side", "Share")
        bars = alt.Chart(long).encode(
            x=alt.X(f"{group}:N", sort=data[group].tolist(), title=x_title, axis=alt.Axis(labelAngle=0)), xOffset=alt.XOffset("Side:N", sort=sides),
            y=alt.Y("Share:Q", title=y_title),
            tooltip=[alt.Tooltip(f"{group}:N", title=x_title), "Side:N", alt.Tooltip("Share:Q", title=y_title, format=".1f"), alt.Tooltip("Seats:Q", title="Seats in this group")])
        st.altair_chart(
            bars.mark_bar(cornerRadiusEnd=4, stroke="#0e1117", strokeWidth=2).encode(
                color=alt.Color("Side:N", title=None, scale=alt.Scale(domain=sides, range=["#338ced", "#00a888"]), legend=alt.Legend(orient="top")))
            + bars.mark_text(dy=-8, color="#efefef", fontSize=13).encode(text=alt.Text("Share:Q", format=".0f")),
            width="stretch", height=400,
        )
        st.caption(note)
