
import math
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from database import (
    add_product,
    get_products,
    delete_product,
    record_sale,
    get_sales,
    get_product_sales,
    get_total_sales_quantity
)


# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="StockSense AI",
    page_icon="📦",
    layout="wide"
)


# ---------------- HELPER FUNCTIONS ----------------

def money(value):
    return f"₹{value:,.2f}"


def load_products():
    return get_products()


def product_dataframe(products):
    return pd.DataFrame(
        products,
        columns=[
            "ID",
            "Product",
            "Category",
            "Quantity",
            "Price",
            "Minimum Stock"
        ]
    )


def get_forecast(product):
    product_id, name, category, quantity, price, min_stock = product

    sales = get_product_sales(product_id)

    total_demand = sum(row[1] for row in sales)

    # Require at least one recorded sale for a basic estimate.
    if not sales or total_demand == 0:
        return {
            "product": name,
            "stock": quantity,
            "demand": None,
            "reorder": 0,
            "risk": "INSUFFICIENT DATA",
            "reason": "No recent sales data is available."
        }

    # Baseline: recent 7-day sales are used as the next 7-day estimate.
    estimated_demand = total_demand

    # Maintain a basic safety-stock buffer.
    safety_stock = max(
        min_stock,
        math.ceil(estimated_demand * 0.20)
    )

    suggested_reorder = max(
        0,
        estimated_demand + safety_stock - quantity
    )

    if quantity < estimated_demand:
        risk = "HIGH"
        reason = "Current stock may not cover estimated demand."
    elif quantity < estimated_demand + safety_stock:
        risk = "MEDIUM"
        reason = "Stock covers estimated demand but has a low buffer."
    else:
        risk = "LOW"
        reason = "Current stock is sufficient for estimated demand."

    return {
        "product": name,
        "stock": quantity,
        "demand": estimated_demand,
        "reorder": suggested_reorder,
        "risk": risk,
        "reason": reason
    }


def show_empty_message(message):
    st.info(message)


# ---------------- SIDEBAR ----------------

st.sidebar.title("📦 StockSense AI")
st.sidebar.caption("Smart Inventory & Demand Prediction")

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Inventory",
        "Sales",
        "Demand Prediction",
        "Reports"
    ]
)

st.sidebar.divider()
st.sidebar.caption("Inventory management system")


# ---------------- LOAD DATA ----------------

try:
    products = load_products()
    sales = get_sales()
except Exception as error:
    st.error("Unable to load database information.")
    st.exception(error)
    st.stop()


# ---------------- DASHBOARD ----------------

if page == "Dashboard":

    st.title("📊 Dashboard")
    st.write("Overview of your inventory and sales performance.")

    total_products = len(products)

    total_units = sum(
        product[3] for product in products
    )

    inventory_value = sum(
        product[3] * product[4] for product in products
    )

    low_stock_products = [
        product for product in products
        if product[3] <= product[5]
    ]

    total_sales = get_total_sales_quantity()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Products", total_products)
    col2.metric("Total Stock Units", total_units)
    col3.metric("Low Stock Products", len(low_stock_products))
    col4.metric("Units Sold", total_sales)

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Inventory Value")
        st.metric("Total Inventory Value", money(inventory_value))

    with col2:
        st.subheader("Inventory Status")
        if total_products:
            st.metric(
                "Products Requiring Restock",
                len(low_stock_products)
            )
        else:
            st.metric("Products Requiring Restock", 0)

    st.divider()

    st.subheader("Stock by Product")

    if products:
        chart_df = product_dataframe(products)

        fig = px.bar(
            chart_df,
            x="Product",
            y="Quantity",
            color="Category",
            title="Current Product Stock",
            text="Quantity"
        )

        st.plotly_chart(fig, use_container_width=True)
    else:
        show_empty_message("Add products to see your inventory dashboard.")

    st.subheader("Low Stock Alerts")

    if low_stock_products:
        alert_df = pd.DataFrame(
            [
                {
                    "Product": p[1],
                    "Current Stock": p[3],
                    "Minimum Stock": p[5]
                }
                for p in low_stock_products
            ]
        )

        st.dataframe(
            alert_df,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.success("No products are currently below their minimum stock level.")


# ---------------- INVENTORY ----------------

elif page == "Inventory":

    st.title("📦 Inventory Management")
    st.write("Add, view and manage your products.")

    st.subheader("Add New Product")

    with st.form("add_product_form", clear_on_submit=True):

        col1, col2 = st.columns(2)

        with col1:
            name = st.text_input("Product Name")
            category = st.text_input("Category")

        with col2:
            quantity = st.number_input(
                "Initial Quantity",
                min_value=0,
                step=1
            )

            price = st.number_input(
                "Price (₹)",
                min_value=0.0,
                step=1.0
            )

            min_stock = st.number_input(
                "Minimum Stock Level",
                min_value=0,
                step=1
            )

        submitted = st.form_submit_button(
            "Add Product",
            use_container_width=True
        )

        if submitted:
            try:
                if not name.strip():
                    st.error("Please enter a product name.")
                else:
                    add_product(
                        name,
                        category,
                        int(quantity),
                        float(price),
                        int(min_stock)
                    )

                    st.success("Product added successfully.")
                    st.rerun()

            except Exception as error:
                st.error(f"Unable to add product: {error}")

    st.divider()

    st.subheader("Current Inventory")

    if products:
        inventory_df = product_dataframe(products)

        st.dataframe(
            inventory_df,
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Delete Product")

        product_options = {
            f"{p[1]} (ID: {p[0]})": p[0]
            for p in products
        }

        selected_product = st.selectbox(
            "Select a product",
            list(product_options.keys())
        )

        confirm_delete = st.checkbox(
            "I understand that deleting this product also deletes its sales history."
        )

        if st.button("Delete Selected Product", type="secondary"):
            if not confirm_delete:
                st.warning("Please confirm before deleting.")
            else:
                try:
                    deleted = delete_product(
                        product_options[selected_product]
                    )

                    if deleted:
                        st.success("Product deleted successfully.")
                    else:
                        st.warning("Product was not found.")

                    st.rerun()

                except Exception as error:
                    st.error(f"Unable to delete product: {error}")

    else:
        show_empty_message("No products found. Add your first product above.")


# ---------------- SALES ----------------

elif page == "Sales":

    st.title("💰 Sales Management")
    st.write("Record sales and automatically update inventory.")

    if products:

        product_options = {
            f"{p[1]} (Available: {p[3]})": p
            for p in products
        }

        st.subheader("Record a Sale")

        with st.form("record_sale_form"):

            selected_label = st.selectbox(
                "Select Product",
                list(product_options.keys())
            )

            selected_product = product_options[selected_label]

            available_stock = selected_product[3]

            sale_quantity = st.number_input(
                "Sale Quantity",
                min_value=1,
                max_value=max(1, available_stock),
                step=1
            )

            st.caption(
                f"Available stock: {available_stock}"
            )

            submitted = st.form_submit_button(
                "Record Sale",
                use_container_width=True
            )

            if submitted:

                if available_stock < 1:
                    st.error("This product is out of stock.")

                else:
                    try:
                        success = record_sale(
                            selected_product[0],
                            int(sale_quantity)
                        )

                        if success:
                            st.success("Sale recorded and stock updated.")
                            st.rerun()
                        else:
                            st.error(
                                "Sale could not be recorded. "
                                "Check the available stock."
                            )

                    except Exception as error:
                        st.error(f"Unable to record sale: {error}")

    else:
        show_empty_message("Add a product before recording a sale.")

    st.divider()

    st.subheader("Sales History")

    if sales:
        sales_df = pd.DataFrame(
            sales,
            columns=[
                "Sale ID",
                "Product",
                "Quantity Sold",
                "Sale Date"
            ]
        )

        st.dataframe(
            sales_df,
            use_container_width=True,
            hide_index=True
        )

        st.metric(
            "Total Units Sold",
            get_total_sales_quantity()
        )

    else:
        show_empty_message("No sales have been recorded yet.")


# ---------------- DEMAND PREDICTION ----------------

elif page == "Demand Prediction":

    st.title("🤖 Demand Prediction")
    st.write(
        "Estimate upcoming demand using recent sales history "
        "and identify products that may need restocking."
    )

    st.info(
        "Forecast method: Total sales from the previous 7 days "
        "are used as a baseline estimate for the next 7 days. "
        "This is a simple sales-based forecasting method, "
        "not a trained machine-learning model."
    )

    if products:

        predictions = [
            get_forecast(product)
            for product in products
        ]

        high_risk = sum(
            1 for p in predictions if p["risk"] == "HIGH"
        )

        medium_risk = sum(
            1 for p in predictions if p["risk"] == "MEDIUM"
        )

        low_risk = sum(
            1 for p in predictions if p["risk"] == "LOW"
        )

        insufficient = sum(
            1 for p in predictions
            if p["risk"] == "INSUFFICIENT DATA"
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("High Risk", high_risk)
        col2.metric("Medium Risk", medium_risk)
        col3.metric("Low Risk", low_risk)
        col4.metric("Insufficient Data", insufficient)

        st.divider()

        st.subheader("Product-wise Recommendations")

        prediction_df = pd.DataFrame(predictions)

        prediction_df.columns = [
            "Product",
            "Current Stock",
            "Estimated 7-Day Demand",
            "Suggested Reorder",
            "Risk Level",
            "Reason"
        ]

        st.dataframe(
            prediction_df,
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Products Requiring Attention")

        attention = [
            p for p in predictions
            if p["risk"] in ["HIGH", "MEDIUM"]
        ]

        if attention:
            for item in attention:
                with st.expander(
                    f"{item['product']} — {item['risk']} RISK"
                ):
                    st.write(
                        f"**Current stock:** {item['stock']}"
                    )

                    st.write(
                        f"**Estimated demand:** {item['demand']}"
                    )

                    st.write(
                        f"**Suggested reorder:** {item['reorder']}"
                    )

                    st.write(
                        f"**Reason:** {item['reason']}"
                    )
        else:
            st.success(
                "No products currently require high or medium risk attention."
            )

    else:
        show_empty_message(
            "Add products to generate demand predictions."
        )


# ---------------- REPORTS ----------------

elif page == "Reports":

    st.title("📑 Reports")
    st.write("Download inventory and sales reports.")

    st.subheader("Inventory Report")

    if products:

        inventory_df = product_dataframe(products)

        inventory_df["Inventory Value"] = (
            inventory_df["Quantity"] * inventory_df["Price"]
        )

        st.dataframe(
            inventory_df,
            use_container_width=True,
            hide_index=True
        )

        inventory_csv = inventory_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            label="Download Inventory CSV",
            data=inventory_csv,
            file_name="stocksense_inventory_report.csv",
            mime="text/csv"
        )

    else:
        show_empty_message("No inventory data available.")

    st.divider()

    st.subheader("Sales Report")

    if sales:

        sales_df = pd.DataFrame(
            sales,
            columns=[
                "Sale ID",
                "Product",
                "Quantity Sold",
                "Sale Date"
            ]
        )

        st.dataframe(
            sales_df,
            use_container_width=True,
            hide_index=True
        )

        sales_csv = sales_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            label="Download Sales CSV",
            data=sales_csv,
            file_name="stocksense_sales_report.csv",
            mime="text/csv"
        )

    else:
        show_empty_message("No sales data available.")

    st.divider()

    st.subheader("Report Summary")

    col1, col2 = st.columns(2)

    col1.metric("Total Products", len(products))
    col2.metric("Total Units Sold", get_total_sales_quantity())


# ---------------- FOOTER ----------------

st.sidebar.divider()
st.sidebar.caption("StockSense AI | Inventory Intelligence")
st.sidebar.caption("Forecasts are estimates based on recorded sales.")
