"""Generator dataset trafik jaringan sintetis untuk proyek Kelompok 5."""
from __future__ import annotations

import argparse
import csv
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

MAX_RECORDS = 2_200_000
FIELDS = [
    "record_id", "timestamp", "src_ip", "dst_ip", "src_port", "dst_port",
    "protocol", "packet_count", "byte_count", "duration", "connection_status",
    "traffic_label"
]


def _anomaly_budget(n: int) -> int:
    budget = max(100, int(n * 0.02))
    return min(budget, n // 5)


def _normal_record(record_id: int, rng: random.Random, start: datetime,
                   normal_sources: list[str], destinations: list[str],
                   common_ports: list[int]) -> dict:
    ts = start + timedelta(seconds=rng.randrange(3600))
    return {
        "record_id": record_id,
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
    }


def _anomaly_record(record_id: int, anomaly_index: int, rng: random.Random,
                    start: datetime, destinations: list[str],
                    common_ports: list[int]) -> dict:
    # 45 koneksi dari satu IP, lalu 25 port unik; sisa budget dibagi rata.
    if anomaly_index < 45 or (anomaly_index >= 70 and anomaly_index % 2 == 0):
        src_ip = "10.255.0.1"
        dst_port = common_ports[anomaly_index % len(common_ports)]
        label = "excessive_connection"
    else:
        src_ip = "10.255.0.2"
        dst_port = 1000 + anomaly_index if anomaly_index < 70 else 2000 + anomaly_index
        label = "port_scan"

    ts = start + timedelta(seconds=1200 + rng.randrange(0, 50))
    return {
        "record_id": record_id,
        "timestamp": ts.isoformat(),
        "src_ip": src_ip,
        "dst_ip": rng.choice(destinations),
        "src_port": rng.randint(1024, 65535),
        "dst_port": dst_port,
        "protocol": "TCP",
        "packet_count": rng.randint(5, 60),
        "byte_count": rng.randint(500, 50000),
        "duration": round(rng.uniform(0.01, 15.0), 3),
        "connection_status": "SUCCESS",
        "traffic_label": label,
    }


def generate_records(n: int, seed: int = 42) -> list[dict]:
    """Membuat n record. traffic_label adalah ground truth data simulasi."""
    if not 1 <= n <= MAX_RECORDS:
        raise ValueError(f"Jumlah record harus antara 1 dan {MAX_RECORDS:,}.")
    rng = random.Random(seed)
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    normal_sources = [f"10.0.{i // 250}.{(i % 250) + 1}" for i in range(1, 501)]
    destinations = [f"192.168.{i // 250}.{(i % 250) + 1}" for i in range(1, 501)]
    common_ports = [80, 443, 53, 22, 123, 8080, 3306, 25]
    anomaly_budget = _anomaly_budget(n)
    normal_n = n - anomaly_budget

    records = [
        _normal_record(i + 1, rng, start, normal_sources, destinations, common_ports)
        for i in range(normal_n)
    ]
    records.extend(
        _anomaly_record(normal_n + j + 1, j, rng, start, destinations, common_ports)
        for j in range(anomaly_budget)
    )
    rng.shuffle(records)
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


def _write_large_csv(n: int, output: str | Path, seed: int) -> None:
    """Tulis dataset besar bertahap agar tidak menahan jutaan dict di RAM."""
    if not 1 <= n <= MAX_RECORDS:
        raise ValueError(f"Jumlah record harus antara 1 dan {MAX_RECORDS:,}.")
    rng = random.Random(seed)
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    normal_sources = [f"10.0.{i // 250}.{(i % 250) + 1}" for i in range(1, 501)]
    destinations = [f"192.168.{i // 250}.{(i % 250) + 1}" for i in range(1, 501)]
    common_ports = [80, 443, 53, 22, 123, 8080, 3306, 25]
    budget = _anomaly_budget(n)
    # Hanya menyimpan posisi anomali (2% dari baris), bukan seluruh dataset.
    anomaly_positions = set(rng.sample(range(n), budget))
    anomaly_index = 0

    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for record_id in range(1, n + 1):
            if record_id - 1 in anomaly_positions:
                row = _anomaly_record(record_id, anomaly_index, rng, start, destinations, common_ports)
                anomaly_index += 1
            else:
                row = _normal_record(record_id, rng, start, normal_sources, destinations, common_ports)
            writer.writerow(row)


def generate_dataset(n: int, output: str | Path, seed: int = 42) -> None:
    """Generate and write up to 2.2 million synthetic traffic rows."""
    if not 1 <= n <= MAX_RECORDS:
        raise ValueError(f"Jumlah record harus antara 1 dan {MAX_RECORDS:,}.")
    # Dataset besar ditulis secara streaming untuk menghindari pemakaian RAM berlebih.
    if n > 600_000:
        _write_large_csv(n, output, seed)
    else:
        write_csv(generate_records(n, seed), output)
    print(f"[OK] {n:,} record tersimpan: {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generator trafik jaringan sintetis")
    parser.add_argument("--size", type=int, default=50000)
    parser.add_argument("--output", default="dataset/traffic_50k.csv")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    generate_dataset(args.size, args.output, args.seed)
