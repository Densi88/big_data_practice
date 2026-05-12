import pyodbc

# Подключения
source_conn = pyodbc.connect(
    f'DRIVER={{ODBC Driver 17 for SQL Server}};'
    f'SERVER=.\\SQLEXPRESS;DATABASE=SocialNetworkDB2;Trusted_Connection=yes;'
)

target_conn = pyodbc.connect(
    f'DRIVER={{ODBC Driver 17 for SQL Server}};'
    f'SERVER=.\\SQLEXPRESS;DATABASE=DWH;Trusted_Connection=yes;'
)

source_cursor = source_conn.cursor()
target_cursor = target_conn.cursor()

print("1. Загрузка date_dimension...")
target_cursor.execute("DELETE FROM date_dimension")
source_cursor.execute("""
    SELECT DISTINCT CAST(created_at AS DATE) FROM users
    UNION SELECT DISTINCT CAST(created_at AS DATE) FROM likes
""")
for row in source_cursor:
    d = row[0]
    target_cursor.execute(
        "INSERT INTO date_dimension (full_date, year, month) VALUES (?, ?, ?)",
        (d, d.year, d.month)
    )

print("2. Загрузка user_dimension...")
target_cursor.execute("DELETE FROM user_dimension")
source_cursor.execute("SELECT id, username, email FROM users")
for row in source_cursor:
    target_cursor.execute(
        "INSERT INTO user_dimension (user_id, username, email) VALUES (?, ?, ?)",
        (row[0], row[1], row[2])
    )

print("3. Загрузка photo_dimension...")
target_cursor.execute("DELETE FROM photo_dimension")
source_cursor.execute("SELECT id, image FROM photos")
for row in source_cursor:
    target_cursor.execute(
        "INSERT INTO photo_dimension (photo_id, url) VALUES (?, ?)",
        (row[0], row[1])
    )

print("4. Загрузка likes_facts...")
target_cursor.execute("DELETE FROM likes_facts")
source_cursor.execute("SELECT user_id, photo_id, created_at FROM likes")
for row in source_cursor:
    target_cursor.execute("SELECT id FROM user_dimension WHERE user_id = ?", (row[0],))
    user_id = target_cursor.fetchone()[0]
    
    target_cursor.execute("SELECT id FROM photo_dimension WHERE photo_id = ?", (row[1],))
    photo_id = target_cursor.fetchone()[0]
    
    target_cursor.execute("SELECT id FROM date_dimension WHERE full_date = ?", (row[2].date(),))
    date_id = target_cursor.fetchone()[0]
    
    target_cursor.execute(
        "INSERT INTO likes_facts (like_count, user_dimension, photo_dimension, date_dimension) VALUES (1, ?, ?, ?)",
        (user_id, photo_id, date_id)
    )

print("5. Загрузка registration_facts...")
target_cursor.execute("DELETE FROM registration_facts")
source_cursor.execute("SELECT id, created_at FROM users")
for row in source_cursor:
    target_cursor.execute("SELECT id FROM user_dimension WHERE user_id = ?", (row[0],))
    user_id = target_cursor.fetchone()[0]
    
    target_cursor.execute("SELECT id FROM date_dimension WHERE full_date = ?", (row[1].date(),))
    date_id = target_cursor.fetchone()[0]
    
    target_cursor.execute(
        "INSERT INTO registration_facts (reg_count, user_dimension, date_dimension) VALUES (1, ?, ?)",
        (user_id, date_id)
    )


target_conn.commit()
print("ГОТОВО!")

source_conn.close()
target_conn.close()