import tkinter as tk
from tabulate import tabulate
from src.subnet_calc import calculate_subnet, load_history, save_history

BG, CARD, CONSOLE, FG, MUTED, ACCENT, BTN, BORDER, ERR = (
    "#121212", "#172121", "#111818", "#F1F5F9", "#8FA3A3", "#0D9488", "#1E2D2D", "#263838", "#F87171"
)


def set_hint(e: tk.Entry, hint: str, val: str | None = None):
    e.delete(0, tk.END)
    e.config(highlightbackground=BORDER, highlightcolor=ACCENT)
    if val:
        e.insert(0, val)
        e.config(fg=FG)
    else:
        e.insert(0, hint)
        e.config(fg=MUTED)


def bind_hint(e: tk.Entry, hint: str):
    set_hint(e, hint)
    e.bind("<FocusIn>", lambda _ev: (e.delete(0, tk.END), e.config(fg=FG, highlightbackground=ACCENT)) if e.cget("fg") == MUTED else e.config(highlightbackground=ACCENT))
    e.bind("<FocusOut>", lambda _ev: set_hint(e, hint) if not e.get().strip() else e.config(highlightbackground=BORDER))


def read_hint(e: tk.Entry) -> str:
    return "" if e.cget("fg") == MUTED else e.get().strip()


def format_history(records) -> str:
    if not records:
        return ""
    blocks = []
    for item in records:
        if not isinstance(item, dict):
            continue
        ts = item.get("timestamp", "-")
        rows = item.get("results") or []
        if rows:
            tbl = tabulate(rows, headers="keys", tablefmt="rounded_outline", showindex=False)
            blocks.append(f"[{ts}]\n{tbl}")
    return "\n\n".join(blocks)


class SubnetGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("IPv4 Subnet Calculator")
        self.root.geometry("700x520")
        self.root.minsize(620, 460)
        self.root.configure(bg=BG)

        hdr = tk.Frame(root, bg=BG)
        hdr.pack(fill="x", padx=20, pady=(18, 12))
        tk.Label(hdr, text="IPv4 Subnet Calculator", font=("Segoe UI", 16, "bold"), bg=BG, fg=FG).pack(anchor="w")

        top = tk.Frame(root, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=16, pady=14)
        top.pack(fill="x", padx=20, pady=(0, 12))
        top.columnconfigure(0, weight=3)
        top.columnconfigure(1, weight=1)

        tk.Label(top, text="IPv4 Address", font=("Segoe UI", 9, "bold"), bg=CARD, fg=FG).grid(row=0, column=0, sticky="w", padx=(0, 10))
        tk.Label(top, text="Prefix (CIDR)", font=("Segoe UI", 9, "bold"), bg=CARD, fg=FG).grid(row=0, column=1, sticky="w", padx=(0, 10))

        self.ip = tk.Entry(top, bg=CONSOLE, fg=FG, insertbackground=FG, relief="flat", highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT, font=("Consolas", 10))
        self.ip.grid(row=1, column=0, sticky="ew", padx=(0, 10), pady=(6, 0), ipady=6)
        bind_hint(self.ip, "Contoh: 192.168.1.10")
        self.ip.bind("<Return>", lambda _ev: self.calc())

        self.pfx = tk.Entry(top, bg=CONSOLE, fg=FG, insertbackground=FG, relief="flat", highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT, font=("Consolas", 10))
        self.pfx.grid(row=1, column=1, sticky="ew", padx=(0, 10), pady=(6, 0), ipady=6)
        bind_hint(self.pfx, "0-32 (Contoh: 24)")
        self.pfx.bind("<Return>", lambda _ev: self.calc())

        tk.Button(
            top, text="Hitung & Simpan", font=("Segoe UI", 9, "bold"), bg=ACCENT, fg="#FFFFFF",
            activebackground="#0F766E", activeforeground="#FFFFFF", relief="flat", bd=0, padx=16, pady=8, cursor="hand2", command=self.calc
        ).grid(row=1, column=2, pady=(6, 0))

        self.alert = tk.Label(top, text="", font=("Segoe UI", 8), bg=CARD, fg=ERR)
        self.alert.grid(row=2, column=0, columnspan=3, sticky="w", pady=(6, 0))
        self.alert.grid_remove()

        box = tk.Frame(root, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=12, pady=12)
        box.pack(fill="both", expand=True, padx=20, pady=(0, 12))
        self.out = tk.Text(box, bg=CONSOLE, fg=FG, insertbackground=FG, relief="flat", bd=0, font=("Consolas", 9), wrap="none", padx=10, pady=10)
        sy = tk.Scrollbar(box, orient="vertical", command=self.out.yview)
        sx = tk.Scrollbar(box, orient="horizontal", command=self.out.xview)
        self.out.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        sy.pack(side="right", fill="y")
        sx.pack(side="bottom", fill="x")
        self.out.pack(side="left", fill="both", expand=True)

        ftr = tk.Frame(root, bg=BG)
        ftr.pack(fill="x", padx=20, pady=(0, 16))
        tk.Button(ftr, text="Lihat Riwayat", font=("Segoe UI", 9, "bold"), bg=BTN, fg=FG, relief="flat", bd=0, padx=14, pady=6, cursor="hand2", command=self.history).pack(side="left")
        tk.Button(ftr, text="Bersihkan", font=("Segoe UI", 9), bg=BTN, fg=MUTED, relief="flat", bd=0, padx=12, pady=6, cursor="hand2", command=self.clear).pack(side="left", padx=(8, 0))

        self.clear()
        self.root.after(10, lambda: self.root.state("zoomed"))

    def _set_alert(self, msg: str = ""):
        if msg:
            self.alert.config(text=msg)
            self.alert.grid()
        else:
            self.alert.config(text="")
            self.alert.grid_remove()

    def _write(self, text: str):
        self.out.config(state="normal")
        self.out.delete("1.0", tk.END)
        self.out.insert(tk.END, text)
        self.out.config(state="disabled")

    def calc(self):
        ip_str, pfx_raw = read_hint(self.ip), read_hint(self.pfx)
        self.ip.config(highlightbackground=ERR if not ip_str else BORDER)
        self.pfx.config(highlightbackground=ERR if not pfx_raw else BORDER)

        if not ip_str or not pfx_raw:
            missing = []
            if not ip_str:
                missing.append("IPv4 Address")
            if not pfx_raw:
                missing.append("Prefix")
            self._set_alert(f"Lengkapi {' dan '.join(missing)}")
            return
        try:
            prefix = int(pfx_raw)
            _, df = calculate_subnet(ip_str, prefix)
            save_history(ip_str, prefix, df)
            self._set_alert()
            self._write(tabulate(df, headers="keys", tablefmt="rounded_outline", showindex=False))
        except ValueError as exc:
            self.pfx.config(highlightbackground=ERR)
            self._set_alert(str(exc))

    def history(self):
        self._set_alert()
        rendered = format_history(load_history())
        if not rendered:
            self._write("Belum ada riwayat.")
            return
        self._write(rendered)

    def clear(self):
        self._set_alert()
        set_hint(self.ip, "192.168.1.10")
        set_hint(self.pfx, "0-32 (mis. 24)")
        self._write("Hasil perhitungan muncul di sini.")


def main():
    root = tk.Tk()
    SubnetGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()