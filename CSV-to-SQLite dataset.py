
import pandas as pd
import random
import hashlib
import os
from datetime import datetime, timedelta

random.seed(42)

OUTPUT = "Shopping_Market_Datasets"
os.makedirs(OUTPUT, exist_ok=True)

# 1. PRODUCTS
categories = [
    "Grocery", "Dairy", "Personal Care",
    "Household", "Food", "Beverages"
]

product_names = [
    "Rice 5kg", "Sugar 1kg", "Milk 1L",
    "Soap", "Shampoo", "Cooking Oil 1L",
    "Biscuits", "Tea 500g", "Toothpaste",
    "Detergent 1kg", "Salt 1kg", "Coffee 200g",
    "Wheat Flour 5kg", "Juice 1L", "Handwash"
]

products = []

for i in range(1, 501):
    purchase = random.randint(10, 500)
    selling = round(purchase * random.uniform(1.10, 1.35), 2)

    products.append({
        "Product_ID": i,
        "Barcode": f"890{1000000+i}",
        "Product_Name": random.choice(product_names) + f" {i}",
        "Category": random.choice(categories),
        "Purchase_Price": purchase,
        "Selling_Price": selling,
        "GST": random.choice([0, 5, 12, 18]),
        "Stock": random.randint(5, 200),
        "Reorder_Level": random.randint(5, 20)
    })

pd.DataFrame(products).to_csv(
    f"{OUTPUT}/Products.csv", index=False
)

# 2. CUSTOMERS
customers = []

for i in range(1, 301):
    customers.append({
        "Customer_ID": i,
        "Name": f"Customer_{i}",
        "Phone": f"98{random.randint(10000000,99999999)}",
        "Email": f"customer{i}@example.com",
        "Address": f"Area_{random.randint(1,30)}, Maharashtra"
    })

pd.DataFrame(customers).to_csv(
    f"{OUTPUT}/Customers.csv", index=False
)

# 3. SUPPLIERS
suppliers = []

for i in range(1, 51):
    suppliers.append({
        "Supplier_ID": i,
        "Supplier_Name": f"Supplier_{i}",
        "Phone": f"90{random.randint(10000000,99999999)}",
        "Email": f"supplier{i}@example.com",
        "Address": f"Market_Area_{i}"
    })

pd.DataFrame(suppliers).to_csv(
    f"{OUTPUT}/Suppliers.csv", index=False
)

# 4. PURCHASES
purchases = []

for i in range(1, 1001):
    product = random.choice(products)
    qty = random.randint(5, 100)

    purchases.append({
        "Purchase_ID": i,
        "Supplier_ID": random.randint(1, 50),
        "Product_ID": product["Product_ID"],
        "Quantity": qty,
        "Unit_Cost": product["Purchase_Price"],
        "Total": qty * product["Purchase_Price"],
        "Purchase_Date": (
            datetime(2026, 1, 1) +
            timedelta(days=random.randint(0, 343))
        ).date()
    })

pd.DataFrame(purchases).to_csv(
    f"{OUTPUT}/Purchases.csv", index=False
)

# 5. SALES AND SALES DETAILS
sales = []
sales_details = []
stock_logs = []

stock = {p["Product_ID"]: p["Stock"] for p in products}

for i in range(1, 2001):
    date_value = (
        datetime(2026, 1, 1) +
        timedelta(days=random.randint(0, 343))
    )

    count = random.randint(1, 5)
    selected = random.sample(products, count)

    subtotal = 0
    gst_total = 0
    detail_records = []

    for product in selected:
        qty = random.randint(1, 5)
        price = product["Selling_Price"]
        gst_rate = product["GST"]

        base = qty * price
        tax = base * gst_rate / 100
        line_total = base + tax

        subtotal += base
        gst_total += tax

        detail_records.append({
            "Sale_Detail_ID": len(sales_details) + 1,
            "Sale_ID": i,
            "Product_ID": product["Product_ID"],
            "Quantity": qty,
            "Price": price,
            "GST": gst_rate,
            "Line_Total": round(line_total, 2)
        })

        stock[product["Product_ID"]] -= qty

        stock_logs.append({
            "Log_ID": len(stock_logs) + 1,
            "Product_ID": product["Product_ID"],
            "Quantity_Change": -qty,
            "Reason": "Sale",
            "Date": date_value.date()
        })

    discount = round(subtotal * random.uniform(0, 0.05), 2)
    gst_after_discount = gst_total * (
        (subtotal - discount) / subtotal
    ) if subtotal else 0

    sales.append({
        "Sale_ID": i,
        "Invoice_No": f"INV-{i:06d}",
        "Customer_ID": random.randint(1, 300),
        "Date": date_value.date(),
        "Subtotal": round(subtotal, 2),
        "Discount": discount,
        "GST": round(gst_after_discount, 2),
        "Grand_Total": round(
            subtotal - discount + gst_after_discount, 2
        )
    })

    sales_details.extend(detail_records)

pd.DataFrame(sales).to_csv(
    f"{OUTPUT}/Sales.csv", index=False
)

pd.DataFrame(sales_details).to_csv(
    f"{OUTPUT}/Sales_Details.csv", index=False
)

# 6. USERS
users = [
    {
        "User_ID": 1,
        "Username": "admin",
        "Password_Hash": hashlib.sha256(
            "admin123".encode()
        ).hexdigest(),
        "Role": "Admin"
    },
    {
        "User_ID": 2,
        "Username": "cashier1",
        "Password_Hash": hashlib.sha256(
            "cashier123".encode()
        ).hexdigest(),
        "Role": "Cashier"
    },
    {
        "User_ID": 3,
        "Username": "manager1",
        "Password_Hash": hashlib.sha256(
            "manager123".encode()
        ).hexdigest(),
        "Role": "Inventory Manager"
    }
]

pd.DataFrame(users).to_csv(
    f"{OUTPUT}/Users.csv", index=False
)

# 7. PURCHASE STOCK LOGS
for purchase in purchases:
    stock_logs.append({
        "Log_ID": len(stock_logs) + 1,
        "Product_ID": purchase["Product_ID"],
        "Quantity_Change": purchase["Quantity"],
        "Reason": "Purchase",
        "Date": purchase["Purchase_Date"]
    })

pd.DataFrame(stock_logs).to_csv(
    f"{OUTPUT}/Stock_Log.csv", index=False
)

# 8. UPDATE PRODUCT STOCK
for product in products:
    product["Stock"] = stock[product["Product_ID"]]

pd.DataFrame(products).to_csv(
    f"{OUTPUT}/Products.csv", index=False
)

print("\nDATASET GENERATION COMPLETED")
print("Output Folder:", OUTPUT)

for filename in os.listdir(OUTPUT):
    print(filename)

print("\nProducts:", len(products))
print("Customers:", len(customers))
print("Suppliers:", len(suppliers))
print("Purchases:", len(purchases))
print("Sales:", len(sales))
print("Sales Details:", len(sales_details))
print("Users:", len(users))
print("Stock Logs:", len(stock_logs))
