# 🍺 HƯỚNG DẪN DEPLOY TOKEN BEER TRÊN POLYGON (MATIC)

## 📋 Thông Tin Token

```
Token Name: BEER
Token Symbol: BEER
Total Supply: 1,000,000,000 BEER
Decimals: 18
Network: Polygon (Matic Mainnet)
Private Key: 0xbdd4560772dee4837629cee3af2d2d0c05fef896f56e6d6e27ab94002ef37ad7
```

---

## 🚀 CÁCH 1: DEPLOY BẰNG REMIX IDE (Dễ Nhất - Khuyến Khích)

### Bước 1: Truy cập Remix IDE
- Mở trình duyệt: https://remix.ethereum.org/

### Bước 2: Tạo File Solidity
1. Click vào icon folder trên thanh sidebar trái
2. Click "Create New File"
3. Đặt tên: `BEER_Token.sol`
4. Copy toàn bộ code từ file `BEER_Token.sol` vào editor

### Bước 3: Compile Contract
1. Click vào icon "Solidity Compiler" (thanh sidebar trái)
2. Chọn Compiler Version: `0.8.19` hoặc cao hơn
3. Click nút "Compile BEER_Token.sol"
4. Chờ cho đến khi xuất hiện dấu ✓ xanh

### Bước 4: Chuẩn Bị MetaMask
1. Cài đặt MetaMask extension: https://metamask.io/download/
2. Nhập private key:
   - Click vào icon người dùng
   - Chọn "Account" → "Import Account"
   - Paste private key: `0xbdd4560772dee4837629cee3af2d2d0c05fef896f56e6d6e27ab94002ef37ad7`
3. Đổi network sang Polygon:
   - Click vào network dropdown (mặc định là Ethereum)
   - Chọn "Polygon" hoặc "Matic Mainnet"
   - Nếu không thấy, click "Add Network" và tìm Polygon

### Bước 5: Deploy Contract
1. Trở lại Remix, click vào icon "Deploy & Run Transactions" (thanh sidebar)
2. Chọn Environment: **"Injected Provider - MetaMask"**
3. Chọn Contract: **"BEER"**
4. Click nút "Deploy"
5. MetaMask sẽ hiện cửa sổ xác nhận, click "Confirm"
6. Chờ transaction hoàn tất (có thể mất vài giây)

### Bước 6: Lấy Contract Address
- Sau deploy thành công, contract address sẽ hiện ở dưới cùng Remix
- Copy contract address (dạng: 0x...)

---

## 🚀 CÁCH 2: DEPLOY BẰNG HARDHAT (Nâng Cao)

### Cài Đặt
```bash
npm install -g hardhat
mkdir beer-token-project
cd beer-token-project
npx hardhat
```

### Tạo .env File
```bash
# .env file
PRIVATE_KEY=0xbdd4560772dee4837629cee3af2d2d0c05fef896f56e6d6e27ab94002ef37ad7
POLYGON_RPC_URL=https://polygon-rpc.com
```

### Tạo Deploy Script
```javascript
// scripts/deploy.js
const hre = require("hardhat");

async function main() {
  const BEER = await hre.ethers.getContractFactory("BEER");
  const beer = await BEER.deploy();
  
  await beer.deployed();
  console.log("BEER Token deployed to:", beer.address);
}

main()
  .then(() => process.exit(0))
  .catch((error) => {
    console.error(error);
    process.exit(1);
  });
```

### Deploy
```bash
npx hardhat run scripts/deploy.js --network polygon
```

---

## 🚀 CÁCH 3: DEPLOY BẰNG PYTHON (Web3.py)

### Cài Đặt Dependencies
```bash
pip install web3 eth-account
```

### Chạy Script
```bash
python deploy_beer_token.py
```

---

## ✅ XÁC MINH CONTRACT TRÊN POLYGONSCAN

### Bước 1: Truy Cập PolygonScan
- Mở: https://polygonscan.com/

### Bước 2: Tìm Contract
- Paste contract address vào search bar
- Click Enter

### Bước 3: Xác Minh Source Code (Tùy Chọn)
1. Click "Contract" tab
2. Scroll xuống, click "Verify and Publish"
3. Chọn Compiler version: 0.8.19
4. Paste toàn bộ source code
5. Click "Verify and Publish"

---

## 🔑 CẤU HÌNH NETWORK VÀO METAMASK

### Polygon Mainnet
```
Network Name: Polygon (Matic)
RPC URL: https://polygon-rpc.com
Chain ID: 137
Currency Symbol: MATIC
Block Explorer: https://polygonscan.com
```

### Polygon Mumbai Testnet (Để Test Trước)
```
Network Name: Polygon Mumbai
RPC URL: https://rpc-mumbai.maticvigil.com
Chain ID: 80001
Currency Symbol: MATIC
Block Explorer: https://mumbai.polygonscan.com
```

---

## 📊 SAU KHI DEPLOY

### Thêm Token Vào MetaMask
1. Click "Import Tokens"
2. Paste contract address
3. Token symbol sẽ tự fill: BEER
4. Click "Import"

### Lưu Thông Tin
```
✅ Contract Address: [copy từ Remix/PolygonScan]
✅ Owner Wallet: [địa chỉ từ private key]
✅ Total Supply: 1,000,000,000 BEER
✅ Network: Polygon (137)
```

---

## ⚠️ LƯU Ý QUAN TRỌNG

1. **Giữ Private Key An Toàn**: Đừng share hoặc upload private key lên công khai
2. **Gas Fee**: Cần ít nhất 0.01 MATIC để deploy
3. **Network**: Kiểm tra đúng network trước deploy
4. **Backup**: Lưu contract address khi deploy thành công
5. **Testnet**: Nên test trên Mumbai testnet trước mainnet

---

## 🆘 TROUBLESHOOTING

### Gas Fee Quá Cao
- Thay RPC URL khác: https://matic-mainnet.chainstacklabs.com
- Hoặc chọn testnet (Mumbai) để test miễn phí

### MetaMask Không Kết Nối
- Reload trang Remix
- Disconnect và reconnect MetaMask
- Kiểm tra đã chọn Polygon network chưa

### Transaction Lỗi
- Kiểm tra gas limit đủ không
- Kiểm tra balance MATIC có đủ không
- Thử lại với gas price thấp hơn

---

## 📞 RESOURCES

- Remix IDE: https://remix.ethereum.org/
- PolygonScan: https://polygonscan.com/
- MetaMask: https://metamask.io/
- Polygon Docs: https://docs.polygon.technology/
- Web3.py Docs: https://web3py.readthedocs.io/

---

**Tạo bởi: AI Assistant**
**Ngày: 22/04/2026**
