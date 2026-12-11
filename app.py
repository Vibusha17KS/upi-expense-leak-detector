import streamlit as st
import pandas as pd
import plotly.express as px
import random
from datetime import datetime, timedelta

# ---------------------------------------------------------
# PAGE CONFIG
# ---------------------------------------------------------
st.set_page_config(
    page_title="UPI Cashflow & Expense Leak Analyzer",
    page_icon="💸",
    layout="wide"
)

# ---------------------------------------------------------
# HELPER FUNCTIONS (Steps 1, 2 & 3 Combined)
# ---------------------------------------------------------
@st.cache_data
def generate_demo_data():
    random.seed(42)
    merchants = [
        ("UPI/DR/{ref}/SWIGGY/UTIB", 150, 650, "Debit"),
        ("UPI/DR/{ref}/ZOMATO/HDFC", 180, 750, "Debit"),
        ("UPI/DR/{ref}/CHAI POINT/ICIC", 60, 180, "Debit"),
        ("UPI/DR/{ref}/ZEPTO/SBIN", 120, 550, "Debit"),
        ("UPI/DR/{ref}/UBER INDIA/UTIB", 140, 480, "Debit"),
        ("UPI/DR/{ref}/AMAZON PAY/HDFC", 400, 3500, "Debit"),
        ("UPI/DR/{ref}/BESCOM BILL/SBIN", 1200, 2600, "Debit"),
        ("UPI/DR/{ref}/JIO PREPAID/ICIC", 299, 719, "Debit"),
        ("UPI/DR/{ref}/LOCAL KIRANA/UTIB", 80, 450, "Debit"),
    ]
    subscriptions = [
        ("ACH/DR/NETFLIX INDIA/SUB", 649, "Debit"),
        ("ACH/DR/SPOTIFY INDIA/SUB", 119, "Debit"),
        ("ACH/DR/GOOGLE ONE/SUB", 130, "Debit"),
        ("ACH/DR/CULT FIT PASS/SUB", 1499, "Debit"),
    ]

    rows = []
    start_date = datetime(2026, 6, 1)
    for day_offset in range(180):
        current_date = start_date + timedelta(days=day_offset)
        date_str = current_date.strftime("%Y-%m-%d")

        if current_date.day == 1:
            rows.append([date_str, "NEFT/CR/ACME TECH PVT LTD/SALARY", 55000, "Credit"])
        if current_date.day == 5:
            rows.append([date_str, "UPI/DR/991023/LANDLORD RENT/HDFC", 16000, "Debit"])
        if current_date.day == 10:
            for sub_desc, sub_amt, sub_type in subscriptions:
                rows.append([date_str, sub_desc, sub_amt, sub_type])

        is_weekend = current_date.weekday() >= 5
        num_txns = random.randint(2, 5) if is_weekend else random.randint(1, 3)
        for _ in range(num_txns):
            pattern, low, high, txn_type = random.choice(merchants)
            desc = pattern.format(ref=random.randint(100000, 999999))
            rows.append([date_str, desc, random.randint(low, high), txn_type])

    return pd.DataFrame(rows, columns=["Date", "Description", "Amount", "Type"])


def extract_merchant(description):
    parts = str(description).split("/")
    if len(parts) >= 4:
        return parts[3].title()
    elif len(parts) >= 3:
        return parts[2].title()
    return str(description).title()


def categorize_transaction(row):
    desc = str(row["Description"]).upper()
    if row["Type"] == "Credit":
        return "Income"
    elif any(w in desc for w in ["SWIGGY", "ZOMATO", "CHAI POINT", "CAFE", "RESTAURANT"]):
        return "Food & Dining"
    elif any(w in desc for w in ["ZEPTO", "BLINKIT", "INSTAMART", "KIRANA"]):
        return "Groceries"
    elif any(w in desc for w in ["NETFLIX", "SPOTIFY", "GOOGLE ONE", "CULT FIT", "PRIME"]):
        return "Subscriptions"
    elif "RENT" in desc:
        return "Housing & Rent"
    elif any(w in desc for w in ["BESCOM", "JIO", "AIRTEL", "ELECTRICITY"]):
        return "Bills & Utilities"
    elif any(w in desc for w in ["UBER", "OLA", "RAPIDO", "METRO"]):
        return "Transport"
    elif any(w in desc for w in ["AMAZON", "FLIPKART", "MYNTRA"]):
        return "Shopping"
    return "Other"


def process_dataframe(raw_df):
    df = raw_df.copy()
    df["Date"] = pd.to_datetime(df["Date"])
    df["Month"] = df["Date"].dt.to_period("M").astype(str)
    df["IsWeekend"] = df["Date"].dt.weekday >= 5
    df["Merchant"] = df["Description"].apply(extract_merchant)
    df["Category"] = df.apply(categorize_transaction, axis=1)
    return df


# ---------------------------------------------------------
# SIDEBAR: DATA SOURCE & CONTROLS
# ---------------------------------------------------------
st.sidebar.header("📂 Data Input")
data_mode = st.sidebar.radio(
    "Choose Statement Source:",
    ["Load 6-Month Demo Statement", "Upload Bank CSV"]
)

if data_mode == "Upload Bank CSV":
    uploaded_file = st.sidebar.file_uploader(
        "Upload CSV (Columns: Date, Description, Amount, Type)",
        type=["csv"]
    )
    if uploaded_file is not None:
        raw_df = pd.read_csv(uploaded_file)
    else:
        st.info("👈 Upload a bank statement CSV in the sidebar, or switch to **Load 6-Month Demo Statement**.")
        st.stop()
else:
    raw_df = generate_demo_data()

df = process_dataframe(raw_df)
debits = df[df["Type"] == "Debit"].copy()
credits = df[df["Type"] == "Credit"].copy()
num_months = max(1, df["Month"].nunique())

# ---------------------------------------------------------
# HEADER & TOP KPIs
# ---------------------------------------------------------
st.title("💸 UPI Cashflow & Expense Leak Analyzer")
st.caption("Automated transaction parser, spending anomaly detector, and SIP recovery simulator.")

total_income = credits["Amount"].sum()
total_spend = debits["Amount"].sum()
net_savings = total_income - total_spend
savings_rate = (net_savings / total_income * 100) if total_income > 0 else 0

col1, col2, col3, col4 = st.columns(4)
col1.metric("Avg Monthly Income", f"₹{total_income / num_months:,.0f}")
col2.metric("Avg Monthly Spend", f"₹{total_spend / num_months:,.0f}")
col3.metric("Avg Monthly Surplus", f"₹{net_savings / num_months:,.0f}")
col4.metric("Savings Rate", f"{savings_rate:.1f}%")

st.divider()

# ---------------------------------------------------------
# TABS FOR ORGANIZED ANALYSIS
# ---------------------------------------------------------
tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Spending Overview",
    "🚨 Leak & Anomaly Detector",
    "📈 Wealth Recovery Simulator",
    "🧾 Cleaned Data"
])

# --- TAB 1: OVERVIEW ---
with tab1:
    c1, c2 = st.columns(2)

    with c1:
        st.subheader("Spending by Category")
        cat_df = debits.groupby("Category", as_index=False)["Amount"].sum().sort_values("Amount", ascending=False)
        fig_pie = px.pie(cat_df, names="Category", values="Amount", hole=0.45)
        st.plotly_chart(fig_pie, use_container_width=True)

    with c2:
        st.subheader("Monthly Income vs. Expenses")
        monthly_df = df.groupby(["Month", "Type"], as_index=False)["Amount"].sum()
        fig_bar = px.bar(monthly_df, x="Month", y="Amount", color="Type", barmode="group")
        st.plotly_chart(fig_bar, use_container_width=True)

# --- TAB 2: LEAK DETECTOR ---
with tab2:
    st.subheader("1️⃣ Recurring Subscription Bleed (3+ Months)")
    recurring = (
        debits[debits["Category"] != "Housing & Rent"]
        .groupby(["Merchant", "Amount"], as_index=False)
        .agg(Months_Charged=("Month", "nunique"), Total_Spent=("Amount", "sum"))
    )
    sub_leaks = recurring[recurring["Months_Charged"] >= 3].sort_values("Total_Spent", ascending=False)
    monthly_sub_bleed = sub_leaks["Amount"].sum()

    if not sub_leaks.empty:
        st.warning(f"Detected **{len(sub_leaks)} recurring charges** costing **₹{monthly_sub_bleed:,.0f}/month** (₹{monthly_sub_bleed * 12:,.0f}/year).")
        st.dataframe(sub_leaks, use_container_width=True, hide_index=True)
    else:
        st.success("No recurring subscription leaks detected!")

    st.divider()

    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("2️⃣ Micro-Spending Traps (< ₹300)")
        micro_txns = debits[debits["Amount"] < 300]
        avg_monthly_micro = micro_txns["Amount"].sum() / num_months
        st.info(f"**{len(micro_txns)} small transactions** averaging **₹{avg_monthly_micro:,.0f}/month**.")
        micro_summary = (
            micro_txns.groupby("Merchant", as_index=False)
            .agg(Orders=("Amount", "count"), Total_Spent=("Amount", "sum"))
            .sort_values("Total_Spent", ascending=False)
        )
        st.dataframe(micro_summary, use_container_width=True, hide_index=True)

    with col_right:
        st.subheader("3️⃣ Weekend Spending Surge")
        discretionary = debits[~debits["Category"].isin(["Housing & Rent", "Subscriptions"])]
        daily_spend = discretionary.groupby(["Date", "IsWeekend"], as_index=False)["Amount"].sum()
        wknd_comp = daily_spend.groupby("IsWeekend")["Amount"].mean()

        weekday_avg = wknd_comp.get(False, 0)
        weekend_avg = wknd_comp.get(True, 0)
        spike_pct = ((weekend_avg - weekday_avg) / weekday_avg * 100) if weekday_avg > 0 else 0

        st.metric("Avg Weekend Daily Spend", f"₹{weekend_avg:,.0f}/day", f"+{spike_pct:.1f}% vs Weekdays")
        wknd_chart_df = pd.DataFrame({
            "Day Type": ["Weekday (Mon–Fri)", "Weekend (Sat–Sun)"],
            "Avg Daily Spend (₹)": [weekday_avg, weekend_avg]
        })
        fig_wknd = px.bar(wknd_chart_df, x="Day Type", y="Avg Daily Spend (₹)", color="Day Type")
        st.plotly_chart(fig_wknd, use_container_width=True)

# --- TAB 3: WHAT-IF SIMULATOR ---
with tab3:
    st.subheader("Redirect Identified Leaks into an SIP")
    st.write("Adjust the sliders below to see how cutting recurring subscriptions and impulse micro-orders compounds over time.")

    s1, s2, s3 = st.columns(3)
    cut_sub_pct = s1.slider("Cut Subscriptions (%)", 0, 100, 50, step=10)
    cut_micro_pct = s2.slider("Cut Micro-Orders (%)", 0, 100, 40, step=10)
    years = s3.slider("Investment Horizon (Years)", 1, 10, 3)

    monthly_recovered = (monthly_sub_bleed * cut_sub_pct / 100) + (avg_monthly_micro * cut_micro_pct / 100)
    annual_rate = 0.12
    r = annual_rate / 12

    timeline = []
    for yr in range(1, years + 1):
        m = yr * 12
        invested = monthly_recovered * m
        corpus = monthly_recovered * (((1 + r) ** m - 1) / r) * (1 + r) if monthly_recovered > 0 else 0
        timeline.append({"Year": f"Year {yr}", "Principal Invested": round(invested), "Projected SIP Value (12% p.a.)": round(corpus)})

    sim_df = pd.DataFrame(timeline)
    final_corpus = sim_df["Projected SIP Value (12% p.a.)"].iloc[-1]

    k1, k2 = st.columns(2)
    k1.metric("Monthly Cashflow Recovered", f"₹{monthly_recovered:,.0f}/month")
    k2.metric(f"Projected {years}-Year Corpus (@12% p.a.)", f"₹{final_corpus:,.0f}")

    fig_sim = px.line(
        sim_df,
        x="Year",
        y=["Principal Invested", "Projected SIP Value (12% p.a.)"],
        markers=True
    )
    st.plotly_chart(fig_sim, use_container_width=True)

# --- TAB 4: CLEANED DATA ---
with tab4:
    st.subheader("Parsed & Categorized Transactions")
    st.dataframe(df[["Date", "Merchant", "Category", "Amount", "Type", "Description"]], use_container_width=True, hide_index=True)
    csv_export = df.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Download Cleaned CSV", csv_export, "cleaned_upi_statement.csv", "text/csv")
