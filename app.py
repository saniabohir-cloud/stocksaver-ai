
import streamlit as st

st.set_page_config(
    page_title="StockSaver AI",
    page_icon="📦",
    layout="wide"
)

st.title("📦 StockSaver AI")
st.subheader("Smart Inventory Management Assistant")

st.write("Welcome! Manage your shop inventory with AI.")

col1, col2, col3 = st.columns(3)

col1.metric("Total Products", 0)
col2.metric("Low Stock Items", 0)
col3.metric("Expiring Products", 0)

st.divider()

st.header("Add a Product")

name = st.text_input("Product Name")
quantity = st.number_input("Quantity", min_value=0)
price = st.number_input("Price (PKR)", min_value=0.0)

if st.button("Add Product"):
    if name:
        st.success(f"{name} added successfully!")
    else:
        st.warning("Please enter a product name.")
