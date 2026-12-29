
from getpass import getpass
from koneksi import get_db_connection
from werkzeug.security import generate_password_hash

print("=== PEMBUATAN AKUN ADMIN PRODI ===")

nama = input("Nama Admin: ")
nim = input("NIM: ")
email = input("Email: ")

password = getpass("Password: ")
konfirmasi = getpass("Ulangi Password: ")

if password != konfirmasi:
    print("Password tidak sama!")
else:
    password_hash = generate_password_hash(password)

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        sql = """
            INSERT INTO users (nama, nim, email, password, role)
            VALUES (%s, %s, %s, %s, %s)
        """

        cursor.execute(sql, (
            nama,
            nim,
            email,
            password_hash,
            "admin"
        ))

        connection.commit()

        print("\nAkun Admin berhasil dibuat!")

        cursor.close()
        connection.close()

    except Exception as e:
        print("Gagal membuat akun Admin:", e)
