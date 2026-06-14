# Pencatat Pemasukan & Pengeluaran Harian

Proyek Flask sederhana untuk mencatat pemasukan dan pengeluaran harian.

Fitur utama:
- Autentikasi pengguna (register/login)
- CRUD transaksi (pemasukan/pengeluaran)
- CRUD kategori dan akun (sederhana)
- Dashboard dengan ringkasan dan grafik (Chart.js)
- Database: SQLite (file `data.db`)

Setup (Windows PowerShell):

1. Buat virtual environment dan aktifkan:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependensi:

```powershell
pip install -r requirements.txt
```

3. Inisialisasi database (jalankan sekali):

```powershell
python db_init.py
```

4. Jalankan aplikasi (default sekarang menjalankan di port 1998):

```powershell
python app.py
```

5. Buka http://127.0.0.1:1998 di browser.

Fitur tambahan yang ditambahkan:
- Export CSV (menu Transaksi -> Export CSV)
- Import CSV (menu Transaksi -> Import CSV). Format minimal header: date,description,type,category,account,amount,note. Date dapat dalam format YYYY-MM-DD atau DD/MM/YYYY.
- Halaman Laporan (`/reports`) untuk filter per periode, ringkasan pemasukan/pengeluaran, dan ekspor.
- API REST sederhana untuk integrasi:
	- GET  `/api/transactions` - daftar transaksi (opsional filter `?type=income|expense`)
	- POST `/api/transactions` - buat transaksi (JSON payload: date,description,type,category,account,amount,note)
	- GET/PUT/DELETE `/api/transactions/<id>` - operasi detail

Catatan: Jika ingin gunakan MySQL alih-alih SQLite, atur `DATABASE_URL` environment variable (contoh: `mysql+pymysql://user:pass@host/dbname`) dan install dependensi yang diperlukan.

- Catatan: Jika linter di editor Anda menandai error import, pastikan Anda sudah aktifkan virtualenv dan menginstal dependensi.

Menghubungkan ke MySQL (opsional)
--------------------------------

Jika Anda ingin menggunakan MySQL (server) alih-alih SQLite lokal (`data.db`), ikuti langkah-langkah berikut.

1) Pastikan MySQL Server sudah terinstall dan berjalan di mesin Anda, atau Anda punya akses ke server MySQL remote.

2) Buat database dan user (contoh menggunakan mysql client):

```sql
CREATE DATABASE ekas CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
CREATE USER 'ekasuser'@'localhost' IDENTIFIED BY 'strongpassword';
GRANT ALL PRIVILEGES ON ekas.* TO 'ekasuser'@'localhost';
FLUSH PRIVILEGES;
```

3) Install dependency yang diperlukan (sudah ditambahkan di `requirements.txt` - `PyMySQL`). Di PowerShell:

```powershell
# aktifkan virtualenv jika belum
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

4) Set environment variable `DATABASE_URL` ke connection string SQLAlchemy format. Contoh (PowerShell):

```powershell
$env:DATABASE_URL = "mysql+pymysql://ekasuser:strongpassword@127.0.0.1:3306/ekas"
```

Catatan: Jika DB berada di host lain, ganti host/port sesuai. Jika password atau user mengandung karakter khusus, pertimbangkan encode URL atau gunakan file `.env`.

5) Inisialisasi skema di MySQL (jalankan sekali):

```powershell
python db_init.py
```

6) Jalankan aplikasi seperti biasa:

```powershell
python app.py
```

Jika koneksi gagal, periksa pesan error di console. Kegagalan umum:
- PyMySQL belum terinstall: jalankan `pip install PyMySQL`.
- MySQL tidak menerima koneksi dari host (cek bind-address dan firewall).
- Kredensial salah.

Catatan teknis
- Aplikasi sudah membaca `DATABASE_URL` dari environment melalui `config.py`. Jika variabel ini diset ke connection string MySQL (contoh di atas), SQLAlchemy akan menggunakan MySQL.
- Alternatif driver: `mysqlclient` (lebih cepat) — namun instalasinya di Windows memerlukan build tools; `PyMySQL` lebih mudah karena pure-Python.

Membuat shortcut Desktop (Windows)
---------------------------------

Saya menyediakan dua skrip di folder proyek untuk membuat shortcut Desktop yang menjalankan aplikasi:

- `run_app.ps1` — mengaktifkan virtualenv (jika ada) dan menjalankan `app.py`.
- `create_shortcut.ps1` — membuat shortcut `e-KAS.lnk` pada Desktop Anda yang menjalankan `run_app.ps1` di PowerShell.

Cara membuat shortcut (jalankan dari folder proyek di PowerShell):

```powershell
# jalankan sekali untuk membuat shortcut di Desktop
powershell -ExecutionPolicy Bypass -File .\create_shortcut.ps1
```

Setelah itu Anda akan menemukan `e-KAS.lnk` di Desktop. Klik shortcut untuk membuka PowerShell yang menjalankan aplikasi.

Catatan: Jika PowerShell menolak menjalankan skrip karena ExecutionPolicy, jalankan command di atas dengan `-ExecutionPolicy Bypass` seperti contoh.

Perubahan penting tentang multi-user data
- Aplikasi sekarang menyimpan `Category`, `Account`, dan `Transaction` dengan `user_id` sehingga setiap pengguna hanya melihat data mereka sendiri.
- Jika Anda sudah memiliki `data.db` lama dari versi sebelumnya, struktur tabel berubah. Untuk memulai bersih, hapus file `data.db` lalu jalankan `python db_init.py` untuk membuat skema dan seed admin.
