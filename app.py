"""Flask dashboard for the network traffic analysis project."""
from __future__ import annotations

import csv
import io
import time
from collections import Counter
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from src.parallel import analyze_parallel
from src.sequential import analyze_sequential
from src.validation import validate_results

ROOT = Path(__file__).resolve().parent
DATASET_DIR = ROOT / "dataset"
DATASET_FILES = {
    "traffic_50k.csv",
    "traffic_100k.csv",
    "traffic_150k.csv",
    "traffic_300k.csv",
    "traffic_400k.csv",
    "traffic_600k.csv",
}
REQUIRED_COLUMNS = {"timestamp", "src_ip", "dst_port"}
MAX_RECORDS = 2_500_000
MAX_WORKERS = 8
MAX_UPLOAD_SIZE = 250 * 1024 * 1024

app = Flask(__name__)
# Batasi upload CSV hingga 250 MiB (sekitar 250 MB).
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_SIZE


def load_csv(stream) -> tuple[list[dict], Counter]:
    """Read and validate a traffic CSV without persisting uploaded files."""
    text_stream = io.TextIOWrapper(stream, encoding="utf-8-sig", newline="")
    reader = csv.DictReader(text_stream)
    columns = set(reader.fieldnames or [])
    missing = REQUIRED_COLUMNS - columns
    if missing:
        raise ValueError("Kolom wajib tidak ditemukan: " + ", ".join(sorted(missing)))

    records: list[dict] = []
    protocols: Counter = Counter()
    for line_number, row in enumerate(reader, start=2):
        if len(records) >= MAX_RECORDS:
            raise ValueError(f"Dataset melebihi batas {MAX_RECORDS:,} baris.")
        try:
            timestamp = (row.get("timestamp") or "").strip()
            src_ip = (row.get("src_ip") or "").strip()
            dst_port = int(row.get("dst_port", ""))
            if not timestamp or not src_ip or not 1 <= dst_port <= 65535:
                raise ValueError
            records.append({**row, "timestamp": timestamp, "src_ip": src_ip, "dst_port": dst_port})
            protocol = (row.get("protocol") or "OTHER").strip().upper() or "OTHER"
            protocols[protocol] += 1
        except (TypeError, ValueError):
            raise ValueError(f"Baris {line_number} memiliki timestamp, IP, atau port yang tidak valid.") from None
    if not records:
        raise ValueError("CSV tidak memiliki data trafik untuk dianalisis.")
    return records, protocols


def load_selected_dataset(filename: str) -> tuple[list[dict], Counter]:
    if filename not in DATASET_FILES:
        raise ValueError("Pilih dataset yang tersedia.")
    path = DATASET_DIR / filename
    if not path.is_file():
        raise ValueError(f"{filename} belum tersedia. Jalankan `python main.py generate` terlebih dahulu.")
    with path.open("rb") as stream:
        return load_csv(stream)


@app.get("/")
def index():
    available = [
        {
            "name": name,
            "records": int(name.split("_")[1].removesuffix("k.csv")) * 1000,
            "available": (DATASET_DIR / name).is_file()
        }
        for name in (
            "traffic_50k.csv",
            "traffic_100k.csv",
            "traffic_150k.csv",
            "traffic_300k.csv",
            "traffic_400k.csv",
            "traffic_600k.csv"
        )
    ]

    return render_template("index.html", datasets=available)


@app.post("/api/analyze")
def analyze():
    try:
        uploaded = request.files.get("file")
        if uploaded and uploaded.filename:
            if not uploaded.filename.lower().endswith(".csv"):
                raise ValueError("Unggah file berformat CSV.")
            records, protocols = load_csv(uploaded.stream)
            dataset_name = Path(uploaded.filename).name
        else:
            filename = request.form.get("dataset", "traffic_50k.csv")
            records, protocols = load_selected_dataset(filename)
            dataset_name = filename

        try:
            workers = int(request.form.get("workers", "4"))
        except ValueError:
            raise ValueError("Jumlah worker harus berupa angka.") from None
        if not 1 <= workers <= MAX_WORKERS:
            raise ValueError(f"Jumlah worker harus antara 1 dan {MAX_WORKERS}.")

        start = time.perf_counter()
        sequential = analyze_sequential(records)
        sequential_seconds = time.perf_counter() - start

        start = time.perf_counter()
        parallel = analyze_parallel(records, workers=workers)
        parallel_seconds = time.perf_counter() - start

        valid, validation_message = validate_results(sequential, parallel)
        if not valid:
            return jsonify({"error": "Validasi hasil sequential dan parallel gagal."}), 500

        top_ports = sorted(
            sequential["dst_port_frequency"].items(),
            key=lambda item: (-item[1], int(item[0])),
        )[:8]
        top_ips = sorted(
            sequential["src_ip_frequency"].items(), key=lambda item: (-item[1], item[0])
        )[:6]
        anomalies = sequential["anomalies"]
        anomaly_types = Counter(item["anomaly_type"] for item in anomalies)
        for item in anomalies:
            item["window_start"] = time.strftime(
                "%d %b %Y, %H:%M:%S", time.gmtime(item["window_start_epoch"])
            )

        return jsonify({
            "dataset": dataset_name,
            "total_records": len(records),
            "unique_ips": len(sequential["src_ip_frequency"]),
            "unique_ports": len(sequential["dst_port_frequency"]),
            "anomaly_count": len(anomalies),
            "anomaly_types": {
                "excessive_connection": anomaly_types["excessive_connection"],
                "port_scan": anomaly_types["port_scan"],
            },
            "protocols": [{"name": key, "count": value} for key, value in protocols.most_common()],
            "top_ports": [{"port": key, "count": value} for key, value in top_ports],
            "top_ips": [{"ip": key, "count": value} for key, value in top_ips],
            "anomalies": anomalies[:100],
            "anomalies_truncated": len(anomalies) > 100,
            "sequential_seconds": round(sequential_seconds, 4),
            "parallel_seconds": round(parallel_seconds, 4),
            "speedup": round(sequential_seconds / parallel_seconds, 2) if parallel_seconds else 0,
            "workers": workers,
            "validation": validation_message,
        })
    except (ValueError, UnicodeDecodeError, csv.Error) as error:
        return jsonify({"error": str(error)}), 400
    except OSError:
        return jsonify({"error": "Dataset tidak dapat dibaca."}), 400


@app.errorhandler(413)
def file_too_large(_error):
    return jsonify({"error": "Ukuran file maksimal 250 MB."}), 413


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
