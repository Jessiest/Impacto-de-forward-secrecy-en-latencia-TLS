import socket
import ssl
import time
import statistics
from datetime import datetime

import psutil
import pandas as pd

try:
    import GPUtil
    GPU_AVAILABLE = True
except ImportError:
    GPU_AVAILABLE = False


# =========================
# CONFIGURACION
# =========================
HOST = "127.0.0.1"
PORT = 4433
ITERATIONS = 300

CIPHERS = {
    #"No_FS": "AES128-SHA",
    "With_FS": "ECDHE-RSA-AES128-GCM-SHA256"
}

OUTPUT_FILE = "tls_benchmark_results_FS300.xlsx"


# =========================
# FUNCIONES AUXILIARES
# =========================
def get_system_metrics():
    """
    Obtiene metricas del sistema antes/despues de una iteracion.
    """
    cpu_percent = psutil.cpu_percent(interval=0.1)
    ram = psutil.virtual_memory()
    ram_used_mb = ram.used / (1024 * 1024)
    ram_percent = ram.percent

    gpu_load = None
    gpu_mem_used_mb = None
    gpu_mem_percent = None
    gpu_name = None

    if GPU_AVAILABLE:
        try:
            gpus = GPUtil.getGPUs()
            if gpus:
                gpu = gpus[0]
                gpu_name = gpu.name
                gpu_load = gpu.load * 100
                gpu_mem_used_mb = gpu.memoryUsed
                gpu_mem_percent = gpu.memoryUtil * 100
        except Exception:
            pass

    return {
        "cpu_percent": cpu_percent,
        "ram_used_mb": ram_used_mb,
        "ram_percent": ram_percent,
        "gpu_name": gpu_name,
        "gpu_load_percent": gpu_load,
        "gpu_mem_used_mb": gpu_mem_used_mb,
        "gpu_mem_percent": gpu_mem_percent
    }


def measure_handshake(host, port, cipher):
    """
    Mide el tiempo total de conexion + handshake TLS.
    """
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE

    # Forzar TLS 1.2
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.maximum_version = ssl.TLSVersion.TLSv1_2

    # Forzar cipher suite
    context.set_ciphers(cipher)

    metrics_before = get_system_metrics()

    try:
        with socket.create_connection((host, port), timeout=5) as sock:
            t0 = time.perf_counter()
            with context.wrap_socket(sock, server_hostname=host):
                t1 = time.perf_counter()
                elapsed_ms = (t1 - t0) * 1000

        metrics_after = get_system_metrics()

        result = {
            "success": True,
            "handshake_time_ms": elapsed_ms,
            "error": None,
        }

        # prefijo before_
        for k, v in metrics_before.items():
            result[f"before_{k}"] = v

        # prefijo after_
        for k, v in metrics_after.items():
            result[f"after_{k}"] = v

        return result

    except Exception as e:
        t1 = time.perf_counter()
        elapsed_ms = (t1 - t0) * 1000
        metrics_after = get_system_metrics()

        result = {
            "success": False,
            "handshake_time_ms": elapsed_ms,
            "error": str(e),
        }

        for k, v in metrics_before.items():
            result[f"before_{k}"] = v

        for k, v in metrics_after.items():
            result[f"after_{k}"] = v

        return result


def run_benchmark():
    """
    Corre todas las iteraciones para cada configuracion.
    """
    raw_rows = []

    for config_name, cipher in CIPHERS.items():
        print(f"\n==============================")
        print(f"Testing {config_name} -> {cipher}")
        print(f"==============================")

        for i in range(1, ITERATIONS + 1):
            row = measure_handshake(HOST, PORT, cipher)

            row["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            row["host"] = HOST
            row["port"] = PORT
            row["config_name"] = config_name
            row["cipher"] = cipher
            row["iteration"] = i

            raw_rows.append(row)

            if row["success"]:
                print(f"Iteration {i:02d}: {row['handshake_time_ms']:.3f} ms")
            else:
                print(f"Iteration {i:02d}: FAILED -> {row['error']}")

    return raw_rows


def build_summary(df_raw):
    """
    Construye resumen estadistico por configuracion.
    """
    summary_rows = []

    for config_name in df_raw["config_name"].unique():
        subset = df_raw[(df_raw["config_name"] == config_name) & (df_raw["success"] == True)]

        if len(subset) == 0:
            summary_rows.append({
                "config_name": config_name,
                "samples_ok": 0,
                "samples_failed": len(df_raw[df_raw["config_name"] == config_name]),
                "mean_ms": None,
                "min_ms": None,
                "max_ms": None,
                "std_dev_ms": None,
                "median_ms": None,
                "cpu_before_avg_percent": None,
                "cpu_after_avg_percent": None,
                "ram_before_avg_mb": None,
                "ram_after_avg_mb": None,
                "gpu_before_avg_percent": None,
                "gpu_after_avg_percent": None
            })
            continue

        failed_count = len(df_raw[(df_raw["config_name"] == config_name) & (df_raw["success"] == False)])

        summary_rows.append({
            "config_name": config_name,
            "samples_ok": len(subset),
            "samples_failed": failed_count,
            "mean_ms": subset["handshake_time_ms"].mean(),
            "min_ms": subset["handshake_time_ms"].min(),
            "max_ms": subset["handshake_time_ms"].max(),
            "std_dev_ms": subset["handshake_time_ms"].std(ddof=1) if len(subset) > 1 else 0.0,
            "median_ms": subset["handshake_time_ms"].median(),
            "cpu_before_avg_percent": subset["before_cpu_percent"].mean(),
            "cpu_after_avg_percent": subset["after_cpu_percent"].mean(),
            "ram_before_avg_mb": subset["before_ram_used_mb"].mean(),
            "ram_after_avg_mb": subset["after_ram_used_mb"].mean(),
            "gpu_before_avg_percent": subset["before_gpu_load_percent"].mean(),
            "gpu_after_avg_percent": subset["after_gpu_load_percent"].mean()
        })

    return pd.DataFrame(summary_rows)


def export_to_excel(df_raw, df_summary, filename):
    """
    Exporta datos crudos y resumen a Excel.
    """
    with pd.ExcelWriter(filename, engine="openpyxl") as writer:
        df_raw.to_excel(writer, sheet_name="raw_data", index=False)
        df_summary.to_excel(writer, sheet_name="summary", index=False)

    print(f"\nExcel generado correctamente: {filename}")


def print_console_summary(df_summary):
    """
    Imprime resumen bonito en consola.
    """
    print("\n========= SUMMARY =========")
    for _, row in df_summary.iterrows():
        print(f"\nConfiguration: {row['config_name']}")
        print(f"  Samples OK      : {row['samples_ok']}")
        print(f"  Samples Failed  : {row['samples_failed']}")
        print(f"  Mean            : {row['mean_ms']:.3f} ms" if pd.notna(row['mean_ms']) else "  Mean            : None")
        print(f"  Min             : {row['min_ms']:.3f} ms" if pd.notna(row['min_ms']) else "  Min             : None")
        print(f"  Max             : {row['max_ms']:.3f} ms" if pd.notna(row['max_ms']) else "  Max             : None")
        print(f"  Std Dev         : {row['std_dev_ms']:.3f} ms" if pd.notna(row['std_dev_ms']) else "  Std Dev         : None")
        print(f"  Median          : {row['median_ms']:.3f} ms" if pd.notna(row['median_ms']) else "  Median          : None")


if __name__ == "__main__":
    raw_rows = run_benchmark()

    df_raw = pd.DataFrame(raw_rows)
    df_summary = build_summary(df_raw)

    print_console_summary(df_summary)
    export_to_excel(df_raw, df_summary, OUTPUT_FILE)