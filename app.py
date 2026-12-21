"""Broadband Opportunity Dashboard — National.

Scores every U.S. county 0–100 on broadband investment opportunity,
from public FCC Broadband Data Collection (June 2026) and Census ACS
5-year 2024 data. No Verizon IP; all data is public.

Coverage: 3,212 counties (50 states + DC + Puerto Rico). Connecticut's
8 counties are excluded: the Census Bureau now reports Connecticut by
planning region, which does not line up with the FCC's county geography.
De Baca County, NM is excluded: the Census reports no median household
income for it. Four counties (three Alaska census areas and Oglala
Lakota County, SD) appear in the table but not on the map, because the
county shapes predate them. Puerto Rico's 78 municipios are scored in
the table but fall outside the map frame.
"""

import json

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Broadband Opportunity Dashboard — National",
    page_icon="📡",
    layout="wide",
)

SCORES_CSV = "national_county_scores.csv"
GEOJSON = "us_counties.geojson"

WEIGHTS = {
    "Gigabit gap (no 1000/100 Mbps)": 0.40,
    "Unsubscribed households": 0.30,
    "Market size (locations, log-scaled)": 0.20,
    "Affordability headwind (low income)": 0.10,
}


@st.cache_data
def load_data(scores_csv, geojson_path):
    # File paths are arguments (not globals) so the cache key changes
    # whenever the data files change; otherwise a redeploy can serve stale
    # data after the file names switch.
    df = pd.read_csv(scores_csv, dtype={"fips": str})
    with open(geojson_path) as fh:
        geo = json.load(fh)
    return df, geo


df, geo = load_data(SCORES_CSV, GEOJSON)
df = df.sort_values("score", ascending=False).reset_index(drop=True)
df["rank"] = df.index + 1
N = len(df)


def _tier(score):
    if score >= 50:
        return "High opportunity"
    if score >= 35:
        return "Moderate opportunity"
    return "Lower opportunity"


df["tier"] = df["score"].map(_tier)

# --- Header ---
st.markdown(
    '<div style="font-size:12px;letter-spacing:0.18em;font-weight:600;'
    'opacity:0.6;margin-bottom:2px">BROADBAND OPPORTUNITY &middot; FCC + CENSUS</div>'
    '<div style="font-size:42px;font-weight:800;line-height:1.05">'
    'Broadband Opportunity Dashboard</div>'
    '<div style="font-size:19px;font-weight:600;opacity:0.85;margin-top:6px">'
    'National &mdash; every U.S. county scored on broadband investment '
    'opportunity</div>'
    '<div style="font-size:13px;opacity:0.6;margin-top:4px">'
    'FCC Broadband Data Collection, availability as of June 30, 2026 '
    '(published Dec 8, 2026) &middot; Census ACS 5-year 2024 &middot; '
    'Score 0&ndash;100, higher means more opportunity &middot; '
    f"{N:,} counties</div>"
    '<div style="height:3px;width:120px;border-radius:2px;margin:14px 0 18px 0;'
    'background:linear-gradient(90deg,#5EEAD4,#7C6FF0)"></div>',
    unsafe_allow_html=True,
)

# --- KPIs ---
# Rounded cards (not st.metric: metric values never wrap, so a long county
# name gets cut off with an ellipsis). The strip shares the map's dark
# surface language, so it reads as one band flowing into the map below.
def kpi_card(label, value, sub="", accent=False):
    accent_css = "border-top:3px solid #5EEAD4;" if accent else ""
    value_css = "color:#5EEAD4;" if accent else ""
    st.markdown(
        f'<div style="background:rgba(127,127,127,0.08);'
        f'border:1px solid rgba(127,127,127,0.18);border-radius:14px;'
        f'padding:14px 16px;line-height:1.25;{accent_css}">'
        f'<div style="font-size:12px;letter-spacing:0.08em;font-weight:600;'
        f'opacity:0.65">{label.upper()}</div>'
        f'<div style="font-size:30px;font-weight:700;line-height:1.15;'
        f'{value_css}">{value}</div>'
        f'<div style="font-size:13px;opacity:0.8">{sub}</div></div>',
        unsafe_allow_html=True,
    )


top = df.iloc[0]
median_score = df["score"].median()
high_gap = int((df["gig_gap_pct"] > 75).sum())
total_unsub = int((df["unsub_pct"] / 100 * df["households"]).sum())
c1, c2, c3, c4 = st.columns(4)
with c1:
    kpi_card("Highest opportunity", f"{top['score']}", top["county"], accent=True)
with c2:
    kpi_card("Median county score", f"{median_score:.1f}", f"across {N:,} counties")
with c3:
    kpi_card("Counties where >75% lack gigabit", f"{high_gap:,}", f"of {N:,} counties")
with c4:
    kpi_card("Unsubscribed households nationwide", f"{total_unsub:,}", "")

# --- Map ---
st.markdown(
    '<div style="font-size:12px;letter-spacing:0.14em;font-weight:600;'
    'opacity:0.55;margin:20px 0 6px 0">WHERE THE OPPORTUNITY IS &middot; '
    'HOVER A COUNTY FOR DETAIL</div>',
    unsafe_allow_html=True,
)
# Editorial U.S. map: Plotly's "usa" scope centers the country by
# construction, with Alaska and Hawaii as insets — no manual zoom or
# center to get wrong. Bright mint = high opportunity on a dark map.
fig = px.choropleth(
    df,
    geojson=geo,
    locations="fips",
    featureidkey="properties.GEOID",
    locationmode="geojson-id",
    color="score",
    scope="usa",
    color_continuous_scale=[
        (0.0, "#2D2A4A"),
        (0.35, "#7C6FF0"),
        (0.7, "#5EEAD4"),
        (1.0, "#E6FFF9"),
    ],
    range_color=(df["score"].min(), df["score"].max()),
    hover_name="county",
    custom_data=["gig_gap_pct", "unsub_pct", "med_income", "units", "tier"],
)
fig.update_traces(
    hovertemplate=(
        "<b style=\"font-size:15px\">%{hovertext}</b><br><br>"
        "<span style=\"font-size:20px;color:#5EEAD4\"><b>%{z:.1f}</b></span>"
        "<span style=\"font-size:12px;color:#C7C5D6\"> / 100 · %{customdata[4]}</span><br>"
        "<span style=\"color:#A8A5BC\">Lack gigabit</span> · %{customdata[0]:.1f}%<br>"
        "<span style=\"color:#A8A5BC\">Unsubscribed</span> · %{customdata[1]:.1f}%<br>"
        "<span style=\"color:#A8A5BC\">Median income</span> · $%{customdata[2]:,.0f}<br>"
        "<span style=\"color:#A8A5BC\">Serviceable locations</span> · %{customdata[3]:,.0f}<br>"
        "<extra></extra>"
    ),
    marker_line_color="#0E0D16",
    marker_line_width=0.3,
)
fig.update_layout(
    margin={"r": 0, "t": 0, "l": 0, "b": 50},
    height=460,
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    hoverlabel=dict(
        bgcolor="#1E1B2E",
        bordercolor="#5EEAD4",
        font=dict(color="#FFFFFF", size=14, family="Inter, system-ui, sans-serif"),
        align="left",
    ),
    coloraxis_colorbar=dict(
        orientation="h",
        y=-0.12,
        x=0.5,
        xanchor="center",
        len=0.45,
        thickness=14,
        title=dict(text="Opportunity score", side="top"),
    ),
)
fig.update_geos(
    bgcolor="#0E0D16",
    landcolor="#1E1B2E",
    oceancolor="#0E0D16",
    lakecolor="#0E0D16",
    subunitcolor="#3A3654",
    showland=True,
    showocean=True,
    showlakes=True,
    showsubunits=True,
    subunitwidth=0.5,
)
st.plotly_chart(fig, use_container_width=True)

# --- Ranked table ---
st.markdown("### Ranked counties")
table = df[
    ["rank", "county", "score", "gig_gap_pct", "unsub_pct", "med_income", "units"]
].rename(
    columns={
        "rank": "Rank",
        "county": "County",
        "score": "Score",
        "gig_gap_pct": "Lack gigabit (%)",
        "unsub_pct": "Unsubscribed (%)",
        "med_income": "Median income ($)",
        "units": "Locations",
    }
)
st.dataframe(table, use_container_width=True, hide_index=True)

# --- County detail ---
st.markdown("### Look closer at a county")
choice = st.selectbox(
    "County",
    df["county"].tolist(),
    index=int(df[df["fips"] == "12057"].index[0]),
)
row = df[df["county"] == choice].iloc[0]
d1, d2, d3, d4 = st.columns(4)
d1.metric("Opportunity score", f"{row['score']} (rank {int(row['rank'])} of {N:,})")
d2.metric("Lack gigabit", f"{row['gig_gap_pct']}%")
d3.metric("Unsubscribed households", f"{row['unsub_pct']}%")
d4.metric("Median household income", f"${int(row['med_income']):,}")

st.markdown(
    f"**{row['county']}** has {int(row['units']):,} serviceable locations. "
    f"{row['gig_gap_pct']}% of them cannot get gigabit service, and "
    f"{row['unsub_pct']}% of households have no broadband subscription. "
    "The score weighs the gigabit gap most heavily, because basic 100/20 Mbps "
    "service is essentially universal in most of the country — the gap that "
    "remains is speed and adoption, not basic availability. In the counties "
    "where 100/20 service is still missing, that shows up in the same "
    "direction: fewer locations served at any speed means fewer at gigabit too."
)

# --- Methodology ---
with st.expander("How the score works"):
    st.markdown(
        """
        Each county scores 0–100 from four components:

        - **Gigabit gap (40%)** — share of serviceable locations without
          1000/100 Mbps service, from the FCC Broadband Data Collection.
        - **Unsubscribed households (30%)** — share of households with
          no broadband subscription (Census ACS table B28002: total
          households minus households with broadband of any type).
        - **Market size (20%)** — total serviceable locations, log-scaled,
          so a county has to be much larger to earn much more.
        - **Affordability headwind (10%)** — lower median household income
          (ACS B19013) scores higher, since affordability is a barrier to
          adoption.

        **Why gigabit, not 100/20?** At the FCC's 100/20 Mbps benchmark,
        most counties are essentially fully served — the unserved share
        rounds to 0.0% in the large majority of counties. The real supply
        gap is gigabit availability, so the score measures that instead.
        Where 100/20 service is still missing, it is captured in the
        gigabit gap as well.

        **Coverage:** 3,212 counties. Connecticut's 8 counties are
        excluded because the Census Bureau now reports Connecticut by
        planning region, which does not line up with the FCC's county
        geography. De Baca County, NM is excluded because the Census
        reports no median household income for it. Four counties appear
        in the table but not on the map because the county shapes
        predate them (three Alaska census areas and Oglala Lakota
        County, SD). Puerto Rico's 78 municipios are scored in the
        table but fall outside the map frame.

        **Sources:** FCC National Broadband Map, Fixed Broadband Summary by
        Geography, data as of June 30, 2026; Census Bureau ACS 5-year 2024,
        tables B28002 (subscriptions), B19013 (median income), B01003
        (population). Speeds are maximum advertised, as reported by
        providers. County boundaries: U.S. Census Bureau (2020).
        """
    )

st.caption(
    "Built by Vlad Dakev · Public data only · "
    "Code and data: github.com/vladdakev/broadband-opportunity-dashboard"
)
