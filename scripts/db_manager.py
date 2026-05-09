import sqlite3
import pandas as pd
import random
import os
from datetime import datetime, timedelta

def initialize_system():
    """Checks if DB exists, if not, creates it and adds data."""
    if not os.path.exists('database'):
        os.makedirs('database')
    
    db_path = 'database/finance.db'
    if not os.path.exists(db_path):
        create_db()
        generate_dummy_data()
        return True
    return False

def create_db():
    conn = sqlite3.connect('database/finance.db')
    cursor = conn.cursor()
    # Ensure user_name is the first column after ID
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_name TEXT,
            date TEXT,
            description TEXT,
            category TEXT,
            amount REAL,
            type TEXT
        )
    ''')
    conn.commit()
    conn.close()
    
def generate_dummy_data():
    users = ['Alice', 'Bob', 'Sreeja', 'Deepak']
    categories = ['Grocery', 'Rent', 'Utilities', 'Dining', 'Salary', 'Transport']
    all_data = []
    
    for user in users:
        for i in range(15):
            date = (datetime.now() - timedelta(days=random.randint(0, 30))).strftime('%Y-%m-%d')
            cat = random.choice(categories)
            amt = round(random.uniform(50.0, 1500.0), 2)
            trans_type = 'Income' if cat == 'Salary' else 'Expense'
            all_data.append([user, date, f"{cat} Payment", cat, amt, trans_type])
    
    df = pd.DataFrame(all_data, columns=['user_name', 'date', 'description', 'category', 'amount', 'type'])
    conn = sqlite3.connect('database/finance.db')
    df.to_sql('transactions', conn, if_exists='replace', index=False)
    conn.close()
    return users