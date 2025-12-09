import streamlit as st
import pandas as pd
import altair as alt

st.set_page_config(
    page_title="AI Readiness & Initiative Recommendation",
    layout="wide"
)

@st.cache_data
def load_company_data():
    df = pd.read_csv("ai_adoption_companies.csv")
    return df

@st.cache_data
def load_initiatives_data():
    df = pd.read_csv("ai_initiatives.csv")
    return df

def compute_readiness_score(row):
    stage_bonus_map = {
        "No AI": 0,
        "Exploring": 1,
        "Pilot": 2,
        "Scaling": 3,
        "Mature": 4,
    }
    stage_bonus = stage_bonus_map.get(row.get("ai_adoption_stage", ""), 0)

    score = (
        2 * row.get("leadership_support", 0)
        + 2 * row.get("data_maturity", 0)
        + 1.5 * row.get("automation_level", 0)
        + stage_bonus
    )
    has_data_team_value = str(row.get("has_data_team", "")).strip().lower()
    if has_data_team_value == "yes":
        score += 2
    return score

def label_readiness(score):
    if score < 12:
        return "Low"
    elif score < 18:
        return "Medium"
        return "High"
    else:
        return "High"

def map_readiness_to_order(level):
    order_map = {"Low": 0, "Medium": 1, "High": 2}
    return order_map.get(level, 0)

st.title("AI Readiness & Initiative Recommendation Platform")
st.caption("Upload or explore organizational data to understand AI readiness, spot opportunities, and recommend initiatives.")

with st.expander("📌 How to use this app"):
    st.write("""
    - Use the sidebar to filter by region, industry, size and AI stage.
    - Optionally upload your own company dataset (with similar columns) to analyze your organizations.
    - Scroll down to see high-opportunity companies and tailored AI initiative recommendations.
    """)

uploaded_file = st.sidebar.file_uploader("Upload your own company CSV (optional)", type=["csv"])

base_company_df = load_company_data()

if uploaded_file:
    df = pd.read_csv(uploaded_file)
else:
    df = base_company_df.copy()

df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")

required_cols = [
    "company_id",
    "company_name",
    "region",
    "industry",
    "company_size",
    "revenue_musd",
    "ai_adoption_stage",
    "primary_use_case",
    "ai_budget_musd",
    "leadership_support",
    "data_maturity",
    "automation_level",
    "has_data_team",
    "pain_point",
]

missing = [c for c in required_cols if c not in df.columns]
if missing:
    st.error(f"Missing required columns in dataset: {missing}")
    st.stop()

df["readiness_score"] = df.apply(compute_readiness_score, axis=1)
df["readiness_level"] = df["readiness_score"].apply(label_readiness)

initiatives_df = load_initiatives_data()
initiatives_df.columns = initiatives_df.columns.str.strip().str.lower().str.replace(" ", "_")

with st.sidebar:
    st.header("Filters")

    regions = st.multiselect(
        "Region",
        options=sorted(df["region"].unique()),
        default=sorted(df["region"].unique())
    )

    industries = st.multiselect(
        "Industry",
        options=sorted(df["industry"].unique()),
        default=sorted(df["industry"].unique())
    )

    stages = st.multiselect(
        "AI Adoption Stage",
        options=sorted(df["ai_adoption_stage"].unique()),
        default=sorted(df["ai_adoption_stage"].unique())
    )

    sizes = st.multiselect(
        "Company Size",
        options=sorted(df["company_size"].unique()),
        default=sorted(df["company_size"].unique())
    )

    min_revenue, max_revenue = st.slider(
        "Revenue range (in million USD)",
        float(df["revenue_musd"].min()),
        float(df["revenue_musd"].max()),
        (float(df["revenue_musd"].min()), float(df["revenue_musd"].max()))
    )

filtered_df = df.copy()

if regions:
    filtered_df = filtered_df[filtered_df["region"].isin(regions)]

if industries:
    filtered_df = filtered_df[filtered_df["industry"].isin(industries)]

if stages:
    filtered_df = filtered_df[filtered_df["ai_adoption_stage"].isin(stages)]

if sizes:
    filtered_df = filtered_df[filtered_df["company_size"].isin(sizes)]

filtered_df = filtered_df[
    (filtered_df["revenue_musd"] >= min_revenue) &
    (filtered_df["revenue_musd"] <= max_revenue)
]

if filtered_df.empty:
    st.warning("⚠ No companies match your filters — showing all data instead.")
    filtered_df = df.copy()

st.subheader("Portfolio Overview")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Companies in view", len(filtered_df))

with col2:
    avg_budget = filtered_df["ai_budget_musd"].mean() if not filtered_df.empty else 0
    st.metric("Avg AI budget (M USD)", f"{avg_budget:.2f}")

with col3:
    avg_readiness = filtered_df["readiness_score"].mean() if not filtered_df.empty else 0
    st.metric("Avg readiness score", f"{avg_readiness:.1f}")

with col4:
    if not filtered_df.empty:
        pct_data_team = 100 * (filtered_df["has_data_team"].astype(str).str.lower() == "yes").mean()
    else:
        pct_data_team = 0
    st.metric("% with data team", f"{pct_data_team:.0f}%")

st.markdown("---")

left_col, right_col = st.columns(2)

with left_col:
    st.subheader("AI Adoption by Stage")
    if not filtered_df.empty:
        stage_counts = (
            filtered_df.groupby("ai_adoption_stage")["company_id"]
            .count()
            .reset_index(name="count")
        )
        chart_stage = (
            alt.Chart(stage_counts)
            .mark_bar()
            .encode(
                x=alt.X("ai_adoption_stage:N", title="Stage"),
                y=alt.Y("count:Q", title="Number of companies"),
                tooltip=["ai_adoption_stage", "count"]
            )
        )
        st.altair_chart(chart_stage, use_container_width=True)
    else:
        st.info("No data available for current filters.")

with right_col:
    st.subheader("Average Readiness by Industry")
    if not filtered_df.empty:
        industry_readiness = (
            filtered_df.groupby("industry")["readiness_score"]
            .mean()
            .reset_index()
        )
        chart_industry = (
            alt.Chart(industry_readiness)
            .mark_bar()
            .encode(
                x=alt.X("industry:N", title="Industry", sort="-y"),
                y=alt.Y("readiness_score:Q", title="Avg readiness score"),
                tooltip=["industry", alt.Tooltip("readiness_score:Q", format=".1f")]
            )
        )
        st.altair_chart(chart_industry, use_container_width=True)
    else:
        st.info("No data available for current filters.")

st.markdown("---")
st.subheader("Company Level View")

st.write(
    "Sorted by readiness score to highlight companies that are more prepared for deeper AI adoption."
)

if not filtered_df.empty:
    display_cols = [
        "company_name",
        "country",
        "region",
        "industry",
        "company_size",
        "revenue_musd",
        "ai_adoption_stage",
        "primary_use_case",
        "ai_budget_musd",
        "leadership_support",
        "data_maturity",
        "automation_level",
        "has_data_team",
        "readiness_score",
        "readiness_level",
        "pain_point",
    ]
    st.dataframe(
        filtered_df[display_cols]
        .sort_values("readiness_score", ascending=False)
        .reset_index(drop=True)
    )
else:
    st.warning("No companies match the current filters.")

st.markdown("---")
st.subheader("High-Opportunity Companies (High intent, lower maturity)")

if not filtered_df.empty:
    opportunity_df = filtered_df[
        (filtered_df["leadership_support"] >= 4) &
        (
            (filtered_df["data_maturity"] <= 3) |
            (filtered_df["automation_level"] <= 3)
        )
    ].copy()

    if opportunity_df.empty:
        st.info("No high-opportunity companies found for the current filters.")
    else:
        st.write(
            "These companies show **strong leadership support for AI** "
            "but still have **gaps in data or automation maturity** — ideal starting points for AI projects or consulting."
        )
        opp_display_cols = [
            "company_name",
            "region",
            "industry",
            "company_size",
            "ai_adoption_stage",
            "leadership_support",
            "data_maturity",
            "automation_level",
            "ai_budget_musd",
            "readiness_score",
            "readiness_level",
            "pain_point",
        ]
        st.dataframe(
            opportunity_df[opp_display_cols]
            .sort_values("readiness_score", ascending=False)
            .reset_index(drop=True)
        )
else:
    st.info("Adjust filters to see potential high-opportunity companies.")

st.markdown("---")
st.subheader("AI Initiative Recommendations for a Selected Company")

if not filtered_df.empty:
    company_names = filtered_df["company_name"].unique().tolist()
    selected_company_name = st.selectbox("Choose a company", company_names)

    selected_row = filtered_df[filtered_df["company_name"] == selected_company_name].iloc[0]
    st.write(f"**Industry:** {selected_row['industry']}  |  **Region:** {selected_row['region']}")
    st.write(f"**AI Stage:** {selected_row['ai_adoption_stage']}  |  **Readiness Level:** {selected_row['readiness_level']}")
    st.write(f"**Primary Use Case:** {selected_row['primary_use_case']}")
    st.write(f"**Key Pain Point:** {selected_row['pain_point']}")

    company_readiness_level = selected_row["readiness_level"]
    company_industry = selected_row["industry"]
    company_use_case = str(selected_row["primary_use_case"]).lower()

    readiness_order_company = map_readiness_to_order(company_readiness_level)

    def is_initiative_suitable(initiative_row):
        industry_focus = initiative_row.get("industry_focus", "Any")
        pain_area = str(initiative_row.get("pain_area", "")).lower()
        min_level = initiative_row.get("min_readiness_level", "Low")
        readiness_order_required = map_readiness_to_order(min_level)

        industry_match = (industry_focus == "Any") or (industry_focus == company_industry)
        pain_match = (pain_area in company_use_case) or (company_use_case in pain_area)
        readiness_ok = readiness_order_company >= readiness_order_required

        return industry_match and readiness_ok and (pain_match or industry_focus == "Any")

    recommended = initiatives_df[initiatives_df.apply(is_initiative_suitable, axis=1)].copy()

    if recommended.empty:
        st.info("No tailored initiatives found based on current company profile. Consider general enablement or data foundation projects.")
    else:
        st.write("Recommended AI initiatives based on industry, pain area, and readiness level:")
        rec_display_cols = [
            "initiative_name",
            "industry_focus",
            "pain_area",
            "description",
            "complexity",
            "expected_impact",
            "min_readiness_level",
            "typical_owner",
        ]
        st.dataframe(recommended[rec_display_cols].reset_index(drop=True))
else:
    st.info("Select filters above to see companies and recommendations.")

st.markdown("---")
st.subheader("Insight Snapshot")

if not filtered_df.empty:
    top_industry = (
        filtered_df["industry"].value_counts().index[0]
        if not filtered_df["industry"].value_counts().empty
        else None
    )
    top_stage = (
        filtered_df["ai_adoption_stage"].value_counts().index[0]
        if not filtered_df["ai_adoption_stage"].value_counts().empty
        else None
    )
    avg_leadership = filtered_df["leadership_support"].mean()
    avg_data_maturity = filtered_df["data_maturity"].mean()
    avg_automation = filtered_df["automation_level"].mean()
    avg_budget_view = filtered_df["ai_budget_musd"].mean()
    high_readiness_share = (
        (filtered_df["readiness_level"] == "High").mean() * 100
    )

    st.markdown(
        f"""
**Key observations based on current view:**

- Most represented industry: **{top_industry}**  
- Most common AI adoption stage: **{top_stage}**  
- Avg leadership support for AI: **{avg_leadership:.1f} / 5**  
- Avg data maturity: **{avg_data_maturity:.1f} / 5**  
- Avg automation level: **{avg_automation:.1f} / 5**  
- Avg AI budget: **{avg_budget_view:.2f} M USD**  
- Share of companies with *High* readiness: **{high_readiness_share:.1f}%**  
"""
    )

    st.subheader("Suggested Strategic Focus")

    if high_readiness_share >= 40:
        st.write(
            "- Many organizations are already **highly ready**. Focus on **advanced AI use cases** and **ROI optimization**, rather than basic pilots."
        )
    elif high_readiness_share >= 15:
        st.write(
            "- There is a **mixed readiness profile**. Consider a **tiered strategy**: advanced offerings for mature firms, and **foundational AI & data programs** for others."
        )
    else:
        st.write(
            "- Most organizations are in **low or medium readiness**. Prioritize **awareness, data foundations, and small pilot projects** before large-scale AI deployments."
        )
else:
    st.info("Adjust filters or upload a dataset to see insights and strategic recommendations.")
