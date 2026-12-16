
import streamlit as st
import pandas as pd
import sqlite3
from datetime import date, timedelta

st.set_page_config(
    page_title="StockSaver AI",
    page_icon="📦",
    layout="wide"
)

# DATABASE
conn = sqlite3.connect("stocksaver.db", check_same_thread=False)

conn.execute("""
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE,
    category TEXT,
    quantity INTEGER,
    reorder_level INTEGER,
    price REAL,
    expiry_date TEXT
)
""")
conn.commit()

def load_products():
    return pd.read_sql_query("SELECT * FROM products", conn)

def save_product(name, category, quantity, reorder, price, expiry):
    conn.execute("""
    INSERT INTO products
    (name, category, quantity, reorder_level, price, expiry_date)
    VALUES (?, ?, ?, ?, ?, ?)
    ON CONFLICT(name) DO UPDATE SET
    category=excluded.category,
    quantity=excluded.quantity,
    reorder_level=excluded.reorder_level,
    price=excluded.price,
    expiry_date=excluded.expiry_date
    """, (name, category, quantity, reorder, price, str(expiry)))
    conn.commit()

# HEADER
st.title("📦 StockSaver AI")
st.subheader("Smart Supermarket Management System")
st.caption("Manage inventory. Reduce waste. Save money.")

df = load_products()

# DASHBOARD
total = len(df)
low_stock = len(df[df["quantity"] <= df["reorder_level"]]) if total else 0

if total:
    expiry_dates = pd.to_datetime(df["expiry_date"], errors="coerce")
    expiring = len(
        df[(expiry_dates >= pd.Timestamp(date.today())) &
           (expiry_dates <= pd.Timestamp(date.today() + timedelta(days=7)))]
    )
else:
    expiring = 0

c1, c2, c3 = st.columns(3)
c1.metric("Total Products", total)
c2.metric("Low Stock Items", low_stock)
c3.metric("Expiring in 7 Days", expiring)

st.divider()

# ADD PRODUCT
st.header("➕ Add Product")

with st.form("product_form"):
    name = st.text_input("Product Name")
    category = st.selectbox(
        "Category",
        ["Dairy", "Beverages", "Bakery", "Fruits & Vegetables",
         "Grocery", "Frozen Food", "Other"]
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        quantity = st.number_input("Quantity", min_value=0, step=1)

    with col2:
        reorder = st.number_input("Minimum Stock Level", min_value=0, step=1)

    with col3:
        price = st.number_input("Unit Price (PKR)", min_value=0.0)

    expiry = st.date_input("Expiry Date", value=date.today() + timedelta(days=30))

    submitted = st.form_submit_button("Save Product")

    if submitted:
        if name.strip():
            save_product(name.strip(), category, quantity, reorder, price, expiry)
            st.success("Product saved successfully!")
            st.rerun()
        else:
            st.error("Please enter a product name.")

st.divider()

# CSV UPLOAD
st.header("📁 One-Time Inventory Setup")
st.write("Upload your supermarket's existing inventory using a CSV file.")

uploaded = st.file_uploader("Upload inventory CSV", type=["csv"])

if uploaded:
    if st.button("Import Inventory"):
        try:
            data = pd.read_csv(uploaded)
            required = [
                "name", "category", "quantity",
                "reorder_level", "price", "expiry_date"
            ]

            if not all(col in data.columns for col in required):
                st.error("CSV must contain: " + ", ".join(required))
            else:
                for _, row in data.iterrows():
                    save_product(
                        str(row["name"]),
                        str(row["category"]),
                        int(row["quantity"]),
                        int(row["reorder_level"]),
                        float(row["price"]),
                        str(row["expiry_date"])
                    )

                st.success("Inventory imported successfully!")
                st.rerun()

        except Exception as e:
            st.error(f"Import failed: {e}")

st.divider()

# INVENTORY
st.header("📊 Supermarket Inventory")

df = load_products()

if not df.empty:
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.subheader("⚠️ Stock Alerts")
    alerts = df[df["quantity"] <= df["reorder_level"]]

    if alerts.empty:
        st.success("No low-stock products.")
    else:
        st.warning("Some products need restocking.")
        st.dataframe(alerts, use_container_width=True, hide_index=True)

    st.subheader("⏳ Expiry Alerts")
    dates = pd.to_datetime(df["expiry_date"], errors="coerce")
    expiring_products = df[
        (dates >= pd.Timestamp(date.today())) &
        (dates <= pd.Timestamp(date.today() + timedelta(days=7)))
    ]

    if expiring_products.empty:
        st.success("No products expiring within 7 days.")
    else:
        st.warning("Products approaching expiry!")
        st.dataframe(expiring_products, use_container_width=True)

else:
    st.info("No products yet. Add a product or upload your inventory CSV.")

st.caption("StockSaver AI | Supermarket Inventory Assistant")


