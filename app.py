
import streamlit as st
import pandas as pd
import database as db
import plotly.express as px
from datetime import date, timedelta

st.set_page_config(
    page_title="StockSense AI",
    page_icon="📦",
    layout="wide"
)

st.title("📦 StockSense AI")
st.caption("Smart Inventory & Demand Prediction System")

st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Choose Section",
    ["Dashboard", "Inventory", "Sales", "Demand Prediction", "Reports"]
)

products = db.get_products()
sales = db.get_sales()

# DASHBOARD
if page == "Dashboard":

    st.header("📊 Business Dashboard")

    total_products = len(products)
    total_stock = sum(p[3] for p in products)
    low_stock = sum(1 for p in products if p[3] <= p[5])
    total_sales = sum(s[2] for s in sales)
    inventory_value = sum(p[3] * p[4] for p in products)

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Products", total_products)
    c2.metric("Units in Stock", total_stock)
    c3.metric("Low Stock Items", low_stock)
    c4.metric("Units Sold", total_sales)

    st.metric("Inventory Value", f"₹{inventory_value:,.2f}")

    if products:
        df = pd.DataFrame(
            products,
            columns=["ID", "Product", "Category", "Stock", "Price", "Minimum Stock"]
        )

        fig = px.bar(
            df, x="Product", y="Stock",
            color="Category",
            title="Current Inventory Levels"
        )

        st.plotly_chart(fig, use_container_width=True)

    st.subheader("⚠️ Low Stock Alerts")

    alerts = [p for p in products if p[3] <= p[5]]

    if alerts:
        for p in alerts:
            st.warning(f"{p[1]}: Only {p[3]} units remaining!")
    else:
        st.success("No low-stock products.")

# INVENTORY
elif page == "Inventory":

    st.header("📦 Inventory Management")

    with st.expander("➕ Add New Product", expanded=True):

        with st.form("add_product_form"):

            name = st.text_input("Product Name")

            category = st.selectbox(
                "Category",
                ["Food", "Beverages", "Electronics", "Clothing", "Other"]
            )

            quantity = st.number_input(
                "Initial Quantity", min_value=0, step=1
            )

            price = st.number_input(
                "Price (₹)", min_value=0.0, step=10.0
            )

            minimum = st.number_input(
                "Minimum Stock Alert", min_value=0, value=5, step=1
            )

            submitted = st.form_submit_button("Add Product")

            if submitted:

                if name.strip() and price > 0:

                    db.add_product(
                        name.strip(), category,
                        int(quantity), price, int(minimum)
                    )

                    st.success("Product added successfully!")
                    st.rerun()

                else:
                    st.error("Enter a product name and valid price.")

    st.subheader("All Products")

    if products:

        df = pd.DataFrame(
            products,
            columns=["ID", "Product", "Category", "Stock", "Price", "Minimum Stock"]
        )

        st.dataframe(df, use_container_width=True, hide_index=True)

        options = {
            f"{p[1]} (ID: {p[0]})": p[0] for p in products
        }

        selected = st.selectbox(
            "Select product to delete", list(options.keys())
        )

        if st.button("🗑️ Delete Selected Product"):

            db.delete_product(options[selected])
            st.success("Product deleted!")
            st.rerun()

    else:
        st.info("No products added yet.")

# SALES
elif page == "Sales":

    st.header("💰 Sales Management")

    if products:

        options = {
            f"{p[1]} — Available: {p[3]}": p[0]
            for p in products
        }

        with st.form("sales_form"):

            selected = st.selectbox(
                "Select Product", list(options.keys())
            )

            quantity_sold = st.number_input(
                "Quantity Sold", min_value=1, step=1
            )

            submitted = st.form_submit_button("Record Sale")

            if submitted:

                success = db.record_sale(
                    options[selected], int(quantity_sold)
                )

                if success:
                    st.success("Sale recorded and stock updated!")
                    st.rerun()

                else:
                    st.error("Not enough stock available.")

    else:
        st.info("Add products before recording sales.")

    st.subheader("Sales History")

    if sales:

        df = pd.DataFrame(
            sales,
            columns=["Sale ID", "Product", "Quantity Sold", "Date"]
        )

        st.dataframe(df, use_container_width=True, hide_index=True)

    else:
        st.info("No sales recorded yet.")

# DEMAND PREDICTION
elif page == "Demand Prediction":

    st.header("🤖 AI Demand Prediction & Reorder Suggestions")

    st.write(
        "StockSense analyses the last 7 days of recorded sales "
        "to estimate next week's demand and suggest replenishment."
    )

    st.info(
        "Forecast method: recent 7-day sales total. "
        "This assumes similar demand next week; it is not a trained ML model."
    )

    if products:

        today = date.today()
        seven_days_ago = today - timedelta(days=6)

        prediction_data = []

        for p in products:

            product_id, name, category, stock, price, minimum = p

            product_sales = [
                s for s in sales
                if s[1] == name
                and seven_days_ago <= pd.to_datetime(s[3]).date() <= today
            ]

            weekly_demand = sum(s[2] for s in product_sales)

            # Reorder enough to cover estimated demand
            # and retain the minimum stock buffer.
            reorder_quantity = max(
                0, weekly_demand + minimum - stock
            )

            if not product_sales:

                risk = "Insufficient Data"
                reason = (
                    "No sales recorded in the last 7 days. "
                    "More sales data is needed for a reliable forecast."
                )

            elif stock <= minimum:

                risk = "High"
                reason = "Stock is at or below the minimum stock limit."

            elif stock < weekly_demand:

                risk = "High"
                reason = "Current stock is below estimated weekly demand."

            elif reorder_quantity > 0:

                risk = "Medium"
                reason = "Replenishment is recommended to maintain safety stock."

            else:

                risk = "Low"
                reason = "Current stock covers estimated demand and minimum stock."

            prediction_data.append({
                "Product": name,
                "Current Stock": stock,
                "7-Day Sales": weekly_demand,
                "Estimated Next 7-Day Demand": weekly_demand,
                "Suggested Reorder": reorder_quantity,
                "Risk": risk,
                "Reason": reason
            })

        df = pd.DataFrame(prediction_data)

        high = sum(df["Risk"] == "High")
        medium = sum(df["Risk"] == "Medium")
        low = sum(df["Risk"] == "Low")

        c1, c2, c3 = st.columns(3)

        c1.metric("High Risk", high)
        c2.metric("Medium Risk", medium)
        c3.metric("Low Risk", low)

        st.subheader("📋 Product-wise Recommendations")

        for item in prediction_data:

            with st.container(border=True):

                st.subheader(item["Product"])

                a, b, c = st.columns(3)

                a.metric("Current Stock", item["Current Stock"])
                b.metric("Estimated Demand", item["Estimated Next 7-Day Demand"])
                c.metric("Suggested Reorder", item["Suggested Reorder"])

                if item["Risk"] == "High":
                    st.error("🔴 HIGH RISK")

                elif item["Risk"] == "Medium":
                    st.warning("🟠 MEDIUM RISK")

                elif item["Risk"] == "Low":
                    st.success("🟢 LOW RISK")

                else:
                    st.info("ℹ️ INSUFFICIENT SALES DATA")

                st.write("**Reason:**", item["Reason"])

        st.subheader("📈 Demand Comparison")

        chart_df = df[
            ["Product", "Current Stock", "Estimated Next 7-Day Demand"]
        ].melt(
            id_vars="Product",
            var_name="Metric",
            value_name="Quantity"
        )

        fig = px.bar(
            chart_df,
            x="Product",
            y="Quantity",
            color="Metric",
            barmode="group",
            title="Current Stock vs Estimated Demand"
        )

        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Download Recommendations")

        csv = df.to_csv(index=False).encode("utf-8")

        st.download_button(
            "⬇️ Download Prediction Report",
            csv,
            "stocksense_predictions.csv",
            "text/csv"
        )

    else:
        st.info("Add products to generate predictions.")

# REPORTS
elif page == "Reports":

    st.header("📈 Business Reports")

    if products:

        df = pd.DataFrame(
            products,
            columns=["ID", "Product", "Category", "Stock", "Price", "Minimum Stock"]
        )

        st.subheader("Inventory Report")
        st.dataframe(df, use_container_width=True, hide_index=True)

        csv = df.to_csv(index=False).encode("utf-8")

        st.download_button(
            "⬇️ Download Inventory CSV",
            csv,
            "inventory_report.csv",
            "text/csv"
        )

    else:
        st.info("No inventory data available.")

    if sales:

        sdf = pd.DataFrame(
            sales,
            columns=["Sale ID", "Product", "Quantity Sold", "Date"]
        )

        st.subheader("Sales Report")
        st.dataframe(sdf, use_container_width=True, hide_index=True)

        csv_sales = sdf.to_csv(index=False).encode("utf-8")

        st.download_button(
            "⬇️ Download Sales CSV",
            csv_sales,
            "sales_report.csv",
            "text/csv"
        )

    else:
        st.info("No sales data available.")

st.divider()
st.caption("StockSense AI | Smart Retail Inventory Management")
