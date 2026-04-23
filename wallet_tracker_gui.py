import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

import bot_whale_alert as whale

DATA_FILE = Path(__file__).with_name("tracked_wallets.json")


def load_wallets() -> list[dict]:
    if not DATA_FILE.exists():
        return []
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_wallets(wallets: list[dict]) -> None:
    DATA_FILE.write_text(json.dumps(wallets, ensure_ascii=False, indent=2), encoding="utf-8")


def detect_chain(address: str) -> str | None:
    for chain in ("BTC", "ETH", "SOL"):
        ok, _ = whale.validate_wallet(chain, address)
        if ok:
            return chain
    return None


def short_addr(address: str) -> str:
    return whale.short_addr(address)


def build_start_tracking_message(chain: str, address: str, snapshot=None) -> str:
    lines = [
        "✅ <b>ĐÃ BẮT ĐẦU THEO DÕI VÍ</b>",
        f"Chain: <b>{chain}</b>",
        f"Ví: <code>{short_addr(address)}</code>",
    ]
    if snapshot is not None:
        lines.append(
            f"Số dư hiện tại: {snapshot.balance_native:,.6f} {chain} (~{snapshot.usd_value:,.2f} USDT)"
        )
    return "\n".join(lines)


class WalletTrackerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Wallet Tracker Telegram")
        self.root.geometry("920x620")

        self.wallets = load_wallets()
        self.snapshot_state: dict[str, whale.WalletSnapshot] = {}
        self.activity_state: dict[str, str] = {}
        self.token_state: dict[str, dict[str, dict]] = {}
        self.log_queue: list[str] = []
        self.running = True
        self.data_lock = threading.RLock()
        self.activity_interval_seconds = max(1, float(os.getenv("GUI_ACTIVITY_INTERVAL_SECONDS", "1")))
        self.eth_activity_interval_seconds = max(8, float(os.getenv("GUI_ETH_ACTIVITY_INTERVAL_SECONDS", "20")))
        self.snapshot_interval_seconds = max(2, float(os.getenv("GUI_SNAPSHOT_INTERVAL_SECONDS", "3")))
        self.token_interval_seconds = max(
            self.activity_interval_seconds,
            float(os.getenv("GUI_TOKEN_INTERVAL_SECONDS", str(max(30, whale.CHECK_INTERVAL_SECONDS)))),
        )
        self.eth_token_interval_seconds = max(60, float(os.getenv("GUI_ETH_TOKEN_INTERVAL_SECONDS", "300")))
        self.ethplorer_rate_limit_cooldown_seconds = max(
            20,
            float(os.getenv("GUI_ETHPLORER_RATE_LIMIT_COOLDOWN_SECONDS", "60")),
        )
        self.price_interval_seconds = max(5, float(os.getenv("GUI_PRICE_INTERVAL_SECONDS", "15")))
        self.activity_workers = max(1, int(os.getenv("GUI_ACTIVITY_WORKERS", "8")))
        self.last_activity_check_at: dict[str, float] = {}
        self.last_snapshot_check_at: dict[str, float] = {}
        self.last_token_check_at: dict[str, float] = {}
        self.cached_prices: dict[str, float] = {}
        self.last_price_fetch_at = 0.0
        self.eth_activity_cooldown_until: dict[str, float] = {}
        self.eth_token_cooldown_until: dict[str, float] = {}
        self.rate_limit_log_until: dict[str, float] = {}

        self._build_ui()
        self._refresh_table()
        self._start_background_worker()
        self.root.after(500, self._flush_logs)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self._log(
            f"Chu kỳ nhanh: activity {self.activity_interval_seconds}s (ETH {self.eth_activity_interval_seconds}s) | snapshot {self.snapshot_interval_seconds}s | token {self.token_interval_seconds}s (ETH {self.eth_token_interval_seconds}s) | price-cache {self.price_interval_seconds}s"
        )

    def _log_rate_limit_once(self, key: str, message: str, ttl_seconds: float = 30.0):
        now = time.time()
        until = self.rate_limit_log_until.get(key, 0)
        if now >= until:
            self._log(message)
            self.rate_limit_log_until[key] = now + ttl_seconds

    def _build_ui(self):
        top = ttk.Frame(self.root, padding=12)
        top.pack(fill="x")

        ttk.Label(top, text="Nhập địa chỉ ví BTC / ETH / SOL:").pack(anchor="w")

        row = ttk.Frame(top)
        row.pack(fill="x", pady=(8, 0))

        self.address_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Sẵn sàng")

        entry = ttk.Entry(row, textvariable=self.address_var)
        entry.pack(side="left", fill="x", expand=True)
        entry.bind("<Return>", lambda _e: self.add_wallet())

        ttk.Button(row, text="Thêm ví", command=self.add_wallet).pack(side="left", padx=(8, 0))
        ttk.Button(row, text="Xóa ví chọn", command=self.remove_selected).pack(side="left", padx=(8, 0))
        ttk.Button(row, text="Gửi test ngay", command=self.send_selected_now).pack(side="left", padx=(8, 0))

        info = ttk.Frame(self.root, padding=(12, 0, 12, 0))
        info.pack(fill="x")
        ttk.Label(info, textvariable=self.status_var, foreground="#0a5").pack(anchor="w", pady=(8, 8))

        columns = ("chain", "address", "enabled")
        self.tree = ttk.Treeview(self.root, columns=columns, show="headings", height=12)
        self.tree.heading("chain", text="Chain")
        self.tree.heading("address", text="Address")
        self.tree.heading("enabled", text="Status")
        self.tree.column("chain", width=80, anchor="center")
        self.tree.column("address", width=620)
        self.tree.column("enabled", width=120, anchor="center")
        self.tree.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        log_frame = ttk.LabelFrame(self.root, text="Log", padding=8)
        log_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self.log_text = tk.Text(log_frame, height=12, wrap="word")
        self.log_text.pack(fill="both", expand=True)
        self.log_text.configure(state="disabled")

    def _log(self, message: str):
        timestamp = time.strftime("%H:%M:%S")
        self.log_queue.append(f"[{timestamp}] {message}")

    def _flush_logs(self):
        if self.log_queue:
            self.log_text.configure(state="normal")
            for line in self.log_queue:
                self.log_text.insert("end", line + "\n")
            self.log_text.see("end")
            self.log_text.configure(state="disabled")
            self.log_queue.clear()
        if self.running:
            self.root.after(500, self._flush_logs)

    def _wallet_key(self, chain: str, address: str) -> str:
        return f"{chain}:{address}"

    def _get_prices(self, force: bool = False) -> dict[str, float]:
        now = time.time()
        with self.data_lock:
            if not force and self.cached_prices and (now - self.last_price_fetch_at) < self.price_interval_seconds:
                return dict(self.cached_prices)

        prices = whale.fetch_prices_usdt()
        with self.data_lock:
            self.cached_prices = dict(prices)
            self.last_price_fetch_at = now
        return prices

    def _wallets_snapshot(self) -> list[dict]:
        with self.data_lock:
            return list(self.wallets)

    def _refresh_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for wallet in self._wallets_snapshot():
            self.tree.insert("", "end", iid=self._wallet_key(wallet['chain'], wallet['address']), values=(wallet["chain"], wallet["address"], "Đang theo dõi"))

    def add_wallet(self):
        address = self.address_var.get().strip()
        if not address:
            messagebox.showwarning("Thiếu dữ liệu", "Nhập địa chỉ ví trước.")
            return

        chain = detect_chain(address)
        if not chain:
            messagebox.showerror("Sai địa chỉ", "Không nhận diện được ví BTC / ETH / SOL hợp lệ.")
            return

        key = self._wallet_key(chain, address)
        if any(self._wallet_key(w["chain"], w["address"]) == key for w in self._wallets_snapshot()):
            messagebox.showinfo("Đã tồn tại", "Ví này đã có trong danh sách theo dõi.")
            return

        wallet = {"chain": chain, "address": address}
        with self.data_lock:
            self.wallets.append(wallet)
            save_wallets(self.wallets)
        self._refresh_table()
        self.address_var.set("")
        self.status_var.set(f"Đã thêm ví {short_addr(address)}")
        self._log(f"Đã thêm ví {chain} {short_addr(address)}")

        snapshot = None
        try:
            prices = self._get_prices(force=True)
            snapshot = whale.fetch_snapshot(chain, address, prices)
            with self.data_lock:
                self.snapshot_state[key] = snapshot
                self.last_activity_check_at[key] = 0
                self.last_snapshot_check_at[key] = time.time()
                self.last_token_check_at[key] = 0
        except Exception as exc:
            self._log(f"Không lấy được snapshot ngay: {exc}")

        whale.send_telegram(build_start_tracking_message(chain, address, snapshot))

    def remove_selected(self):
        selection = self.tree.selection()
        if not selection:
            return
        selected = set(selection)
        with self.data_lock:
            self.wallets = [w for w in self.wallets if self._wallet_key(w["chain"], w["address"]) not in selected]
            save_wallets(self.wallets)
            for key in selected:
                self.snapshot_state.pop(key, None)
                self.activity_state.pop(key, None)
                self.token_state.pop(key, None)
                self.last_activity_check_at.pop(key, None)
                self.last_snapshot_check_at.pop(key, None)
                self.last_token_check_at.pop(key, None)
                self.eth_activity_cooldown_until.pop(key, None)
                self.eth_token_cooldown_until.pop(key, None)
        self._refresh_table()
        self.status_var.set("Đã xóa ví khỏi danh sách theo dõi")

    def send_selected_now(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("Chưa chọn", "Chọn một ví để gửi test ngay.")
            return
        item_id = selection[0]
        chain, address = item_id.split(":", 1)
        try:
            prices = self._get_prices(force=True)
            snapshot = whale.fetch_snapshot(chain, address, prices)
            whale.send_telegram(build_start_tracking_message(chain, address, snapshot))
            self._log(f"Đã gửi thông báo test cho {chain} {short_addr(address)}")
        except Exception as exc:
            messagebox.showerror("Lỗi", str(exc))

    def _start_background_worker(self):
        threading.Thread(target=self._activity_worker_loop, daemon=True).start()
        threading.Thread(target=self._snapshot_worker_loop, daemon=True).start()

    def _process_token_holdings(self, chain: str, address: str):
        if chain not in ("ETH", "SOL") or not whale.TOKEN_HOLDINGS_ALERTS_ENABLED:
            return

        key = self._wallet_key(chain, address)
        now = time.time()
        if chain == "ETH" and now < self.eth_token_cooldown_until.get(key, 0):
            return

        try:
            holdings = whale.fetch_wallet_token_holdings(chain, address)
        except Exception as exc:
            if chain == "ETH" and whale.is_rate_limit_error(exc):
                self.eth_token_cooldown_until[key] = now + self.ethplorer_rate_limit_cooldown_seconds
                self._log_rate_limit_once(
                    f"token:{key}",
                    f"Token ETH {short_addr(address)} tạm dừng {int(self.ethplorer_rate_limit_cooldown_seconds)}s do rate limit",
                    ttl_seconds=self.ethplorer_rate_limit_cooldown_seconds,
                )
                return
            raise

        current_map = whale.holdings_to_map(holdings)
        with self.data_lock:
            previous_map = self.token_state.get(key)

        if previous_map is None:
            with self.data_lock:
                self.token_state[key] = current_map
            if whale.TOKEN_SEND_INITIAL_HOLDINGS:
                whale.send_telegram_multiline(whale.build_holdings_report_lines(chain, address, holdings))
            return

        changes = whale.build_holdings_change_lines(chain, address, previous_map, current_map)
        with self.data_lock:
            self.token_state[key] = current_map
        if changes:
            whale.send_telegram_multiline(changes)
            self._log(f"Token thay đổi: {chain} {short_addr(address)}")

    def _process_activity(self, chain: str, address: str):
        if not whale.ACTIVITY_ALERTS_ENABLED:
            return
        if whale.is_activity_temporarily_paused(chain, address):
            return

        key = self._wallet_key(chain, address)
        if chain == "ETH" and time.time() < self.eth_activity_cooldown_until.get(key, 0):
            return

        try:
            activity = whale.fetch_wallet_activity(chain, address)
            if not activity or not activity.get("tx_id"):
                return
            with self.data_lock:
                last_tx = self.activity_state.get(key)
            if last_tx is None:
                with self.data_lock:
                    self.activity_state[key] = activity["tx_id"]
                return
            if last_tx != activity["tx_id"]:
                whale.send_telegram(whale.build_activity_message(chain, address, activity))
                with self.data_lock:
                    self.activity_state[key] = activity["tx_id"]
                self._log(f"Activity mới: {chain} {short_addr(address)}")
        except Exception as exc:
            if chain == "SOL" and whale.is_rate_limit_error(exc):
                whale.pause_activity_checks(chain, address, whale.ACTIVITY_ERROR_COOLDOWN_SECONDS)
                self._log(f"Activity {chain} {short_addr(address)} tạm dừng do rate limit")
            elif chain == "ETH" and whale.is_rate_limit_error(exc):
                self.eth_activity_cooldown_until[key] = time.time() + self.ethplorer_rate_limit_cooldown_seconds
                self._log_rate_limit_once(
                    f"activity:{key}",
                    f"Activity ETH {short_addr(address)} tạm dừng {int(self.ethplorer_rate_limit_cooldown_seconds)}s do rate limit",
                    ttl_seconds=self.ethplorer_rate_limit_cooldown_seconds,
                )
            else:
                self._log(f"Lỗi activity {chain} {short_addr(address)}: {exc}")

    def _process_snapshot(self, chain: str, address: str, prices: dict[str, float]):
        key = self._wallet_key(chain, address)
        current = whale.fetch_snapshot(chain, address, prices)
        with self.data_lock:
            previous = self.snapshot_state.get(key)
            self.snapshot_state[key] = current

        if previous is None:
            self._log(f"Đã khởi tạo snapshot {chain} {short_addr(address)}")
            return

        tx_delta = 0
        if previous.tx_count is not None and current.tx_count is not None:
            tx_delta = max(0, current.tx_count - previous.tx_count)
        elif current.latest_tx_id and previous.latest_tx_id and current.latest_tx_id != previous.latest_tx_id:
            tx_delta = 1

        if whale.should_alert(current, previous, tx_delta):
            whale.send_telegram(whale.build_alert_message(current, previous, tx_delta))
            self._log(f"Biến động số dư: {chain} {short_addr(address)}")

    def _activity_worker_loop(self):
        while self.running:
            wallets_snapshot = self._wallets_snapshot()
            if not wallets_snapshot:
                time.sleep(0.5)
                continue

            now = time.time()
            due_wallets = []
            for wallet in wallets_snapshot:
                key = self._wallet_key(wallet["chain"], wallet["address"])
                interval = self.activity_interval_seconds
                if wallet["chain"] == "ETH":
                    interval = max(interval, self.eth_activity_interval_seconds)
                last_at = self.last_activity_check_at.get(key, 0)
                if now - last_at >= interval:
                    due_wallets.append(wallet)

            if due_wallets:
                max_workers = min(self.activity_workers, len(due_wallets))
                with ThreadPoolExecutor(max_workers=max_workers) as executor:
                    futures = [executor.submit(self._activity_task, wallet, now) for wallet in due_wallets]
                    for future in futures:
                        try:
                            future.result()
                        except Exception as exc:
                            self._log(f"Lỗi worker activity: {exc}")

            time.sleep(max(0.25, self.activity_interval_seconds / 2))

    def _activity_task(self, wallet: dict, now: float):
        chain = wallet["chain"]
        address = wallet["address"]
        key = self._wallet_key(chain, address)
        try:
            self._process_activity(chain, address)
        except Exception as exc:
            self._log(f"Lỗi activity {chain} {short_addr(address)}: {exc}")
        finally:
            with self.data_lock:
                self.last_activity_check_at[key] = now

    def _snapshot_worker_loop(self):
        while self.running:
            wallets_snapshot = self._wallets_snapshot()
            if not wallets_snapshot:
                time.sleep(1)
                continue

            now = time.time()
            prices = None
            need_prices = False
            for wallet in wallets_snapshot:
                key = self._wallet_key(wallet["chain"], wallet["address"])
                if now - self.last_snapshot_check_at.get(key, 0) >= self.snapshot_interval_seconds:
                    need_prices = True
                    break

            if need_prices:
                try:
                    prices = self._get_prices()
                except Exception as exc:
                    self._log(f"Lỗi lấy giá: {exc}")
                    time.sleep(1)
                    continue

            for wallet in wallets_snapshot:
                chain = wallet["chain"]
                address = wallet["address"]
                key = self._wallet_key(chain, address)
                try:
                    if prices is not None and now - self.last_snapshot_check_at.get(key, 0) >= self.snapshot_interval_seconds:
                        self._process_snapshot(chain, address, prices)
                        with self.data_lock:
                            self.last_snapshot_check_at[key] = now

                    token_interval = self.eth_token_interval_seconds if chain == "ETH" else self.token_interval_seconds
                    if now - self.last_token_check_at.get(key, 0) >= token_interval:
                        self._process_token_holdings(chain, address)
                        with self.data_lock:
                            self.last_token_check_at[key] = now
                except Exception as exc:
                    self._log(f"Lỗi theo dõi {chain} {short_addr(address)}: {exc}")
                if chain in ("ETH", "SOL") and whale.RPC_CALL_DELAY_SECONDS > 0:
                    time.sleep(whale.RPC_CALL_DELAY_SECONDS)

            time.sleep(1)

    def _on_close(self):
        self.running = False
        self.root.destroy()


def main():
    root = tk.Tk()
    app = WalletTrackerApp(root)
    app._log("App đã khởi động. Nhập ví và bấm 'Thêm ví'.")
    root.mainloop()


if __name__ == "__main__":
    main()
