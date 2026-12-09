
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import hashlib
from datetime import datetime
import shutil
import csv

DB = "shopping_market.db"


# ---------------- DATABASE ----------------

def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def password_hash(password):
    return hashlib.sha256(password.encode()).hexdigest()


def initialize_database():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            role TEXT
        );

        CREATE TABLE IF NOT EXISTS products(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            barcode TEXT UNIQUE,
            name TEXT NOT NULL,
            category TEXT,
            purchase_price REAL DEFAULT 0,
            selling_price REAL DEFAULT 0,
            gst REAL DEFAULT 0,
            stock REAL DEFAULT 0,
            reorder_level REAL DEFAULT 5
        );

        CREATE TABLE IF NOT EXISTS customers(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT,
            email TEXT,
            address TEXT
        );

        CREATE TABLE IF NOT EXISTS suppliers(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT,
            email TEXT,
            address TEXT
        );

        CREATE TABLE IF NOT EXISTS purchases(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            supplier_id INTEGER,
            invoice_no TEXT,
            purchase_date TEXT,
            total REAL
        );

        CREATE TABLE IF NOT EXISTS sales(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_no TEXT UNIQUE,
            customer_id INTEGER,
            sale_date TEXT,
            subtotal REAL,
            discount REAL,
            gst_total REAL,
            grand_total REAL,
            cashier TEXT
        );

        CREATE TABLE IF NOT EXISTS sale_items(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER,
            product_id INTEGER,
            product_name TEXT,
            quantity REAL,
            price REAL,
            gst REAL,
            total REAL
        );

        CREATE TABLE IF NOT EXISTS stock_log(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER,
            quantity_change REAL,
            reason TEXT,
            log_date TEXT
        );
        """)

        con.execute("""
        INSERT OR IGNORE INTO users(username,password,role)
        VALUES(?,?,?)
        """, ("admin", password_hash("admin123"), "Admin"))


# ---------------- MAIN APPLICATION ----------------

class ShoppingMarket:

    def __init__(self, root):
        self.root = root
        self.root.title("Shopping Market Management System")
        self.root.geometry("1200x750")
        self.root.minsize(950, 600)

        self.username = None
        self.role = None
        self.cart = []

        self.login_screen()

    def clear(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    # ---------------- LOGIN ----------------

    def login_screen(self):
        self.clear()

        frame = ttk.Frame(self.root, padding=40)
        frame.place(relx=.5, rely=.5, anchor="center")

        ttk.Label(
            frame,
            text="SHOPPING MARKET MANAGEMENT SYSTEM",
            font=("Arial", 19, "bold")
        ).pack(pady=20)

        ttk.Label(frame, text="Username").pack()
        self.user_entry = ttk.Entry(frame, width=30)
        self.user_entry.pack(pady=5)
        self.user_entry.insert(0, "admin")

        ttk.Label(frame, text="Password").pack()
        self.pass_entry = ttk.Entry(frame, show="*", width=30)
        self.pass_entry.pack(pady=5)

        ttk.Button(
            frame,
            text="LOGIN",
            command=self.login
        ).pack(pady=15, fill="x")

        ttk.Label(
            frame,
            text="Default: admin / admin123"
        ).pack()

    def login(self):
        username = self.user_entry.get().strip()
        password = password_hash(self.pass_entry.get())

        with connect() as con:
            user = con.execute(
                "SELECT * FROM users WHERE username=? AND password=?",
                (username, password)
            ).fetchone()

        if user:
            self.username = user["username"]
            self.role = user["role"]
            self.dashboard()
        else:
            messagebox.showerror("Login", "Invalid username or password")

    # ---------------- DASHBOARD ----------------

    def dashboard(self):
        self.clear()

        header = ttk.Frame(self.root, padding=12)
        header.pack(fill="x")

        ttk.Label(
            header,
            text="SHOPPING MARKET MANAGEMENT SYSTEM",
            font=("Arial", 18, "bold")
        ).pack(side="left")

        ttk.Button(
            header, text="Logout",
            command=self.login_screen
        ).pack(side="right")

        ttk.Label(
            header,
            text=f"User: {self.username} ({self.role})"
        ).pack(side="right", padx=15)

        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=10, pady=10)

        self.create_dashboard_tab()
        self.create_product_tab()
        self.create_customer_tab()
        self.create_supplier_tab()
        self.create_purchase_tab()
        self.create_billing_tab()
        self.create_report_tab()
        self.create_backup_tab()

    # ---------------- DASHBOARD TAB ----------------

    def create_dashboard_tab(self):
        tab = ttk.Frame(self.tabs, padding=15)
        self.tabs.add(tab, text="Dashboard")

        ttk.Label(
            tab,
            text="Business Overview",
            font=("Arial", 17, "bold")
        ).pack(anchor="w")

        with connect() as con:
            products = con.execute(
                "SELECT COUNT(*) FROM products"
            ).fetchone()[0]

            stock = con.execute(
                "SELECT COALESCE(SUM(stock),0) FROM products"
            ).fetchone()[0]

            sales = con.execute(
                "SELECT COALESCE(SUM(grand_total),0) FROM sales"
            ).fetchone()[0]

            low = con.execute(
                "SELECT COUNT(*) FROM products WHERE stock<=reorder_level"
            ).fetchone()[0]

        for label, value in [
            ("Total Products", products),
            ("Available Stock", stock),
            ("Total Sales", f"₹{sales:,.2f}"),
            ("Low Stock Items", low)
        ]:
            box = ttk.LabelFrame(tab, text=label, padding=20)
            box.pack(side="left", expand=True, fill="x", padx=5, pady=20)

            ttk.Label(
                box,
                text=str(value),
                font=("Arial", 18, "bold")
            ).pack()

        ttk.Label(
            tab,
            text="Low Stock Alerts",
            font=("Arial", 14, "bold")
        ).pack(anchor="w", pady=10)

        tree = self.create_tree(
            tab,
            ("id", "name", "stock", "reorder_level")
        )

        with connect() as con:
            rows = con.execute(
                "SELECT id,name,stock,reorder_level "
                "FROM products WHERE stock<=reorder_level"
            ).fetchall()

        for row in rows:
            tree.insert("", "end", values=tuple(row))

    # ---------------- TREEVIEW ----------------

    def create_tree(self, parent, columns):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True, pady=5)

        tree = ttk.Treeview(
            frame,
            columns=columns,
            show="headings"
        )

        for col in columns:
            tree.heading(col, text=col.replace("_", " ").title())
            tree.column(col, width=120, anchor="center")

        scrollbar = ttk.Scrollbar(
            frame,
            orient="vertical",
            command=tree.yview
        )

        tree.configure(yscrollcommand=scrollbar.set)

        tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        return tree

    # ---------------- PRODUCT MANAGEMENT ----------------

    def create_product_tab(self):
        tab = ttk.Frame(self.tabs, padding=10)
        self.tabs.add(tab, text="Products")

        fields = [
            "Barcode", "Name", "Category",
            "Purchase Price", "Selling Price",
            "GST", "Stock", "Reorder Level"
        ]

        self.product_vars = {}

        form = ttk.LabelFrame(tab, text="Product Information", padding=10)
        form.pack(fill="x")

        for i, field in enumerate(fields):
            r, c = divmod(i, 4)

            ttk.Label(form, text=field).grid(
                row=r*2, column=c, padx=5, sticky="w"
            )

            var = tk.StringVar()
            self.product_vars[field] = var

            ttk.Entry(
                form, textvariable=var, width=20
            ).grid(row=r*2+1, column=c, padx=5, pady=5)

        buttons = ttk.Frame(tab)
        buttons.pack(fill="x", pady=5)

        ttk.Button(
            buttons, text="Add Product",
            command=self.add_product
        ).pack(side="left", padx=5)

        ttk.Button(
            buttons, text="Update Product",
            command=self.update_product
        ).pack(side="left", padx=5)

        ttk.Button(
            buttons, text="Delete Product",
            command=self.delete_product
        ).pack(side="left", padx=5)

        ttk.Button(
            buttons, text="Refresh",
            command=self.refresh_products
        ).pack(side="left", padx=5)

        self.product_tree = self.create_tree(
            tab,
            ("id", "barcode", "name", "category",
             "purchase_price", "selling_price",
             "gst", "stock", "reorder_level")
        )

        self.product_tree.bind(
            "<<TreeviewSelect>>",
            self.select_product
        )

        self.refresh_products()

    def get_product_values(self):
        v = {
            key: var.get().strip()
            for key, var in self.product_vars.items()
        }

        if not v["Name"]:
            raise ValueError("Product name is required.")

        for key in [
            "Purchase Price", "Selling Price",
            "GST", "Stock", "Reorder Level"
        ]:
            v[key] = float(v[key] or 0)
            if v[key] < 0:
                raise ValueError(f"{key} cannot be negative.")

        return v

    def add_product(self):
        try:
            v = self.get_product_values()

            with connect() as con:
                cur = con.execute("""
                    INSERT INTO products
                    (barcode,name,category,purchase_price,
                     selling_price,gst,stock,reorder_level)
                    VALUES(?,?,?,?,?,?,?,?)
                """, (
                    v["Barcode"] or None,
                    v["Name"],
                    v["Category"],
                    v["Purchase Price"],
                    v["Selling Price"],
                    v["GST"],
                    v["Stock"],
                    v["Reorder Level"]
                ))

                if v["Stock"]:
                    con.execute("""
                        INSERT INTO stock_log
                        (product_id,quantity_change,reason,log_date)
                        VALUES(?,?,?,?)
                    """, (
                        cur.lastrowid, v["Stock"],
                        "Opening stock", datetime.now().isoformat()
                    ))

            self.refresh_products()
            messagebox.showinfo("Success", "Product added successfully.")

        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "Barcode already exists.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def refresh_products(self):
        if not hasattr(self, "product_tree"):
            return

        self.product_tree.delete(
            *self.product_tree.get_children()
        )

        with connect() as con:
            rows = con.execute(
                "SELECT * FROM products ORDER BY id DESC"
            ).fetchall()

        for row in rows:
            self.product_tree.insert(
                "", "end", values=tuple(row)
            )

    def select_product(self, event=None):
        selected = self.product_tree.selection()
        if not selected:
            return

        values = self.product_tree.item(
            selected[0], "values"
        )

        self.selected_product_id = values[0]

        keys = [
            "Barcode", "Name", "Category",
            "Purchase Price", "Selling Price",
            "GST", "Stock", "Reorder Level"
        ]

        for key, value in zip(keys, values[1:]):
            self.product_vars[key].set(value)

    def update_product(self):
        try:
            if not hasattr(self, "selected_product_id"):
                raise ValueError("Select a product first.")

            v = self.get_product_values()

            with connect() as con:
                old = con.execute(
                    "SELECT stock FROM products WHERE id=?",
                    (self.selected_product_id,)
                ).fetchone()

                con.execute("""
                    UPDATE products SET
                    barcode=?,name=?,category=?,
                    purchase_price=?,selling_price=?,
                    gst=?,stock=?,reorder_level=?
                    WHERE id=?
                """, (
                    v["Barcode"] or None,
                    v["Name"], v["Category"],
                    v["Purchase Price"], v["Selling Price"],
                    v["GST"], v["Stock"], v["Reorder Level"],
                    self.selected_product_id
                ))

                difference = v["Stock"] - old["stock"]

                if difference:
                    con.execute("""
                        INSERT INTO stock_log
                        (product_id,quantity_change,reason,log_date)
                        VALUES(?,?,?,?)
                    """, (
                        self.selected_product_id,
                        difference,
                        "Manual stock adjustment",
                        datetime.now().isoformat()
                    ))

            self.refresh_products()
            messagebox.showinfo("Success", "Product updated.")

        except Exception as e:
            messagebox.showerror("Error", str(e))

    def delete_product(self):
        if not hasattr(self, "selected_product_id"):
            messagebox.showwarning("Warning", "Select a product.")
            return

        if not messagebox.askyesno(
            "Confirm", "Delete selected product?"
        ):
            return

        try:
            with connect() as con:
                con.execute(
                    "DELETE FROM products WHERE id=?",
                    (self.selected_product_id,)
                )

            del self.selected_product_id
            self.refresh_products()

        except sqlite3.IntegrityError:
            messagebox.showerror(
                "Error",
                "Product has transaction history and cannot be deleted."
            )

    # ---------------- CUSTOMER / SUPPLIER ----------------

    def create_people_tab(self, kind):
        pass

    def create_customer_tab(self):
        self.create_contact_tab("customers", "Customers")

    def create_supplier_tab(self):
        self.create_contact_tab("suppliers", "Suppliers")

    def create_contact_tab(self, table, title):
        tab = ttk.Frame(self.tabs, padding=10)
        self.tabs.add(tab, text=title)

        vars_ = {
            key: tk.StringVar()
            for key in ["Name", "Phone", "Email", "Address"]
        }

        form = ttk.LabelFrame(tab, text=title + " Details", padding=10)
        form.pack(fill="x")

        for i, key in enumerate(vars_):
            ttk.Label(form, text=key).grid(
                row=0, column=i, padx=5
            )
            ttk.Entry(
                form, textvariable=vars_[key], width=24
            ).grid(row=1, column=i, padx=5)

        tree = self.create_tree(
            tab, ("id", "name", "phone", "email", "address")
        )

        def refresh():
            tree.delete(*tree.get_children())
            with connect() as con:
                rows = con.execute(
                    f"SELECT * FROM {table}"
                ).fetchall()

            for row in rows:
                tree.insert("", "end", values=tuple(row))

        def add():
            name = vars_["Name"].get().strip()

            if not name:
                messagebox.showwarning("Required", "Enter a name.")
                return

            with connect() as con:
                con.execute(
                    f"INSERT INTO {table}(name,phone,email,address) "
                    "VALUES(?,?,?,?)",
                    tuple(vars_[k].get() for k in vars_)
                )

            for var in vars_.values():
                var.set("")

            refresh()

        def delete():
            selected = tree.selection()
            if not selected:
                return

            record_id = tree.item(
                selected[0], "values"
            )[0]

            if not messagebox.askyesno(
                "Confirm", "Delete selected record?"
            ):
                return

            try:
                with connect() as con:
                    con.execute(
                        f"DELETE FROM {table} WHERE id=?",
                        (record_id,)
                    )
                refresh()
            except sqlite3.IntegrityError:
                messagebox.showerror(
                    "Error", "Record is linked to transactions."
                )

        buttons = ttk.Frame(tab)
        buttons.pack(fill="x", pady=5)

        ttk.Button(
            buttons, text="Add", command=add
        ).pack(side="left", padx=5)

        ttk.Button(
            buttons, text="Delete Selected", command=delete
        ).pack(side="left", padx=5)

        refresh()

    # ---------------- PURCHASE MANAGEMENT ----------------

    def create_purchase_tab(self):
        tab = ttk.Frame(self.tabs, padding=10)
        self.tabs.add(tab, text="Purchases")

        ttk.Label(
            tab, text="Supplier Purchase Entry",
            font=("Arial", 15, "bold")
        ).pack(anchor="w")

        self.purchase_product = tk.StringVar()
        self.purchase_supplier = tk.StringVar()
        self.purchase_qty = tk.StringVar(value="1")
        self.purchase_cost = tk.StringVar(value="0")
        self.purchase_invoice = tk.StringVar()

        form = ttk.LabelFrame(tab, text="Purchase Details", padding=10)
        form.pack(fill="x", pady=10)

        ttk.Label(form, text="Product ID").grid(row=0, column=0)
        ttk.Entry(
            form, textvariable=self.purchase_product
        ).grid(row=1, column=0, padx=5)

        ttk.Label(form, text="Supplier ID").grid(row=0, column=1)
        ttk.Entry(
            form, textvariable=self.purchase_supplier
        ).grid(row=1, column=1, padx=5)

        ttk.Label(form, text="Quantity").grid(row=0, column=2)
        ttk.Entry(
            form, textvariable=self.purchase_qty
        ).grid(row=1, column=2, padx=5)

        ttk.Label(form, text="Unit Cost").grid(row=0, column=3)
        ttk.Entry(
            form, textvariable=self.purchase_cost
        ).grid(row=1, column=3, padx=5)

        ttk.Label(form, text="Invoice No.").grid(row=0, column=4)
        ttk.Entry(
            form, textvariable=self.purchase_invoice
        ).grid(row=1, column=4, padx=5)

        ttk.Button(
            form,
            text="Save Purchase",
            command=self.save_purchase
        ).grid(row=1, column=5, padx=8)

        self.purchase_tree = self.create_tree(
            tab, ("id", "invoice_no", "purchase_date", "total")
        )

        self.refresh_purchases()

    def save_purchase(self):
        try:
            pid = int(self.purchase_product.get())
            sid = int(self.purchase_supplier.get())
            qty = float(self.purchase_qty.get())
            cost = float(self.purchase_cost.get())

            if qty <= 0 or cost < 0:
                raise ValueError("Invalid quantity or cost.")

            with connect() as con:
                if not con.execute(
                    "SELECT id FROM products WHERE id=?", (pid,)
                ).fetchone():
                    raise ValueError("Product ID not found.")

                if not con.execute(
                    "SELECT id FROM suppliers WHERE id=?", (sid,)
                ).fetchone():
                    raise ValueError("Supplier ID not found.")

                total = qty * cost
                now = datetime.now().isoformat()

                cur = con.execute("""
                    INSERT INTO purchases
                    (supplier_id,invoice_no,purchase_date,total)
                    VALUES(?,?,?,?)
                """, (
                    sid, self.purchase_invoice.get(),
                    now, total
                ))

                con.execute(
                    "UPDATE products SET stock=stock+?,purchase_price=? WHERE id=?",
                    (qty, cost, pid)
                )

                con.execute("""
                    INSERT INTO stock_log
                    (product_id,quantity_change,reason,log_date)
                    VALUES(?,?,?,?)
                """, (pid, qty, "Purchase", now))

            self.refresh_products()
            self.refresh_purchases()

            messagebox.showinfo(
                "Purchase Saved",
                f"Purchase recorded.\nStock increased by {qty:g}."
            )

        except Exception as e:
            messagebox.showerror("Purchase Error", str(e))

    def refresh_purchases(self):
        if not hasattr(self, "purchase_tree"):
            return

        self.purchase_tree.delete(
            *self.purchase_tree.get_children()
        )

        with connect() as con:
            rows = con.execute(
                "SELECT id,invoice_no,purchase_date,total "
                "FROM purchases ORDER BY id DESC"
            ).fetchall()

        for row in rows:
            self.purchase_tree.insert(
                "", "end", values=tuple(row)
            )

    # ---------------- BILLING ----------------

    def create_billing_tab(self):
        tab = ttk.Frame(self.tabs, padding=10)
        self.tabs.add(tab, text="Billing")

        self.bill_product = tk.StringVar()
        self.bill_qty = tk.StringVar(value="1")
        self.bill_discount = tk.StringVar(value="0")
        self.bill_customer = tk.StringVar()

        form = ttk.LabelFrame(tab, text="Add Product", padding=10)
        form.pack(fill="x")

        ttk.Label(form, text="Barcode / Product ID").grid(
            row=0, column=0
        )
        entry = ttk.Entry(
            form, textvariable=self.bill_product, width=25
        )
        entry.grid(row=1, column=0, padx=5)
        entry.bind("<Return>", lambda e: self.add_to_cart())

        ttk.Label(form, text="Quantity").grid(row=0, column=1)
        ttk.Entry(
            form, textvariable=self.bill_qty, width=12
        ).grid(row=1, column=1, padx=5)

        ttk.Label(form, text="Discount %").grid(row=0, column=2)
        ttk.Entry(
            form, textvariable=self.bill_discount, width=12
        ).grid(row=1, column=2, padx=5)

        ttk.Button(
            form, text="Add Item",
            command=self.add_to_cart
        ).grid(row=1, column=3, padx=5)

        ttk.Button(
            form, text="Remove Item",
            command=self.remove_from_cart
        ).grid(row=1, column=4, padx=5)

        self.cart_tree = self.create_tree(
            tab,
            ("id", "product", "quantity", "price", "gst", "total")
        )

        bottom = ttk.Frame(tab)
        bottom.pack(fill="x", pady=10)

        ttk.Label(bottom, text="Customer ID (optional)").pack(side="left")
        ttk.Entry(
            bottom, textvariable=self.bill_customer, width=10
        ).pack(side="left", padx=5)

        ttk.Button(
            bottom,
            text="Complete Sale / Generate Invoice",
            command=self.complete_sale
        ).pack(side="right")

        self.total_label = ttk.Label(
            tab, text="Total: ₹0.00",
            font=("Arial", 15, "bold")
        )
        self.total_label.pack(anchor="e")

    def add_to_cart(self):
        try:
            key = self.bill_product.get().strip()
            qty = float(self.bill_qty.get())

            if not key or qty <= 0:
                raise ValueError("Enter product and valid quantity.")

            with connect() as con:
                product = con.execute(
                    "SELECT * FROM products WHERE barcode=? OR CAST(id AS TEXT)=?",
                    (key, key)
                ).fetchone()

            if not product:
                raise ValueError("Product not found.")

            existing = next(
                (x for x in self.cart if x["id"] == product["id"]),
                None
            )

            already = existing["qty"] if existing else 0

            if already + qty > product["stock"]:
                raise ValueError("Insufficient stock.")

            if existing:
                existing["qty"] += qty
            else:
                self.cart.append({
                    "id": product["id"],
                    "name": product["name"],
                    "qty": qty,
                    "price": product["selling_price"],
                    "gst": product["gst"]
                })

            self.bill_product.set("")
            self.refresh_cart()

        except Exception as e:
            messagebox.showerror("Billing Error", str(e))

    def remove_from_cart(self):
        selected = self.cart_tree.selection()

        if not selected:
            return

        pid = int(
            self.cart_tree.item(selected[0], "values")[0]
        )

        self.cart = [
            x for x in self.cart if x["id"] != pid
        ]

        self.refresh_cart()

    def calculate_bill(self):
        subtotal = sum(
            x["qty"] * x["price"] for x in self.cart
        )

        discount_rate = float(self.bill_discount.get() or 0)

        if not 0 <= discount_rate <= 100:
            raise ValueError("Discount must be between 0 and 100.")

        discount = subtotal * discount_rate / 100
        gst = sum(
            x["qty"] * x["price"]
            * (1 - discount_rate / 100)
            * x["gst"] / 100
            for x in self.cart
        )

        total = subtotal - discount + gst

        return subtotal, discount, gst, total

    def refresh_cart(self):
        self.cart_tree.delete(
            *self.cart_tree.get_children()
        )

        for item in self.cart:
            total = (
                item["qty"] * item["price"]
                * (1 + item["gst"] / 100)
            )

            self.cart_tree.insert(
                "", "end",
                values=(
                    item["id"], item["name"],
                    item["qty"], item["price"],
                    item["gst"], round(total, 2)
                )
            )

        try:
            s, d, g, total = self.calculate_bill()
            self.total_label.config(
                text=f"Subtotal: ₹{s:.2f} | "
                     f"Discount: ₹{d:.2f} | "
                     f"GST: ₹{g:.2f} | "
                     f"Total: ₹{total:.2f}"
            )
        except Exception as e:
            self.total_label.config(text=str(e))

    def complete_sale(self):
        if not self.cart:
            messagebox.showwarning("Warning", "Cart is empty.")
            return

        try:
            subtotal, discount, gst, total = self.calculate_bill()

            customer_text = self.bill_customer.get().strip()
            customer_id = int(customer_text) if customer_text else None

            invoice = "INV-" + datetime.now().strftime("%Y%m%d-%H%M%S")
            now = datetime.now().isoformat()

            with connect() as con:
                if customer_id and not con.execute(
                    "SELECT id FROM customers WHERE id=?",
                    (customer_id,)
                ).fetchone():
                    raise ValueError("Customer ID does not exist.")

                cur = con.execute("""
                    INSERT INTO sales
                    (invoice_no,customer_id,sale_date,subtotal,
                     discount,gst_total,grand_total,cashier)
                    VALUES(?,?,?,?,?,?,?,?)
                """, (
                    invoice, customer_id, now,
                    subtotal, discount, gst, total,
                    self.username
                ))

                sale_id = cur.lastrowid

                for item in self.cart:
                    product = con.execute(
                        "SELECT stock FROM products WHERE id=?",
                        (item["id"],)
                    ).fetchone()

                    if product["stock"] < item["qty"]:
                        raise ValueError(
                            f"Insufficient stock for {item['name']}"
                        )

                    base = item["qty"] * item["price"]
                    item_discount = discount * base / subtotal if subtotal else 0
                    taxable = base - item_discount
                    line_total = taxable * (1 + item["gst"] / 100)

                    con.execute("""
                        INSERT INTO sale_items
                        (sale_id,product_id,product_name,quantity,
                         price,gst,total)
                        VALUES(?,?,?,?,?,?,?)
                    """, (
                        sale_id, item["id"], item["name"],
                        item["qty"], item["price"],
                        item["gst"], line_total
                    ))

                    con.execute(
                        "UPDATE products SET stock=stock-? WHERE id=?",
                        (item["qty"], item["id"])
                    )

                    con.execute("""
                        INSERT INTO stock_log
                        (product_id,quantity_change,reason,log_date)
                        VALUES(?,?,?,?)
                    """, (
                        item["id"], -item["qty"], "Sale", now
                    ))

            self.show_invoice(invoice)

            self.cart = []
            self.refresh_cart()
            self.refresh_products()
            self.bill_customer.set("")
            self.bill_discount.set("0")

        except Exception as e:
            messagebox.showerror("Sale Error", str(e))

    # ---------------- INVOICE ----------------

    def show_invoice(self, invoice):
        with connect() as con:
            sale = con.execute(
                "SELECT * FROM sales WHERE invoice_no=?",
                (invoice,)
            ).fetchone()

            items = con.execute(
                "SELECT * FROM sale_items WHERE sale_id=?",
                (sale["id"],)
            ).fetchall()

            customer = None
            if sale["customer_id"]:
                customer = con.execute(
                    "SELECT name FROM customers WHERE id=?",
                    (sale["customer_id"],)
                ).fetchone()

        lines = [
            "              SHOPPING MARKET",
            "                    TAX INVOICE",
            "=" * 65,
            f"Invoice No: {invoice}",
            f"Date: {sale['sale_date']}",
            f"Customer: {customer['name'] if customer else 'Walk-in Customer'}",
            "-" * 65,
            f"{'Product':25} {'Qty':>6} {'Price':>10} {'GST':>7} {'Total':>12}"
        ]

        for item in items:
            lines.append(
                f"{item['product_name'][:25]:25} "
                f"{item['quantity']:>6g} "
                f"{item['price']:>10.2f} "
                f"{item['gst']:>6g}% "
                f"{item['total']:>12.2f}"
            )

        lines.extend([
            "-" * 65,
            f"Subtotal: ₹{sale['subtotal']:.2f}",
            f"Discount: ₹{sale['discount']:.2f}",
            f"GST: ₹{sale['gst_total']:.2f}",
            f"Grand Total: ₹{sale['grand_total']:.2f}",
            "=" * 65,
            "          THANK YOU FOR SHOPPING!"
        ])

        win = tk.Toplevel(self.root)
        win.title("Customer Invoice")
        win.geometry("750x550")

        text = tk.Text(win, font=("Courier New", 10))
        text.pack(fill="both", expand=True)
        text.insert("1.0", "\n".join(lines))
        text.config(state="disabled")

        ttk.Button(
            win,
            text="Save Invoice",
            command=lambda: self.save_invoice(invoice, lines)
        ).pack(pady=8)

    def save_invoice(self, invoice, lines):
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            initialfile=invoice + ".txt",
            filetypes=[("Text files", "*.txt")]
        )

        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))

            messagebox.showinfo("Saved", "Invoice saved successfully.")

    # ---------------- SALES REPORTS ----------------

    def create_report_tab(self):
        tab = ttk.Frame(self.tabs, padding=10)
        self.tabs.add(tab, text="Reports")

        ttk.Label(
            tab,
            text="Sales Reports",
            font=("Arial", 16, "bold")
        ).pack(anchor="w")

        buttons = ttk.Frame(tab)
        buttons.pack(fill="x", pady=5)

        ttk.Button(
            buttons, text="Refresh",
            command=self.refresh_reports
        ).pack(side="left", padx=5)

        ttk.Button(
            buttons, text="Export CSV",
            command=self.export_csv
        ).pack(side="left", padx=5)

        self.report_tree = self.create_tree(
            tab,
            ("invoice_no", "sale_date", "subtotal",
             "discount", "gst_total", "grand_total", "cashier")
        )

        self.refresh_reports()

    def refresh_reports(self):
        if not hasattr(self, "report_tree"):
            return

        self.report_tree.delete(
            *self.report_tree.get_children()
        )

        with connect() as con:
            rows = con.execute(
                "SELECT invoice_no,sale_date,subtotal,discount,"
                "gst_total,grand_total,cashier "
                "FROM sales ORDER BY id DESC"
            ).fetchall()

        for row in rows:
            self.report_tree.insert(
                "", "end", values=tuple(row)
            )

    def export_csv(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")]
        )

        if not path:
            return

        with connect() as con:
            rows = con.execute(
                "SELECT * FROM sales ORDER BY id DESC"
            ).fetchall()

        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)

            if rows:
                writer.writerow(rows[0].keys())
                writer.writerows([tuple(r) for r in rows])

        messagebox.showinfo("Export", "Sales report exported.")

    # ---------------- BACKUP ----------------

    def create_backup_tab(self):
        tab = ttk.Frame(self.tabs, padding=20)
        self.tabs.add(tab, text="Backup")

        ttk.Label(
            tab,
            text="Database Backup and Recovery",
            font=("Arial", 16, "bold")
        ).pack(anchor="w", pady=10)

        ttk.Button(
            tab,
            text="Create Database Backup",
            command=self.backup_database
        ).pack(anchor="w", pady=8)

        ttk.Button(
            tab,
            text="Restore Database Backup",
            command=self.restore_database
        ).pack(anchor="w", pady=8)

    def backup_database(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".db",
            initialfile="shopping_market_backup.db"
        )

        if path:
            with connect() as source:
                destination = sqlite3.connect(path)
                try:
                    source.backup(destination)
                finally:
                    destination.close()

            messagebox.showinfo("Backup", "Backup created successfully.")

    def restore_database(self):
        path = filedialog.askopenfilename(
            filetypes=[("SQLite Database", "*.db")]
        )

        if not path:
            return

        if not messagebox.askyesno(
            "Confirm",
            "This will replace current database. Continue?"
        ):
            return

        try:
            with sqlite3.connect(path) as source:
                with connect() as target:
                    source.backup(target)

            messagebox.showinfo(
                "Restore",
                "Database restored. Please restart the application."
            )

        except Exception as e:
            messagebox.showerror("Restore Error", str(e))


# ---------------- START APPLICATION ----------------

if __name__ == "__main__":
    initialize_database()

    root = tk.Tk()
    app = ShoppingMarket(root)
    root.mainloop()
