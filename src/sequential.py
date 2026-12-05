"""Baseline pemrosesan sequential."""
from collections import Counter, defaultdict
from .analysis_common import window_key, finalize_result

def analyze_sequential(records: list[dict]) -> dict:
    src_freq = Counter()
    port_freq = Counter()
    window_stats = defaultdict(lambda: {"connection_count": 0, "ports": set()})

    for row in records:
        src = row["src_ip"]
        port = str(int(row["dst_port"]))
        win = window_key(row["timestamp"])
        src_freq[src] += 1
        port_freq[port] += 1
        key = (src, win)
        window_stats[key]["connection_count"] += 1
        window_stats[key]["ports"].add(port)

    return finalize_result(len(records), src_freq, port_freq, window_stats)
