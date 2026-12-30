from agent import validate_sql, UnsafeSQLError

tests = {
    "SELECT * FROM data": True,
    "SELECT * FROM data WHERE product = 'Pen Set'": True,
    "DELETE FROM data": False,
    "DROP TABLE data": False,
    "SELECT * FROM data; DROP TABLE data": False,
    "SELECT * FROM read_csv('C:/Windows/win.ini')": False,
    "COPY data TO 'out.csv'": False,
}

for sql, should_pass in tests.items():
    try:
        validate_sql(sql)
        passed = True
    except UnsafeSQLError:
        passed = False
    print("OK  " if passed == should_pass else "FAIL", sql)