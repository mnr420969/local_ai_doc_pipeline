import sqlite3
import shutil
import os
import time
import logging

# This will create a local file named 'pipeline.db' in your folder
DB_NAME = "pipeline.db"

def setup_database():
    """
    Creates the database and the table if they do not exist yet.
    """
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Writing our SQL schema
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vendor_name TEXT,
            invoice_number TEXT,
            total_amount REAL,
            invoice_date TEXT,
            processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()
    print("Database initialized and ready.")

def save_invoice_data(data):
    """
    Inserts the AI's JSON dictionary into the SQL database.
    """
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        # We use '?' placeholders for safe data insertion
        sql_query ='''
            INSERT INTO invoices (vendor_name, invoice_number, total_amount, invoice_date)
            VALUES (?, ?, ?, ?)
            '''
        query_data =(
            data.get('vendor_name'),
            data.get('invoice_number'),
            data.get('total_amount'),
            data.get('date')
        )

        # Save exactly what we are about to do into our log file
        logging.info(f"EXECUTING SQL: {sql_query.strip()} WITH DATA: {query_data}")

        cursor.execute(sql_query, query_data)
        conn.commit()
        conn.close()
        print("Data successfully committed to SQL database!")
        return True
        
    except Exception as e:
        logging.error(f"SQL Database insertion failed: {e}")
        print(f"SQL Error: {e}")
        return False

def route_file(filepath, success=True):
    """
    Moves the physical file out of the input folder so it isn't processed twice.
    """
    filename = os.path.basename(filepath)
    
    if success:
        destination = os.path.join("./processed_docs", filename)
    else:
        destination = os.path.join("./error_docs", filename)
        
    # The Duplicate File Safety Check
    if os.path.exists(destination):
        base, extension = os.path.splitext(filename)
        # Add a unique timestamp to the end of the filename
        new_filename = f"{base}_{int(time.time())}{extension}"
        destination = os.path.join(os.path.dirname(destination), new_filename)
        
    try:
        shutil.move(filepath, destination)
        print(f"File moved to: {destination}\n")
    except Exception as e:
        logging.error(f"Failed to move file {filepath}: {e}")