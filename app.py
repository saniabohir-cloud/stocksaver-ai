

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
CREATE TABLE IF NOT EXISTS batches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    batch_number TEXT,
    quantity INTEGER NOT NULL,
    expiry_date DATE,
    received_date DATE DEFAULT CURRENT_DATE,
    FOREIGN KEY (product_id) REFERENCES products(id)
)
""")

conn.commit()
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


def update_product(product_id, name, category, quantity,
                   reorder, price, expiry):
    conn.execute("""
    UPDATE products
    SET name=?, category=?, quantity=?,
        reorder_level=?, price=?, expiry_date=?
    WHERE id=?
    """, (name, category, quantity, reorder, price,
          str(expiry), product_id))
    conn.commit()


def delete_product(product_id):
    conn.execute("DELETE FROM products WHERE id=?", (product_id,))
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

categories = [
    "Dairy", "Beverages", "Bakery",
    "Fruits & Vegetables", "Grocery",
    "Frozen Food", "Other"
]

with st.form("product_form"):
    name = st.text_input("Product Name")

    category = st.selectbox("Category", categories)

    col1, col2, col3 = st.columns(3)

    with col1:
        quantity = st.number_input("Quantity", min_value=0, step=1)

    with col2:
        reorder = st.number_input("Minimum Stock Level", min_value=0, step=1)

    with col3:
        price = st.number_input("Unit Price (PKR)", min_value=0.0)

    expiry = st.date_input(
        "Expiry Date",
        value=date.today() + timedelta(days=30)
    )

    submitted = st.form_submit_button("Save Product")

    if submitted:
        if name.strip():
            try:
                save_product(
                    name.strip(), category, quantity,
                    reorder, price, expiry
                )
                st.success("Product saved successfully!")
                st.rerun()
            except sqlite3.Error as e:
                st.error(f"Could not save product: {e}")
        else:
            st.error("Please enter a product name.")

st.divider()

# EDIT PRODUCT
st.header("✏️ Edit Product")

df = load_products()

if not df.empty:
    product_ids = df["id"].tolist()
    product_names = dict(zip(df["id"], df["name"]))

    selected_id = st.selectbox(
        "Select a product to edit",
        product_ids,
        format_func=lambda x: product_names[x],
        key="edit_product"
    )

    selected = df[df["id"] == selected_id].iloc[0]

    with st.form("edit_form"):
        new_name = st.text_input(
            "Product Name",
            value=str(selected["name"])
        )

        current_category = str(selected["category"])
        category_options = categories.copy()

        if current_category not in category_options:
            category_options.append(current_category)

        new_category = st.selectbox(
            "Category",
            category_options,
            index=category_options.index(current_category)
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            new_quantity = st.number_input(
                "Quantity",
                min_value=0,
                value=int(selected["quantity"]),
                step=1
            )

        with col2:
            new_reorder = st.number_input(
                "Minimum Stock Level",
                min_value=0,
                value=int(selected["reorder_level"]),
                step=1
            )

        with col3:
            new_price = st.number_input(
                "Unit Price (PKR)",
                min_value=0.0,
                value=float(selected["price"])
            )

        try:
            current_expiry = date.fromisoformat(
                str(selected["expiry_date"])
            )
        except ValueError:
            current_expiry = date.today()

        new_expiry = st.date_input(
            "Expiry Date",
            value=current_expiry
        )

        update_button = st.form_submit_button("Update Product")

        if update_button:
            if new_name.strip():
                try:
                    update_product(
                        selected_id,
                        new_name.strip(),
                        new_category,
                        new_quantity,
                        new_reorder,
                        new_price,
                        new_expiry
                    )
                    st.success("Product updated successfully!")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("Another product already uses this name.")
            else:
                st.error("Product name cannot be empty.")
else:
    st.info("Add a product before using the edit feature.")

st.divider()

# DELETE PRODUCT
st.header("🗑️ Delete Product")

df = load_products()

if not df.empty:
    delete_ids = df["id"].tolist()
    delete_names = dict(zip(df["id"], df["name"]))

    selected_delete_id = st.selectbox(
        "Select a product to delete",
        delete_ids,
        format_func=lambda x: delete_names[x],
        key="delete_product"
    )

    confirm_delete = st.checkbox(
        "I confirm that I want to permanently delete this product."
    )

    if st.button("Delete Selected Product", type="primary"):
        if confirm_delete:
            delete_product(selected_delete_id)
            st.success("Product deleted successfully!")
            st.rerun()
        else:
            st.warning("Please confirm before deleting.")
else:
    st.info("There are no products to delete.")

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
                        str(row["name"]).strip(),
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

# SEARCH PRODUCTS
st.header("🔍 Search Products")

search_query = st.text_input(
    "Search by product name or category",
    placeholder="Example: Milk or Dairy"
)

df = load_products()

if search_query.strip():
    search_results = df[
        df["name"].str.contains(search_query, case=False, na=False) |
        df["category"].str.contains(search_query, case=False, na=False)
    ]
else:
    search_results = df

if search_results.empty:
    st.info("No matching products found.")
else:
    st.dataframe(
        search_results,
        use_container_width=True,
        hide_index=True
    )

st.divider()
# BATCH TRACKING
st.header("📦 Batch Tracking")

products_df = load_products()

if not products_df.empty:

    product_options = {
        f"{row['name']} (ID: {row['id']})": row['id']
        for _, row in products_df.iterrows()
    }

    selected_product = st.selectbox(
        "Select Product",
        list(product_options.keys())
    )

    batch_number = st.text_input("Batch Number")

    batch_quantity = st.number_input(
        "Batch Quantity",
        min_value=1,
        step=1
    )

    batch_expiry = st.date_input("Batch Expiry Date")

    if st.button("Add Batch"):

        conn.execute("""
            INSERT INTO batches
            (product_id, batch_number, quantity, expiry_date)
            VALUES (?, ?, ?, ?)
        """, (
            product_options[selected_product],
            batch_number,
            batch_quantity,
            batch_expiry
        ))

        conn.commit()

        st.success("Batch added successfully!")
        st.rerun()

else:
    st.info("Add a product first to start batch tracking.")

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
        st.dataframe(
            expiring_products,
            use_container_width=True,
            hide_index=True
        )
else:
    st.info("No products yet. Add a product or upload your inventory CSV.")

st.caption("StockSaver AI | Supermarket Inventory Assistant")
