
import os
from dotenv import load_dotenv
load_dotenv()
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session
)

from werkzeug.utils import secure_filename
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from koneksi import get_db_connection


# ==========================================
# KONFIGURASI APLIKASI
# ==========================================

app = Flask(__name__)

app.secret_key = os.getenv("SECRET_KEY")

# Pengaturan upload foto
UPLOAD_FOLDER = os.path.join(
    app.root_path,
    "static",
    "uploads"
)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# ==========================================
# HALAMAN BERANDA
# ==========================================

@app.route("/")
def beranda():
    return render_template("index.html")


# ==========================================
# TES KONEKSI DATABASE
# ==========================================

@app.route("/test-db")
def test_db():
    try:
        connection = get_db_connection()
        connection.close()

        return "Koneksi ke database MySQL berhasil!"

    except Exception as e:
        return f"Koneksi database gagal: {e}"


# ==========================================
# HALAMAN LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        identitas = request.form["identitas"]
        password = request.form["password"]
        role = request.form["role"]

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            sql = """
                SELECT * FROM users
                WHERE (nim = %s OR email = %s)
                AND role = %s
            """

            cursor.execute(
                sql,
                (identitas, identitas, role)
            )

            user = cursor.fetchone()

            cursor.close()
            connection.close()

            if user and check_password_hash(
                user["password"],
                password
            ):

                session["user_id"] = user["id"]
                session["nama"] = user["nama"]
                session["role"] = user["role"]

                if user["role"] == "admin":
                    return redirect(
                        url_for("dashboard_admin")
                    )

                return redirect(
                    url_for("dashboard_mahasiswa")
                )

            return "Login gagal! Periksa NIM/email dan password."

        except Exception as e:
            return f"Terjadi kesalahan: {e}"

    return render_template("login.html")


# ==========================================
# DASHBOARD MAHASISWA
# ==========================================

@app.route("/dashboard-mahasiswa")
def dashboard_mahasiswa():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "mahasiswa":
        return "Akses ditolak!"

    return render_template(
        "dashboard_mahasiswa.html",
        nama=session["nama"]
    )


# ==========================================
# LOGOUT
# ==========================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# ==========================================
# MEMBUAT PENGADUAN
# ==========================================

@app.route("/buat-pengaduan", methods=["GET", "POST"])
def buat_pengaduan():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "mahasiswa":
        return "Akses ditolak!"

    if request.method == "POST":

        judul = request.form["judul"]
        kategori = request.form["kategori"]
        isi_pengaduan = request.form["isi_pengaduan"]
        anonim = request.form["anonim"]

        file = request.files.get("bukti_foto")
        nama_file = None

        if file and file.filename:

            if not allowed_file(file.filename):
                return "Format foto tidak didukung!"

            nama_file = secure_filename(file.filename)
            nama_file = f"{session['user_id']}_{nama_file}"

            os.makedirs(
                UPLOAD_FOLDER,
                exist_ok=True
            )

            file.save(
                os.path.join(UPLOAD_FOLDER, nama_file)
            )

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            sql = """
                INSERT INTO pengaduan
                (
                    user_id,
                    kategori,
                    judul,
                    isi_pengaduan,
                    bukti_foto,
                    anonim,
                    status
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """

            cursor.execute(
                sql,
                (
                    session["user_id"],
                    kategori,
                    judul,
                    isi_pengaduan,
                    nama_file,
                    anonim,
                    "Menunggu"
                )
            )

            connection.commit()

            cursor.close()
            connection.close()

            return render_template(
                "pengaduan_berhasil.html"
            )

        except Exception as e:
            return f"Pengaduan gagal dikirim: {e}"

    return render_template("buat_pengaduan.html")


# ==========================================
# HALAMAN REGISTRASI
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        nama = request.form["nama"]
        nim = request.form["nim"]
        email = request.form["email"]
        password = request.form["password"]

        password_hash = generate_password_hash(password)

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            sql = """
                INSERT INTO users
                (nama, nim, email, password, role)
                VALUES (%s, %s, %s, %s, %s)
            """

            cursor.execute(
                sql,
                (
                    nama,
                    nim,
                    email,
                    password_hash,
                    "mahasiswa"
                )
            )

            connection.commit()

            cursor.close()
            connection.close()

            return render_template(
                "registrasi_berhasil.html"
            )

        except Exception as e:
            return f"Registrasi gagal: {e}"

    return render_template("register.html")


# ==========================================
# RIWAYAT PENGADUAN MAHASISWA
# ==========================================

@app.route("/riwayat-pengaduan")
def riwayat_pengaduan():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "mahasiswa":
        return "Akses ditolak!"

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        sql = """
            SELECT *
            FROM pengaduan
            WHERE user_id = %s
            ORDER BY created_at DESC
        """

        cursor.execute(
            sql,
            (session["user_id"],)
        )

        data_pengaduan = cursor.fetchall()

        cursor.close()
        connection.close()

        return render_template(
            "riwayat_pengaduan.html",
            pengaduan=data_pengaduan
        )

    except Exception as e:
        return f"Gagal mengambil riwayat pengaduan: {e}"


# ==========================================
# DASHBOARD ADMIN PRODI
# ==========================================

@app.route("/dashboard-admin")
def dashboard_admin():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "admin":
        return "Akses ditolak!"

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        sql = """
            SELECT
                pengaduan.*,
                users.nama,
                users.nim
            FROM pengaduan
            JOIN users
                ON pengaduan.user_id = users.id
            ORDER BY pengaduan.created_at DESC
        """

        cursor.execute(sql)

        data_pengaduan = cursor.fetchall()

        cursor.execute("""
            SELECT
                COUNT(*) AS total,
                SUM(status = 'Menunggu') AS menunggu,
                SUM(status = 'Diproses') AS diproses,
                SUM(status = 'Selesai') AS selesai,
                SUM(status = 'Ditolak') AS ditolak
            FROM pengaduan
        """)

        statistik = cursor.fetchone()

        cursor.close()
        connection.close()

        return render_template(
            "dashboard_admin.html",
            nama=session["nama"],
            pengaduan=data_pengaduan,
            statistik=statistik
        )

    except Exception as e:
        return f"Gagal membuka Dashboard Admin: {e}"


# ==========================================
# DETAIL PENGADUAN
# ==========================================

@app.route("/detail-pengaduan/<int:id>")
def detail_pengaduan(id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "admin":
        return "Akses ditolak!"

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        sql = """
            SELECT
                pengaduan.*,
                users.nama,
                users.nim
            FROM pengaduan
            JOIN users
                ON pengaduan.user_id = users.id
            WHERE pengaduan.id = %s
        """

        cursor.execute(sql, (id,))

        data = cursor.fetchone()

        cursor.close()
        connection.close()

        if data is None:
            return "Pengaduan tidak ditemukan!"

        return render_template(
            "detail_pengaduan.html",
            pengaduan=data
        )

    except Exception as e:
        return f"Gagal membuka detail pengaduan: {e}"


# ==========================================
# UPDATE PENGADUAN ADMIN
# ==========================================

@app.route("/update-pengaduan/<int:id>", methods=["POST"])
def update_pengaduan(id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "admin":
        return "Akses ditolak!"

    status = request.form.get("status")

    tanggapan = request.form.get(
        "tanggapan_admin",
        ""
    ).strip()

    alasan = request.form.get(
        "alasan_penolakan",
        ""
    ).strip()

    status_valid = [
        "Menunggu",
        "Diproses",
        "Selesai",
        "Ditolak"
    ]

    if status not in status_valid:
        return "Status pengaduan tidak valid!"

    if status == "Ditolak" and not alasan:
        return "Alasan penolakan wajib diisi!"

    if status != "Ditolak":
        alasan = ""

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        sql = """
            UPDATE pengaduan
            SET
                status = %s,
                tanggapan_admin = %s,
                alasan_penolakan = %s
            WHERE id = %s
        """

        cursor.execute(
            sql,
            (
                status,
                tanggapan,
                alasan,
                id
            )
        )

        connection.commit()

        cursor.close()
        connection.close()

        return redirect(
            url_for("detail_pengaduan", id=id)
        )

    except Exception as e:
        return f"Gagal memperbarui pengaduan: {e}"


# ==========================================
# LAPORAN PENGADUAN ADMIN
# ==========================================

@app.route("/laporan-pengaduan")
def laporan_pengaduan():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "admin":
        return "Akses ditolak!"

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        # Rekap berdasarkan kategori
        sql = """
            SELECT
                kategori,
                COUNT(*) AS jumlah
            FROM pengaduan
            GROUP BY kategori
            ORDER BY jumlah DESC
        """

        cursor.execute(sql)

        laporan_kategori = cursor.fetchall()

        # Rekap berdasarkan status
        sql = """
            SELECT
                status,
                COUNT(*) AS jumlah
            FROM pengaduan
            GROUP BY status
        """

        cursor.execute(sql)

        laporan_status = cursor.fetchall()

        # Mengambil seluruh data pengaduan
        sql = """
            SELECT
                pengaduan.*,
                users.nama,
                users.nim
            FROM pengaduan
            JOIN users
                ON pengaduan.user_id = users.id
            ORDER BY pengaduan.created_at DESC
        """

        cursor.execute(sql)

        data_pengaduan = cursor.fetchall()

        cursor.close()
        connection.close()

        return render_template(
            "laporan_pengaduan.html",
            nama=session["nama"],
            laporan_kategori=laporan_kategori,
            laporan_status=laporan_status,
            pengaduan=data_pengaduan
        )

    except Exception as e:
        return f"Gagal membuka laporan pengaduan: {e}"


# ==========================================
# MENJALANKAN APLIKASI
# ==========================================

if __name__ == "__main__":
    app.run(debug=True)
