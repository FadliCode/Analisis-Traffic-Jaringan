# Menjalankan dashboard web

Dashboard Flask untuk menganalisis CSV trafik jaringan, melihat pola anomali simulasi, dan membandingkan pemrosesan sequential dengan multiprocessing.

## Persiapan

Gunakan Python 3.10 atau lebih baru. Dari direktori utama proyek:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

Jika dataset bawaan belum ada, buat terlebih dahulu:

```bash
python main.py generate
```

## Jalankan aplikasi

```bash
python app.py
```

Buka http://127.0.0.1:5000 di browser. Pilih dataset yang tersedia atau unggah CSV berisi kolom `timestamp`, `src_ip`, dan `dst_port`. Kolom `protocol` ditampilkan jika tersedia. Upload diproses sementara, tidak disimpan, dibatasi 25 MB dan 250.000 baris. Jumlah worker dapat dipilih antara 2, 4, atau 8 di antarmuka.

Dashboard menjalankan algoritma sequential dan parallel yang ada di `src/`, kemudian memvalidasi kecocokan hasilnya. Waktu benchmark adalah hasil eksekusi aktual pada mesin yang menjalankan aplikasi; hasil dapat berbeda menurut perangkat. Threshold deteksi mengikuti aturan simulasi yang dijelaskan di README utama.

Aplikasi hanya mendengarkan pada `127.0.0.1` secara default.
