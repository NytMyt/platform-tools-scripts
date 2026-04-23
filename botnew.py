import json
import os
import time
from html import escape
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

import bot_whale_alert as whale

load_dotenv()


TRACK_ASSETS = [x.strip().upper() for x in os.getenv("ARKHAM_TRACK_ASSETS", "BTC,ETH,SOL").split(",") if x.strip()]
HOLDERS_PER_ASSET = max(1, int(os.getenv("ARKHAM_HOLDERS_PER_ASSET", "10")))
REFRESH_HOLDERS_SECONDS = max(60, int(os.getenv("ARKHAM_REFRESH_HOLDERS_SECONDS", "900")))
CHECK_INTERVAL_SECONDS = max(1, int(os.getenv("ARKHAM_CHECK_INTERVAL_SECONDS", "5")))
ACTIVITY_COOLDOWN_SECONDS = max(20, int(os.getenv("ARKHAM_ACTIVITY_COOLDOWN_SECONDS", "120")))

ARKHAM_BEARER_TOKEN = os.getenv("ARKHAM_BEARER_TOKEN", "").strip()
ARKHAM_EXTRA_HEADERS_JSON = os.getenv("ARKHAM_EXTRA_HEADERS_JSON", "").strip()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()

WORKDIR = Path(__file__).resolve().parent
CACHE_FILE = WORKDIR / "arkham_holders_cache.json"
NAME_CACHE_FILE = WORKDIR / "arkham_holder_names_cache.json"
SEED_FILE = WORKDIR / "arkham_seed_wallets.json"
TRACKED_WALLETS_FILE = WORKDIR / "tracked_wallets.json"

holder_name_map: dict[str, str] = {}

DEFAULT_ENDPOINTS = [
	"https://intel.arkm.com/api/token/{asset}/holders?limit={limit}",
	"https://intel.arkm.com/api/holders?asset={asset}&limit={limit}",
]


def log_console(message: str) -> None:
	try:
		print(message)
	except UnicodeEncodeError:
		safe = message.encode("cp1252", errors="replace").decode("cp1252", errors="replace")
		print(safe)


def send_telegram(message: str) -> None:
	if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
		return
	try:
		requests.post(
			f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
			data={"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "HTML"},
			timeout=12,
		)
	except Exception as exc:
		log_console(f"[ERR] Telegram error: {exc}")


def send_telegram_multiline(lines: list[str], max_chars: int = 3500) -> None:
	if not lines:
		return
	chunks: list[str] = []
	current = ""
	for line in lines:
		candidate = line if not current else f"{current}\n{line}"
		if len(candidate) <= max_chars:
			current = candidate
		else:
			if current:
				chunks.append(current)
			current = line
	if current:
		chunks.append(current)

	for chunk in chunks:
		send_telegram(chunk)


def _safe_json_file(path: Path, default: Any) -> Any:
	if not path.exists():
		return default
	try:
		return json.loads(path.read_text(encoding="utf-8"))
	except Exception:
		return default


def _write_json_file(path: Path, data: Any) -> None:
	path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _build_arkham_headers() -> dict[str, str]:
	headers = {
		"Accept": "application/json,text/plain,*/*",
		"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
		"Origin": "https://intel.arkm.com",
		"Referer": "https://intel.arkm.com/",
	}
	if ARKHAM_BEARER_TOKEN:
		headers["Authorization"] = f"Bearer {ARKHAM_BEARER_TOKEN}"
	if ARKHAM_EXTRA_HEADERS_JSON:
		try:
			extra = json.loads(ARKHAM_EXTRA_HEADERS_JSON)
			if isinstance(extra, dict):
				for k, v in extra.items():
					headers[str(k)] = str(v)
		except Exception:
			pass
	return headers


def _extract_addresses(payload: Any) -> list[str]:
	results: list[str] = []

	def walk(node: Any):
		if isinstance(node, dict):
			for key in ("address", "wallet", "ownerAddress", "owner_address"):
				value = node.get(key)
				if isinstance(value, str):
					results.append(value)
			for value in node.values():
				walk(value)
		elif isinstance(node, list):
			for item in node:
				walk(item)

	walk(payload)
	unique = []
	seen = set()
	for addr in results:
		candidate = addr.strip()
		if not candidate:
			continue
		if candidate in seen:
			continue
		seen.add(candidate)
		unique.append(candidate)
	return unique


def _wallet_key(chain: str, address: str) -> str:
	if chain == "ETH":
		return f"{chain}:{address.lower()}"
	return f"{chain}:{address}"


def _extract_name_from_node(node: dict[str, Any]) -> str | None:
	for key in ("name", "label", "displayName", "ownerName", "entityName", "clusterName"):
		value = node.get(key)
		if isinstance(value, str) and value.strip():
			return value.strip()
	entity = node.get("entity")
	if isinstance(entity, dict):
		for key in ("name", "label", "displayName"):
			value = entity.get(key)
			if isinstance(value, str) and value.strip():
				return value.strip()
	return None


def _extract_address_name_pairs(payload: Any) -> list[tuple[str, str | None]]:
	pairs: list[tuple[str, str | None]] = []

	def walk(node: Any):
		if isinstance(node, dict):
			addresses: list[str] = []
			for key in ("address", "wallet", "ownerAddress", "owner_address"):
				value = node.get(key)
				if isinstance(value, str) and value.strip():
					addresses.append(value.strip())

			name = _extract_name_from_node(node)
			for addr in addresses:
				pairs.append((addr, name))

			for value in node.values():
				walk(value)
		elif isinstance(node, list):
			for item in node:
				walk(item)

	walk(payload)
	return pairs


def load_holder_name_cache() -> dict[str, str]:
	data = _safe_json_file(NAME_CACHE_FILE, {})
	if not isinstance(data, dict):
		return {}
	out: dict[str, str] = {}
	for key, value in data.items():
		if isinstance(key, str) and isinstance(value, str) and key.strip() and value.strip():
			out[key.strip()] = value.strip()
	return out


def save_holder_name_cache() -> None:
	if not holder_name_map:
		return
	_write_json_file(NAME_CACHE_FILE, holder_name_map)


def get_wallet_name(chain: str, address: str) -> str | None:
	key = _wallet_key(chain, address)
	name = holder_name_map.get(key)
	if name and name.strip():
		return name.strip()
	return None


def with_holder_name_prefix(message: str, chain: str, address: str) -> str:
	name = get_wallet_name(chain, address)
	if not name:
		return message
	return f"👤 Holder: <b>{escape(name)}</b>\n{message}"


def _chain_of_asset(asset: str) -> str:
	mapping = {"BTC": "BTC", "ETH": "ETH", "SOL": "SOL"}
	return mapping.get(asset.upper(), asset.upper())


def _filter_valid_addresses(addresses: list[str], chain: str) -> list[str]:
	valid = []
	for addr in addresses:
		ok, _ = whale.validate_wallet(chain, addr)
		if ok:
			valid.append(addr)
	return valid


def fetch_arkham_holders_for_asset(asset: str, limit: int) -> list[str]:
	chain = _chain_of_asset(asset)
	session = requests.Session()
	headers = _build_arkham_headers()
	endpoints = list(DEFAULT_ENDPOINTS)

	custom = os.getenv("ARKHAM_HOLDERS_ENDPOINT", "").strip()
	if custom:
		endpoints.insert(0, custom)

	last_error: Exception | None = None
	for endpoint in endpoints:
		url = endpoint.format(asset=asset, chain=chain, limit=limit)
		try:
			resp = session.get(url, headers=headers, timeout=20)
			if resp.status_code in (401, 403, 404, 429):
				raise RuntimeError(f"{resp.status_code} from {url}")
			resp.raise_for_status()
			payload = resp.json()
			for raw_addr, raw_name in _extract_address_name_pairs(payload):
				ok, _ = whale.validate_wallet(chain, raw_addr)
				if not ok:
					continue
				if raw_name:
					holder_name_map[_wallet_key(chain, raw_addr)] = raw_name
			extracted = _extract_addresses(payload)
			valid = _filter_valid_addresses(extracted, chain)
			if valid:
				return valid[:limit]
		except Exception as exc:
			last_error = exc
			continue

	if last_error:
		raise RuntimeError(str(last_error))
	return []


def load_seed_wallets() -> dict[str, list[str]]:
	data = _safe_json_file(SEED_FILE, {})
	if not isinstance(data, dict):
		return {}
	out: dict[str, list[str]] = {}
	for asset, wallets in data.items():
		if not isinstance(wallets, list):
			continue
		chain = _chain_of_asset(str(asset))
		addresses = [str(x).strip() for x in wallets if str(x).strip()]
		out[chain] = _filter_valid_addresses(addresses, chain)
	return out


def _parse_env_wallets(env_name: str) -> list[str]:
	raw = os.getenv(env_name, "")
	if not raw:
		return []
	return [x.strip() for x in raw.split(",") if x.strip()]


def load_local_fallback_wallets() -> dict[str, list[str]]:
	out: dict[str, list[str]] = {"BTC": [], "ETH": [], "SOL": []}

	# 1) fallback từ .env
	env_map = {
		"BTC": _parse_env_wallets("BTC_WHALE_WALLETS"),
		"ETH": _parse_env_wallets("ETH_WHALE_WALLETS"),
		"SOL": _parse_env_wallets("SOL_WHALE_WALLETS"),
	}
	for chain, wallets in env_map.items():
		out[chain].extend(_filter_valid_addresses(wallets, chain))

	# 2) fallback từ GUI tracker
	tracked = _safe_json_file(TRACKED_WALLETS_FILE, [])
	if isinstance(tracked, list):
		for row in tracked:
			if not isinstance(row, dict):
				continue
			chain = str(row.get("chain", "")).upper().strip()
			address = str(row.get("address", "")).strip()
			if chain not in out or not address:
				continue
			ok, _ = whale.validate_wallet(chain, address)
			if ok:
				out[chain].append(address)

	# dedupe
	for chain in out.keys():
		seen = set()
		unique = []
		for addr in out[chain]:
			if addr in seen:
				continue
			seen.add(addr)
			unique.append(addr)
		out[chain] = unique

	return out


def refresh_wallet_catalog() -> tuple[dict[str, list[str]], list[str]]:
	issues: list[str] = []
	catalog: dict[str, list[str]] = {"BTC": [], "ETH": [], "SOL": []}

	for asset in TRACK_ASSETS:
		chain = _chain_of_asset(asset)
		try:
			holders = fetch_arkham_holders_for_asset(asset, HOLDERS_PER_ASSET)
			catalog[chain] = holders
			log_console(f"[OK] {asset}: fetched {len(holders)} holders")
		except Exception as exc:
			issues.append(f"{asset}: {exc}")

	seed = load_seed_wallets()
	local_fallback = load_local_fallback_wallets()
	for chain, wallets in seed.items():
		merged = list(catalog.get(chain, []))
		seen = set(merged)
		for addr in wallets:
			if addr not in seen:
				merged.append(addr)
				seen.add(addr)
		catalog[chain] = merged

	for chain, wallets in local_fallback.items():
		merged = list(catalog.get(chain, []))
		seen = set(merged)
		for addr in wallets:
			if addr not in seen:
				merged.append(addr)
				seen.add(addr)
		catalog[chain] = merged

	for chain in list(catalog.keys()):
		catalog[chain] = catalog[chain][:HOLDERS_PER_ASSET]

	_write_json_file(CACHE_FILE, catalog)
	save_holder_name_cache()
	return catalog, issues


def load_catalog_from_cache() -> dict[str, list[str]]:
	data = _safe_json_file(CACHE_FILE, {})
	if not isinstance(data, dict):
		return {"BTC": [], "ETH": [], "SOL": []}
	out = {"BTC": [], "ETH": [], "SOL": []}
	for chain in out.keys():
		wallets = data.get(chain, [])
		if isinstance(wallets, list):
			out[chain] = _filter_valid_addresses([str(x) for x in wallets], chain)
	return out


def catalog_wallets_flat(catalog: dict[str, list[str]]) -> list[tuple[str, str]]:
	items: list[tuple[str, str]] = []
	for chain in ("BTC", "ETH", "SOL"):
		for addr in catalog.get(chain, []):
			items.append((chain, addr))
	return items


def build_startup_message(catalog: dict[str, list[str]], issues: list[str]) -> str:
	lines = ["🚀 <b>Arkham Holder Tracker started</b>"]
	for chain in ("BTC", "ETH", "SOL"):
		lines.append(f"{chain}: {len(catalog.get(chain, []))} ví")
	unresolved: list[str] = []
	for issue in issues:
		asset = issue.split(":", 1)[0].strip().upper()
		chain = _chain_of_asset(asset)
		if len(catalog.get(chain, [])) == 0:
			unresolved.append(issue)
	if unresolved:
		lines.append("")
		lines.append("⚠️ Arkham API issues:")
		lines.extend(f"- {x}" for x in unresolved[:5])
	return "\n".join(lines)


def send_startup_holdings_report(wallets: list[tuple[str, str]]) -> None:
	if not wallets:
		return
	try:
		prices = whale.fetch_prices_usdt()
	except Exception as exc:
		send_telegram(f"⚠️ Không lấy được giá để báo cáo số dư ví lúc khởi động: {exc}")
		return

	lines: list[str] = ["📊 <b>Số dư ví đang theo dõi</b>"]
	for chain in ("BTC", "ETH", "SOL"):
		chain_wallets = [addr for c, addr in wallets if c == chain]
		if not chain_wallets:
			continue
		lines.append("")
		lines.append(f"<b>{chain}</b> ({len(chain_wallets)} ví):")
		for address in chain_wallets:
			name = get_wallet_name(chain, address)
			name_part = f"<b>{escape(name)}</b> | " if name else ""
			try:
				snap = whale.fetch_snapshot(chain, address, prices)
				lines.append(
					f"• {name_part}<code>{whale.short_addr(address)}</code>: "
					f"{snap.balance_native:,.6f} {chain} (~{snap.usd_value:,.2f} USDT)"
				)
			except Exception as exc:
				lines.append(f"• {name_part}<code>{whale.short_addr(address)}</code>: lỗi lấy số dư ({exc})")
			if chain in ("ETH", "SOL"):
				time.sleep(max(0.1, whale.RPC_CALL_DELAY_SECONDS))

	send_telegram_multiline(lines)


def monitor_loop() -> None:
	holder_name_map.update(load_holder_name_cache())
	catalog, issues = refresh_wallet_catalog()
	wallets = catalog_wallets_flat(catalog)
	if not wallets:
		catalog = load_catalog_from_cache()
		wallets = catalog_wallets_flat(catalog)

	if not wallets:
		warn = (
			"⚠️ Không lấy được holder từ Arkham và cache rỗng. "
			"Bot sẽ tiếp tục chạy chế độ chờ và tự thử lại định kỳ. "
			"Bạn có thể điền ví thủ công vào arkham_seed_wallets.json để chạy ngay."
		)
		log_console(warn)
		send_telegram(f"⚠️ <b>Arkham tracker chờ dữ liệu</b>\n{warn}")

	send_telegram(build_startup_message(catalog, issues))
	send_startup_holdings_report(wallets)

	snapshot_state: dict[str, whale.WalletSnapshot] = {}
	activity_state: dict[str, str] = {}
	activity_pause_until: dict[str, float] = {}

	last_refresh = time.time()
	loop_count = 0

	while True:
		loop_count += 1
		now = time.time()

		if not wallets:
			try:
				catalog, issues = refresh_wallet_catalog()
				wallets = catalog_wallets_flat(catalog)
				if not wallets:
					catalog = load_catalog_from_cache()
					wallets = catalog_wallets_flat(catalog)
				if wallets:
					msg = f"✅ Arkham tracker có dữ liệu trở lại: {len(wallets)} ví"
					log_console(msg)
					send_telegram(msg)
					send_startup_holdings_report(wallets)
			except Exception as exc:
				log_console(f"[WARN] Retry holders failed: {exc}")
			time.sleep(min(60, CHECK_INTERVAL_SECONDS))
			continue

		if now - last_refresh >= REFRESH_HOLDERS_SECONDS:
			try:
				catalog, issues = refresh_wallet_catalog()
				refreshed_wallets = catalog_wallets_flat(catalog)
				if refreshed_wallets:
					wallets = refreshed_wallets
				last_refresh = now
				if issues:
					log_console("[WARN] Arkham refresh warnings: " + " | ".join(issues[:3]))
			except Exception as exc:
				log_console(f"[WARN] Holder refresh failed: {exc}")

		try:
			prices = whale.fetch_prices_usdt()
		except Exception as exc:
			log_console(f"[ERR] Price fetch error: {exc}")
			time.sleep(CHECK_INTERVAL_SECONDS)
			continue

		for chain, address in wallets:
			key = f"{chain}:{address}"
			try:
				curr = whale.fetch_snapshot(chain, address, prices)
			except Exception as exc:
				log_console(f"   [ERR] Snapshot {chain} {whale.short_addr(address)}: {exc}")
				if chain in ("ETH", "SOL"):
					time.sleep(max(0.1, whale.RPC_CALL_DELAY_SECONDS))
				continue

			prev = snapshot_state.get(key)
			snapshot_state[key] = curr

			if prev is not None:
				tx_delta = 0
				if prev.tx_count is not None and curr.tx_count is not None:
					tx_delta = max(0, curr.tx_count - prev.tx_count)
				elif curr.latest_tx_id and prev.latest_tx_id and curr.latest_tx_id != prev.latest_tx_id:
					tx_delta = 1

				if whale.should_alert(curr, prev, tx_delta):
					base_msg = whale.build_alert_message(curr, prev, tx_delta)
					send_telegram(with_holder_name_prefix(base_msg, curr.chain, curr.address))

			if now >= activity_pause_until.get(key, 0):
				try:
					activity = whale.fetch_wallet_activity(chain, address)
					if activity and activity.get("tx_id"):
						last_tx = activity_state.get(key)
						if last_tx is None:
							activity_state[key] = activity["tx_id"]
						elif last_tx != activity["tx_id"]:
							base_msg = whale.build_activity_message(chain, address, activity)
							send_telegram(with_holder_name_prefix(base_msg, chain, address))
							activity_state[key] = activity["tx_id"]
				except Exception as exc:
					if whale.is_rate_limit_error(exc):
						activity_pause_until[key] = now + ACTIVITY_COOLDOWN_SECONDS
					else:
							log_console(f"   [ERR] Activity {chain} {whale.short_addr(address)}: {exc}")

			if chain in ("ETH", "SOL"):
				time.sleep(max(0.1, whale.RPC_CALL_DELAY_SECONDS))

		if loop_count % 20 == 0:
			log_console(f"[INFO] Loop {loop_count} | wallets={len(wallets)}")

		time.sleep(CHECK_INTERVAL_SECONDS)


def ensure_seed_file() -> None:
	if SEED_FILE.exists():
		return
	template = {
		"BTC": [],
		"ETH": [],
		"SOL": [],
	}
	_write_json_file(SEED_FILE, template)


if __name__ == "__main__":
	ensure_seed_file()
	try:
		monitor_loop()
	except KeyboardInterrupt:
		log_console("\n[STOP] Stopped by user")
