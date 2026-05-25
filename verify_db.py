import sqlite3
import os

# Path to the new database
db_path = os.path.join('instance', 'blue_carbon.db')

if not os.path.exists(db_path):
    print(f"ERROR: {db_path} does not exist!")
else:
    print(f"Checking database: {db_path}")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get columns for 'project' table
    cursor.execute("PRAGMA table_info(project)")
    columns = cursor.fetchall()
    
    print("\nColumns in 'project' table:")
    found_owner = False
    for col in columns:
        print(f"- {col[1]} ({col[2]})")
        if col[1] == 'owner_id':
            found_owner = True
            
    if found_owner:
        print("\nSUCCESS: 'owner_id' column found!")
    else:
        print("\nFAILURE: 'owner_id' column NOT found.")
        
    conn.close()
