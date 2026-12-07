"""Entry point proyek Kelompok 5."""
import argparse
import csv
from pathlib import Path
from src.generator import generate_dataset
from src.sequential import analyze_sequential
from src.parallel import analyze_parallel
from src.validation import validate_results
from src.benchmark import benchmark_records, save_benchmark, save_charts

MAX_RECORDS = 2_200_000


def load_records(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def generate_all():
    for size in (50000, 100000, 150000):
        generate_dataset(size, f"dataset/traffic_{size//1000}k.csv", seed=42)


def run_demo(path, workers):
    records = load_records(path)
    seq = analyze_sequential(records)
    par = analyze_parallel(records, workers)
    valid, message = validate_results(seq, par)
    print(f"Dataset       : {path}")
    print(f"Total record  : {len(records):,}")
    print(f"Jumlah IP     : {len(seq['src_ip_frequency']):,}")
    print(f"Jumlah port   : {len(seq['dst_port_frequency']):,}")
    print(f"Anomali       : {len(seq['anomalies']):,}")
    print(f"Validasi      : {message}")
    if not valid:
        raise SystemExit(1)
    print("\nContoh anomali:")
    for item in seq["anomalies"][:10]:
        print(item)


def run_benchmark(repeats):
    all_rows = []
    for size in (50000, 100000, 150000):
        path = Path(f"dataset/traffic_{size//1000}k.csv")
        if not path.exists():
            generate_dataset(size, path, seed=42)
        records = load_records(path)
        rows = benchmark_records(records, path.stem, workers_list=(2, 4, 8), repeats=repeats)
        all_rows.extend(rows)
        print(f"[OK] Benchmark selesai: {path.stem}")
    save_benchmark(all_rows)
    save_charts(all_rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Proyek Komputasi Paralel Kelompok 5")
    sub = parser.add_subparsers(dest="command", required=True)
    generate = sub.add_parser("generate", help="Buat dataset simulasi")
    generate.add_argument("--size", type=int, help="Jumlah baris (maksimal 2.200.000); tanpa opsi ini dibuat dataset default")
    generate.add_argument("--output", help="Lokasi output CSV (default otomatis untuk --size)")
    demo = sub.add_parser("demo", help="Jalankan sequential dan parallel")
    demo.add_argument("--file", default="dataset/traffic_50k.csv")
    demo.add_argument("--workers", type=int, default=4)
    bench = sub.add_parser("benchmark", help="Jalankan benchmark seluruh ukuran dataset")
    bench.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()

    if args.command == "generate":
        if args.size is None:
            if args.output:
                parser.error("--output harus digunakan bersama --size")
            generate_all()
        else:
            if not 1 <= args.size <= MAX_RECORDS:
                parser.error(f"--size harus antara 1 dan {MAX_RECORDS:,} baris")
            output = args.output or f"dataset/traffic_{args.size // 1000}k.csv"
            generate_dataset(args.size, output, seed=42)
    elif args.command == "demo":
        run_demo(args.file, args.workers)
    elif args.command == "benchmark":
        run_benchmark(args.repeats)
