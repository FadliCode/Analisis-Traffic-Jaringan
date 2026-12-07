Dataset CSV simulasi dibuat menggunakan generator proyek.

Buat dataset 2 juta baris (2% anomali sintetis / 40.000 baris):

    python main.py generate --size 2000000 --output dataset/traffic_2m.csv

Jalankan analisis sequential dan multiprocessing pada dataset tersebut:

    python main.py demo --file dataset/traffic_2m.csv --workers 4

Atau jalankan aplikasi web dengan `python app.py`, buka http://127.0.0.1:5000,
lalu pilih `traffic_2m.csv` pada menu dataset. Bila belum ada, buat dulu dengan
perintah generate di atas. Dataset tidak disertakan sebagai CSV di Git karena
ukurannya ratusan MB; generator membuatnya secara streaming agar pembuatan data
tidak menahan seluruh baris di RAM. Batas generator dan aplikasi adalah
2.200.000 baris.
