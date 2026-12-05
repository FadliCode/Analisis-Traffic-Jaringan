"""Benchmark sequential vs multiprocessing dan ekspor hasil CSV/grafik."""
import csv
import statistics
import time
from pathlib import Path
from .sequential import analyze_sequential
from .parallel import analyze_parallel
from .validation import validate_results

def benchmark_records(records, dataset_name, workers_list=(2, 4, 8), repeats=5):
    # Warm-up kecil agar overhead import/initialisasi awal tidak mendominasi.
    sample = records[:min(1000, len(records))]
    analyze_sequential(sample)
    rows = []

    seq_times = []
    seq_result = None
    for _ in range(repeats):
        start = time.perf_counter()
        seq_result = analyze_sequential(records)
        seq_times.append(time.perf_counter() - start)
    seq_avg = statistics.mean(seq_times)

    for workers in workers_list:
        parallel_times = []
        valid = True
        message = ""
        for _ in range(repeats):
            start = time.perf_counter()
            par_result = analyze_parallel(records, workers)
            parallel_times.append(time.perf_counter() - start)
            valid, message = validate_results(seq_result, par_result)
            if not valid:
                raise RuntimeError(f"Validasi gagal ({dataset_name}, {workers} worker): {message}")
        par_avg = statistics.mean(parallel_times)
        speedup = seq_avg / par_avg if par_avg else 0
        efficiency = speedup / workers
        rows.append({
            "dataset": dataset_name,
            "records": len(records),
            "method": "parallel",
            "workers": workers,
            "sequential_avg_seconds": round(seq_avg, 6),
            "parallel_avg_seconds": round(par_avg, 6),
            "speedup": round(speedup, 4),
            "efficiency": round(efficiency, 4),
            "validation": "PASS" if valid else "FAIL",
            "validation_message": message,
            "repeats": repeats,
        })
    rows.append({
        "dataset": dataset_name,
        "records": len(records),
        "method": "sequential",
        "workers": 1,
        "sequential_avg_seconds": round(seq_avg, 6),
        "parallel_avg_seconds": "",
        "speedup": 1.0,
        "efficiency": 1.0,
        "validation": "BASELINE",
        "validation_message": "Sequential baseline",
        "repeats": repeats,
    })
    return rows

def save_benchmark(rows, output="results/benchmark.csv"):
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0].keys()) if rows else []
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"[OK] Hasil benchmark: {path}")

def save_charts(rows, output_dir="results/charts"):
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("[INFO] matplotlib belum terpasang; grafik dilewati.")
        return
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    datasets = sorted({r["dataset"] for r in rows})
    for dataset in datasets:
        subset = [r for r in rows if r["dataset"] == dataset and r["method"] == "parallel"]
        if not subset:
            continue
        labels = [str(r["workers"]) for r in subset]
        times = [float(r["parallel_avg_seconds"]) for r in subset]
        plt.figure()
        plt.bar(labels, times)
        plt.xlabel("Jumlah worker")
        plt.ylabel("Rata-rata waktu (detik)")
        plt.title(f"Waktu parallel — {dataset}")
        plt.tight_layout()
        plt.savefig(out / f"parallel_time_{dataset}.png", dpi=150)
        plt.close()

        speedups = [float(r["speedup"]) for r in subset]
        plt.figure()
        plt.plot(labels, speedups, marker="o")
        plt.xlabel("Jumlah worker")
        plt.ylabel("Speedup")
        plt.title(f"Speedup — {dataset}")
        plt.tight_layout()
        plt.savefig(out / f"speedup_{dataset}.png", dpi=150)
        plt.close()
