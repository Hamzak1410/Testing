import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import json
import datetime
import os
import sqlite3
#from PIL import Image, ImageTk
#import barcode
#from barcode.writer import ImageWriter
import random
import string

class SupermarketPOS:
    def __init__(self, root):
        self.root = root
        self.root.title("Advanced Supermarket POS System")
        self.root.geometry("1400x900")
        self.root.configure(bg='#2c3e50')
        
        # Initialize database
        self.init_database()
        
        # Current transaction
        self.current_transaction = []
        self.total_amount = 0.0
        
        # Create main frame
        self.create_main_frame()
        
        # Load inventory
        self.load_inventory()
        
        # Update display
        self.update_inventory_display()
        self.update_receipt_preview()

    def init_database(self):
        """Initialize SQLite database for better performance"""
        self.conn = sqlite3.connect('supermarket.db')
        self.cursor = self.conn.cursor()
        
        # Create tables
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                barcode TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                price REAL NOT NULL,
                quantity INTEGER NOT NULL,
                category TEXT,
                min_stock INTEGER DEFAULT 10
            )
        ''')
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id TEXT,
                timestamp TEXT,
                total_amount REAL,
                payment_method TEXT,
                items TEXT
            )
        ''')
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS inventory_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                barcode TEXT,
                product_name TEXT,
                change_type TEXT,
                quantity_change INTEGER,
                new_quantity INTEGER
            )
        ''')
        
        self.conn.commit()
        
        # Insert sample data if empty
        self.cursor.execute("SELECT COUNT(*) FROM products")
        if self.cursor.fetchone()[0] == 0:
            self.insert_sample_data()

    def insert_sample_data(self):
        """Insert sample products"""
        sample_products = [
            ('123456789012', 'Milk 1L', 2.50, 50, 'Dairy'),
            ('234567890123', 'Bread Whole Wheat', 3.25, 30, 'Bakery'),
            ('345678901234', 'Eggs Large 12pk', 4.75, 40, 'Dairy'),
            ('456789012345', 'Apple Red Delicious', 0.75, 100, 'Produce'),
            ('567890123456', 'Chicken Breast 1kg', 12.99, 25, 'Meat'),
            ('678901234567', 'Coca-Cola 2L', 2.25, 60, 'Beverages'),
            ('789012345678', 'Toothpaste', 3.50, 35, 'Personal Care'),
            ('890123456789', 'Rice Basmati 1kg', 5.99, 45, 'Grains'),
            ('901234567890', 'Shampoo', 6.75, 20, 'Personal Care'),
            ('012345678901', 'Coffee Ground 500g', 8.99, 30, 'Beverages')
        ]
        
        for product in sample_products:
            self.cursor.execute('''
                INSERT OR REPLACE INTO products 
                (barcode, name, price, quantity, category)
                VALUES (?, ?, ?, ?, ?)
            ''', product)
        
        self.conn.commit()

    def create_main_frame(self):
        """Create the main application interface"""
        # Header
        header_frame = tk.Frame(self.root, bg='#34495e', height=80)
        header_frame.pack(fill='x', padx=10, pady=5)
        header_frame.pack_propagate(False)
        
        title_label = tk.Label(header_frame, text="SUPERMARKET POS SYSTEM", 
                              font=('Arial', 24, 'bold'), 
                              fg='white', bg='#34495e')
        title_label.pack(pady=20)
        
        # Main content frame
        main_content = tk.Frame(self.root, bg='#2c3e50')
        main_content.pack(fill='both', expand=True, padx=10, pady=5)
        
        # Left side - Product search and inventory
        left_frame = tk.Frame(main_content, bg='#34495e')
        left_frame.pack(side='left', fill='both', expand=True, padx=(0, 5))
        
        # Right side - Cart and checkout
        right_frame = tk.Frame(main_content, bg='#34495e')
        right_frame.pack(side='right', fill='both', expand=True, padx=(5, 0))
        
        # Create left side widgets
        self.create_left_side(left_frame)
        
        # Create right side widgets
        self.create_right_side(right_frame)

    def create_left_side(self, parent):
        """Create left side with product search and inventory"""
        # Search frame
        search_frame = tk.Frame(parent, bg='#34495e')
        search_frame.pack(fill='x', padx=10, pady=10)
        
        tk.Label(search_frame, text="Search Products:", 
                font=('Arial', 12, 'bold'), 
                fg='white', bg='#34495e').pack(side='left')
        
        self.search_var = tk.StringVar()
        self.search_var.trace('w', self.on_search)
        search_entry = tk.Entry(search_frame, textvariable=self.search_var, 
                               font=('Arial', 12), width=30)
        search_entry.pack(side='left', padx=10)
        
        # Barcode entry
        barcode_frame = tk.Frame(parent, bg='#34495e')
        barcode_frame.pack(fill='x', padx=10, pady=5)
        
        tk.Label(barcode_frame, text="Scan Barcode:", 
                font=('Arial', 12, 'bold'), 
                fg='white', bg='#34495e').pack(side='left')
        
        self.barcode_var = tk.StringVar()
        barcode_entry = tk.Entry(barcode_frame, textvariable=self.barcode_var, 
                                font=('Arial', 12), width=20)
        barcode_entry.pack(side='left', padx=10)
        barcode_entry.bind('<Return>', self.add_by_barcode)
        
        # Category filter
        category_frame = tk.Frame(parent, bg='#34495e')
        category_frame.pack(fill='x', padx=10, pady=5)
        
        tk.Label(category_frame, text="Category:", 
                font=('Arial', 12, 'bold'), 
                fg='white', bg='#34495e').pack(side='left')
        
        self.category_var = tk.StringVar(value="All")
        categories = ["All", "Dairy", "Bakery", "Produce", "Meat", "Beverages", 
                     "Personal Care", "Grains"]
        category_combo = ttk.Combobox(category_frame, textvariable=self.category_var,
                                     values=categories, state='readonly', width=15)
        category_combo.pack(side='left', padx=10)
        category_combo.bind('<<ComboboxSelected>>', self.on_category_change)
        
        # Products display
        products_frame = tk.Frame(parent, bg='#34495e')
        products_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Treeview for products
        columns = ('Barcode', 'Name', 'Price', 'Stock', 'Category')
        self.products_tree = ttk.Treeview(products_frame, columns=columns, 
                                         show='headings', height=15)
        
        # Define headings
        for col in columns:
            self.products_tree.heading(col, text=col)
            self.products_tree.column(col, width=120)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(products_frame, orient='vertical', 
                                 command=self.products_tree.yview)
        self.products_tree.configure(yscrollcommand=scrollbar.set)
        
        self.products_tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # Bind double click to add product
        self.products_tree.bind('<Double-1>', self.add_selected_product)

    def create_right_side(self, parent):
        """Create right side with cart and checkout"""
        # Cart frame
        cart_frame = tk.Frame(parent, bg='#34495e')
        cart_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        tk.Label(cart_frame, text="Shopping Cart", 
                font=('Arial', 16, 'bold'), 
                fg='white', bg='#34495e').pack()
        
        # Cart treeview
        cart_columns = ('Product', 'Price', 'Qty', 'Subtotal')
        self.cart_tree = ttk.Treeview(cart_frame, columns=cart_columns, 
                                     show='headings', height=10)
        
        for col in cart_columns:
            self.cart_tree.heading(col, text=col)
            self.cart_tree.column(col, width=100)
        
        cart_scrollbar = ttk.Scrollbar(cart_frame, orient='vertical', 
                                      command=self.cart_tree.yview)
        self.cart_tree.configure(yscrollcommand=cart_scrollbar.set)
        
        self.cart_tree.pack(side='left', fill='both', expand=True)
        cart_scrollbar.pack(side='right', fill='y')
        
        # Cart controls
        cart_controls = tk.Frame(cart_frame, bg='#34495e')
        cart_controls.pack(fill='x', pady=5)
        
        tk.Button(cart_controls, text="Remove Item", 
                 command=self.remove_item, bg='#e74c3c', fg='white',
                 font=('Arial', 10)).pack(side='left', padx=5)
        
        tk.Button(cart_controls, text="Clear Cart", 
                 command=self.clear_cart, bg='#e67e22', fg='white',
                 font=('Arial', 10)).pack(side='left', padx=5)
        
        # Total frame
        total_frame = tk.Frame(parent, bg='#34495e')
        total_frame.pack(fill='x', padx=10, pady=5)
        
        self.total_label = tk.Label(total_frame, text="Total: $0.00", 
                                   font=('Arial', 18, 'bold'), 
                                   fg='#2ecc71', bg='#34495e')
        self.total_label.pack()
        
        # Payment methods
        payment_frame = tk.Frame(parent, bg='#34495e')
        payment_frame.pack(fill='x', padx=10, pady=10)
        
        tk.Label(payment_frame, text="Payment Method:", 
                font=('Arial', 12, 'bold'), 
                fg='white', bg='#34495e').pack()
        
        self.payment_var = tk.StringVar(value="Cash")
        payment_methods = [("Cash", "Cash"), ("Credit Card", "Credit Card"), 
                          ("Debit Card", "Debit Card"), ("Mobile Payment", "Mobile Payment")]
        
        for text, value in payment_methods:
            tk.Radiobutton(payment_frame, text=text, variable=self.payment_var,
                          value=value, bg='#34495e', fg='white',
                          selectcolor='#2c3e50').pack(anchor='w')
        
        # Checkout button
        checkout_btn = tk.Button(parent, text="PROCESS PAYMENT", 
                                command=self.process_payment,
                                font=('Arial', 14, 'bold'), 
                                bg='#27ae60', fg='white', 
                                height=2, width=20)
        checkout_btn.pack(pady=10)
        
        # Receipt preview
        receipt_frame = tk.Frame(parent, bg='#34495e')
        receipt_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        tk.Label(receipt_frame, text="Receipt Preview", 
                font=('Arial', 12, 'bold'), 
                fg='white', bg='#34495e').pack()
        
        self.receipt_text = scrolledtext.ScrolledText(receipt_frame, 
                                                     height=8, 
                                                     font=('Courier', 10),
                                                     bg='white', fg='black')
        self.receipt_text.pack(fill='both', expand=True)

    def load_inventory(self):
        """Load inventory from database"""
        self.inventory = {}
        self.cursor.execute("SELECT * FROM products")
        for row in self.cursor.fetchall():
            barcode, name, price, quantity, category, min_stock = row
            self.inventory[barcode] = {
                'name': name,
                'price': price,
                'quantity': quantity,
                'category': category,
                'min_stock': min_stock
            }

    def update_inventory_display(self):
        """Update products treeview"""
        # Clear existing items
        for item in self.products_tree.get_children():
            self.products_tree.delete(item)
        
        # Add products
        for barcode, product in self.inventory.items():
            stock_color = ""
            if product['quantity'] <= product['min_stock']:
                stock_color = "red"
            elif product['quantity'] <= product['min_stock'] * 2:
                stock_color = "orange"
            
            self.products_tree.insert('', 'end', values=(
                barcode, product['name'], f"${product['price']:.2f}", 
                product['quantity'], product['category']
            ))
            
            # Color low stock items
            if stock_color:
                children = self.products_tree.get_children()
                if children:
                    last_item = children[-1]
                    self.products_tree.set(last_item, 'Stock', product['quantity'])

    def on_search(self, *args):
        """Handle search functionality"""
        search_term = self.search_var.get().lower()
        category_filter = self.category_var.get()
        
        # Clear existing items
        for item in self.products_tree.get_children():
            self.products_tree.delete(item)
        
        # Filter and add products
        for barcode, product in self.inventory.items():
            if (search_term in product['name'].lower() or 
                search_term in barcode) and \
               (category_filter == "All" or product['category'] == category_filter):
                
                self.products_tree.insert('', 'end', values=(
                    barcode, product['name'], f"${product['price']:.2f}", 
                    product['quantity'], product['category']
                ))

    def on_category_change(self, event):
        """Handle category filter change"""
        self.on_search()

    def add_selected_product(self, event):
        """Add selected product to cart"""
        selection = self.products_tree.selection()
        if selection:
            item = self.products_tree.item(selection[0])
            barcode = item['values'][0]
            self.add_to_cart(barcode)

    def add_by_barcode(self, event):
        """Add product to cart by barcode"""
        barcode = self.barcode_var.get().strip()
        if barcode in self.inventory:
            self.add_to_cart(barcode)
            self.barcode_var.set("")
        else:
            messagebox.showerror("Error", "Product not found!")

    def add_to_cart(self, barcode):
        """Add product to shopping cart"""
        product = self.inventory[barcode]
        
        # Check if already in cart
        for item in self.cart_tree.get_children():
            cart_item = self.cart_tree.item(item)
            if cart_item['values'][0] == product['name']:
                # Update quantity
                new_qty = cart_item['values'][2] + 1
                subtotal = new_qty * product['price']
                self.cart_tree.item(item, values=(
                    product['name'], f"${product['price']:.2f}", 
                    new_qty, f"${subtotal:.2f}"
                ))
                break
        else:
            # Add new item
            subtotal = product['price']
            self.cart_tree.insert('', 'end', values=(
                product['name'], f"${product['price']:.2f}", 
                1, f"${subtotal:.2f}"
            ))
        
        # Add to current transaction
        self.current_transaction.append({
            'barcode': barcode,
            'name': product['name'],
            'price': product['price'],
            'quantity': 1
        })
        
        self.update_totals()
        self.update_receipt_preview()

    def remove_item(self):
        """Remove selected item from cart"""
        selection = self.cart_tree.selection()
        if selection:
            item = self.cart_tree.item(selection[0])
            product_name = item['values'][0]
            
            # Find and remove from current transaction
            for i, trans_item in enumerate(self.current_transaction):
                if trans_item['name'] == product_name:
                    if trans_item['quantity'] > 1:
                        trans_item['quantity'] -= 1
                    else:
                        self.current_transaction.pop(i)
                    break
            
            self.cart_tree.delete(selection[0])
            self.update_totals()
            self.update_receipt_preview()

    def clear_cart(self):
        """Clear entire cart"""
        self.cart_tree.delete(*self.cart_tree.get_children())
        self.current_transaction.clear()
        self.update_totals()
        self.update_receipt_preview()

    def update_totals(self):
        """Update total amount"""
        self.total_amount = sum(item['price'] * item['quantity'] 
                               for item in self.current_transaction)
        self.total_label.config(text=f"Total: ${self.total_amount:.2f}")

    def update_receipt_preview(self):
        """Update receipt preview"""
        receipt = "=== SUPERMARKET RECEIPT ===\n"
        receipt += f"Date: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        receipt += "-" * 40 + "\n"
        
        for item in self.current_transaction:
            line_total = item['price'] * item['quantity']
            receipt += f"{item['name'][:20]:20} ${line_total:7.2f}\n"
            receipt += f"  {item['quantity']} x ${item['price']:.2f}\n"
        
        receipt += "-" * 40 + "\n"
        receipt += f"TOTAL: ${self.total_amount:26.2f}\n"
        receipt += f"Payment: {self.payment_var.get()}\n"
        receipt += "=" * 40 + "\n"
        receipt += "Thank you for shopping with us!\n"
        
        self.receipt_text.delete('1.0', tk.END)
        self.receipt_text.insert('1.0', receipt)

    def process_payment(self):
        """Process the payment and complete transaction"""
        if not self.current_transaction:
            messagebox.showwarning("Warning", "Cart is empty!")
            return
        
        # Update inventory
        for item in self.current_transaction:
            barcode = item['barcode']
            quantity_sold = item['quantity']
            
            # Update database
            self.cursor.execute('''
                UPDATE products SET quantity = quantity - ? 
                WHERE barcode = ?
            ''', (quantity_sold, barcode))
            
            # Log inventory change
            self.cursor.execute('''
                INSERT INTO inventory_log 
                (timestamp, barcode, product_name, change_type, quantity_change, new_quantity)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                datetime.datetime.now().isoformat(),
                barcode,
                item['name'],
                'SALE',
                -quantity_sold,
                self.inventory[barcode]['quantity'] - quantity_sold
            ))
            
            # Update local inventory
            self.inventory[barcode]['quantity'] -= quantity_sold
        
        # Save transaction
        transaction_id = ''.join(random.choices(string.digits, k=8))
        self.cursor.execute('''
            INSERT INTO transactions 
            (transaction_id, timestamp, total_amount, payment_method, items)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            transaction_id,
            datetime.datetime.now().isoformat(),
            self.total_amount,
            self.payment_var.get(),
            json.dumps(self.current_transaction)
        ))
        
        self.conn.commit()
        
        # Show success message
        messagebox.showinfo("Success", 
                          f"Payment processed successfully!\n"
                          f"Transaction ID: {transaction_id}\n"
                          f"Amount: ${self.total_amount:.2f}")
        
        # Print receipt (simulated)
        self.print_receipt(transaction_id)
        
        # Reset for next transaction
        self.clear_cart()
        self.update_inventory_display()

    def print_receipt(self, transaction_id):
        """Generate and save receipt"""
        receipt_content = self.receipt_text.get('1.0', tk.END)
        
        # Save to file
        filename = f"receipt_{transaction_id}.txt"
        with open(filename, 'w') as f:
            f.write(receipt_content)
        
        print(f"Receipt saved as: {filename}")

    def generate_barcode(self, product_code, product_name):
        """Generate barcode image"""
        try:
            # Create barcode
            barcode_class = barcode.get_barcode_class('code128')
            barcode_image = barcode_class(product_code, writer=ImageWriter())
            
            # Save barcode
            filename = f"barcodes/{product_code}"
            barcode_image.save(filename)
            
            return filename
        except Exception as e:
            print(f"Error generating barcode: {e}")
            return None

    def show_inventory_report(self):
        """Show inventory management window"""
        report_window = tk.Toplevel(self.root)
        report_window.title("Inventory Management")
        report_window.geometry("800x600")
        
        # Create inventory report interface
        frame = tk.Frame(report_window)
        frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Low stock warning
        low_stock_frame = tk.LabelFrame(frame, text="Low Stock Alert", font=('Arial', 12, 'bold'))
        low_stock_frame.pack(fill='x', pady=5)
        
        low_stock_text = scrolledtext.ScrolledText(low_stock_frame, height=8)
        low_stock_text.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Populate low stock items
        low_stock_items = []
        for barcode, product in self.inventory.items():
            if product['quantity'] <= product['min_stock']:
                low_stock_items.append(
                    f"{product['name']} - Current: {product['quantity']}, "
                    f"Min: {product['min_stock']}"
                )
        
        if low_stock_items:
            low_stock_text.insert('1.0', '\n'.join(low_stock_items))
        else:
            low_stock_text.insert('1.0', "No low stock items")
        
        low_stock_text.config(state='disabled')
        
        # Add product frame
        add_frame = tk.LabelFrame(frame, text="Add/Update Product", font=('Arial', 12, 'bold'))
        add_frame.pack(fill='x', pady=5)
        
        # Add product form
        tk.Label(add_frame, text="Barcode:").grid(row=0, column=0, sticky='w', padx=5, pady=2)
        barcode_entry = tk.Entry(add_frame, width=20)
        barcode_entry.grid(row=0, column=1, padx=5, pady=2)
        
        tk.Label(add_frame, text="Name:").grid(row=1, column=0, sticky='w', padx=5, pady=2)
        name_entry = tk.Entry(add_frame, width=30)
        name_entry.grid(row=1, column=1, padx=5, pady=2)
        
        tk.Label(add_frame, text="Price:").grid(row=2, column=0, sticky='w', padx=5, pady=2)
        price_entry = tk.Entry(add_frame, width=15)
        price_entry.grid(row=2, column=1, padx=5, pady=2)
        
        tk.Label(add_frame, text="Quantity:").grid(row=3, column=0, sticky='w', padx=5, pady=2)
        qty_entry = tk.Entry(add_frame, width=15)
        qty_entry.grid(row=3, column=1, padx=5, pady=2)
        
        tk.Label(add_frame, text="Category:").grid(row=4, column=0, sticky='w', padx=5, pady=2)
        category_entry = tk.Entry(add_frame, width=20)
        category_entry.grid(row=4, column=1, padx=5, pady=2)
        
        def save_product():
            """Save new or updated product"""
            try:
                barcode = barcode_entry.get().strip()
                name = name_entry.get().strip()
                price = float(price_entry.get())
                quantity = int(qty_entry.get())
                category = category_entry.get().strip()
                
                self.cursor.execute('''
                    INSERT OR REPLACE INTO products 
                    (barcode, name, price, quantity, category)
                    VALUES (?, ?, ?, ?, ?)
                ''', (barcode, name, price, quantity, category))
                
                self.conn.commit()
                self.load_inventory()
                self.update_inventory_display()
                
                messagebox.showinfo("Success", "Product saved successfully!")
                
                # Clear form
                barcode_entry.delete(0, tk.END)
                name_entry.delete(0, tk.END)
                price_entry.delete(0, tk.END)
                qty_entry.delete(0, tk.END)
                category_entry.delete(0, tk.END)
                
            except ValueError:
                messagebox.showerror("Error", "Please enter valid price and quantity!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save product: {e}")
        
        save_btn = tk.Button(add_frame, text="Save Product", 
                           command=save_product, bg='#3498db', fg='white')
        save_btn.grid(row=5, column=0, columnspan=2, pady=10)

def main():
    # Create barcodes directory
    os.makedirs('barcodes', exist_ok=True)
    
    root = tk.Tk()
    app = SupermarketPOS(root)
    
    # Add inventory management button to main window
    inventory_btn = tk.Button(root, text="Inventory Management", 
                            command=app.show_inventory_report,
                            bg='#8e44ad', fg='white', font=('Arial', 12))
    inventory_btn.place(x=10, y=10)
    
    root.mainloop()

if __name__ == "__main__":
    main()