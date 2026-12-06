from tabulate import tabulate
from src.subnet_calc import calculate_subnet, load_history, save_history


def show_history():
    records = load_history()
    if not records:
        print("\nBelum ada riwayat perhitungan tersimpan.")
        return

    print("\n=== RIWAYAT PERHITUNGAN SUBNET ===")
    for item in records:
        if not isinstance(item, dict):
            continue
        ts = item.get("timestamp", "-")
        rows = item.get("results") or []
        print(f"\nWaktu: {ts}")
        if rows:
            print(tabulate(rows, headers="keys", tablefmt="grid", showindex=False))
        else:
            print("Data riwayat kosong.")


def main():
    while True:
        print("\n=== IPv4 Subnet Calculator ===")
        print("1. Hitung Subnet Baru")
        print("2. Lihat Riwayat Perhitungan")
        print("3. Keluar")
        choice = input("Pilih menu (1/2/3): ").strip()

        if choice == "1":
            ip_str = input("Masukkan IPv4 Address (contoh: 192.168.1.10): ").strip()
            try:
                prefix = int(input("Masukkan Prefix (0-32, contoh: 24): ").strip())
                _, df = calculate_subnet(ip_str, prefix)
                print()
                print(tabulate(df, headers="keys", tablefmt="grid", showindex=False))
                save_history(ip_str, prefix, df)
                print("Hasil perhitungan disimpan ke history.json.")
            except ValueError as e:
                print(f"Input tidak valid: {e}")
        elif choice == "2":
            show_history()
        elif choice == "3":
            print("Selesai.")
            break
        else:
            print("Pilihan tidak valid.")


if __name__ == "__main__":
    main()