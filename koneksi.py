
import os
import pymysql

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def get_db_connection():
    host = os.getenv("DB_HOST", "localhost")
    user = os.getenv("DB_USER", "root")
    password = os.getenv("DB_PASSWORD", "")
    database = os.getenv("DB_NAME", "pengaduan_mahasiswa")
    port = int(os.getenv("DB_PORT", "3306"))

    # Pengaturan SSL untuk TiDB Cloud
    ssl_config = None

    if host != "localhost" and host != "127.0.0.1":
        ca_path = os.path.join(BASE_DIR, "tidb-ca.pem")

        ssl_config = {
            "ca": ca_path
        }

    connection = pymysql.connect(
        host=host,
        user=user,
        password=password,
        database=database,
        port=port,
        cursorclass=pymysql.cursors.DictCursor,
        ssl=ssl_config,
        ssl_verify_cert=ssl_config is not None,
        ssl_verify_identity=ssl_config is not None
    )

    return connection
