import pymysql

# Connect to MySQL server
connection = pymysql.connect(
    host='localhost',
    user='root',
    password='root',
    database='smartg_db'
)

try:
    with connection.cursor() as cursor:
        cursor.execute("ALTER TABLE devices ADD COLUMN last_seen DATETIME NULL;")
        print("Column last_seen added to devices table.")
except pymysql.err.OperationalError as e:
    if e.args[0] == 1060: # Duplicate column error
        print("Column last_seen already exists.")
    else:
        print(f"Error: {e}")

connection.commit()
connection.close()
