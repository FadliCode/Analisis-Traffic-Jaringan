"""Pemrosesan parallel dengan multiprocessing.Pool."""
from collections import Counter, defaultdict
from multiprocessing import Pool, freeze_support
from .analysis_common import window_key, finalize_result

def _process_chunk(chunk: list[dict]) -> dict:
    src_freq = Counter()
    port_freq = Counter()
    window_stats = defaultdict(lambda: {"connection_count": 0, "ports": set()})
    for row in chunk:
        src = row["src_ip"]
        port = str(int(row["dst_port"]))
        win = window_key(row["timestamp"])
        src_freq[src] += 1
        port_freq[port] += 1
        key = (src, win)
        window_stats[key]["connection_count"] += 1
        window_stats[key]["ports"].add(port)
    # Set diubah menjadi list agar hasil dapat dipickle dengan aman.
    return {
        "src_freq": dict(src_freq),
        "port_freq": dict(port_freq),
        "window_stats": {
            key: {"connection_count": value["connection_count"], "ports": list(value["ports"])}
            for key, value in window_stats.items()
        },
        "records": len(chunk),
    }

def _chunks(records: list[dict], workers: int) -> list[list[dict]]:
    if not records:
        return []
    chunk_count = min(workers * 4, len(records))
    chunk_size = (len(records) + chunk_count - 1) // chunk_count
    return [records[i:i + chunk_size] for i in range(0, len(records), chunk_size)]

def analyze_parallel(records: list[dict], workers: int = 2) -> dict:
    if workers < 1:
        raise ValueError("Jumlah worker minimal 1.")
    chunks = _chunks(records, workers)
    if not chunks:
        return finalize_result(0, Counter(), Counter(), {})
    with Pool(processes=workers) as pool:
        partials = pool.map(_process_chunk, chunks)

    src_freq, port_freq = Counter(), Counter()
    window_stats = defaultdict(lambda: {"connection_count": 0, "ports": set()})
    total = 0
    for part in partials:
        src_freq.update(part["src_freq"])
        port_freq.update(part["port_freq"])
        total += part["records"]
        for key, value in part["window_stats"].items():
            window_stats[key]["connection_count"] += value["connection_count"]
            window_stats[key]["ports"].update(value["ports"])

    return finalize_result(total, src_freq, port_freq, window_stats)

if __name__ == "__main__":
    freeze_support()
