from tabulate import tabulate
from src.subnet_calc import calculate_subnet


def run_cli():
    print("=== IP ADDRESS & SUBNETTING CALCULATOR (CI EDITION) ===")
    ip_user = input("Masukkan IP Address (Contoh: 192.168.1.1): ").strip()
    prefix_raw = input("Masukkan Prefix / CIDR (Contoh: 24): ").strip()

    try:
        prefix_user = int(prefix_raw)
        _, result_df = calculate_subnet(ip_user, prefix_user)
        print("\n--- HASIL PERHITUNGAN SUBNETTING ---")
        print(tabulate(result_df, headers="keys", tablefmt="fancy_grid", showindex=False))
    except Exception as e:
        print(f"[ERROR] {e}")


if __name__ == "__main__":
    run_cli()