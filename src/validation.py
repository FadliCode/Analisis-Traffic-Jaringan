"""Validasi kesetaraan hasil sequential dan parallel."""
import json

def normalize(result: dict) -> str:
    return json.dumps(result, sort_keys=True, ensure_ascii=False)

def validate_results(sequential_result: dict, parallel_result: dict) -> tuple[bool, str]:
    if sequential_result["total_records"] != parallel_result["total_records"]:
        return False, "Jumlah record berbeda."
    if sequential_result["src_ip_frequency"] != parallel_result["src_ip_frequency"]:
        return False, "Frekuensi src_ip berbeda."
    if sequential_result["dst_port_frequency"] != parallel_result["dst_port_frequency"]:
        return False, "Frekuensi dst_port berbeda."
    if normalize(sequential_result["anomalies"]) != normalize(parallel_result["anomalies"]):
        return False, "Daftar anomali berbeda."
    return True, "VALID: output sequential dan parallel identik."
