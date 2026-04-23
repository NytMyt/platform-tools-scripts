import argparse
import hashlib
import os
import time
from multiprocessing import Process, Event, Queue, cpu_count


def load_dotenv_if_exists(path: str = ".env") -> None:
    if not os.path.exists(path):
        return

    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue

            key, value = line.split("=", 1)
            key = key.strip()                       
            value = value.strip().split("#", 1)[0].strip()
            if key and key not in os.environ:
                os.environ[key] = value


def get_runtime_inputs(challenge_arg: str | None, miner_arg: str | None) -> tuple[str, str]:
    challenge = challenge_arg or os.getenv("BEER_CHALLENGE")
    miner = miner_arg or os.getenv("BEER_MINER")

    if not challenge:
        challenge = os.urandom(32).hex()
        print("[info] Khong co --challenge hoac BEER_CHALLENGE. Da tu sinh challenge demo.")

    if not miner:
        miner = os.urandom(32).hex()
        print("[info] Khong co --miner hoac BEER_MINER. Da tu sinh miner demo.")

    return challenge, miner


def has_leading_zero_bits(digest: bytes, difficulty_bits: int) -> bool:
    full_bytes = difficulty_bits // 8
    rem_bits = difficulty_bits % 8

    if any(b != 0 for b in digest[:full_bytes]):
        return False

    if rem_bits:
        mask = 0xFF << (8 - rem_bits) & 0xFF
        return (digest[full_bytes] & mask) == 0

    return True


def worker(challenge, miner_pubkey, difficulty_bits, stop, out, start_nonce, step):
    nonce = start_nonce
    while not stop.is_set():
        nonce_bytes = nonce.to_bytes(8, "little", signed=False)
        digest = hashlib.sha3_256(challenge + miner_pubkey + nonce_bytes).digest()

        if has_leading_zero_bits(digest, difficulty_bits):
            out.put((nonce, digest.hex()))
            stop.set()
            return

        nonce += step


def run_cpu(challenge_hex: str, miner_pubkey_hex: str, difficulty_bits: int):
    challenge = bytes.fromhex(challenge_hex)
    miner_pubkey = bytes.fromhex(miner_pubkey_hex)

    if len(challenge) != 32 or len(miner_pubkey) != 32:
        raise ValueError("challenge và miner pubkey phải đủ 32 bytes hex")

    workers = max(1, cpu_count())
    stop = Event()
    out = Queue()
    procs = []

    started = time.time()
    for i in range(workers):
        p = Process(target=worker, args=(challenge, miner_pubkey, difficulty_bits, stop, out, i, workers), daemon=True)
        p.start()
        procs.append(p)

    nonce, digest_hex = out.get()
    elapsed = time.time() - started

    for p in procs:
        p.terminate()

    print(f"FOUND nonce={nonce}")
    print(f"hash={digest_hex}")
    print(f"elapsed={elapsed:.2f}s workers={workers}")
    print("Dùng nonce này gọi instruction Mine trên Solana.")


def run_gpu_note():
    print("GPU mining: dùng cùng thuật toán SHA3-256, bạn có thể chạy bằng OpenCL/CUDA.")
    print("Gợi ý: viết kernel nhận challenge + miner_pubkey + nonce_range, trả nonce đầu tiên thỏa difficulty.")
    print("On-chain chỉ verify hash, nên CPU hay GPU đều hợp lệ nếu cùng thuật toán.")


def main():
    load_dotenv_if_exists(".env")

    parser = argparse.ArgumentParser(description="BEER PoW miner (CPU/GPU-ready)")
    parser.add_argument("--mode", choices=["cpu", "gpu"], default="cpu")
    parser.add_argument("--challenge", help="32-byte hex challenge")
    parser.add_argument("--miner", help="32-byte hex miner pubkey")
    parser.add_argument("--difficulty", type=int, default=20, help="difficulty bits")

    args = parser.parse_args()
    challenge, miner = get_runtime_inputs(args.challenge, args.miner)

    if args.mode == "cpu":
        run_cpu(challenge, miner, args.difficulty)
    else:
        run_gpu_note()


if __name__ == "__main__":
    main()
