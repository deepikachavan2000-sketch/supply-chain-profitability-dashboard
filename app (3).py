
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Supply Chain Profitability Dashboard",
    page_icon="📊",
    layout="wide"
)

# Load dataset
@st.cache_data
def load_data():
    return pd.read_csv("Supply_Chain_Dashboard_Data.csv.gz", compression="gzip")

df = load_data()

# Dashboard title
st.title("📊 Supply Chain Profitability Dashboard")
st.subheader("Customer, Product & Profitability Performance Analysis")

st.markdown("---")

# Sidebar filters
st.sidebar.header("Dashboard Filters")

segments = st.sidebar.multiselect(
    "Customer Segment",
    df["Customer Segment"].unique(),
    default=list(df["Customer Segment"].unique())
)

categories = st.sidebar.multiselect(
    "Product Category",
    df["Category Name"].unique(),
    default=list(df["Category Name"].unique())
)

markets = st.sidebar.multiselect(
    "Market",
    df["Market"].unique(),
    default=list(df["Market"].unique())
)

regions = st.sidebar.multiselect(
    "Order Region",
    df["Order Region"].unique(),
    default=list(df["Order Region"].unique())
)

discount_range = st.sidebar.slider(
    "Discount Rate (%)",
    0.0,
    25.0,
    (0.0, 25.0)
)

# Apply filters
filtered_df = df[
    (df["Customer Segment"].isin(segments)) &
    (df["Category Name"].isin(categories)) &
    (df["Market"].isin(markets)) &
    (df["Order Region"].isin(regions)) &
    (df["Order Item Discount Rate"].between(
        discount_range[0] / 100,
        discount_range[1] / 100
    ))
].copy()

# Navigation
page = st.sidebar.radio(
    "Select Dashboard",
    [
        "Revenue & Profit Overview",
        "Customer Value Dashboard",
        "Product & Category Performance",
        "Discount Impact Analyzer"
    ]
)

if filtered_df.empty:
    st.warning("No records found for the selected filters.")

else:
    revenue = filtered_df["Sales"].sum()
    profit = filtered_df["Order Profit Per Order"].sum()
    margin = (profit / revenue * 100) if revenue else 0
    discounts = filtered_df["Order Item Discount"].sum()

    # Revenue and Profit Overview
    if page == "Revenue & Profit Overview":

        st.header("Revenue & Profit Overview")

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Total Revenue", f"${revenue:,.2f}")
        c2.metric("Total Profit", f"${profit:,.2f}")
        c3.metric("Profit Margin", f"{margin:.2f}%")
        c4.metric("Total Discounts", f"${discounts:,.2f}")

        chart_data = pd.DataFrame({
            "Metric": ["Revenue", "Profit"],
            "Amount": [revenue, profit]
        })

        fig = px.bar(
            chart_data,
            x="Metric",
            y="Amount",
            title="Revenue vs Profit",
            text_auto=".3s"
        )

        st.plotly_chart(fig, use_container_width=True)

        market_data = filtered_df.groupby("Market", as_index=False).agg(
            Total_Profit=("Order Profit Per Order", "sum")
        )

        fig = px.bar(
            market_data,
            x="Market",
            y="Total_Profit",
            title="Profit by Global Market"
        )

        st.plotly_chart(fig, use_container_width=True)

    # Customer Value Dashboard
    elif page == "Customer Value Dashboard":

        st.header("Customer Value Dashboard")

        customer_data = filtered_df.groupby(
            ["Customer Id", "Customer Segment"],
            as_index=False
        ).agg(
            Total_Revenue=("Sales", "sum"),
            Total_Profit=("Order Profit Per Order", "sum")
        )

        top_customers = customer_data.nlargest(
            10, "Total_Profit"
        )

        bottom_customers = customer_data.nsmallest(
            10, "Total_Profit"
        )

        fig = px.bar(
            top_customers,
            x="Customer Id",
            y="Total_Profit",
            color="Customer Segment",
            title="Top 10 Customers by Profit"
        )

        st.plotly_chart(fig, use_container_width=True)

        fig = px.bar(
            bottom_customers,
            x="Customer Id",
            y="Total_Profit",
            color="Customer Segment",
            title="Bottom 10 Customers by Profit"
        )

        st.plotly_chart(fig, use_container_width=True)

        segment_data = filtered_df.groupby(
            "Customer Segment",
            as_index=False
        )["Order Profit Per Order"].sum()

        fig = px.pie(
            segment_data,
            names="Customer Segment",
            values="Order Profit Per Order",
            title="Profit Contribution by Customer Segment"
        )

        st.plotly_chart(fig, use_container_width=True)

    # Product and Category Performance
    elif page == "Product & Category Performance":

        st.header("Product & Category Performance")

        category_data = filtered_df.groupby(
            "Category Name",
            as_index=False
        ).agg(
            Total_Revenue=("Sales", "sum"),
            Total_Profit=("Order Profit Per Order", "sum")
        )

        category_data["Profit_Margin"] = (
            category_data["Total_Profit"] /
            category_data["Total_Revenue"] * 100
        )

        fig = px.bar(
            category_data.nlargest(10, "Total_Profit"),
            x="Total_Profit",
            y="Category Name",
            orientation="h",
            title="Top 10 Categories by Profit"
        )

        st.plotly_chart(fig, use_container_width=True)

        fig = px.bar(
            category_data.sort_values("Profit_Margin"),
            x="Profit_Margin",
            y="Category Name",
            orientation="h",
            title="Category-wise Profit Margins"
        )

        st.plotly_chart(fig, use_container_width=True)

        product_data = filtered_df.groupby(
            "Product Name",
            as_index=False
        ).agg(
            Total_Revenue=("Sales", "sum"),
            Total_Profit=("Order Profit Per Order", "sum")
        )

        st.subheader("Product Performance Table")
        st.dataframe(
            product_data.sort_values(
                "Total_Profit", ascending=False
            ),
            use_container_width=True
        )

    # Discount Impact Analyzer
    elif page == "Discount Impact Analyzer":

        st.header("Discount Impact Analyzer")

        discount_data = filtered_df.copy()

        discount_data["Discount_Band"] = pd.cut(
            discount_data["Order Item Discount Rate"],
            bins=[-0.001, 0.05, 0.10, 0.15, 0.20, 0.25],
            labels=[
                "0-5%", "5-10%", "10-15%",
                "15-20%", "20-25%"
            ],
            include_lowest=True
        )

        discount_summary = discount_data.groupby(
            "Discount_Band",
            observed=False,
            as_index=False
        ).agg(
            Total_Revenue=("Sales", "sum"),
            Total_Profit=("Order Profit Per Order", "sum")
        )

        discount_summary["Profit_Margin"] = (
            discount_summary["Total_Profit"] /
            discount_summary["Total_Revenue"] * 100
        )

        fig = px.bar(
            discount_summary,
            x="Discount_Band",
            y="Profit_Margin",
            title="Discount Rate vs Profit Margin"
        )

        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Discount Analysis Results")
        st.dataframe(
            discount_summary,
            use_container_width=True
        )

# Footer
st.markdown("---")
st.caption(
    "Supply Chain Profitability Analysis | "
    "Unified Mentor | APL Logistics Case Study"
)
