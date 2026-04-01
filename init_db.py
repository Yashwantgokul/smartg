import pymysql

# Connect to MySQL server without selecting a database
connection = pymysql.connect(
    host='localhost',
    user='root',
    password='root'
)

with connection.cursor() as cursor:
    cursor.execute("CREATE DATABASE IF NOT EXISTS smartg_db")
    print("Database `smartg_db` created or already exists.")

connection.commit()
connection.close()
