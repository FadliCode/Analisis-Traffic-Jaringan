Dataset CSV simulasi dibuat menggunakan generator proyek.

Buat 2 juta baris (format kolom sama seperti dataset lain, dengan 2% anomali sintetis / 40.000 baris):

    python main.py generate --size 2000000 --output dataset/traffic_2m.csv

Dataset besar ditulis bertahap agar penggunaan memori tetap rendah. File hasilnya sekitar 200 MB dan tidak disimpan di GitHub karena melebihi batas ukuran file Git biasa. Untuk menganalisisnya lewat dashboard, unggah CSV tersebut; batas aplikasi saat ini 2.500.000 baris dan 250 MiB.
