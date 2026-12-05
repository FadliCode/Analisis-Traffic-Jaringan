"""Fungsi bersama untuk parsing waktu dan format hasil."""
from datetime import datetime

EXCESSIVE_THRESHOLD = 30       # lebih dari 30 koneksi / IP / window
PORT_SCAN_THRESHOLD = 20       # minimal 20 port tujuan unik / IP / window
WINDOW_SECONDS = 60

def window_key(timestamp: str) -> int:
    dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    return int(dt.timestamp()) // WINDOW_SECONDS

def finalize_result(total_records, src_freq, port_freq, window_stats):
    anomalies = []
    for (src_ip, window), stats in window_stats.items():
        count = stats["connection_count"]
        unique_ports = len(stats["ports"])
        if count > EXCESSIVE_THRESHOLD:
            anomalies.append({
                "src_ip": src_ip,
                "window_start_epoch": window * WINDOW_SECONDS,
                "anomaly_type": "excessive_connection",
                "metric_value": count,
                "threshold": EXCESSIVE_THRESHOLD,
            })
        if unique_ports >= PORT_SCAN_THRESHOLD:
            anomalies.append({
                "src_ip": src_ip,
                "window_start_epoch": window * WINDOW_SECONDS,
                "anomaly_type": "port_scan",
                "metric_value": unique_ports,
                "threshold": PORT_SCAN_THRESHOLD,
            })
    anomalies.sort(key=lambda x: (x["src_ip"], x["window_start_epoch"], x["anomaly_type"]))
    return {
        "total_records": total_records,
        "src_ip_frequency": dict(sorted(src_freq.items())),
        "dst_port_frequency": dict(sorted(port_freq.items(), key=lambda x: int(x[0]))),
        "anomalies": anomalies,
    }
