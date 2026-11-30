import math

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.pdf_report import create_pdf_report
from src.notion_data import get_all_opportunities


# -----------------------------------
# 0. Configurable settings (change here)
# -----------------------------------

# Separate threshold controls for Potential and Challenge
# These are the DEFAULT values used when the app starts.
# You can still adjust them live in the sidebar.
POTENTIAL_THRESHOLD = 5.5
CHALLENGE_THRESHOLD = 7.45

# -----------------------------------
# 1. Page configuration
# -----------------------------------

st.set_page_config(
    page_title="MON Attractiveness Analysis",
    page_icon="📊",
    layout="wide"
)

st.title("MON Attractiveness Analysis")
st.caption("Business Opportunity Evaluation Dashboard")

st.divider()


# -----------------------------------
# 2. Retrieve Notion data (cached + refresh)
# -----------------------------------

@st.cache_data(ttl=300, show_spinner="Fetching opportunities from Notion…")
def load_opportunities():
    """Fetch and normalise all opportunity records from Notion."""
    records = get_all_opportunities()

    def extract_value(property_data):
        property_type = property_data["type"]
        value = property_data[property_type]

        if property_type == "title":
            return "".join(item["plain_text"] for item in value)

        if property_type == "formula":
            return value.get(value["type"])

        if property_type == "select":
            return value["name"] if value else None

        return value

    data = []
    for record in records:
        properties = record["properties"]
        row = {
            name: extract_value(prop)
            for name, prop in properties.items()
        }
        data.append(row)

    return pd.DataFrame(data)

# Sidebar controls
with st.sidebar:
    st.header("Controls")

    if st.button("🔄 Refresh data from Notion", use_container_width=True):
        load_opportunities.clear()
        st.rerun()

    st.divider()
    st.subheader("Quadrant thresholds")

    # Defaults come from the constants at the top of this file.
    # Changing the number inputs updates the live dashboard;
    # change the top-level constants if you want new defaults on next restart.
    POTENTIAL_THRESHOLD = st.number_input(
        "Potential Threshold",
        min_value=1.0,
        max_value=10.0,
        value=float(POTENTIAL_THRESHOLD),
        step=0.01,
        key="potential_threshold",
    )
    CHALLENGE_THRESHOLD = st.number_input(
        "Challenge Threshold",
        min_value=1.0,
        max_value=10.0,
        value=float(CHALLENGE_THRESHOLD),
        step=0.01,
        key="challenge_threshold",
    )

    st.caption(
        "The values above control the cross-hairs and quadrant colours "
        "on this dashboard. To change the *default* values that appear "
        "when the app starts, edit the constants at the top of `main.py`. "
        "Keep your Notion formula in sync with the values you use."
    )

    st.markdown(
        f"""
**Notion formula to keep in sync**

Quadrant formula – replace thresholds with your values:
if(Collapsed Potential >= {POTENTIAL_THRESHOLD} and Collapsed Challenge < {CHALLENGE_THRESHOLD},
"1. Sweet Spot (High Potential / Low Challenge)",
if(Collapsed Potential >= {POTENTIAL_THRESHOLD} and Collapsed Challenge >= {CHALLENGE_THRESHOLD},
"2. Invest & De-risk (High Potential / High Challenge)",
if(Collapsed Potential < {POTENTIAL_THRESHOLD} and Collapsed Challenge < {CHALLENGE_THRESHOLD},
"3. Maintain (Low Potential / Low Challenge)",
"4. Avoid (Low Potential / High Challenge)")))

"""
    )


df = load_opportunities()


# -----------------------------------
# 3. Original opportunity data
# -----------------------------------

st.header("Opportunity Overview")

aggregated_df = df[
    [
        "Opportunity Name",
        "Collapsed Potential",
        "Collapsed Challenge",
        "Quadrant"
    ]
].copy()

aggregated_df["Collapsed Potential"] = pd.to_numeric(
    aggregated_df["Collapsed Potential"],
    errors="coerce"
)

aggregated_df["Collapsed Challenge"] = pd.to_numeric(
    aggregated_df["Collapsed Challenge"],
    errors="coerce"
)

st.dataframe(
    aggregated_df,
    width="stretch",
    hide_index=True,
    column_config={
        "Opportunity Name": st.column_config.TextColumn(
            "Opportunity",
            width="large"
        ),
        "Collapsed Potential": st.column_config.NumberColumn(
            "Potential",
            format="%.2f",
            help="Average Potential score"
        ),
        "Collapsed Challenge": st.column_config.NumberColumn(
            "Challenge",
            format="%.2f",
            help="Average Challenge score"
        ),
        "Quadrant": st.column_config.TextColumn(
            "Strategic Quadrant",
            width="medium"
        )
    }
)

st.download_button(
    label="Download opportunity data as CSV",
    data=df.to_csv(index=False),
    file_name="business_opportunities.csv",
    mime="text/csv"
)

st.divider()


# -----------------------------------
# 4. Prepare Potential data
# -----------------------------------

opportunity_name = "Opportunity Name"

potential_dimensions = [
    "P1 - Reason to Buy",
    "P2 - Market Size",
    "P3 - Economic Viability"
]

potential_df = df[
    [opportunity_name] + potential_dimensions
].copy()

for dimension in potential_dimensions:
    potential_df[dimension] = pd.to_numeric(
        potential_df[dimension],
        errors="coerce"
    )

complete_potential = potential_df.dropna(
    subset=potential_dimensions
)


# -----------------------------------
# 5. Prepare Challenge data
# -----------------------------------

challenge_dimensions = [
    "C1 - Implementation Difficulty",
    "C2 - Time to Revenue",
    "C3 - External Risks"
]

challenge_df = df[
    [opportunity_name] + challenge_dimensions
].copy()

for dimension in challenge_dimensions:
    challenge_df[dimension] = pd.to_numeric(
        challenge_df[dimension],
        errors="coerce"
    )

complete_challenge = challenge_df.dropna(
    subset=challenge_dimensions
)


# -----------------------------------
# 6. Dashboard summary
# -----------------------------------

total_opportunities = len(df)
potential_completed = len(complete_potential)
challenge_completed = len(complete_challenge)

kpi1, kpi2, kpi3 = st.columns(3)

kpi1.metric(
    "Total Opportunities",
    total_opportunities
)

kpi2.metric(
    "Complete Potential Ratings",
    potential_completed
)

kpi3.metric(
    "Complete Challenge Ratings",
    challenge_completed
)

st.divider()


# -----------------------------------
# 7. 3D analysis graphs
# -----------------------------------

st.header("Dimension Analysis")

st.caption(
    "Compare the Potential and Challenge dimensions "
    "of each opportunity."
)

potential_column, challenge_column = st.columns(2, gap="large")

# Initialise figures so PDF export never hits NameError
fig_potential = None
fig_challenge = None
fig_mon = None
fig_dartboard = None


# Potential graph

with potential_column:

    st.subheader("Potential")
    st.caption("Higher values indicate greater potential.")

    if not complete_potential.empty:

        fig_potential = px.scatter_3d(
            complete_potential,
            x="P1 - Reason to Buy",
            y="P2 - Market Size",
            z="P3 - Economic Viability",
            color=opportunity_name,
            hover_name=opportunity_name,
            range_x=[1, 10],
            range_y=[1, 10],
            range_z=[1, 10],
            title="3D Potential Analysis",
            template="plotly_dark"
        )

        fig_potential.update_layout(
            height=650,
            margin=dict(l=0, r=0, t=55, b=100),
            legend=dict(
                title="Opportunities",
                orientation="h",
                yanchor="top",
                y=-0.12,
                xanchor="left",
                x=0,
                font=dict(size=11)
            ),
            scene=dict(
                xaxis=dict(
                    title="Reason to Buy",
                    range=[1, 10]
                ),
                yaxis=dict(
                    title="Market Size",
                    range=[1, 10]
                ),
                zaxis=dict(
                    title="Economic Viability",
                    range=[1, 10]
                ),
                aspectmode="cube"
            ),
            scene_camera=dict(
                eye=dict(x=1.6, y=1.6, z=1.2)
            )
        )

        fig_potential.update_traces(
            marker=dict(
                size=7,
                opacity=0.9,
                line=dict(width=1, color="white")
            )
        )

        st.plotly_chart(
            fig_potential,
            width="stretch"
        )

    else:
        st.info(
            "Complete P1, P2 and P3 ratings "
            "to display the Potential graph."
        )

    st.caption(
        f"Complete opportunities: "
        f"{len(complete_potential)} / {len(potential_df)}"
    )


# Challenge graph

with challenge_column:

    st.subheader("Challenge")
    st.caption("Higher values indicate greater challenges.")

    if not complete_challenge.empty:

        fig_challenge = px.scatter_3d(
            complete_challenge,
            x="C1 - Implementation Difficulty",
            y="C2 - Time to Revenue",
            z="C3 - External Risks",
            color=opportunity_name,
            hover_name=opportunity_name,
            range_x=[1, 10],
            range_y=[1, 10],
            range_z=[1, 10],
            title="3D Challenge Analysis",
            template="plotly_dark"
        )

        fig_challenge.update_layout(
            height=650,
            margin=dict(l=0, r=0, t=55, b=100),
            legend=dict(
                title="Opportunities",
                orientation="h",
                yanchor="top",
                y=-0.12,
                xanchor="left",
                x=0,
                font=dict(size=11)
            ),
            scene=dict(
                xaxis=dict(
                    title="Implementation Difficulty",
                    range=[1, 10]
                ),
                yaxis=dict(
                    title="Time to Revenue",
                    range=[1, 10]
                ),
                zaxis=dict(
                    title="External Risks",
                    range=[1, 10]
                ),
                aspectmode="cube"
            ),
            scene_camera=dict(
                eye=dict(x=1.6, y=1.6, z=1.2)
            )
        )

        fig_challenge.update_traces(
            marker=dict(
                size=7,
                opacity=0.9,
                line=dict(width=1, color="white")
            )
        )

        st.plotly_chart(
            fig_challenge,
            width="stretch"
        )

    else:
        st.info(
            "Complete C1, C2 and C3 ratings "
            "to display the Challenge graph."
        )

    st.caption(
        f"Complete opportunities: "
        f"{len(complete_challenge)} / {len(challenge_df)}"
    )


st.divider()


# -----------------------------------
# 8. Aggregated opportunity analysis
# -----------------------------------

st.header("Aggregated Opportunity Analysis")

st.caption(
    "The averaged scores and quadrant classifications "
    "retrieved directly from Notion."
)

st.dataframe(
    aggregated_df,
    width="stretch",
    hide_index=True
)

st.divider()


# -----------------------------------
# 9. MON Attractiveness Map
# -----------------------------------

st.header("MON Attractiveness Map")

# Because Y is inverted (Attractiveness = 11 − Challenge), the horizontal
# threshold line must also be inverted so it matches the classification logic:
#   Low Challenge  ⇔  Challenge < CHALLENGE_THRESHOLD
#                 ⇔  Attractiveness > 11 − CHALLENGE_THRESHOLD
# High challenge therefore correctly appears in the LOWER quadrants
# (Moon Shot and Questionable).
attractiveness_threshold = 11 - CHALLENGE_THRESHOLD

st.caption(
    "X = Potential (higher is better).  "
    "Y = Challenge Attractiveness = 11 − Challenge "
    "(higher Y means *lower* challenge, i.e. easier).  "
    f"Cross-hair: Potential ≥ {POTENTIAL_THRESHOLD:.2f}, "
    f"Challenge < {CHALLENGE_THRESHOLD:.2f} "
    f"(i.e. Attractiveness > {attractiveness_threshold:.2f}). "
    "High-challenge opportunities therefore sit in the lower half "
    "(Moon Shot / Questionable)."
)

mon_df = aggregated_df.dropna(
    subset=[
        "Collapsed Potential",
        "Collapsed Challenge"
    ]
).copy()

# Invert challenge so that low challenge appears high on the Y axis
mon_df["Challenge Attractiveness"] = (
    11 - mon_df["Collapsed Challenge"]
)


if not mon_df.empty:

    fig_mon = px.scatter(
        mon_df,
        x="Collapsed Potential",
        y="Challenge Attractiveness",
        color="Opportunity Name",
        hover_name="Opportunity Name",
        hover_data={
            "Collapsed Potential": True,
            "Collapsed Challenge": True,
            "Challenge Attractiveness": False
        },
        range_x=[1, 10],
        range_y=[1, 10],
        title="MON Attractiveness Map",
        template="plotly_dark"
    )

    pt = POTENTIAL_THRESHOLD
    # Horizontal line on the *Attractiveness* axis (inverted)
    at = attractiveness_threshold

    # Quadrant background colours (consistent with dartboard / Notion logic)
    # Top-right  (High Pot, Low Challenge)  → Gold Mine
    fig_mon.add_shape(
        type="rect",
        x0=pt, x1=10, y0=at, y1=10,
        fillcolor="rgba(218, 165, 32, 0.12)",
        line=dict(width=0),
        layer="below"
    )
    # Top-left   (Low Pot, Low Challenge)   → Quick Win
    fig_mon.add_shape(
        type="rect",
        x0=1, x1=pt, y0=at, y1=10,
        fillcolor="rgba(100, 149, 237, 0.12)",
        line=dict(width=0),
        layer="below"
    )
    # Bottom-right (High Pot, High Challenge) → Moon Shot
    fig_mon.add_shape(
        type="rect",
        x0=pt, x1=10, y0=1, y1=at,
        fillcolor="rgba(80, 170, 120, 0.12)",
        line=dict(width=0),
        layer="below"
    )
    # Bottom-left  (Low Pot, High Challenge)  → Questionable
    fig_mon.add_shape(
        type="rect",
        x0=1, x1=pt, y0=1, y1=at,
        fillcolor="rgba(180, 90, 90, 0.12)",
        line=dict(width=0),
        layer="below"
    )

    fig_mon.add_vline(
        x=pt,
        line_dash="dash",
        line_color="white",
        line_width=1
    )

    fig_mon.add_hline(
        y=at,
        line_dash="dash",
        line_color="white",
        line_width=1
    )

    fig_mon.update_layout(
        height=800,
        margin=dict(l=50, r=50, t=80, b=100),
        xaxis=dict(
            title="Potential Attractiveness",
            range=[1, 10],
            dtick=1
        ),
        yaxis=dict(
            title="Challenge Attractiveness (11 − Challenge)",
            range=[1, 10],
            dtick=1
        ),
        legend=dict(
            title="Opportunities",
            orientation="h",
            yanchor="top",
            y=-0.12,
            xanchor="left",
            x=0
        )
    )

    # Mid-points of each quadrant relative to the (inverted) thresholds
    left_x = (1 + pt) / 2
    right_x = (pt + 10) / 2
    top_y = (at + 10) / 2
    bottom_y = (1 + at) / 2


    fig_mon.add_annotation(
        x=right_x,
        y=top_y,
        text="<b>GOLD MINE</b><br>High Potential · Low Challenge",
        showarrow=False,
        font=dict(size=15),
        bgcolor="rgba(40,40,40,0.8)",
        borderpad=8
    )

    fig_mon.add_annotation(
        x=left_x,
        y=top_y,
        text="<b>QUICK WIN</b><br>Low Potential · Low Challenge",
        showarrow=False,
        font=dict(size=15),
        bgcolor="rgba(40,40,40,0.8)",
        borderpad=8
    )

    fig_mon.add_annotation(
        x=right_x,
        y=bottom_y,
        text="<b>MOON SHOT</b><br>High Potential · High Challenge",
        showarrow=False,
        font=dict(size=15),
        bgcolor="rgba(40,40,40,0.8)",
        borderpad=8
    )

    fig_mon.add_annotation(
        x=left_x,
        y=bottom_y,
        text="<b>QUESTIONABLE</b><br>Low Potential · High Challenge",
        showarrow=False,
        font=dict(size=15),
        bgcolor="rgba(40,40,40,0.8)",
        borderpad=8
    )

    st.plotly_chart(
        fig_mon,
        width="stretch"
    )

else:
    st.info(
        "No opportunities have both aggregated scores available yet."
    )


# -----------------------------------
# 10. Agile Focus Dartboard
# -----------------------------------

st.divider()

st.header("Agile Focus Dartboard")

st.caption(
    "Opportunities are positioned automatically according "
    "to their aggregated Potential and Challenge scores. "
    f"Classification uses the configured thresholds: "
    f"Potential = {POTENTIAL_THRESHOLD}, Challenge = {CHALLENGE_THRESHOLD}."
)

# Prepare dartboard data directly from aggregated scores

dartboard_df = aggregated_df.dropna(
    subset=[
        "Collapsed Potential",
        "Collapsed Challenge"
    ]
).copy()

# Higher challenge scores mean lower attractiveness
dartboard_df["Challenge Attractiveness"] = (
    11 - dartboard_df["Collapsed Challenge"]
)

# Classify using the configurable independent thresholds
high_potential = dartboard_df["Collapsed Potential"] >= POTENTIAL_THRESHOLD
low_challenge = dartboard_df["Collapsed Challenge"] < CHALLENGE_THRESHOLD

dartboard_df["Dartboard Category"] = "Questionable"

dartboard_df.loc[
    high_potential & low_challenge,
    "Dartboard Category"
] = "Gold Mine"

dartboard_df.loc[
    high_potential & ~low_challenge,
    "Dartboard Category"
] = "Moon Shot"

dartboard_df.loc[
    ~high_potential & low_challenge,
    "Dartboard Category"
] = "Quick Win"

dartboard_df.loc[
    ~high_potential & ~low_challenge,
    "Dartboard Category"
] = "Questionable"

# Create dartboard

fig_dartboard = go.Figure()

# Outer ring (Questionable)
fig_dartboard.add_shape(
    type="circle",
    x0=-3, y0=-3, x1=3, y1=3,
    fillcolor="rgba(180, 90, 90, 0.30)",
    line=dict(color="#B45A5A", width=2),
    layer="below"
)

# Middle ring (Moon Shot / Quick Win)
fig_dartboard.add_shape(
    type="circle",
    x0=-2, y0=-2, x1=2, y1=2,
    fillcolor="rgba(100, 149, 237, 0.35)",
    line=dict(color="#6495ED", width=2),
    layer="below"
)

# Inner circle (Gold Mine)
fig_dartboard.add_shape(
    type="circle",
    x0=-1, y0=-1, x1=1, y1=1,
    fillcolor="rgba(218, 165, 32, 0.55)",
    line=dict(color="#DAA520", width=2),
    layer="below"
)


# Category positions on the dartboard
category_positions = {
    "Gold Mine": {
        "radius": 0.55,
        "start": 0,
        "end": 2 * math.pi
    },
    "Moon Shot": {
        "radius": 1.55,
        "start": math.radians(120),
        "end": math.radians(240)
    },
    "Quick Win": {
        "radius": 1.55,
        "start": math.radians(-60),
        "end": math.radians(60)
    },
    "Questionable": {
        "radius": 2.55,
        "start": 0,
        "end": 2 * math.pi
    }
}


# Add opportunities to their respective rings

for category, settings in category_positions.items():

    opportunities = dartboard_df[
        dartboard_df["Dartboard Category"] == category
    ].copy()

    if opportunities.empty:
        continue

    count = len(opportunities)

    x_values = []
    y_values = []

    for index in range(count):

        if count == 1:
            angle = (settings["start"] + settings["end"]) / 2
        else:
            angle = settings["start"] + (
                settings["end"] - settings["start"]
            ) * index / count

        x_values.append(
            settings["radius"] * math.cos(angle)
        )
        y_values.append(
            settings["radius"] * math.sin(angle)
        )

    fig_dartboard.add_trace(
        go.Scatter(
            x=x_values,
            y=y_values,
            mode="markers+text",
            text=opportunities["Opportunity Name"],
            textposition="top center",
            textfont=dict(
                size=11,
                color="white"
            ),
            marker=dict(
                size=13,
                color="white",
                line=dict(
                    color="#111111",
                    width=1
                )
            ),
            name=category,
            customdata=opportunities[
                [
                    "Collapsed Potential",
                    "Collapsed Challenge"
                ]
            ],
            hovertemplate=(
                "<b>%{text}</b><br>"
                f"Category: {category}<br>"
                "Potential: %{customdata[0]:.2f}<br>"
                "Challenge: %{customdata[1]:.2f}"
                "<extra></extra>"
            )
        )
    )


# Category labels

fig_dartboard.add_annotation(
    x=0, y=0,
    text="<b>GOLD MINE</b>",
    showarrow=False,
    font=dict(size=12, color="white")
)

fig_dartboard.add_annotation(
    x=-1.35, y=0,
    text="<b>MOON SHOT</b>",
    showarrow=False,
    font=dict(size=11, color="white")
)

fig_dartboard.add_annotation(
    x=1.35, y=0,
    text="<b>QUICK WIN</b>",
    showarrow=False,
    font=dict(size=11, color="white")
)

fig_dartboard.add_annotation(
    x=0, y=2.65,
    text="<b>QUESTIONABLE</b>",
    showarrow=False,
    font=dict(size=12, color="white")
)


# Final layout

fig_dartboard.update_layout(
    template="plotly_dark",
    height=750,
    title=dict(
        text="MON Agile Focus Dartboard",
        x=0.5,
        xanchor="center"
    ),
    xaxis=dict(
        range=[-3.5, 3.5],
        visible=False,
        scaleanchor="y"
    ),
    yaxis=dict(
        range=[-3.5, 3.5],
        visible=False
    ),
    margin=dict(
        l=50,
        r=50,
        t=80,
        b=50
    ),
    showlegend=False
)

st.plotly_chart(
    fig_dartboard,
    width="stretch"
)


# -----------------------------------
# 11. Quadrant interpretations
# -----------------------------------

st.divider()

st.header("Quadrant Interpretations")

col1, col2 = st.columns(2, gap="large")

with col1:

    st.subheader("Gold Mine")
    st.markdown(
        f"**High Potential (≥ {POTENTIAL_THRESHOLD}), "
        f"Low Challenge (< {CHALLENGE_THRESHOLD})**"
    )

    st.write(
        "High value with relatively low barriers to entry; "
        "ideal as a primary market focus."
    )

    st.divider()

    st.subheader("Moon Shot")
    st.markdown(
        f"**High Potential (≥ {POTENTIAL_THRESHOLD}), "
        f"High Challenge (≥ {CHALLENGE_THRESHOLD})**"
    )
    st.write(
        "Massive upside, but difficult, costly, or slow to capture; "
        "best kept open as a long-term growth option."
    )


with col2:

    st.subheader("Quick Win")
    st.markdown(
        f"**Low Potential (< {POTENTIAL_THRESHOLD}), "
        f"Low Challenge (< {CHALLENGE_THRESHOLD})**"
    )
    st.write(
        "Smaller upside, but easy and fast to enter; useful for "
        "generating early cash flow or acting as a backup option."
    )

    st.divider()

    st.subheader("Questionable")
    st.markdown(
        f"**Low Potential (< {POTENTIAL_THRESHOLD}), "
        f"High Challenge (≥ {CHALLENGE_THRESHOLD})**"
    )
    st.write(
        "Limited reward paired with high difficulty and risk; "
        "typically placed in storage rather than pursued."
    )


# -----------------------------------
# 12. PDF export
# -----------------------------------

st.divider()

st.header("Export Report")

if (
    fig_potential is not None
    and fig_challenge is not None
    and fig_mon is not None
    and fig_dartboard is not None
):
    try:
        pdf_data = create_pdf_report(
            df,
            aggregated_df,
            fig_potential,
            fig_challenge,
            fig_mon,
            fig_dartboard
        )
        st.download_button(
            label="Download PDF Report",
            data=pdf_data,
            file_name="MON_Attractiveness_Analysis.pdf",
            mime="application/pdf",
            width="stretch"
        )
    except Exception as e:
        st.warning(
            "PDF export is currently unavailable on this server "
            "(missing Chrome for graph rendering). "
            "The rest of the dashboard works normally."
        )
        st.caption(f"Technical detail: {type(e).__name__}")
else:
    st.info(
        "PDF export becomes available once Potential, Challenge, "
        "Attractiveness Map and Dartboard all have data."
    )
