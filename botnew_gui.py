import json
import os
import queue
import subprocess
import sys
import threading
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

APP_DIR = Path(__file__).resolve().parent
BOT_PATH = APP_DIR / "botnew.py"
CONFIG_PATH = APP_DIR / "botnew_gui_config.json"


DEFAULT_CONFIG = {
    "arkham_token": "",
    "holders_per_asset": 10,
    "track_btc": True,
    "track_eth": True,
    "track_sol": True,
    "check_interval_seconds": 5,
    "refresh_holders_seconds": 900,
    "activity_cooldown_seconds": 120,
}


class BotNewGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Arkham Holder Bot - GUI")
        self.root.geometry("920x680")

        self.process: subprocess.Popen | None = None
        self.reader_thread: threading.Thread | None = None
        self.log_queue: queue.Queue[str] = queue.Queue()

        self.config = self._load_config()
        self._build_ui()
        self._fill_form()

        self.root.after(300, self._flush_logs)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _load_config(self) -> dict:
        if not CONFIG_PATH.exists():
            return dict(DEFAULT_CONFIG)
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            cfg = dict(DEFAULT_CONFIG)
            if isinstance(data, dict):
                cfg.update(data)
            return cfg
        except Exception:
            return dict(DEFAULT_CONFIG)

    def _save_config(self) -> None:
        cfg = self._collect_form_data()
        CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        self.config = cfg
        self._log("✅ Đã lưu cấu hình GUI")

    def _build_ui(self):
        frame = ttk.Frame(self.root, padding=12)
        frame.pack(fill="x")

        ttk.Label(frame, text="Arkham Bearer Token").grid(row=0, column=0, sticky="w")
        self.arkham_token_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.arkham_token_var, show="*").grid(row=1, column=0, columnspan=4, sticky="ew", pady=(0, 10))

        ttk.Label(frame, text="Số holder mỗi chain").grid(row=2, column=0, sticky="w")
        self.holders_var = tk.IntVar(value=10)
        ttk.Spinbox(frame, from_=1, to=1000, textvariable=self.holders_var, width=12).grid(row=3, column=0, sticky="w", pady=(0, 10))

        ttk.Label(frame, text="Chu kỳ quét (giây)").grid(row=2, column=1, sticky="w")
        self.check_interval_var = tk.IntVar(value=5)
        ttk.Spinbox(frame, from_=1, to=300, textvariable=self.check_interval_var, width=12).grid(row=3, column=1, sticky="w", pady=(0, 10))

        ttk.Label(frame, text="Refresh holder từ Arkham (giây)").grid(row=2, column=2, sticky="w")
        self.refresh_holders_var = tk.IntVar(value=900)
        ttk.Spinbox(frame, from_=60, to=86400, textvariable=self.refresh_holders_var, width=12).grid(row=3, column=2, sticky="w", pady=(0, 10))

        ttk.Label(frame, text="Cooldown activity khi rate-limit (giây)").grid(row=2, column=3, sticky="w")
        self.cooldown_var = tk.IntVar(value=120)
        ttk.Spinbox(frame, from_=20, to=3600, textvariable=self.cooldown_var, width=12).grid(row=3, column=3, sticky="w", pady=(0, 10))

        chain_box = ttk.LabelFrame(frame, text="Chọn chain theo dõi", padding=8)
        chain_box.grid(row=4, column=0, columnspan=4, sticky="ew")

        self.track_btc_var = tk.BooleanVar(value=True)
        self.track_eth_var = tk.BooleanVar(value=True)
        self.track_sol_var = tk.BooleanVar(value=True)

        ttk.Checkbutton(chain_box, text="BTC", variable=self.track_btc_var).pack(side="left", padx=8)
        ttk.Checkbutton(chain_box, text="ETH", variable=self.track_eth_var).pack(side="left", padx=8)
        ttk.Checkbutton(chain_box, text="SOL", variable=self.track_sol_var).pack(side="left", padx=8)

        btn_row = ttk.Frame(self.root, padding=(12, 10, 12, 0))
        btn_row.pack(fill="x")

        ttk.Button(btn_row, text="Lưu cấu hình", command=self._save_config).pack(side="left")
        ttk.Button(btn_row, text="Start Bot", command=self._start_bot).pack(side="left", padx=(8, 0))
        ttk.Button(btn_row, text="Stop Bot", command=self._stop_bot).pack(side="left", padx=(8, 0))
        ttk.Button(btn_row, text="Mở file seed ví", command=self._open_seed_file).pack(side="left", padx=(8, 0))

        self.status_var = tk.StringVar(value="Bot chưa chạy")
        ttk.Label(btn_row, textvariable=self.status_var, foreground="#0a5").pack(side="right")

        log_frame = ttk.LabelFrame(self.root, text="Log bot", padding=8)
        log_frame.pack(fill="both", expand=True, padx=12, pady=12)

        self.log_text = tk.Text(log_frame, wrap="word")
        self.log_text.pack(fill="both", expand=True)
        self.log_text.configure(state="disabled")

        for col in range(4):
            frame.columnconfigure(col, weight=1)

    def _fill_form(self):
        self.arkham_token_var.set(str(self.config.get("arkham_token", "")))
        self.holders_var.set(int(self.config.get("holders_per_asset", 10)))
        self.track_btc_var.set(bool(self.config.get("track_btc", True)))
        self.track_eth_var.set(bool(self.config.get("track_eth", True)))
        self.track_sol_var.set(bool(self.config.get("track_sol", True)))
        self.check_interval_var.set(int(self.config.get("check_interval_seconds", 5)))
        self.refresh_holders_var.set(int(self.config.get("refresh_holders_seconds", 900)))
        self.cooldown_var.set(int(self.config.get("activity_cooldown_seconds", 120)))

    def _collect_form_data(self) -> dict:
        return {
            "arkham_token": self.arkham_token_var.get().strip(),
            "holders_per_asset": max(1, int(self.holders_var.get())),
            "track_btc": bool(self.track_btc_var.get()),
            "track_eth": bool(self.track_eth_var.get()),
            "track_sol": bool(self.track_sol_var.get()),
            "check_interval_seconds": max(1, int(self.check_interval_var.get())),
            "refresh_holders_seconds": max(60, int(self.refresh_holders_var.get())),
            "activity_cooldown_seconds": max(20, int(self.cooldown_var.get())),
        }

    def _compose_track_assets(self, cfg: dict) -> str:
        assets = []
        if cfg.get("track_btc"):
            assets.append("BTC")
        if cfg.get("track_eth"):
            assets.append("ETH")
        if cfg.get("track_sol"):
            assets.append("SOL")
        return ",".join(assets)

    def _log(self, msg: str):
        self.log_queue.put(msg)

    def _flush_logs(self):
        while not self.log_queue.empty():
            line = self.log_queue.get_nowait()
            self.log_text.configure(state="normal")
            self.log_text.insert("end", line + "\n")
            self.log_text.see("end")
            self.log_text.configure(state="disabled")
        self.root.after(300, self._flush_logs)

    def _start_bot(self):
        if self.process and self.process.poll() is None:
            messagebox.showinfo("Đang chạy", "Bot đang chạy rồi.")
            return

        cfg = self._collect_form_data()
        assets = self._compose_track_assets(cfg)
        if not assets:
            messagebox.showwarning("Thiếu chain", "Hãy bật ít nhất 1 chain (BTC/ETH/SOL).")
            return

        self._save_config()

        env = os.environ.copy()
        env["ARKHAM_TRACK_ASSETS"] = assets
        env["ARKHAM_HOLDERS_PER_ASSET"] = str(cfg["holders_per_asset"])
        env["ARKHAM_CHECK_INTERVAL_SECONDS"] = str(cfg["check_interval_seconds"])
        env["ARKHAM_REFRESH_HOLDERS_SECONDS"] = str(cfg["refresh_holders_seconds"])
        env["ARKHAM_ACTIVITY_COOLDOWN_SECONDS"] = str(cfg["activity_cooldown_seconds"])

        token = cfg.get("arkham_token", "")
        if token:
            env["ARKHAM_BEARER_TOKEN"] = token

        self.process = subprocess.Popen(
            [sys.executable, str(BOT_PATH)],
            cwd=str(APP_DIR),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            env=env,
        )
        self.status_var.set("Bot đang chạy")
        self._log("🚀 Start botnew.py")

        self.reader_thread = threading.Thread(target=self._read_process_output, daemon=True)
        self.reader_thread.start()

    def _read_process_output(self):
        if not self.process or not self.process.stdout:
            return
        for line in self.process.stdout:
            self._log(line.rstrip())
        code = self.process.poll()
        self._log(f"⛔ Bot dừng, exit code={code}")
        self.status_var.set("Bot đã dừng")

    def _stop_bot(self):
        if not self.process or self.process.poll() is not None:
            self.status_var.set("Bot chưa chạy")
            return
        self.process.terminate()
        try:
            self.process.wait(timeout=6)
        except Exception:
            self.process.kill()
        self.status_var.set("Bot đã dừng")
        self._log("🛑 Stop bot")

    def _open_seed_file(self):
        seed_path = APP_DIR / "arkham_seed_wallets.json"
        if not seed_path.exists():
            seed_path.write_text(json.dumps({"BTC": [], "ETH": [], "SOL": []}, indent=2), encoding="utf-8")
        try:
            os.startfile(str(seed_path))
        except Exception as exc:
            messagebox.showerror("Lỗi mở file", str(exc))

    def _on_close(self):
        self._stop_bot()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = BotNewGUI(root)
    app._log("App sẵn sàng. Nhập token Arkham, chọn chain và bấm Start Bot.")
    root.mainloop()


if __name__ == "__main__":
    main()
