import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title="Malaysia Birth Statistics Explorer", page_icon="📊", layout="wide")
DATA_FILE = Path(__file__).parent / "birth_district_sex.csv"

@st.cache_data
def load_data():
    data = pd.read_csv(DATA_FILE)
    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    data["year"] = data["date"].dt.year
    data["sex"] = data["sex"].astype(str).str.lower()
    return data

st.title("Malaysia Birth Statistics Explorer")
st.caption("District-level birth counts and rates by sex, 2020–2025")
try:
    df = load_data()
except Exception as exc:
    st.error(f"Could not load the dataset: {exc}")
    st.stop()

with st.sidebar:
    st.header("Filters")
    all_years = sorted(df["year"].dropna().unique().tolist())
    years = st.multiselect("Year", all_years, default=all_years)
    all_states = sorted(df["state"].dropna().unique().tolist())
    states = st.multiselect("State", all_states, default=all_states)

data = df[df["year"].isin(years) & df["state"].isin(states)].copy()
if data.empty:
    st.warning("No records match these filters. Select at least one year and state.")
    st.stop()

# 'both' is already the combined total. Do not add it to male and female.
total = data[data["sex"] == "both"].copy()
by_sex = data[data["sex"].isin(["male", "female"])].copy()
latest_year = int(max(years))
latest = total[total["year"] == latest_year]
birth_total = latest["abs"].sum()
mean_rate = latest["rate"].mean()
districts = latest["district"].nunique()

a, b, c = st.columns(3)
a.metric(f"Total births in {latest_year}", f"{birth_total:,.0f}")
b.metric(f"Mean district birth rate in {latest_year}", f"{mean_rate:.2f}")
c.metric(f"Districts represented", f"{districts:,}")
st.info("Data note: 'both' is the combined total. Male/female comparisons use only the male and female rows.")

tab1, tab2, tab3 = st.tabs(["Objective 1 · Trends", "Objective 2 · Sex comparison", "Objective 3 · Geography"])

with tab1:
    st.subheader("Objective 1: Examine changes in births over time")
    st.write("Explore annual birth totals, state-level changes and birth-rate patterns.")
    annual = total.groupby("year", as_index=False)["abs"].sum()
    fig = px.line(annual, x="year", y="abs", markers=True, title="1. Total births by year",
                  labels={"year":"Year", "abs":"Number of births"})
    st.plotly_chart(fig, use_container_width=True)

    state_year = total.groupby(["year","state"], as_index=False)["abs"].sum()
    fig = px.line(state_year, x="year", y="abs", color="state", title="2. Annual births by state",
                  labels={"year":"Year", "abs":"Number of births", "state":"State"})
    st.plotly_chart(fig, use_container_width=True)

    annual_rate = total.groupby("year", as_index=False)["rate"].mean()
    fig = px.line(annual_rate, x="year", y="rate", markers=True, title="3. Mean district birth rate by year",
                  labels={"year":"Year", "rate":"Mean district birth rate"})
    st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.subheader("Objective 2: Compare male and female birth statistics")
    st.write("These charts exclude the combined 'both' category.")
    sex_year = by_sex.groupby(["year","sex"], as_index=False)["abs"].sum()
    fig = px.bar(sex_year, x="year", y="abs", color="sex", barmode="group",
                 title="4. Male and female births by year",
                 labels={"year":"Year", "abs":"Number of births", "sex":"Sex"})
    st.plotly_chart(fig, use_container_width=True)

    sex_rate = by_sex.groupby(["year","sex"], as_index=False)["rate"].mean()
    fig = px.line(sex_rate, x="year", y="rate", color="sex", markers=True,
                  title="5. Mean district birth rate by sex and year",
                  labels={"year":"Year", "rate":"Mean district birth rate", "sex":"Sex"})
    st.plotly_chart(fig, use_container_width=True)

    paired = by_sex[by_sex["year"] == latest_year].pivot_table(
        index=["state","district"], columns="sex", values="abs", aggfunc="sum").reset_index()
    if {"male","female"}.issubset(paired.columns):
        fig = px.scatter(paired, x="female", y="male", color="state", hover_name="district",
                         title=f"6. Male vs female births by district ({latest_year})",
                         labels={"female":"Female births", "male":"Male births", "state":"State"})
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("Paired male/female values are unavailable for the selected filters.")

with tab3:
    st.subheader("Objective 3: Explore district and state differences")
    st.write("Rankings use the latest year selected and the combined 'both' records.")
    latest = total[total["year"] == latest_year]
    top = latest.groupby("district", as_index=False)["abs"].sum().nlargest(10, "abs")
    fig = px.bar(top.sort_values("abs"), x="abs", y="district", orientation="h",
                 title=f"7. Ten districts with the highest birth counts ({latest_year})",
                 labels={"abs":"Number of births", "district":"District"})
    st.plotly_chart(fig, use_container_width=True)

    state_totals = latest.groupby("state", as_index=False)["abs"].sum().sort_values("abs", ascending=False)
    fig = px.bar(state_totals, x="state", y="abs", title=f"8. Birth counts by state ({latest_year})",
                 labels={"state":"State", "abs":"Number of births"})
    st.plotly_chart(fig, use_container_width=True)

    top_names = total.groupby("district")["abs"].sum().nlargest(15).index
    heat = total[total["district"].isin(top_names)].pivot_table(
        index="district", columns="year", values="abs", aggfunc="sum", fill_value=0)
    fig = px.imshow(heat, aspect="auto", color_continuous_scale="Blues",
                    title="9. Birth-count heatmap for the 15 highest-count districts",
                    labels={"x":"Year", "y":"District", "color":"Births"})
    st.plotly_chart(fig, use_container_width=True)

with st.expander("Dataset preview"):
    st.write(f"Rows displayed after filters: {len(data):,}")
    st.dataframe(data.head(30), use_container_width=True)
    st.write("Missing values:", int(df.isna().sum().sum()))
