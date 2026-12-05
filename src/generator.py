"""Generator dataset trafik jaringan sintetis untuk proyek Kelompok 5."""
from __future__ import annotations
import argparse
import csv
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

FIELDS = [
    "record_id", "timestamp", "src_ip", "dst_ip", "src_port", "dst_port",
    "protocol", "packet_count", "byte_count", "duration", "connection_status",
    "traffic_label"
]

def generate_records(n: int, seed: int = 42) -> list[dict]:
    """Membuat n record. traffic_label adalah ground truth khusus data simulasi."""
    if n < 1:
        raise ValueError("Jumlah record harus lebih dari 0.")
    rng = random.Random(seed)
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    normal_sources = [f"10.0.{i // 250}.{(i % 250) + 1}" for i in range(1, 501)]
    destinations = [f"192.168.{i // 250}.{(i % 250) + 1}" for i in range(1, 501)]
    common_ports = [80, 443, 53, 22, 123, 8080, 3306, 25]
    records = []

    # Tentukan jumlah anomali yang cukup untuk menguji dua aturan.
    anomaly_budget = max(100, int(n * 0.02))
    anomaly_budget = min(anomaly_budget, n // 5)
    normal_n = n - anomaly_budget

    for i in range(normal_n):
        second = rng.randrange(3600)
        ts = start + timedelta(seconds=second)
        records.append({
            "record_id": i + 1,
            "timestamp": ts.isoformat(),
            "src_ip": rng.choice(normal_sources),
            "dst_ip": rng.choice(destinations),
            "src_port": rng.randint(1024, 65535),
            "dst_port": rng.choice(common_ports),
            "protocol": rng.choice(["TCP", "UDP", "ICMP"]),
            "packet_count": rng.randint(1, 20),
            "byte_count": rng.randint(40, 15000),
            "duration": round(rng.uniform(0.01, 8.0), 3),
            "connection_status": rng.choice(["SUCCESS", "SUCCESS", "SUCCESS", "FAILED"]),
            "traffic_label": "normal",
        })

    # Pola excessive connection: >30 koneksi dari satu IP pada satu window 60 detik.
    # Pola port scan: >=20 dst_port unik dari satu IP pada satu window 60 detik.
    excessive_ip = "10.255.0.1"
    scanning_ip = "10.255.0.2"
    anomaly_start = start + timedelta(seconds=1200)
    anomaly_records = []
    for j in range(45):
        anomaly_records.append({
            "src_ip": excessive_ip,
            "dst_port": common_ports[j % len(common_ports)],
            "traffic_label": "excessive_connection",
        })
    for j in range(25):
        anomaly_records.append({
            "src_ip": scanning_ip,
            "dst_port": 1000 + j,
            "traffic_label": "port_scan",
        })

    # Isi sisa budget dengan variasi tambahan pada kedua pola.
    while len(anomaly_records) < anomaly_budget:
        j = len(anomaly_records)
        if j % 2 == 0:
            anomaly_records.append({
                "src_ip": excessive_ip,
                "dst_port": common_ports[j % len(common_ports)],
                "traffic_label": "excessive_connection",
            })
        else:
            anomaly_records.append({
                "src_ip": scanning_ip,
                "dst_port": 2000 + j,
                "traffic_label": "port_scan",
            })

    for j, anomaly in enumerate(anomaly_records[:anomaly_budget]):
        ts = anomaly_start + timedelta(seconds=rng.randrange(0, 50))
        records.append({
            "record_id": normal_n + j + 1,
            "timestamp": ts.isoformat(),
            "src_ip": anomaly["src_ip"],
            "dst_ip": rng.choice(destinations),
            "src_port": rng.randint(1024, 65535),
            "dst_port": anomaly["dst_port"],
            "protocol": "TCP",
            "packet_count": rng.randint(5, 60),
            "byte_count": rng.randint(500, 50000),
            "duration": round(rng.uniform(0.01, 15.0), 3),
            "connection_status": "SUCCESS",
            "traffic_label": anomaly["traffic_label"],
        })

    rng.shuffle(records)
    # ID unik dipertahankan setelah pengacakan.
    for idx, row in enumerate(records, start=1):
        row["record_id"] = idx
    return records

def write_csv(records: list[dict], output: str | Path) -> None:
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(records)

def generate_dataset(n: int, output: str | Path, seed: int = 42) -> None:
    write_csv(generate_records(n, seed), output)
    print(f"[OK] {n:,} record tersimpan: {output}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generator trafik jaringan sintetis")
    parser.add_argument("--size", type=int, default=50000)
    parser.add_argument("--output", default="dataset/traffic_50k.csv")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    generate_dataset(args.size, args.output, args.seed)
