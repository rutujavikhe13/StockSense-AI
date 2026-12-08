# StockSense AI

## Smart Inventory and Demand Prediction System

StockSense AI is a smart inventory management application designed for small retailers and supermarkets.

It helps businesses monitor stock, record sales, estimate product demand and make informed reorder decisions.

## Features

- Dashboard with inventory statistics and charts
- Add and delete products
- Inventory management
- Sales recording with automatic stock reduction
- Sales history
- Seven-day sales-based demand estimation
- Product-wise reorder recommendations
- High, medium and low stock-risk classification
- Inventory and sales CSV downloads

## Technology Stack

- Python
- Streamlit
- SQLite
- Pandas
- Plotly

## Forecasting Method

StockSense AI uses the total sales recorded during the last seven days to estimate demand for the next seven days.

It assumes similar demand in the following week. This is a transparent sales-based estimate, not a trained machine learning model.

## Installation

1. Clone this repository.
2. Install the required packages:

   pip install -r requirements.txt

3. Run the application:

   streamlit run app.py

## Target Users

Small retailers, supermarkets and shop owners who need a simple way to monitor inventory and plan replenishment.

## Project Status

Developed as a hackathon project.
