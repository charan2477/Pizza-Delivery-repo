import tkinter as tk
from tkinter import messagebox
from random import randint
from datetime import datetime, timedelta
import sqlite3

# --- Database setup --------------------------------------------------------
DB_FILE = "Pizza_delivery.db"
conn = sqlite3.connect(DB_FILE)
c = conn.cursor()

# Create tables if they do not exist
c.execute("""
CREATE TABLE IF NOT EXISTS Pizza(
    Order_no INTEGER PRIMARY KEY,
    Name TEXT,
    Address TEXT,
    PType INTEGER,
    Mobile TEXT,
    Email TEXT,
    TimeStamp TEXT
)
""")
c.execute("""
CREATE TABLE IF NOT EXISTS Canceled_Pizza AS
    SELECT * FROM Pizza WHERE 0
""")
c.execute("""
CREATE TABLE IF NOT EXISTS Served_Pizza AS
    SELECT * FROM Pizza WHERE 0
""")
c.execute("""
CREATE TABLE IF NOT EXISTS Pending_Pizza AS
    SELECT * FROM Pizza WHERE 0
""")
conn.commit()

# --- Helper utilities -----------------------------------------------------
def now_iso():
    return datetime.now().isoformat(timespec='seconds')

def minutes_since(iso_ts):
    """Return minutes elapsed between stored ISO timestamp and now."""
    try:
        t = datetime.fromisoformat(iso_ts)
        delta = datetime.now() - t
        return int(delta.total_seconds() // 60)
    except Exception:
        return None

def generate_order_id():
    """Generate a reasonably-unique order id (int)."""
    return randint(1000, 99999)

# --- GUI functions --------------------------------------------------------
def Order():
    """Place a new order window."""
    def ordernow():
        name = entername.get().strip()
        address = enteraddress.get().strip()
        ptype = var.get()
        mobile = entermob.get().strip()
        email = entermail.get().strip()

        # Validation
        if not (name and address and mobile and email and ptype in (1, 2, 3)):
            messagebox.showerror("Empty/Invalid Field", "Please fill all fields correctly.")
            return

        # Very simple mobile validation
        if not mobile.isdigit() or len(mobile) < 7:
            messagebox.showerror("Invalid Mobile", "Enter a valid mobile number (digits only).")
            return

        order_id = generate_order_id()
        ts = now_iso()

        try:
            c.execute(
                "INSERT INTO Pizza (Order_no, Name, Address, PType, Mobile, Email, TimeStamp) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (order_id, name, address, ptype, mobile, email, ts)
            )
            conn.commit()
        except Exception as e:
            messagebox.showerror("Database Error", f"Could not place order: {e}")
            return

        messagebox.showinfo("Order Placed", f"Your order id is: {order_id}")
        order.destroy()

    order = tk.Toplevel()
    order.title("Order Pizza")

    var = tk.IntVar(value=0)

    tk.Label(order, text="Order Pizza", bg="black", fg="white").grid(row=0, column=1, columnspan=3, pady=6)
    tk.Label(order, text="Name:").grid(row=1, column=0, sticky="e")
    entername = tk.Entry(order)
    entername.grid(row=1, column=1, columnspan=2)

    tk.Label(order, text="Address:").grid(row=2, column=0, sticky="e")
    enteraddress = tk.Entry(order)
    enteraddress.grid(row=2, column=1, columnspan=2)

    tk.Label(order, text="Pizza Type:").grid(row=3, column=0, sticky="e")
    tk.Radiobutton(order, text="Small (95/-)", value=1, variable=var).grid(row=3, column=1, sticky="w")
    tk.Radiobutton(order, text="Medium (195/-)", value=2, variable=var).grid(row=3, column=2, sticky="w")
    tk.Radiobutton(order, text="Big (295/-)", value=3, variable=var).grid(row=3, column=3, sticky="w")

    tk.Label(order, text="Mobile no:").grid(row=4, column=0, sticky="e")
    entermob = tk.Entry(order)
    entermob.grid(row=4, column=1, columnspan=2)

    tk.Label(order, text="Email id:").grid(row=5, column=0, sticky="e")
    entermail = tk.Entry(order)
    entermail.grid(row=5, column=1, columnspan=2)

    tk.Button(order, text="Order Now", bg="yellow", fg="blue", command=ordernow).grid(row=6, column=1, pady=8)

def Cancel():
    """Cancel an existing order by Order ID."""
    def cancel_now():
        order_text = enter_order.get().strip()
        name_text = enter_name.get().strip()
        if not order_text.isdigit() or not name_text:
            messagebox.showerror("Invalid", "Please enter a valid Order ID and Name.")
            return

        order_no = int(order_text)
        # Check if order exists and matches name
        c.execute("SELECT Name FROM Pizza WHERE Order_no = ?", (order_no,))
        row = c.fetchone()
        if row is None:
            messagebox.showinfo("Invalid Order id", "Order ID you entered is not correct")
            return

        db_name = row[0]
        if db_name.strip().lower() != name_text.strip().lower():
            messagebox.showerror("Mismatch", "Name doesn't match the order record.")
            return

        # Move to canceled table and delete from Pizza
        try:
            c.execute("INSERT INTO Canceled_Pizza SELECT * FROM Pizza WHERE Order_no = ?", (order_no,))
            c.execute("DELETE FROM Pizza WHERE Order_no = ?", (order_no,))
            conn.commit()
            messagebox.showinfo("Order Cancelled Successfully", "Your Order has been cancelled")
        except Exception as e:
            messagebox.showerror("DB Error", f"Could not cancel: {e}")
            return

        cancel.destroy()

    cancel = tk.Toplevel()
    cancel.title("Cancel Order")

    tk.Label(cancel, text="Cancel Order", bg="black", fg="white").grid(row=0, column=1, pady=6)
    tk.Label(cancel, text="Name:").grid(row=1, column=0, sticky="e")
    enter_name = tk.Entry(cancel)
    enter_name.grid(row=1, column=1)

    tk.Label(cancel, text="Order ID:").grid(row=2, column=0, sticky="e")
    enter_order = tk.Entry(cancel)
    enter_order.grid(row=2, column=1)

    tk.Button(cancel, text="Cancel Now", bg="yellow", fg="blue", command=cancel_now).grid(row=3, column=1, pady=8)

def Track():
    """Track order status based on minutes since order."""
    def track_now():
        order_text = enter_order.get().strip()
        if not order_text.isdigit():
            messagebox.showerror("Invalid", "Please enter a valid Order ID.")
            return

        order_no = int(order_text)
        c.execute("SELECT TimeStamp FROM Pizza WHERE Order_no = ?", (order_no,))
        row = c.fetchone()
        if row is None:
            messagebox.showinfo("Track Order", "Please enter a valid Order ID")
            return

        iso_ts = row[0]
        mins = minutes_since(iso_ts)
        if mins is None:
            messagebox.showerror("Error", "Stored timestamp is invalid.")
            return

        if mins <= 20:
            messagebox.showinfo("Track Order", "Your order is Preparing\nIt will be delivered within 20 minutes of order")
        else:
            messagebox.showinfo("Track Order", "Your order is Ready / Out for Delivery\nIt will be delivered soon")

        track.destroy()

    track = tk.Toplevel()
    track.title("Track Order")

    tk.Label(track, text="Track Order", bg="black", fg="white").grid(row=0, column=1, pady=6)
    tk.Label(track, text="Order ID:").grid(row=1, column=0, sticky="e")
    enter_order = tk.Entry(track)
    enter_order.grid(row=1, column=1)
    tk.Button(track, text="Track Now", bg="yellow", fg="blue", command=track_now).grid(row=2, column=1, pady=8)

def NewPizzaOrder():
    """Show recent and all orders (Vendor view)."""
    new_orders = tk.Toplevel()
    new_orders.title("New Pizza Orders")

    text = tk.Text(new_orders, height=20, width=100)
    text.pack(padx=6, pady=6)
    text.insert(tk.END, "                    ALL ORDERS\n\n")
    text.insert(tk.END, "ID | NAME | ADDRESS | TYPE | MOBILE | EMAIL | TIMESTAMP\n\n")

    for row in c.execute("SELECT * FROM Pizza ORDER BY TimeStamp DESC"):
        text.insert(tk.END, f"{row}\n")

def CanceledOrder():
    canceled_orders = tk.Toplevel()
    canceled_orders.title("Canceled Orders")

    text = tk.Text(canceled_orders, height=20, width=100)
    text.pack(padx=6, pady=6)
    text.insert(tk.END, "                 CANCELED ORDERS\n\n")
    text.insert(tk.END, "ID | NAME | ADDRESS | TYPE | MOBILE | EMAIL | TIMESTAMP\n\n")

    for row in c.execute("SELECT * FROM Canceled_Pizza ORDER BY TimeStamp DESC"):
        text.insert(tk.END, f"{row}\n")

def ServedOrder():
    """Mark orders as served if older than 20 minutes and show them."""
    # Move eligible orders to Served_Pizza
    for row in c.execute("SELECT Order_no, TimeStamp FROM Pizza"):
        order_no, iso_ts = row
        mins = minutes_since(iso_ts)
        if mins is not None and mins > 20:
            c.execute("INSERT INTO Served_Pizza SELECT * FROM Pizza WHERE Order_no = ?", (order_no,))
            c.execute("DELETE FROM Pizza WHERE Order_no = ?", (order_no,))
    conn.commit()

    served = tk.Toplevel()
    served.title("Served Orders")
    text = tk.Text(served, height=20, width=100)
    text.pack(padx=6, pady=6)
    text.insert(tk.END, "                 SERVED ORDERS\n\n")
    text.insert(tk.END, "ID | NAME | ADDRESS | TYPE | MOBILE | EMAIL | TIMESTAMP\n\n")

    for row in c.execute("SELECT * FROM Served_Pizza ORDER BY TimeStamp DESC"):
        text.insert(tk.END, f"{row}\n")

def PendingOrder():
    """Show orders still pending (<=20 minutes)."""
    # Populate Pending_Pizza (clear then insert)
    c.execute("DELETE FROM Pending_Pizza")
    for row in c.execute("SELECT * FROM Pizza"):
        order_no, name, address, ptype, mobile, email, iso_ts = row
        mins = minutes_since(iso_ts)
        if mins is not None and mins <= 20:
            c.execute("INSERT INTO Pending_Pizza SELECT * FROM Pizza WHERE Order_no = ?", (order_no,))
    conn.commit()

    pending = tk.Toplevel()
    pending.title("Pending Orders")
    text = tk.Text(pending, height=20, width=100)
    text.pack(padx=6, pady=6)
    text.insert(tk.END, "                 PENDING ORDERS\n\n")
    text.insert(tk.END, "ID | NAME | ADDRESS | TYPE | MOBILE | EMAIL | TIMESTAMP\n\n")
    for row in c.execute("SELECT * FROM Pending_Pizza ORDER BY TimeStamp DESC"):
        text.insert(tk.END, f"{row}\n")

# --- Main windows for Customer / Vendor -----------------------------------
def Customer():
    cust_window = tk.Toplevel()
    cust_window.title("Customer")

    tk.Label(cust_window, text="Customer", fg="white", bg="black").grid(row=0, column=1, pady=6)
    tk.Button(cust_window, text="Order Pizza", bg="light blue", width=15, height=3, command=Order).grid(row=1, column=0, padx=8, pady=6)
    tk.Button(cust_window, text="Cancel Order", bg="light blue", width=15, height=3, command=Cancel).grid(row=1, column=1, padx=8, pady=6)
    tk.Button(cust_window, text="Track Order", bg="light blue", width=15, height=3, command=Track).grid(row=1, column=2, padx=8, pady=6)

def Vendor():
    ven_window = tk.Toplevel()
    ven_window.title("Vendor")

    tk.Label(ven_window, text="Vendor", fg="white", bg="black").grid(row=0, column=1, pady=6)
    tk.Button(ven_window, text="New Pizza Order", bg="light blue", width=20, height=3, command=NewPizzaOrder).grid(row=1, column=0, padx=8, pady=6)
    tk.Button(ven_window, text="Canceled Order", bg="light blue", width=20, height=3, command=CanceledOrder).grid(row=1, column=1, padx=8, pady=6)
    tk.Button(ven_window, text="Served Order", bg="light blue", width=20, height=3, command=ServedOrder).grid(row=2, column=0, padx=8, pady=6)
    tk.Button(ven_window, text="Pending Order", bg="light blue", width=20, height=3, command=PendingOrder).grid(row=2, column=1, padx=8, pady=6)

# --- Main launcher --------------------------------------------------------
def main():
    root = tk.Tk()
    root.title("Pizza Delivery System")

    tk.Button(root, text="Customer", bg="light green", width=15, height=3, command=Customer).grid(row=0, column=0, padx=12, pady=12)
    tk.Button(root, text="Vendor", bg="light green", width=15, height=3, command=Vendor).grid(row=0, column=1, padx=12, pady=12)

    root.mainloop()
    # close DB on exit
    conn.close()

if __name__ == "__main__":
    main()