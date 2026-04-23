# BEER Token (Solana) - PoW mineable by CPU/GPU

## Thực tế kỹ thuật quan trọng
- SPL token mặc định **khong co co che dao** nhu Bitcoin.
- De token BEER "dao duoc", can mot **Solana program** kiem tra Proof-of-Work (PoW) va mint thuong.
- CPU/GPU deu hop le vi on-chain chi xac minh hash + nonce, khong quan tam miner dung phan cung gi.

## Kien truc
1. SPL Mint: token `BEER` (decimals tuy chon, vi du 9).
2. Program BEER PoW:
- Luu `difficulty`, `reward_lamports`, `challenge`, `total_mined`.
- Instruction `Mine(nonce)`:
  - Hash = `keccak(challenge || miner_pubkey || nonce || timestamp)`
  - Neu dat difficulty -> mint reward cho miner token account
  - Cap nhat challenge moi
3. Mint authority cua token phai la PDA cua program (`beer_mint_auth`).
4. De phi tap trung toi da:
- Deploy len mainnet
- Set upgrade authority cua program ve `none`
- Loai bo admin key / multisig governance neu can

## Cau truc thu muc
- `program/`: Solana on-chain program
- `miner/cpu_gpu_miner.py`: miner CPU da dung duoc, GPU la mode huong dan

## Cai dat nhanh
```powershell
cd beer-pow\program
cargo build-sbf
```

## Luong trien khai de tao BEER
1. Tao SPL token BEER (mint account)
2. Tinh PDA `beer_mint_auth` theo `program_id`
3. Chuyen mint authority cua token sang PDA nay
4. Tao state account PDA `beer_state`
5. Goi `Init(difficulty, reward, challenge)`
6. Chay miner CPU/GPU de tim nonce
7. Goi `Mine(nonce)` de nhan thuong BEER

## Miner CPU thu nghiem
```powershell
cd beer-pow\miner
python cpu_gpu_miner.py --mode cpu --challenge <32-byte-hex> --miner <32-byte-pubkey-hex> --difficulty 20
```

## Luu y bao mat
- Them anti-spam: gioi han 1 reward/slot hoac dynamic difficulty.
- Tranh dung timestamp lam thanh phan hash neu muon deterministic hoan toan.
- Kiem toan smart contract truoc khi len mainnet.

## Ghi chu
Bo khung nay la MVP de ban bat dau nhanh. Neu ban muon, toi co the nang cap tiep:
- Them dynamic difficulty + halving
- Viet worker GPU OpenCL thuc te
- Them script TypeScript gui transaction Mine tu dong
