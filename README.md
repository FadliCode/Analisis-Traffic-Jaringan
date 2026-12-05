# Kelompok 5 — Analisis Trafik Jaringan dengan Multiprocessing

## Ruang lingkup
Program ini mengimplementasikan pengolahan data trafik jaringan, perhitungan frekuensi IP/port, deteksi pola anomali berbasis aturan, pembagian pekerjaan ke beberapa worker, serta evaluasi waktu dan ketepatan hasil. Dataset yang dibuat adalah **simulasi**, bukan trafik jaringan aktual.

## Struktur
- `dataset/`: CSV simulasi 50k, 100k, 150k
- `src/generator.py`: pembangkit dataset
- `src/sequential.py`: baseline sequential
- `src/parallel.py`: multiprocessing
- `src/validation.py`: pembanding hasil
- `src/benchmark.py`: eksperimen dan grafik
- `results/`: hasil benchmark dan grafik
- `docs/`: tempat proposal dan laporan
- `presentation/`: tempat PPT
- `tests/`: pengujian otomatis
- `main.py`: entry point

## Persiapan
Gunakan Python 3.10 atau lebih baru.

```bash
python -m venv .venv
```

Windows:
```powershell
.venv\Scripts\activate
```

Linux/macOS:
```bash
source .venv/bin/activate
```

Install:
```bash
pip install -r requirements.txt
```

## Menjalankan
Dari folder `kelompok5`:

1. Buat dataset:
```bash
python main.py generate
```

2. Demo sequential vs parallel:
```bash
python main.py demo --file dataset/traffic_50k.csv --workers 4
```

3. Jalankan benchmark 5 pengulangan:
```bash
python main.py benchmark --repeats 5
```

4. Jalankan tes:
```bash
python -m unittest discover -s tests -v
```

## Aturan deteksi simulasi
- Excessive connection: lebih dari 30 koneksi dari satu IP pada satu window 60 detik.
- Port scanning pattern: minimal 20 port tujuan unik dari satu IP pada satu window 60 detik.

Ambang tersebut adalah parameter eksperimen kelompok, bukan definisi universal serangan.

## Metrik
- Speedup = waktu sequential / waktu parallel
- Efficiency = speedup / jumlah worker

Timing utama mencakup pemrosesan di memori, pembagian chunk, pembuatan worker, komunikasi, dan penggabungan hasil. Pembacaan CSV dan pembuatan dataset berada di luar timing utama.

## Catatan metodologi
1. Jalankan pada komputer yang sama dan tutup beban kerja berat lain.
2. Catat spesifikasi CPU, RAM, OS, dan versi Python di laporan.
3. Lakukan minimal 5 repetisi tiap skenario.
4. Jangan mengubah dataset atau threshold di tengah eksperimen final.
5. Angka performa harus berasal dari eksekusi aktual, bukan perkiraan.
6. Untuk eksperimen formal, pertimbangkan melaporkan median selain rata-rata agar dampak outlier terlihat.

## Catatan implementasi
Generator menyimpan `traffic_label` sebagai ground truth sintetis tambahan untuk membantu mengecek apakah pola yang diinjeksi masuk akal. Evaluasi utama program tetap membandingkan hasil analisis sequential dan parallel. Jika ingin menghitung precision/recall deteksi terhadap label simulasi, itu merupakan analisis tambahan yang harus dijelaskan terpisah.
# Analisis-Traffic-Jaringan
