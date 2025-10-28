try:
    import pymysql
    pymysql.install_as_MySQLdb()
except Exception:
    # PyMySQL is optional for environments that use mysqlclient
    pass

