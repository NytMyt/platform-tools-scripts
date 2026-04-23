════════════════════════════════════════════════════════════════════════
🍺 BEER WEB MINING - QUICK REFERENCE
════════════════════════════════════════════════════════════════════════

🎯 Mục Đích: 
Trang web để đào token BEER trên browser
- Không cần cài gì
- Mọi người ai cũng có thể dùng
- Trên PC hay điện thoại đều được
- Độ khó cao nhưng vẫn khai được

════════════════════════════════════════════════════════════════════════
📁 MAIN FILES
════════════════════════════════════════════════════════════════════════

🌐 WEB INTERFACE:
├─ beer_web_mining_v2.html ⭐ RECOMMENDED
│  └─ Trang chính, mở trực tiếp trong browser
│  └─ Version 2 cải tiến với UI đẹp hơn
│  └─ Fully responsive (desktop + mobile)
│
├─ beer_mining_web.html
│  └─ Version 1 (still works)
│
└─ beer_mining_worker.js
   └─ Web Worker cho mining (optional)

🖥️ SERVER:
├─ run_mining_server.py
│  └─ Python server để serve trang web
│  └─ Dùng khi muốn share URL với bạn
│
📖 GUIDES:
├─ WEB_MINING_GUIDE_VI.txt
│  └─ Chi tiết hướng dẫn (bạn đang đọc)
│
└─ README_WEB_MINING.txt
   └─ Quick reference

════════════════════════════════════════════════════════════════════════
🚀 LỰA CHỌN 1: OPEN FILE TRỰC TIẾP (Cách nhanh nhất)
════════════════════════════════════════════════════════════════════════

Step 1: Mở file
  - Windows: Double-click beer_web_mining_v2.html
  - Mac: Drag file to browser
  - Linux: Right-click > Open with > Browser

Step 2: Wait for page to load

Step 3: Bấm "🔗 Kết Nối MetaMask"

Step 4: Chọn số threads (1-16)

Step 5: Bấm "⛏️ Bắt Đầu"

Step 6: Mining chạy! 🎉

════════════════════════════════════════════════════════════════════════
🚀 LỰA CHỌN 2: CHẠY SERVER (Để share)
════════════════════════════════════════════════════════════════════════

Step 1: Mở PowerShell
  cd c:\Users\ADMIN\AppData\Local\Android\Sdk\platform-tools

Step 2: Chạy server
  python run_mining_server.py

Step 3: Browser tự mở
  http://localhost:8888

Step 4: Chia link cho bạn
  http://YOUR_IP:8888/beer_web_mining_v2.html

Step 5: Bạn access link, kết nối MetaMask, và mine! 🎉

════════════════════════════════════════════════════════════════════════
📱 MOBILE MINING
════════════════════════════════════════════════════════════════════════

Setup:
1. Chạy server trên PC (Option 2 trên)
2. Mở điện thoại
3. Chrome > http://YOUR_COMPUTER_IP:8888/beer_web_mining_v2.html
4. Kết nối MetaMask
5. Start mining trên điện thoại!

Lưu ý:
- Để charging (mining dùng CPU)
- Để Wi-Fi bật (avoid data usage)
- Dùng 1-2 threads (avoid overheating)
- Mining vẫn chạy khi tắt màn hình

════════════════════════════════════════════════════════════════════════
⚙️ SETTINGS
════════════════════════════════════════════════════════════════════════

CPU Threads:
  - 1: Minimum (very slow)
  - 2: Slow (điện thoại)
  - 4: Medium (laptop default)
  - 8: Fast (desktop)
  - 16: Max (powerful CPU)

Recommend:
  - Laptop: 2-4 threads
  - Desktop: 4-8 threads
  - Điện thoại: 1-2 threads

════════════════════════════════════════════════════════════════════════
📊 STATISTICS EXPLAINED
════════════════════════════════════════════════════════════════════════

Hash Rate (H/s):
  - Hashes per second
  - Higher = faster mining
  - Typical: 50K-300K H/s

Blocks Found:
  - Số blocks bạn tìm được
  - Mỗi block = 100 BEER
  - Blocks = Random (3-10 min mỗi cái)

Rewards (BEER):
  - = Blocks × 100
  - Pending (chưa claim)
  - Claim khi sẵn sàng

Uptime:
  - Mining duration
  - Show bao lâu mining chạy rồi

════════════════════════════════════════════════════════════════════════
💰 CLAIMING REWARDS
════════════════════════════════════════════════════════════════════════

1. Mine cho đến khi "Blocks Found" > 0

2. Xem "Rewards" amount

3. Bấm "💰 Claim Rewards"

4. MetaMask ask for confirm

5. Pay gas fee (~0.003 MATIC)

6. BEER arrives in wallet!

Check: https://polygonscan.com/address/YOUR_WALLET

════════════════════════════════════════════════════════════════════════
🔗 IMPORTANT LINKS
════════════════════════════════════════════════════════════════════════

Token: 0xFB36aC3c58d10a2393CEef471C5a15E438e0787d
Mining Pool: 0xae76a5E921A710C9523445Caeed5060D4d9b2ddE
Network: Polygon (Chain 137)

Explorer: https://polygonscan.com
MetaMask: https://metamask.io

════════════════════════════════════════════════════════════════════════
✨ FEATURES
════════════════════════════════════════════════════════════════════════

✅ SHA-256 Mining (transparent)
✅ Multi-threaded CPU
✅ Browser-based (no install)
✅ Real-time statistics
✅ MetaMask integration
✅ Mobile responsive
✅ Works on all devices
✅ Open source
✅ Fair mining
✅ Decentralized

════════════════════════════════════════════════════════════════════════
🎯 WORKFLOW
════════════════════════════════════════════════════════════════════════

┌─────────────┐
│ Open HTML   │
└──────┬──────┘
       │
       ▼
┌─────────────────────┐
│ Connect MetaMask    │ (đồng ý network change)
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│ Set Threads (4)     │
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│ Start Mining ⛏️      │ (watch console)
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│ Wait for Blocks     │ (3-10 min each)
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│ Claim Rewards 💰    │ (MetaMask confirm)
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│ ✅ BEER in Wallet   │ (done!)
└─────────────────────┘

════════════════════════════════════════════════════════════════════════
❌ TROUBLESHOOTING
════════════════════════════════════════════════════════════════════════

Problem: "Chưa kết nối"
Fix: 
  - Cài MetaMask (https://metamask.io)
  - Refresh page
  - Check MetaMask is active

Problem: "Hashes quá chậm"
Fix:
  - Tăng threads
  - Close other apps
  - Use stronger CPU

Problem: "Không tìm blocks"
Fix:
  - Đó là bình thường (high difficulty)
  - Chạy lâu hơn
  - Hay dùng nhiều machine

Problem: "MetaMask popup không show"
Fix:
  - Refresh page
  - Check if MetaMask locked
  - Give permissions

════════════════════════════════════════════════════════════════════════
🎉 YOU'RE READY!
════════════════════════════════════════════════════════════════════════

1. Open: beer_web_mining_v2.html
2. Click: 🔗 Kết Nối MetaMask
3. Click: ⛏️ Bắt Đầu
4. Wait: For blocks
5. Claim: 💰 Rewards

LET'S MINE! 🚀🍺
