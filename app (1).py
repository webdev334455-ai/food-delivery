import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import streamlit as st

st.set_page_config(page_title="Food Delivery Dashboard", page_icon="🛵", layout="wide")

DEFAULT_CSV = "bAmxpv (1).csv"  # same file as the notebook; used if present next to app.py
REQUIRED = ["Order_ID", "City", "Time_Slot", "Delivery_Min", "Order_Amount", "Status"]


@st.cache_data
def load_and_clean(raw: pd.DataFrame, max_min: int, max_amount: int):
    """Same cleaning steps as the notebook. Returns (clean_df, report)."""
    df = raw.copy()
    report = {"Original rows": len(df)}
    report["Missing Delivery_Min"] = int(df["Delivery_Min"].isnull().sum())
    report["Missing Order_Amount"] = int(df["Order_Amount"].isnull().sum())

    df["Delivery_Min"] = df["Delivery_Min"].fillna(df["Delivery_Min"].mean())
    df = df.dropna(subset=["Order_Amount"])

    report["Duplicate rows removed"] = int(df.duplicated().sum())
    df = df.drop_duplicates()

    for col in ["City", "Time_Slot", "Status"]:
        df[col] = df[col].astype(str).str.strip().str.title()

    clean = df[(df["Delivery_Min"] <= max_min) & (df["Order_Amount"] <= max_amount)].copy()
    report["Outliers removed"] = len(df) - len(clean)
    report["Clean rows"] = len(clean)
    return clean, report


# ---------------- Sidebar: data ----------------
st.sidebar.header("📂 Data")
uploaded = st.sidebar.file_uploader("Upload CSV", type="csv")

if uploaded is not None:
    raw = pd.read_csv(uploaded)
elif os.path.exists(DEFAULT_CSV):
    raw = pd.read_csv(DEFAULT_CSV)
else:
    st.title("🛵 Food Delivery Dashboard")
    st.info("Sidebar se apni CSV file upload karein (columns: " + ", ".join(REQUIRED) + ").")
    st.stop()

missing = [c for c in REQUIRED if c not in raw.columns]
if missing:
    st.error(f"CSV mein ye columns nahi hain: {missing}")
    st.stop()

st.sidebar.header("🧹 Outlier limits")
max_min = st.sidebar.slider("Max Delivery_Min", 30, 300, 120, step=5)
max_amount = st.sidebar.slider("Max Order_Amount (PKR)", 2000, 40000, 10000, step=500)

clean_df, report = load_and_clean(raw, max_min, max_amount)

st.sidebar.header("🔎 Filters")
cities = st.sidebar.multiselect("City", sorted(clean_df["City"].unique()), default=sorted(clean_df["City"].unique()))
slots = st.sidebar.multiselect("Time Slot", sorted(clean_df["Time_Slot"].unique()), default=sorted(clean_df["Time_Slot"].unique()))
statuses = st.sidebar.multiselect("Status", sorted(clean_df["Status"].unique()), default=sorted(clean_df["Status"].unique()))
slow_limit = st.sidebar.number_input("Slow delivery threshold (min)", 10, 200, 50)
fast_limit = st.sidebar.number_input("Fast delivery threshold (min)", 10, 200, 35)
budget_limit = st.sidebar.number_input("Budget order below (PKR)", 500, 10000, 1600, step=100)
target_line = st.sidebar.number_input("Target delivery time line (min)", 10, 200, 45)

f = clean_df[
    clean_df["City"].isin(cities) & clean_df["Time_Slot"].isin(slots) & clean_df["Status"].isin(statuses)
]

# ---------------- Main ----------------
st.title("🛵 Food Delivery Dashboard")
st.caption("Class project – delivery time, order amount, city & time slot analysis")

if f.empty:
    st.warning("Filters ke hisab se koi data nahi mila.")
    st.stop()

slow_delivered = f[(f["Delivery_Min"] > slow_limit) & (f["Status"] == "Delivered")]
fast_budget = f[(f["Delivery_Min"] <= fast_limit) & (f["Order_Amount"] < budget_limit)]

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Orders", len(f))
c2.metric("Avg delivery (min)", f"{f['Delivery_Min'].mean():.1f}")
c3.metric("Avg order (PKR)", f"{f['Order_Amount'].mean():,.0f}")
c4.metric(f"Slow delivered (>{slow_limit} min)", len(slow_delivered))
c5.metric("Fast & budget", len(fast_budget))

tab_charts, tab_summary, tab_data, tab_clean = st.tabs(["📊 Charts", "📋 Summary", "🗂️ Data", "🧹 Cleaning report"])

with tab_charts:
    col_a, col_b = st.columns(2)

    with col_a:
        fig, ax = plt.subplots(figsize=(8, 4))
        sns.countplot(data=f, x="Time_Slot", hue="Status", palette="Set2", ax=ax)
        ax.set_title("Order Status per Time Slot")
        ax.set_xlabel("Time Slot")
        ax.set_ylabel("Order Count")
        st.pyplot(fig)

    with col_b:
        fig, ax = plt.subplots(figsize=(8, 4))
        sns.barplot(data=f, x="City", y="Delivery_Min", hue="Time_Slot", palette="Set2", errorbar=None, ax=ax)
        ax.axhline(y=target_line, linestyle="--", color="red", label=f"Target ({target_line} min)")
        ax.set_title("Average Delivery Time by City (by Time Slot)", fontfamily="serif")
        ax.set_xlabel("City")
        ax.set_ylabel("Average Delivery Time (min)")
        ax.legend(title="Time Slot")
        st.pyplot(fig)

    fig, ax = plt.subplots(figsize=(10, 4.5))
    sns.scatterplot(data=f, x="Order_Amount", y="Delivery_Min", hue="City", palette="Set1_r", s=70, alpha=0.8, ax=ax)
    ax.set_title("Order Amount vs Delivery Time (by City)")
    ax.grid(True, alpha=0.3)
    ax.set_xlabel("Order Amount (PKR)", fontsize=11, color="darkgreen")
    ax.set_ylabel("Delivery Time (Minutes)", fontsize=11, color="darkred")
    st.pyplot(fig)

with tab_summary:
    st.subheader("Average by City & Time Slot")
    summary = f.groupby(["City", "Time_Slot"])[["Delivery_Min", "Order_Amount"]].mean().round(1)
    st.dataframe(summary, use_container_width=True)

    left, right = st.columns(2)
    with left:
        st.subheader(f"Slow delivered orders (>{slow_limit} min)")
        st.dataframe(slow_delivered, use_container_width=True, hide_index=True)
    with right:
        st.subheader(f"Fast & budget orders (≤{fast_limit} min, <{budget_limit} PKR)")
        st.dataframe(fast_budget, use_container_width=True, hide_index=True)

with tab_data:
    st.dataframe(f, use_container_width=True, hide_index=True)
    st.download_button("⬇️ Download filtered CSV", f.to_csv(index=False).encode("utf-8"),
                       file_name="filtered_orders.csv", mime="text/csv")

with tab_clean:
    st.table(pd.Series(report, name="Count").to_frame())
    st.write("Describe (clean data):")
    st.dataframe(clean_df[["Delivery_Min", "Order_Amount"]].describe().round(2), use_container_width=True)
