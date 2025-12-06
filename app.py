import streamlit as st
import google.generativeai as genai
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date
import json
import os
import sqlite3
import hashlib
import base64
from dotenv import load_dotenv
from PIL import Image
import io

# Load environment variables
load_dotenv()

# Configure Streamlit page
st.set_page_config(
    page_title="KiraKira POS Pro",
    page_icon="🦁",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Glassmorphism CSS Theme
st.markdown("""
    <style>
    .main {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        color: #2c3e50;
    }
    .stButton>button {
        width: 100%;
        height: 50px;
        font-size: 16px;
        font-weight: 600;
        background: rgba(255, 215, 0, 0.8);
        backdrop-filter: blur(10px);
        color: #1a1a1a;
        border: 1px solid rgba(255, 215, 0, 0.3);
        border-radius: 15px;
        margin: 5px 0;
        box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.37);
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        background: rgba(255, 215, 0, 1);
        transform: translateY(-2px);
        box-shadow: 0 12px 40px 0 rgba(31, 38, 135, 0.5);
    }
    .stTextInput>div>div>input, .stNumberInput>div>div>input {
        font-size: 16px;
        padding: 12px;
        background: rgba(255, 255, 255, 0.7);
        backdrop-filter: blur(10px);
        color: #2c3e50;
        border: 1px solid rgba(255, 255, 255, 0.3);
        border-radius: 12px;
        box-shadow: 0 4px 16px 0 rgba(31, 38, 135, 0.2);
    }
    .product-card {
        background: rgba(255, 255, 255, 0.8);
        backdrop-filter: blur(10px);
        border-radius: 20px;
        padding: 15px;
        border: 1px solid rgba(255, 255, 255, 0.3);
        box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.37);
        transition: all 0.3s ease;
        cursor: pointer;
        text-align: center;
    }
    .product-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 12px 40px 0 rgba(31, 38, 135, 0.5);
    }
    .metric-card {
        background: rgba(255, 255, 255, 0.7);
        backdrop-filter: blur(10px);
        padding: 20px;
        border-radius: 15px;
        border: 1px solid rgba(255, 255, 255, 0.3);
        box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.37);
        text-align: center;
    }
    h1, h2, h3 {
        color: #2c3e50;
    }
    .stDataFrame {
        background: rgba(255, 255, 255, 0.7);
        backdrop-filter: blur(10px);
        border-radius: 15px;
    }
    .login-container {
        background: rgba(255, 255, 255, 0.8);
        backdrop-filter: blur(10px);
        border-radius: 20px;
        padding: 40px;
        border: 1px solid rgba(255, 255, 255, 0.3);
        box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.37);
        max-width: 400px;
        margin: 100px auto;
    }
    [data-testid="stSidebar"] {
        background: rgba(255, 255, 255, 0.7);
        backdrop-filter: blur(10px);
    }
    .audio-recorder-button {
        background: linear-gradient(135deg, #ff6b6b 0%, #ee5a6f 100%);
        border-radius: 50%;
        padding: 20px;
        color: white;
        border: 3px solid white;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2);
    }
    </style>
""", unsafe_allow_html=True)

# Database Functions
def init_db():
    """Initialize database and create tables if they don't exist"""
    conn = sqlite3.connect('pos_system.db', check_same_thread=False)
    c = conn.cursor()
    
    # Create users table
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (username TEXT PRIMARY KEY, password TEXT, role TEXT)''')
    
    # Create categories table
    c.execute('''CREATE TABLE IF NOT EXISTS categories
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE)''')
    
    # Create products table with category_id
    c.execute('''CREATE TABLE IF NOT EXISTS products
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, price REAL, 
                  image_data BLOB, category_id INTEGER, 
                  FOREIGN KEY(category_id) REFERENCES categories(id))''')
    
    # Create promo_codes table
    c.execute('''CREATE TABLE IF NOT EXISTS promo_codes
                 (code TEXT PRIMARY KEY, discount_type TEXT, value REAL, active INTEGER)''')
    
    # Create shop_info table
    c.execute('''CREATE TABLE IF NOT EXISTS shop_info
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, phone TEXT, 
                  address TEXT, hours TEXT, links TEXT, banner_image BLOB)''')
    
    # Create transactions table
    c.execute('''CREATE TABLE IF NOT EXISTS transactions
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT, type TEXT, 
                  items_json TEXT, total_amount REAL, payment_method TEXT, status TEXT,
                  delivery_address TEXT, customer_phone TEXT, delivery_fee REAL,
                  distance_km REAL, order_type TEXT, customer_name TEXT)''')
    
    # Add new columns to existing table if they don't exist (for migration)
    try:
        c.execute('ALTER TABLE transactions ADD COLUMN delivery_address TEXT')
    except sqlite3.OperationalError:
        pass
    try:
        c.execute('ALTER TABLE transactions ADD COLUMN customer_phone TEXT')
    except sqlite3.OperationalError:
        pass
    try:
        c.execute('ALTER TABLE transactions ADD COLUMN delivery_fee REAL')
    except sqlite3.OperationalError:
        pass
    try:
        c.execute('ALTER TABLE transactions ADD COLUMN distance_km REAL')
    except sqlite3.OperationalError:
        pass
    try:
        c.execute('ALTER TABLE transactions ADD COLUMN order_type TEXT')
    except sqlite3.OperationalError:
        pass
    try:
        c.execute('ALTER TABLE transactions ADD COLUMN customer_name TEXT')
    except sqlite3.OperationalError:
        pass
    try:
        c.execute('ALTER TABLE transactions ADD COLUMN payment_proof TEXT')
    except sqlite3.OperationalError:
        pass
    try:
        c.execute('ALTER TABLE transactions ADD COLUMN remarks TEXT')
    except sqlite3.OperationalError:
        pass
    
    # Check if shop_info table is empty, create default shop info
    c.execute('SELECT COUNT(*) FROM shop_info')
    if c.fetchone()[0] == 0:
        c.execute('''INSERT INTO shop_info (name, phone, address, hours, links, banner_image) 
                     VALUES (?, ?, ?, ?, ?, ?)''',
                  ('KiraKira Shop', '012-3456789', '123 Jalan Tech, KL', '9 AM - 9 PM', 'FB/Insta', None))
        conn.commit()
    
    # Check if users table is empty, create default users
    c.execute('SELECT COUNT(*) FROM users')
    if c.fetchone()[0] == 0:
        # Create default admin user (password: admin123)
        admin_password_hash = hashlib.sha256('admin123'.encode()).hexdigest()
        c.execute('INSERT INTO users (username, password, role) VALUES (?, ?, ?)',
                  ('admin', admin_password_hash, 'Owner'))
        
        # Create default staff user (password: staff123)
        staff_password_hash = hashlib.sha256('staff123'.encode()).hexdigest()
        c.execute('INSERT INTO users (username, password, role) VALUES (?, ?, ?)',
                  ('staff', staff_password_hash, 'Employee'))
        
        conn.commit()
    
    # Check if categories table is empty, create default categories
    c.execute('SELECT COUNT(*) FROM categories')
    if c.fetchone()[0] == 0:
        default_categories = ['Main Dish', 'Beverage', 'Snack', 'Dessert']
        for cat_name in default_categories:
            c.execute('INSERT INTO categories (name) VALUES (?)', (cat_name,))
        conn.commit()
    
    conn.close()

def get_db_connection():
    """Get database connection with check_same_thread=False"""
    return sqlite3.connect('pos_system.db', check_same_thread=False)

def hash_password(password):
    """Hash password using SHA256"""
    return hashlib.sha256(password.encode()).hexdigest()

def verify_user(username, password):
    """Verify user credentials"""
    conn = get_db_connection()
    c = conn.cursor()
    password_hash = hash_password(password)
    c.execute('SELECT role FROM users WHERE username=? AND password=?', 
              (username, password_hash))
    result = c.fetchone()
    conn.close()
    return result[0] if result else None

def register_user(username, password, role):
    """Register a new user"""
    conn = get_db_connection()
    c = conn.cursor()
    
    # Check if username already exists
    c.execute('SELECT username FROM users WHERE username=?', (username,))
    if c.fetchone():
        conn.close()
        return False, "Username already exists"
    
    # Insert new user
    try:
        password_hash = hash_password(password)
        c.execute('INSERT INTO users (username, password, role) VALUES (?, ?, ?)',
                  (username, password_hash, role))
        conn.commit()
        conn.close()
        return True, "Account created successfully!"
    except Exception as e:
        conn.close()
        return False, f"Error: {str(e)}"

def get_categories():
    """Get all categories from database"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('SELECT id, name FROM categories ORDER BY name')
    categories = c.fetchall()
    conn.close()
    return categories

def add_category(name):
    """Add a new category to database"""
    conn = get_db_connection()
    c = conn.cursor()
    try:
        c.execute('INSERT INTO categories (name) VALUES (?)', (name,))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False

def delete_category(category_id):
    """Delete a category from database"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('DELETE FROM categories WHERE id=?', (category_id,))
    conn.commit()
    conn.close()

def get_products(category_id=None):
    """Get all products from database, optionally filtered by category"""
    conn = get_db_connection()
    c = conn.cursor()
    if category_id:
        c.execute('SELECT id, name, price, image_data, category_id FROM products WHERE category_id=?', (category_id,))
    else:
        c.execute('SELECT id, name, price, image_data, category_id FROM products')
    products = c.fetchall()
    conn.close()
    return products

def add_product(name, price, image_data, category_id):
    """Add a new product to database"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('INSERT INTO products (name, price, image_data, category_id) VALUES (?, ?, ?, ?)',
              (name, price, image_data, category_id))
    conn.commit()
    conn.close()

def delete_product(product_id):
    """Delete a product from database"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('DELETE FROM products WHERE id=?', (product_id,))
    conn.commit()
    conn.close()

def get_promo_code(code):
    """Get promo code from database"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('SELECT discount_type, value, active FROM promo_codes WHERE code=?', (code,))
    result = c.fetchone()
    conn.close()
    return result if result and result[2] == 1 else None

def add_promo_code(code, discount_type, value, active):
    """Add a promo code to database"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('INSERT OR REPLACE INTO promo_codes (code, discount_type, value, active) VALUES (?, ?, ?, ?)',
              (code, discount_type, value, 1 if active else 0))
    conn.commit()
    conn.close()

def get_promo_codes():
    """Get all promo codes from database"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('SELECT code, discount_type, value, active FROM promo_codes')
    codes = c.fetchall()
    conn.close()
    return codes

def add_transaction(date_str, type, items_json, total_amount, payment_method, status, 
                   delivery_address=None, customer_phone=None, delivery_fee=None, 
                   distance_km=None, order_type=None, customer_name=None,
                   payment_proof=None, remarks=None):
    """Add a transaction to database"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('''INSERT INTO transactions (date, type, items_json, total_amount, payment_method, status,
                 delivery_address, customer_phone, delivery_fee, distance_km, order_type, customer_name,
                 payment_proof, remarks) 
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
              (date_str, type, items_json, total_amount, payment_method, status,
               delivery_address, customer_phone, delivery_fee, distance_km, order_type, customer_name,
               payment_proof, remarks))
    conn.commit()
    transaction_id = c.lastrowid
    conn.close()
    return transaction_id

def get_transactions(start_date=None, end_date=None, delivery_only=False):
    """Get all transactions from database, optionally filtered by date range and order type"""
    conn = get_db_connection()
    c = conn.cursor()
    
    if delivery_only:
        if start_date and end_date:
            c.execute('''SELECT id, date, type, items_json, total_amount, payment_method, status,
                        delivery_address, customer_phone, delivery_fee, distance_km, order_type, customer_name,
                        payment_proof, remarks
                        FROM transactions 
                        WHERE date >= ? AND date <= ? AND order_type = 'Delivery'
                        ORDER BY date DESC''', 
                     (start_date, end_date))
        else:
            c.execute('''SELECT id, date, type, items_json, total_amount, payment_method, status,
                        delivery_address, customer_phone, delivery_fee, distance_km, order_type, customer_name,
                        payment_proof, remarks
                        FROM transactions 
                        WHERE order_type = 'Delivery'
                        ORDER BY date DESC''')
    else:
        if start_date and end_date:
            c.execute('''SELECT id, date, type, items_json, total_amount, payment_method, status,
                        delivery_address, customer_phone, delivery_fee, distance_km, order_type, customer_name,
                        payment_proof, remarks
                        FROM transactions 
                        WHERE date >= ? AND date <= ? 
                        ORDER BY date DESC''', 
                     (start_date, end_date))
        else:
            c.execute('''SELECT id, date, type, items_json, total_amount, payment_method, status,
                        delivery_address, customer_phone, delivery_fee, distance_km, order_type, customer_name,
                        payment_proof, remarks
                        FROM transactions ORDER BY date DESC''')
    transactions = c.fetchall()
    conn.close()
    return transactions

def get_shop_info():
    """Get shop information from database"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('SELECT id, name, phone, address, hours, links, banner_image FROM shop_info LIMIT 1')
    result = c.fetchone()
    conn.close()
    if result:
        return {
            'id': result[0],
            'name': result[1],
            'phone': result[2],
            'address': result[3],
            'hours': result[4],
            'links': result[5],
            'banner_image': result[6]
        }
    return None

def update_shop_info(name, phone, address, hours, links, banner_image=None):
    """Update shop information in database"""
    conn = get_db_connection()
    c = conn.cursor()
    
    # Check if shop info exists
    c.execute('SELECT id FROM shop_info LIMIT 1')
    existing = c.fetchone()
    
    if existing:
        # Update existing
        if banner_image:
            c.execute('''UPDATE shop_info SET name=?, phone=?, address=?, hours=?, links=?, banner_image=?
                         WHERE id=?''',
                     (name, phone, address, hours, links, banner_image, existing[0]))
        else:
            c.execute('''UPDATE shop_info SET name=?, phone=?, address=?, hours=?, links=?
                         WHERE id=?''',
                     (name, phone, address, hours, links, existing[0]))
    else:
        # Insert new
        c.execute('''INSERT INTO shop_info (name, phone, address, hours, links, banner_image)
                     VALUES (?, ?, ?, ?, ?, ?)''',
                 (name, phone, address, hours, links, banner_image))
    
    conn.commit()
    conn.close()

# Initialize database
init_db()

# Initialize session state
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
if 'username' not in st.session_state:
    st.session_state.username = None
if 'role' not in st.session_state:
    st.session_state.role = None
if 'cart' not in st.session_state:
    st.session_state.cart = []
if 'voice_text' not in st.session_state:
    st.session_state.voice_text = ""
if 'portal_mode' not in st.session_state:
    st.session_state.portal_mode = None  # None, 'staff', or 'customer'
if 'customer_cart' not in st.session_state:
    st.session_state.customer_cart = []
if 'theme_mode' not in st.session_state:
    st.session_state.theme_mode = 'Gradient'
if 'theme_color1' not in st.session_state:
    st.session_state.theme_color1 = '#f5f7fa'
if 'theme_color2' not in st.session_state:
    st.session_state.theme_color2 = '#c3cfe2'
if 'theme_bg_image' not in st.session_state:
    st.session_state.theme_bg_image = None
if 'custom_bg_hex' not in st.session_state:
    st.session_state.custom_bg_hex = '#0E1117'
if 'custom_card_hex' not in st.session_state:
    st.session_state.custom_card_hex = '#262730'
if 'custom_accent_hex' not in st.session_state:
    st.session_state.custom_accent_hex = '#FFD700'

# Configure Gemini API
api_key = os.getenv('GOOGLE_API_KEY')
if api_key:
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-2.5-flash')
else:
    model = None

# Helper function for text contrast
def get_text_color(bg_hex):
    """Calculate appropriate text color based on background brightness"""
    # Remove # if present
    bg_hex = bg_hex.lstrip('#')
    
    # Convert hex to RGB
    try:
        r = int(bg_hex[0:2], 16)
        g = int(bg_hex[2:4], 16)
        b = int(bg_hex[4:6], 16)
    except (ValueError, IndexError):
        # Default to black if invalid hex
        return '#000000'
    
    # Calculate brightness using relative luminance formula
    # Using the standard formula: (0.299*R + 0.587*G + 0.114*B)
    brightness = (0.299 * r + 0.587 * g + 0.114 * b)
    
    # Return black for bright backgrounds, white for dark backgrounds
    return '#000000' if brightness > 128 else '#FFFFFF'

# Theme Engine Function
def render_custom_theme():
    """Render custom theme based on user settings"""
    mode = st.session_state.theme_mode
    css = ""
    text_color = "#2c3e50"  # Default text color
    
    if mode == 'Light':
        bg_color = '#ffffff'
        text_color = get_text_color(bg_color)
        css = f"""
        <style>
        .stApp {{
            background-color: {bg_color};
        }}
        body, .stMarkdown, p, h1, h2, h3 {{
            color: {text_color} !important;
        }}
        </style>
        """
    elif mode == 'Dark':
        bg_color = '#1a1a1a'
        text_color = get_text_color(bg_color)
        css = f"""
        <style>
        .stApp {{
            background-color: {bg_color};
        }}
        body, .stMarkdown, p, h1, h2, h3 {{
            color: {text_color} !important;
        }}
        </style>
        """
    elif mode == 'Solid Color':
        color = st.session_state.theme_color1
        text_color = get_text_color(color)
        css = f"""
        <style>
        .stApp {{
            background-color: {color};
        }}
        body, .stMarkdown, p, h1, h2, h3 {{
            color: {text_color} !important;
        }}
        </style>
        """
    elif mode == 'Gradient':
        color1 = st.session_state.theme_color1
        color2 = st.session_state.theme_color2
        # Use the first color for text contrast calculation
        text_color = get_text_color(color1)
        css = f"""
        <style>
        .stApp {{
            background: linear-gradient(135deg, {color1} 0%, {color2} 100%);
        }}
        body, .stMarkdown, p, h1, h2, h3 {{
            color: {text_color} !important;
        }}
        </style>
        """
    elif mode == 'Image':
        if st.session_state.theme_bg_image:
            # Default to white text for images (usually dark backgrounds)
            text_color = '#FFFFFF'
            css = f"""
            <style>
            .stApp {{
                background-image: url(data:image/png;base64,{st.session_state.theme_bg_image});
                background-size: cover;
                background-position: center;
                background-repeat: no-repeat;
            }}
            body, .stMarkdown, p, h1, h2, h3 {{
                color: {text_color} !important;
            }}
            </style>
            """
    elif mode == 'Custom Hex (Coolors)':
        bg_color = st.session_state.custom_bg_hex
        card_color = st.session_state.custom_card_hex
        accent_color = st.session_state.custom_accent_hex
        text_color = get_text_color(bg_color)
        card_text_color = get_text_color(card_color)
        
        css = f"""
        <style>
        .stApp {{
            background-color: {bg_color} !important;
        }}
        body, .stMarkdown, p, label {{
            color: {text_color} !important;
        }}
        div[data-testid="stExpander"], 
        .product-card,
        .metric-card,
        .stDataFrame,
        .stMarkdown > div,
        div[data-baseweb="card"] {{
            background-color: {card_color} !important;
            color: {card_text_color} !important;
        }}
        .stButton > button {{
            background-color: {accent_color} !important;
            color: {get_text_color(accent_color)} !important;
            border-color: {accent_color} !important;
        }}
        .stButton > button:hover {{
            background-color: {accent_color} !important;
            opacity: 0.9;
        }}
        h1, h2, h3 {{
            color: {accent_color} !important;
        }}
        </style>
        """
    
    if css:
        st.markdown(css, unsafe_allow_html=True)

# Start Screen - Portal Selection
if st.session_state.portal_mode is None:
    # Hide sidebar
    st.markdown("""
        <style>
        [data-testid="stSidebar"] {
            visibility: hidden;
        }
        .portal-button {
            height: 200px;
            font-size: 32px;
            font-weight: bold;
            border-radius: 20px;
            margin: 20px;
        }
        .staff-portal {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }
        .customer-portal {
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
            color: white;
        }
        </style>
    """, unsafe_allow_html=True)
    
    st.title("🦁 KiraKira POS Pro")
    st.markdown("### Choose Your Portal")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🔐 Staff Portal", use_container_width=True, key="staff_portal_btn"):
            st.session_state.portal_mode = 'staff'
            st.rerun()
    
    with col2:
        if st.button("🛵 Customer Delivery", use_container_width=True, key="customer_portal_btn"):
            st.session_state.portal_mode = 'customer'
            st.rerun()
    
    st.stop()

# Staff Portal - Login Screen
if st.session_state.portal_mode == 'staff' and not st.session_state.authenticated:
    # Hide sidebar during login
    st.markdown("""
        <style>
        [data-testid="stSidebar"] {
            visibility: hidden;
        }
        </style>
    """, unsafe_allow_html=True)
    
    # Back button
    if st.button("← Back to Portal Selection"):
        st.session_state.portal_mode = None
        st.rerun()
    
    st.markdown('<div class="login-container">', unsafe_allow_html=True)
    st.title("🔐 Staff Portal")
    
    # Login/Sign Up Tabs
    login_tab, signup_tab = st.tabs(["Login", "Sign Up"])
    
    with login_tab:
        st.markdown("### Login")
        username = st.text_input("Username", key="login_username")
        password = st.text_input("Password", type="password", key="login_password")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Login", use_container_width=True, key="login_btn"):
                role = verify_user(username, password)
                if role:
                    st.session_state.authenticated = True
                    st.session_state.username = username
                    st.session_state.role = role
                    st.rerun()
                else:
                    st.error("Invalid username or password")
        
        with col2:
            if st.button("Clear", use_container_width=True, key="clear_login"):
                st.rerun()
    
    with signup_tab:
        st.markdown("### Sign Up")
        new_username = st.text_input("New Username", key="signup_username")
        new_password = st.text_input("New Password", type="password", key="signup_password")
        new_role = st.selectbox("Role", ["Owner", "Employee"], key="signup_role")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Create Account", use_container_width=True, key="signup_btn"):
                if new_username and new_password:
                    success, message = register_user(new_username, new_password, new_role)
                    if success:
                        st.success("Account Created! Please Login.")
                        st.info("Switch to the Login tab to sign in.")
                    else:
                        st.error(message)
                else:
                    st.error("Please fill in all fields")
        
        with col2:
            if st.button("Clear", use_container_width=True, key="clear_signup"):
                st.rerun()
    
    st.markdown('</div>', unsafe_allow_html=True)
    st.stop()

# Customer Portal
if st.session_state.portal_mode == 'customer':
    # Apply Customer Portal Theme (Orange/White)
    st.markdown("""
        <style>
        .stApp {
            background: linear-gradient(135deg, #ff9a56 0%, #ff6a88 100%);
        }
        .customer-card {
            background: rgba(255, 255, 255, 0.95);
            backdrop-filter: blur(10px);
            border-radius: 20px;
            padding: 20px;
            border: 2px solid rgba(255, 255, 255, 0.3);
            box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.37);
        }
        .stButton > button {
            background: linear-gradient(135deg, #ff6a88 0%, #ff9a56 100%);
            color: white;
            border: none;
            border-radius: 15px;
            font-weight: bold;
        }
        h1, h2, h3 {
            color: white;
        }
        </style>
    """, unsafe_allow_html=True)
    
    # Hide sidebar for customer portal
    st.markdown("""
        <style>
        [data-testid="stSidebar"] {
            visibility: hidden;
        }
        </style>
    """, unsafe_allow_html=True)
    
    st.title("🛵 KiraKira Delivery")
    st.markdown("### Order Online - Fast Delivery")
    
    # Back button
    if st.button("← Back to Portal Selection"):
        st.session_state.portal_mode = None
        st.session_state.customer_cart = []
        st.rerun()
    
    # Shop Info Header
    shop_info = get_shop_info()
    if shop_info:
        st.markdown("---")
        col_shop1, col_shop2 = st.columns([2, 1])
        with col_shop1:
            st.markdown(f"### {shop_info['name']}")
            st.write(f"📍 {shop_info['address']}")
            st.write(f"📞 {shop_info['phone']}")
            st.write(f"🕐 {shop_info['hours']}")
            if shop_info['links']:
                st.write(f"🔗 {shop_info['links']}")
        with col_shop2:
            if shop_info['banner_image']:
                try:
                    img = Image.open(io.BytesIO(shop_info['banner_image']))
                    st.image(img, use_container_width=True)
                except:
                    pass
        st.markdown("---")
    
    # Main content
    main_col, cart_col = st.columns([2, 1])
    
    with main_col:
        # Product Grid
        st.subheader("📋 Menu")
        products = get_products()
        
        if products:
            cols = st.columns(3)
            for idx, (product_id, name, price, image_data, cat_id) in enumerate(products):
                col_idx = idx % 3
                with cols[col_idx]:
                    st.markdown('<div class="customer-card">', unsafe_allow_html=True)
                    if image_data:
                        try:
                            img = Image.open(io.BytesIO(image_data))
                            st.image(img, use_container_width=True)
                        except:
                            st.write("📷")
                    else:
                        st.write("📷")
                    st.write(f"**{name}**")
                    st.write(f"RM {price:.2f}")
                    if st.button("Add to Cart", key=f"customer_add_{product_id}", use_container_width=True):
                        # Check if item already in cart
                        item_in_cart = False
                        for item in st.session_state.customer_cart:
                            if item['id'] == product_id:
                                item['quantity'] += 1
                                item_in_cart = True
                                break
                        
                        if not item_in_cart:
                            st.session_state.customer_cart.append({
                                'id': product_id,
                                'name': name,
                                'price': price,
                                'quantity': 1
                            })
                        st.success(f"Added {name} to cart!")
                        st.rerun()
                    st.markdown('</div>', unsafe_allow_html=True)
        else:
            st.info("No products available.")
    
    with cart_col:
        st.subheader("🛒 Your Order")
        
        if st.session_state.customer_cart:
            subtotal = sum(item['price'] * item['quantity'] for item in st.session_state.customer_cart)
            
            for item in st.session_state.customer_cart:
                st.write(f"{item['name']} x{item['quantity']}")
                st.write(f"RM {item['price'] * item['quantity']:.2f}")
                if st.button("Remove", key=f"customer_remove_{item['id']}"):
                    st.session_state.customer_cart.remove(item)
                    st.rerun()
            
            st.markdown("---")
            st.write(f"**Subtotal: RM {subtotal:.2f}**")
            
            # Delivery Details Form
            st.markdown("---")
            st.subheader("📍 Delivery Details")
            
            customer_name = st.text_input("Your Name", key="customer_name")
            customer_phone = st.text_input("Phone Number", key="customer_phone")
            delivery_address = st.text_area("Full Address", key="delivery_address", height=100)
            
            # Distance Simulator
            distance_km = st.slider("Distance from Shop (km)", 0, 30, 5, key="distance_slider")
            
            # Delivery Fee Calculation
            base_fee = 5.00
            per_km = 1.00
            delivery_fee = base_fee + (distance_km * per_km)
            st.write(f"**Delivery Fee: RM {delivery_fee:.2f}**")
            st.caption(f"Base: RM {base_fee:.2f} + RM {per_km:.2f}/km × {distance_km}km")
            
            # Promo Code
            promo_code = st.text_input("Promo Code (Optional)", key="customer_promo")
            discount_amount = 0
            
            if promo_code:
                promo = get_promo_code(promo_code)
                if promo:
                    discount_type, value, _ = promo
                    if discount_type == 'Percent':
                        discount_amount = subtotal * (value / 100)
                    else:
                        discount_amount = value
                    st.success(f"Discount: RM {discount_amount:.2f}")
                else:
                    st.error("Invalid or inactive promo code")
            
            # Remarks / Special Requests
            remarks = st.text_area("Remarks / Special Requests", key="customer_remarks", 
                                  placeholder="e.g., No spicy, Extra sauce, etc.", height=80)
            
            # Payment Method
            payment_method = st.selectbox(
                "Payment Method",
                ["Cash on Delivery", "E-Wallet QR", "Online Banking"],
                key="customer_payment"
            )
            
            # Payment Proof Upload (for E-Wallet QR and Online Banking)
            payment_proof = None
            payment_proof_base64 = None
            
            if payment_method in ["E-Wallet QR", "Online Banking"]:
                payment_proof_file = st.file_uploader(
                    "Upload Payment Proof (Screenshot/Receipt)",
                    type=['png', 'jpg', 'jpeg'],
                    key="payment_proof_uploader"
                )
                if payment_proof_file:
                    img = Image.open(payment_proof_file)
                    buffer = io.BytesIO()
                    img.save(buffer, format='PNG')
                    payment_proof_base64 = base64.b64encode(buffer.getvalue()).decode()
                    st.image(img, caption="Payment Proof", width=200)
            
            # Calculate Total
            final_total = max(0, subtotal - discount_amount) + delivery_fee
            
            st.markdown("---")
            st.write(f"**Total: RM {final_total:.2f}**")
            st.caption(f"Subtotal: RM {subtotal:.2f} - Discount: RM {discount_amount:.2f} + Delivery: RM {delivery_fee:.2f}")
            
            # Place Order Button
            if st.button("✅ Place Delivery Order", use_container_width=True, key="place_order_btn"):
                # Validation
                validation_error = None
                if not customer_name or not customer_phone or not delivery_address:
                    validation_error = "Please fill in all delivery details"
                elif payment_method in ["E-Wallet QR", "Online Banking"] and not payment_proof_base64:
                    validation_error = "Please upload payment proof for online payment methods"
                
                if validation_error:
                    st.error(validation_error)
                else:
                    # Prepare items JSON
                    items_list = []
                    for item in st.session_state.customer_cart:
                        items_list.append({
                            'name': item['name'],
                            'price': item['price'],
                            'quantity': item['quantity']
                        })
                    items_json = json.dumps(items_list)
                    
                    # Save transaction
                    transaction_id = add_transaction(
                        datetime.now().isoformat(),
                        'Income',
                        items_json,
                        final_total,
                        payment_method,
                        'Pending',
                        delivery_address,
                        customer_phone,
                        delivery_fee,
                        distance_km,
                        'Delivery',
                        customer_name,
                        payment_proof_base64,
                        remarks if remarks else None
                    )
                    
                    # Show success modal
                    st.success(f"🎉 Order #{transaction_id} Confirmed!")
                    st.balloons()
                    
                    # Show receipt
                    st.markdown("### receipt")
                    st.write(f"**Order #:** {transaction_id}")
                    st.write(f"**Customer:** {customer_name}")
                    st.write(f"**Phone:** {customer_phone}")
                    st.write(f"**Address:** {delivery_address}")
                    st.write(f"**Distance:** {distance_km} km")
                    st.write(f"**Items:** {len(items_list)}")
                    st.write(f"**Subtotal:** RM {subtotal:.2f}")
                    st.write(f"**Discount:** RM {discount_amount:.2f}")
                    st.write(f"**Delivery Fee:** RM {delivery_fee:.2f}")
                    st.write(f"**Total:** RM {final_total:.2f}")
                    st.write(f"**Payment:** {payment_method}")
                    if remarks:
                        st.write(f"**Remarks:** {remarks}")
                    st.write(f"**Status:** Pending")
                    
                    # Clear cart
                    st.session_state.customer_cart = []
                    
                    if st.button("Place New Order", key="new_order_btn"):
                        st.rerun()
        else:
            st.info("Your cart is empty. Add items from the menu!")
    
    st.stop()

# Show sidebar after login
st.sidebar.write(f"**Logged in as:** {st.session_state.username}")
st.sidebar.write(f"**Role:** {st.session_state.role}")

# Appearance Settings
with st.sidebar.expander("🎨 Appearance Settings"):
    theme_mode = st.selectbox(
        "Background Mode",
        ['Light', 'Dark', 'Solid Color', 'Gradient', 'Image', 'Custom Hex (Coolors)'],
        index=['Light', 'Dark', 'Solid Color', 'Gradient', 'Image', 'Custom Hex (Coolors)'].index(st.session_state.theme_mode) if st.session_state.theme_mode in ['Light', 'Dark', 'Solid Color', 'Gradient', 'Image', 'Custom Hex (Coolors)'] else 3,
        key="theme_mode_selector"
    )
    st.session_state.theme_mode = theme_mode
    
    if theme_mode == 'Solid Color':
        color1 = st.color_picker("Background Color", value=st.session_state.theme_color1, key="theme_color1_picker")
        st.session_state.theme_color1 = color1
    
    elif theme_mode == 'Gradient':
        color1 = st.color_picker("Color 1", value=st.session_state.theme_color1, key="theme_gradient_color1")
        color2 = st.color_picker("Color 2", value=st.session_state.theme_color2, key="theme_gradient_color2")
        st.session_state.theme_color1 = color1
        st.session_state.theme_color2 = color2
    
    elif theme_mode == 'Image':
        bg_image = st.file_uploader("Upload Background Image", type=['png', 'jpg', 'jpeg'], key="bg_image_uploader")
        if bg_image:
            img = Image.open(bg_image)
            buffer = io.BytesIO()
            img.save(buffer, format='PNG')
            img_base64 = base64.b64encode(buffer.getvalue()).decode()
            st.session_state.theme_bg_image = img_base64
            st.success("Background image uploaded!")
        if st.session_state.theme_bg_image and st.button("Remove Image", key="remove_bg_image"):
            st.session_state.theme_bg_image = None
            st.rerun()
    
    elif theme_mode == 'Custom Hex (Coolors)':
        st.markdown("**Enter Hex Codes:**")
        bg_hex = st.text_input(
            "Background Color (#Hex)",
            value=st.session_state.custom_bg_hex,
            key="custom_bg_hex_input",
            placeholder="#0E1117"
        )
        if bg_hex:
            # Validate and format hex code
            bg_hex = bg_hex.strip()
            if not bg_hex.startswith('#'):
                bg_hex = '#' + bg_hex
            if len(bg_hex) == 7:  # Valid hex format
                st.session_state.custom_bg_hex = bg_hex
        
        card_hex = st.text_input(
            "Card/Container Color (#Hex)",
            value=st.session_state.custom_card_hex,
            key="custom_card_hex_input",
            placeholder="#262730"
        )
        if card_hex:
            card_hex = card_hex.strip()
            if not card_hex.startswith('#'):
                card_hex = '#' + card_hex
            if len(card_hex) == 7:
                st.session_state.custom_card_hex = card_hex
        
        accent_hex = st.text_input(
            "Accent/Button Color (#Hex)",
            value=st.session_state.custom_accent_hex,
            key="custom_accent_hex_input",
            placeholder="#FFD700"
        )
        if accent_hex:
            accent_hex = accent_hex.strip()
            if not accent_hex.startswith('#'):
                accent_hex = '#' + accent_hex
            if len(accent_hex) == 7:
                st.session_state.custom_accent_hex = accent_hex
        
        # Show color previews
        col1, col2, col3 = st.columns(3)
        with col1:
            st.color_picker("Preview BG", value=st.session_state.custom_bg_hex, key="preview_bg", disabled=True)
        with col2:
            st.color_picker("Preview Card", value=st.session_state.custom_card_hex, key="preview_card", disabled=True)
        with col3:
            st.color_picker("Preview Accent", value=st.session_state.custom_accent_hex, key="preview_accent", disabled=True)

# Apply custom theme
render_custom_theme()

if st.sidebar.button("Logout"):
    st.session_state.authenticated = False
    st.session_state.username = None
    st.session_state.role = None
    st.session_state.cart = []
    st.rerun()

# Main Application
st.title("🦁 KiraKira POS Pro")

# Role-based tabs
if st.session_state.role == 'Owner':
    tabs = st.tabs(["💳 Cashier", "📊 Transaction History", "🍽️ Menu Manager", "🏪 Shop Settings", "📈 Analytics"])
    cashier_tab, history_tab, menu_tab, shop_tab, analytics_tab = tabs
else:
    tabs = st.tabs(["💳 Cashier", "📊 Transaction History"])
    cashier_tab, history_tab = tabs
    menu_tab = None
    shop_tab = None
    analytics_tab = None

# Cashier Tab
with cashier_tab:
    st.header("💳 Cashier")
    
    # Main content area with sidebar for cart
    main_col, cart_col = st.columns([3, 1])
    
    with main_col:
        # Voice Input Section
        st.subheader("🎤 Voice Input")
        
        # Fake record button
        if st.button("🎙️ Record", disabled=True, use_container_width=True):
            pass
        
        # Text input for transcription
        voice_input = st.text_input(
            "Transcribed text:",
            value=st.session_state.voice_text,
            key="voice_input",
            placeholder="Enter order manually (e.g., '2 Nasi Lemak') or type text..."
        )
        
        # Process the text input
        if st.button("📝 Process Input", key="process_voice_input"):
            if voice_input:
                if model:
                    with st.spinner("Processing input..."):
                        try:
                            # Send to Gemini for processing
                            prompt = f"""Process this text input. 
If it contains an order (e.g. '2 Nasi Lemak'), output JSON: {{"items": [{{"name": "Nasi Lemak", "quantity": 2}}]}}.
If it's just text, return the text as-is.
User input: {voice_input}"""
                            
                            response = model.generate_content(prompt)
                            processed = response.text.strip()
                            
                            # Check if it's JSON (order) or plain text
                            try:
                                order_data = json.loads(processed)
                                if 'items' in order_data:
                                    # Process order items
                                    products = get_products()
                                    product_dict = {p[1].lower(): p[0] for p in products}
                                    
                                    for item in order_data['items']:
                                        item_name_lower = item['name'].lower()
                                        quantity = item.get('quantity', 1)
                                        
                                        # Find matching product
                                        for prod_name, prod_id in product_dict.items():
                                            if item_name_lower in prod_name or prod_name in item_name_lower:
                                                # Add to cart
                                                product = next((p for p in products if p[0] == prod_id), None)
                                                if product:
                                                    # Check if already in cart
                                                    item_in_cart = False
                                                    for cart_item in st.session_state.cart:
                                                        if cart_item['id'] == prod_id:
                                                            cart_item['quantity'] += quantity
                                                            item_in_cart = True
                                                            break
                                                    
                                                    if not item_in_cart:
                                                        st.session_state.cart.append({
                                                            'id': prod_id,
                                                            'name': product[1],
                                                            'price': product[2],
                                                            'quantity': quantity
                                                        })
                                                break
                                    
                                    st.success("Order added to cart!")
                                    st.session_state.voice_text = ""
                                    st.rerun()
                                else:
                                    st.session_state.voice_text = processed
                                    st.success("Text processed!")
                            except json.JSONDecodeError:
                                # Plain text
                                st.session_state.voice_text = processed
                                st.success("Text processed!")
                        except Exception as e:
                            st.error(f"Error processing input: {str(e)}")
                else:
                    st.warning("Gemini API not configured")
            else:
                st.warning("Please enter some text")
        
        # Categorized Product Grid
        st.markdown("---")
        st.subheader("Menu")
        
        categories = get_categories()
        category_dict = {cat[0]: cat[1] for cat in categories}
        category_dict[0] = "All"
        
        # Category Tabs
        category_tab_names = ["All"] + [cat[1] for cat in categories]
        category_tabs = st.tabs(category_tab_names)
        
        # Show products in each tab
        for tab_idx, tab in enumerate(category_tabs):
            with tab:
                # Get products for this category
                if tab_idx == 0:
                    # All products
                    products = get_products()
                else:
                    # Filtered by category
                    selected_category_id = categories[tab_idx-1][0]
                    products = get_products(selected_category_id)
                
                # Display products in a 3-column grid
                if products:
                    cols = st.columns(3)
                    for idx, (product_id, name, price, image_data, cat_id) in enumerate(products):
                        col_idx = idx % 3
                        with cols[col_idx]:
                            st.markdown('<div class="product-card">', unsafe_allow_html=True)
                            if image_data:
                                try:
                                    img = Image.open(io.BytesIO(image_data))
                                    st.image(img, use_container_width=True)
                                except:
                                    st.write("📷")
                            else:
                                st.write("📷")
                            st.write(f"**{name}**")
                            st.write(f"RM {price:.2f}")
                            if st.button("Add to Cart", key=f"add_{product_id}_tab{tab_idx}", use_container_width=True):
                                # Check if item already in cart
                                item_in_cart = False
                                for item in st.session_state.cart:
                                    if item['id'] == product_id:
                                        item['quantity'] += 1
                                        item_in_cart = True
                                        break
                                
                                if not item_in_cart:
                                    st.session_state.cart.append({
                                        'id': product_id,
                                        'name': name,
                                        'price': price,
                                        'quantity': 1
                                    })
                                st.success(f"Added {name} to cart!")
                                st.rerun()
                            st.markdown('</div>', unsafe_allow_html=True)
                else:
                    st.info("No products available in this category.")
        
        # Receipt Scanner
        st.markdown("---")
        st.subheader("📷 Receipt Scanner")
        uploaded_file = st.file_uploader(
            "Upload receipt image:",
            type=['png', 'jpg', 'jpeg'],
            key="receipt_uploader"
        )
        
        if uploaded_file is not None:
            image = Image.open(uploaded_file)
            st.image(image, caption="Uploaded Receipt", use_container_width=True, width=300)
            
            if st.button("🔍 Extract Transaction", key="extract_receipt"):
                if model:
                    with st.spinner("Analyzing receipt with AI..."):
                        try:
                            prompt = """You are a POS Assistant. Extract item details from this receipt/image.
Return ONLY valid JSON in this exact format: {"items": [{"name": "item name", "price": 10.0}], "total": 50.0}.
Ignore currency symbols in prices, just return numbers."""
                            response = model.generate_content([prompt, image])
                            response_text = response.text.strip()
                            
                            # Extract JSON from response
                            if "```json" in response_text:
                                response_text = response_text.split("```json")[1].split("```")[0].strip()
                            elif "```" in response_text:
                                response_text = response_text.split("```")[1].split("```")[0].strip()
                            
                            data = json.loads(response_text)
                            
                            if 'items' in data and 'total' in data:
                                # Smart Logic: Check if items match products in DB
                                products = get_products()
                                product_names = [p[1].lower() for p in products]
                                
                                all_match = True
                                for item in data['items']:
                                    item_name_lower = item['name'].lower()
                                    if not any(item_name_lower in name or name in item_name_lower for name in product_names):
                                        all_match = False
                                        break
                                
                                transaction_type = 'Income' if all_match else 'Expense'
                                
                                items_json = json.dumps(data['items'])
                                add_transaction(
                                    datetime.now().isoformat(),
                                    transaction_type,
                                    items_json,
                                    float(data['total']),
                                    'Receipt Scan',
                                    'Completed',
                                    None,  # delivery_address
                                    None,  # customer_phone
                                    None,  # delivery_fee
                                    None,  # distance_km
                                    'Dine-in',  # order_type
                                    None,  # customer_name
                                    None,  # payment_proof
                                    None  # remarks
                                )
                                st.success(f"✅ Transaction added: {transaction_type} - RM{data['total']:.2f}")
                                st.rerun()
                        except Exception as e:
                            st.error(f"Error: {str(e)}")
    
    with cart_col:
        st.subheader("🛒 Cart")
        
        if st.session_state.cart:
            total = 0
            for item in st.session_state.cart:
                item_total = item['price'] * item['quantity']
                total += item_total
                st.write(f"{item['name']} x{item['quantity']}")
                st.write(f"RM {item_total:.2f}")
                if st.button("Remove", key=f"remove_{item['id']}"):
                    st.session_state.cart.remove(item)
                    st.rerun()
            
            st.markdown("---")
            st.write(f"**Subtotal: RM {total:.2f}**")
            
            # Discount Code
            promo_code = st.text_input("Promo Code", key="promo_input")
            discount_amount = 0
            
            if promo_code:
                promo = get_promo_code(promo_code)
                if promo:
                    discount_type, value, _ = promo
                    if discount_type == 'Percent':
                        discount_amount = total * (value / 100)
                    else:  # Fixed
                        discount_amount = value
                    st.success(f"Discount: RM {discount_amount:.2f}")
                else:
                    st.error("Invalid or inactive promo code")
            
            final_total = max(0, total - discount_amount)
            st.write(f"**Total: RM {final_total:.2f}**")
            
            # Payment Methods
            st.markdown("---")
            st.subheader("Payment")
            payment_method = st.radio(
                "Select payment method:",
                ["Cash", "E-Wallet", "Debit Card"],
                key="payment_method"
            )
            
            if st.button("✅ Checkout", use_container_width=True):
                # Prepare items JSON
                items_list = []
                for item in st.session_state.cart:
                    items_list.append({
                        'name': item['name'],
                        'price': item['price'],
                        'quantity': item['quantity']
                    })
                items_json = json.dumps(items_list)
                
                # Save transaction (Dine-in order)
                add_transaction(
                    datetime.now().isoformat(),
                    'Income',
                    items_json,
                    final_total,
                    payment_method,
                    'Completed',
                    None,  # delivery_address
                    None,  # customer_phone
                    None,  # delivery_fee
                    None,  # distance_km
                    'Dine-in',  # order_type
                    None,  # customer_name
                    None,  # payment_proof
                    None  # remarks
                )
                st.success(f"Transaction completed! Total: RM {final_total:.2f}")
                st.session_state.cart = []
                st.rerun()
            
            if st.button("🗑️ Clear Cart", use_container_width=True):
                st.session_state.cart = []
                st.rerun()
        else:
            st.info("Cart is empty")

# Transaction History Tab
if history_tab:
    with history_tab:
        st.header("📊 Transaction History")
        
        # Filter for delivery orders
        show_delivery_only = st.checkbox("Show Delivery Orders Only", key="delivery_filter")
        
        transactions = get_transactions(delivery_only=show_delivery_only)
        if transactions:
            # Prepare data for display
            display_data = []
            for t in transactions:
                items = json.loads(t[3]) if t[3] else []
                items_str = ", ".join([f"{item.get('name', 'N/A')} x{item.get('quantity', 1)}" for item in items])
                
                # Build display row
                row = {
                    'ID': t[0],
                    'Date': t[1],
                    'Type': t[2],
                    'Items': items_str,
                    'Total': f"RM {t[4]:.2f}",
                    'Payment Method': t[5],
                    'Status': t[6]
                }
                
                # Add delivery info if it's a delivery order
                if len(t) > 7 and t[11] == 'Delivery':  # order_type is at index 11
                    row['Order Type'] = 'Delivery'
                    row['Customer'] = t[12] if len(t) > 12 else 'N/A'  # customer_name
                    row['Phone'] = t[8] if len(t) > 8 else 'N/A'  # customer_phone
                    row['Address'] = t[7] if len(t) > 7 else 'N/A'  # delivery_address
                    row['Distance'] = f"{t[10]:.1f} km" if len(t) > 10 and t[10] else 'N/A'  # distance_km
                    row['Delivery Fee'] = f"RM {t[9]:.2f}" if len(t) > 9 and t[9] else 'N/A'  # delivery_fee
                else:
                    row['Order Type'] = t[11] if len(t) > 11 and t[11] else 'Dine-in'
                
                # Add remarks and payment proof info
                if len(t) > 13:
                    row['Remarks'] = t[14] if len(t) > 14 and t[14] else 'N/A'  # remarks
                    row['Payment Proof'] = 'Yes' if len(t) > 13 and t[13] else 'No'  # payment_proof
                else:
                    row['Remarks'] = 'N/A'
                    row['Payment Proof'] = 'No'
                
                display_data.append(row)
            
            # Display transactions with payment proof buttons
            for idx, t in enumerate(transactions):
                with st.expander(f"Order #{t[0]} - {t[1]} - RM {t[4]:.2f}"):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write(f"**Type:** {t[2]}")
                        st.write(f"**Payment:** {t[5]}")
                        st.write(f"**Status:** {t[6]}")
                        if len(t) > 11:
                            st.write(f"**Order Type:** {t[11] if t[11] else 'Dine-in'}")
                        if len(t) > 14 and t[14]:
                            st.write(f"**Remarks:** {t[14]}")
                    
                    with col2:
                        items = json.loads(t[3]) if t[3] else []
                        st.write("**Items:**")
                        for item in items:
                            st.write(f"- {item.get('name', 'N/A')} x{item.get('quantity', 1)}")
                    
                    # Payment Proof Viewer
                    if len(t) > 13 and t[13]:  # payment_proof exists
                        st.markdown("---")
                        if st.button(f"📷 View Payment Proof", key=f"view_proof_{t[0]}"):
                            try:
                                img_data = base64.b64decode(t[13])
                                img = Image.open(io.BytesIO(img_data))
                                st.image(img, caption=f"Payment Proof - Order #{t[0]}", use_container_width=True)
                            except:
                                st.error("Could not display payment proof image")
            
            # Also show as dataframe
            df = pd.DataFrame(display_data)
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("No transactions found.")

# Menu Manager Tab (Owner Only)
if menu_tab:
    with menu_tab:
        st.header("🍽️ Menu Manager")
        
        # Category Management
        st.subheader("Manage Categories")
        col_cat1, col_cat2 = st.columns([2, 1])
        
        with col_cat1:
            new_category = st.text_input("New Category Name", key="new_category")
        
        with col_cat2:
            if st.button("➕ Add Category", use_container_width=True):
                if new_category:
                    if add_category(new_category):
                        st.success(f"Category '{new_category}' added!")
                        st.rerun()
                    else:
                        st.error("Category already exists!")
                else:
                    st.error("Please enter a category name")
        
        # List and delete categories
        categories = get_categories()
        if categories:
            st.write("**Existing Categories:**")
            for cat_id, cat_name in categories:
                col_del1, col_del2 = st.columns([3, 1])
                with col_del1:
                    st.write(f"- {cat_name}")
                with col_del2:
                    if st.button("🗑️ Delete", key=f"del_cat_{cat_id}"):
                        delete_category(cat_id)
                        st.success(f"Category '{cat_name}' deleted!")
                        st.rerun()
        
        st.markdown("---")
        
        # Add New Product
        st.subheader("Add New Product")
        with st.form("add_product_form"):
            col1, col2 = st.columns(2)
            with col1:
                product_name = st.text_input("Product Name")
                product_price = st.number_input("Price (RM)", min_value=0.0, step=0.01)
            with col2:
                categories = get_categories()
                category_options = {cat[1]: cat[0] for cat in categories}
                selected_category_name = st.selectbox("Category", options=list(category_options.keys()))
                selected_category_id = category_options[selected_category_name]
                product_image = st.file_uploader("Product Image", type=['png', 'jpg', 'jpeg'])
            
            if st.form_submit_button("➕ Add Product", use_container_width=True):
                if product_name and product_price:
                    image_data = None
                    if product_image:
                        img = Image.open(product_image)
                        buffer = io.BytesIO()
                        img.save(buffer, format='PNG')
                        image_data = buffer.getvalue()
                    
                    add_product(product_name, product_price, image_data, selected_category_id)
                    st.success(f"Product '{product_name}' added successfully!")
                    st.rerun()
                else:
                    st.error("Please fill in all required fields.")
        
        st.markdown("---")
        
        # Manage Existing Products
        st.subheader("Manage Products")
        products = get_products()
        if products:
            for product_id, name, price, image_data, cat_id in products:
                cat_name = category_dict.get(cat_id, "Unknown")
                with st.expander(f"🍽️ {name} - RM {price:.2f} ({cat_name})"):
                    col1, col2 = st.columns([2, 1])
                    with col1:
                        if image_data:
                            try:
                                img = Image.open(io.BytesIO(image_data))
                                st.image(img, width=200)
                            except:
                                st.write("Image not available")
                        else:
                            st.write("No image")
                    with col2:
                        if st.button("🗑️ Delete", key=f"delete_{product_id}"):
                            delete_product(product_id)
                            st.success(f"Product '{name}' deleted!")
                            st.rerun()
        else:
            st.info("No products in menu. Add your first product above!")
        
        st.markdown("---")
        
        # Promo Codes Management
        st.subheader("Promo Codes")
        with st.form("add_promo_form"):
            col1, col2, col3 = st.columns(3)
            with col1:
                promo_code = st.text_input("Code")
            with col2:
                discount_type = st.selectbox("Discount Type", ["Percent", "Fixed"])
            with col3:
                discount_value = st.number_input("Value", min_value=0.0, step=0.01)
            
            active = st.checkbox("Active", value=True)
            
            if st.form_submit_button("➕ Add Promo Code", use_container_width=True):
                if promo_code and discount_value:
                    add_promo_code(promo_code, discount_type, discount_value, active)
                    st.success(f"Promo code '{promo_code}' added!")
                    st.rerun()
                else:
                    st.error("Please fill in all fields.")
        
        # List Promo Codes
        st.subheader("Existing Promo Codes")
        promo_codes = get_promo_codes()
        if promo_codes:
            promo_df = pd.DataFrame(promo_codes, columns=['Code', 'Type', 'Value', 'Active'])
            promo_df['Active'] = promo_df['Active'].apply(lambda x: 'Yes' if x == 1 else 'No')
            st.dataframe(promo_df, use_container_width=True, hide_index=True)
        else:
            st.info("No promo codes. Add one above!")

# Shop Settings Tab (Owner Only)
if shop_tab:
    with shop_tab:
        st.header("🏪 Shop Settings")
        
        shop_info = get_shop_info()
        
        with st.form("shop_info_form"):
            st.subheader("Shop Profile")
            
            shop_name = st.text_input("Shop Name", value=shop_info['name'] if shop_info else "KiraKira Shop", key="shop_name")
            shop_phone = st.text_input("Phone Number", value=shop_info['phone'] if shop_info else "012-3456789", key="shop_phone")
            shop_address = st.text_area("Address", value=shop_info['address'] if shop_info else "123 Jalan Tech, KL", key="shop_address", height=100)
            shop_hours = st.text_input("Operating Hours", value=shop_info['hours'] if shop_info else "9 AM - 9 PM", key="shop_hours")
            shop_links = st.text_input("Social Media Links", value=shop_info['links'] if shop_info else "FB/Insta", key="shop_links", 
                                      placeholder="e.g., Facebook: @shopname, Instagram: @shopname")
            
            st.subheader("Banner Image")
            banner_upload = st.file_uploader("Upload Shop Banner Image", type=['png', 'jpg', 'jpeg'], key="banner_uploader")
            
            if banner_upload:
                img = Image.open(banner_upload)
                st.image(img, caption="Banner Preview", width=400)
                buffer = io.BytesIO()
                img.save(buffer, format='PNG')
                banner_data = buffer.getvalue()
            else:
                banner_data = shop_info['banner_image'] if shop_info and shop_info['banner_image'] else None
            
            if st.form_submit_button("💾 Save Shop Profile", use_container_width=True):
                update_shop_info(shop_name, shop_phone, shop_address, shop_hours, shop_links, banner_data)
                st.success("Shop profile updated successfully!")
                st.rerun()

# Analytics Tab (Owner Only)
if analytics_tab:
    with analytics_tab:
        st.header("📈 Analytics")
        
        # Date Filter
        st.subheader("Date Range Filter")
        col_date1, col_date2 = st.columns(2)
        with col_date1:
            start_date = st.date_input("Start Date", value=date.today().replace(day=1))
        with col_date2:
            end_date = st.date_input("End Date", value=date.today())
        
        # Get filtered transactions
        transactions = get_transactions(
            start_date.isoformat(),
            end_date.isoformat()
        )
        
        if transactions:
            # Prepare data
            transaction_data = []
            for t in transactions:
                transaction_data.append({
                    'date': t[1],
                    'type': t[2],
                    'total': t[4]
                })
            
            df = pd.DataFrame(transaction_data)
            df['date'] = pd.to_datetime(df['date'])
            df['month_year'] = df['date'].dt.to_period('M').astype(str)
            
            # Calculate metrics
            income_total = df[df['type'] == 'Income']['total'].sum()
            expense_total = df[df['type'] == 'Expense']['total'].sum()
            net_profit = income_total - expense_total
            
            # Metrics
            metric_col1, metric_col2, metric_col3 = st.columns(3)
            with metric_col1:
                st.metric("💰 Total Sales", f"RM {income_total:,.2f}")
            with metric_col2:
                st.metric("💸 Total Expenses", f"RM {expense_total:,.2f}")
            with metric_col3:
                st.metric("📈 Net Profit", f"RM {net_profit:,.2f}")
            
            # Monthly Grouping
            monthly_data = df.groupby(['month_year', 'type'])['total'].sum().reset_index()
            monthly_pivot = monthly_data.pivot(index='month_year', columns='type', values='total').fillna(0)
            
            # Line Chart: Sales Trend
            st.subheader("Sales Trend Over Months")
            income_monthly = df[df['type'] == 'Income'].groupby('month_year')['total'].sum().reset_index()
            fig_line = px.line(
                income_monthly,
                x='month_year',
                y='total',
                title="Monthly Sales Trend",
                labels={'month_year': 'Month', 'total': 'Amount (RM)'}
            )
            fig_line.update_layout(
                plot_bgcolor='rgba(255, 255, 255, 0.8)',
                paper_bgcolor='rgba(255, 255, 255, 0)',
                font_color='#2c3e50'
            )
            st.plotly_chart(fig_line, use_container_width=True)
            
            # Bar Chart: Income vs Expense per Month
            st.subheader("Income vs Expense per Month")
            fig_bar = go.Figure()
            
            if 'Income' in monthly_pivot.columns:
                fig_bar.add_trace(go.Bar(
                    x=monthly_pivot.index,
                    y=monthly_pivot['Income'],
                    name='Income',
                    marker_color='#00FF00'
                ))
            
            if 'Expense' in monthly_pivot.columns:
                fig_bar.add_trace(go.Bar(
                    x=monthly_pivot.index,
                    y=monthly_pivot['Expense'],
                    name='Expense',
                    marker_color='#FF0000'
                ))
            
            fig_bar.update_layout(
                title="Income vs Expense by Month",
                xaxis_title="Month",
                yaxis_title="Amount (RM)",
                barmode='group',
                plot_bgcolor='rgba(255, 255, 255, 0.8)',
                paper_bgcolor='rgba(255, 255, 255, 0)',
                font_color='#2c3e50'
            )
            st.plotly_chart(fig_bar, use_container_width=True)
            
            # Excel Export
            st.markdown("---")
            st.subheader("📥 Export Data")
            
            # Prepare full transaction data for export
            export_data = []
            for t in transactions:
                items = json.loads(t[3]) if t[3] else []
                export_data.append({
                    'ID': t[0],
                    'Date': t[1],
                    'Type': t[2],
                    'Items': json.dumps(items),
                    'Total Amount': t[4],
                    'Payment Method': t[5],
                    'Status': t[6]
                })
            
            export_df = pd.DataFrame(export_data)
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                export_df.to_excel(writer, index=False, sheet_name='Transactions')
            output.seek(0)
            
            st.download_button(
                label="📥 Download transactions.xlsx",
                data=output,
                file_name='transactions.xlsx',
                mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                key='download_excel'
            )
        else:
            st.info("No transaction data available for the selected date range.")
