"""
BOT FARM PRO v3.1 — Optimized
Setup Telegram:
  1. /newbot -> @BotFather -> BOT_TOKEN
  2. Send any msg -> https://api.telegram.org/bot<TOKEN>/getUpdates -> CHAT_ID
"""

import os, time, json, random, threading, subprocess, urllib.request
from time import sleep
from datetime import datetime, timedelta

import numpy as np
import cv2
import tkinter as tk
from tkinter import messagebox, simpledialog, filedialog

# ── Telegram config ──────────────────────────────────────────────────────────
TG_TOKEN   = 'PASTE_BOT_TOKEN_HERE'
TG_CHAT_ID = 'PASTE_CHAT_ID_HERE'
TG_CFG = {
    'enabled': True, 'send_errors': True,
    'send_cycle_report': True, 'send_screenshot': True,
    'screenshot_every': 600, 'send_log_lines': False,
    'log_filter': ['OK','LOI','CANH BAO','TAT','BAT','XONG'],
}

# ── App config images ────────────────────────────────────────────────────────
name11_images = ['khoday.png', 'khoday1.png']
name1_clicks  = [
    (29,854),(263,183),(357,85),(300,123),(276,334),(270,470),
    (235,118),(276,334),(270,470),(276,334),(270,470),(29,854)
]
name1_image  = ['baotien.png','baotien1.png']
name2_images = ['luombaotien.png','luombaotien1.png','luombaotien2.png','luombaotien3.png']
name3_images = ['xacnhanbaotien.png','nhattieptheo.png']
name12_image = 'bantatca.png'
name12_extra = (26, 300)

# ── Global state ─────────────────────────────────────────────────────────────
RUN_DURATION  = 2 * 3600
REST_DURATION = 30
bot_running = {}; in_rest_mode = {}; cycle_end_time = {}
device_frames = {}; device_log_texts = {}
device_python_file = {}; device_python_thread = {}
run_hours_var = run_mins_var = rest_secs_var = None
current_control_window = None
auto_reset_btn = None; auto_reset_enabled = False; auto_reset_thread = None

# ── Theme ────────────────────────────────────────────────────────────────────
C = {
    'bg':'#0d0f14','panel':'#13161e','border':'#1f2535',
    'accent':'#00c8ff','accent2':'#7c3aed',
    'green':'#00e676','orange':'#ff9800','red':'#ff3d71',
    'text':'#e8eaf0','muted':'#4a5168',
    'log_bg':'#080a0f','log_fg':'#39ff14',
    'entry_bg':'#1a1d27','entry_fg':'#00c8ff',
}
FM = ('Consolas', 9); FT = ('Consolas', 11, 'bold')
FB = ('Consolas', 13, 'bold'); FL = ('Segoe UI', 9); FBN = ('Segoe UI', 9, 'bold')


# ═══════════════════════════════════════════════════════════════════════════════
# TELEGRAM
# ═══════════════════════════════════════════════════════════════════════════════
class TelegramMonitor:
    def __init__(self, token, chat_id):
        self.token = token; self.chat_id = str(chat_id)
        self.base  = 'https://api.telegram.org/bot' + token
        self._q = []; self._lock = threading.Lock()
        threading.Thread(target=self._loop, daemon=True).start()

    def _ok(self):
        return (TG_CFG.get('enabled') and len(self.token) > 20
                and self.token not in ('PASTE_BOT_TOKEN_HERE', '')
                and self.chat_id not in ('PASTE_CHAT_ID_HERE', ''))

    def send(self, text):
        if self._ok():
            with self._lock: self._q.append((0, str(text)[:4096]))

    def send_photo(self, img_bytes, caption=''):
        if self._ok():
            with self._lock: self._q.append((1, img_bytes, str(caption)[:1024]))

    def send_device_screenshot(self, adb_obj, caption=''):
        try:
            raw = adb_obj.screen_capture_bytes()
            if raw is None: return
            _, buf = cv2.imencode('.jpg', raw, [cv2.IMWRITE_JPEG_QUALITY, 72])
            self.send_photo(buf.tobytes(), caption)
        except Exception as e: print('[TG-SCR]', e)

    def _loop(self):
        while True:
            with self._lock:
                item = self._q.pop(0) if self._q else None
            if item:
                try:
                    (self._post_photo(item[1], item[2]) if item[0] == 1
                     else self._post_text(item[1]))
                except Exception as e: print('[TG]', e)
                time.sleep(0.5)
            else: time.sleep(0.3)

    def _post_text(self, text):
        data = json.dumps({'chat_id':self.chat_id,'text':text,'parse_mode':'HTML'}).encode()
        req = urllib.request.Request(
            self.base+'/sendMessage', data=data,
            headers={'Content-Type':'application/json'}, method='POST')
        urllib.request.urlopen(req, timeout=10)

    def _post_photo(self, img_bytes, caption):
        bd = 'BotBound888'
        def f(n, v): return ('--'+bd+'\r\nContent-Disposition: form-data; name="'+n+'"\r\n\r\n'+v+'\r\n').encode()
        ih = ('--'+bd+'\r\nContent-Disposition: form-data; name="photo"; filename="s.jpg"\r\nContent-Type: image/jpeg\r\n\r\n').encode()
        body = f('chat_id',self.chat_id)+f('caption',caption)+ih+img_bytes+('\r\n--'+bd+'--\r\n').encode()
        req = urllib.request.Request(
            self.base+'/sendPhoto', data=body,
            headers={'Content-Type':'multipart/form-data; boundary='+bd}, method='POST')
        urllib.request.urlopen(req, timeout=20)


tg = TelegramMonitor(TG_TOKEN, TG_CHAT_ID)

def tg_notify(device, message, force=False):
    if not TG_CFG.get('send_log_lines') and not force:
        if not any(f.upper() in str(message).upper() for f in TG_CFG.get('log_filter', [])): return
    tg.send(f'[{device}]  {datetime.now():%H:%M:%S}\n{message}')

def tg_alert(device, message):
    if TG_CFG.get('send_errors'):
        tg.send(f'CANH BAO\nThiet bi: {device}  {datetime.now():%H:%M %d/%m}\n{message}')

def tg_cycle_report(device, duration_s, status='done'):
    if not TG_CFG.get('send_cycle_report'): return
    h, m = duration_s//3600, (duration_s%3600)//60
    tg.send(f'{"XONG" if status=="done" else "DUNG"} Chu ky hoan thanh\n'
            f'Thiet bi: {device}\nThoi gian: {h}h{m:02d}m\n{datetime.now():%H:%M  %d/%m/%Y}')

def tg_status_msg(device, on):
    tg.send(f'{"BAT" if on else "TAT"} BOT\nThiet bi: {device}\n{datetime.now():%H:%M  %d/%m/%Y}')

def start_screenshot_loop(device, adb_obj):
    if not TG_CFG.get('send_screenshot'): return
    ivl = int(TG_CFG.get('screenshot_every', 600))
    def _loop():
        time.sleep(30)
        while bot_running.get(device, False):
            try: tg.send_device_screenshot(adb_obj, f'{device}  {datetime.now():%H:%M  %d/%m}')
            except Exception as e: print('[TG-SCR]', e)
            for _ in range(ivl):
                if not bot_running.get(device, False): return
                time.sleep(1)
    threading.Thread(target=_loop, daemon=True).start()


# ═══════════════════════════════════════════════════════════════════════════════
# ADB
# ═══════════════════════════════════════════════════════════════════════════════
class ADB:
    _template_cache = {}
    _screen_cache   = {}
    SCREEN_TTL = 0.15
    SCALES     = [1.0, 0.95, 0.90, 0.85, 1.05, 1.10]

    def __init__(self, handle): self.handle = handle

    def _run(self, cmd):
        subprocess.run(cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def scroll(self, x1,y1,x2,y2): self._run(f'adb -s {self.handle} shell input swipe {x1} {y1} {x2} {y2}')
    def xoadulieu(self, pkg):       self._run(f'adb -s {self.handle} shell pm clear {pkg}')
    def tatapp(self, pkg):          self._run(f'adb -s {self.handle} shell am force-stop {pkg}')
    def write(self, v):             self._run(f'adb -s {self.handle} shell input text {v}')
    def key(self, k):               self._run(f'adb -s {self.handle} shell input keyevent {k}')

    def click(self, x, y):
        self._run(f'adb -s {self.handle} shell input tap {x} {y}')
        ADB._screen_cache.pop(self.handle, None)

    def screen_capture_bytes(self):
        r = subprocess.run(f'adb -s {self.handle} exec-out screencap -p',
                           shell=True, capture_output=True)
        if not r.stdout: return None
        return cv2.imdecode(np.frombuffer(r.stdout, np.uint8), cv2.IMREAD_COLOR)

    def _load_template(self, path):
        if path in ADB._template_cache: return ADB._template_cache[path]
        color = cv2.imread(path)
        if color is None: ADB._template_cache[path] = None; return None
        gray = cv2.cvtColor(color, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        scales = []
        for s in ADB.SCALES:
            if s == 1.0: scales.append((s, gray)); continue
            nh, nw = max(1,int(h*s)), max(1,int(w*s))
            scales.append((s, cv2.resize(gray,(nw,nh),interpolation=cv2.INTER_AREA)))
        data = {'gray':gray,'scales':scales}
        ADB._template_cache[path] = data; return data

    def _get_screen(self):
        now = time.time()
        cached = ADB._screen_cache.get(self.handle)
        if cached and (now - cached[0]) < ADB.SCREEN_TTL:
            return cached[1], cached[2]
        raw = self.screen_capture_bytes()
        if raw is None: return None, None
        gray = cv2.cvtColor(raw, cv2.COLOR_BGR2GRAY)
        ADB._screen_cache[self.handle] = (now, raw, gray)
        return raw, gray

    def find_best(self, img, threshold=0.75):
        tmpl = self._load_template(img)
        if tmpl is None: return None
        _, sg = self._get_screen()
        if sg is None: return None
        sh, sw = sg.shape
        best_val, best_loc, best_tw, best_th = -1.0, None, 0, 0
        for _, tg in tmpl['scales']:
            th, tw = tg.shape
            if th > sh or tw > sw: continue
            res = cv2.matchTemplate(sg, tg, cv2.TM_CCOEFF_NORMED)
            _, mv, _, ml = cv2.minMaxLoc(res)
            if mv > best_val: best_val, best_loc, best_tw, best_th = mv, ml, tw, th
        if best_val < threshold or best_loc is None: return None
        return (best_loc[0]+best_tw//2, best_loc[1]+best_th//2, best_val)

    def find_any(self, img_list, threshold=0.75):
        for path in img_list:
            r = self.find_best(path, threshold)
            if r: return path, [(r[0], r[1])]
        return None, []

    def click_center(self, img, threshold=0.75, delay=0.3):
        r = self.find_best(img, threshold)
        if r:
            self.click(r[0], r[1])
            if delay > 0: sleep(delay)
            return True
        return False

    @staticmethod
    def clear_template_cache():
        ADB._template_cache.clear(); ADB._screen_cache.clear()


# ═══════════════════════════════════════════════════════════════════════════════
# LOGGING
# ═══════════════════════════════════════════════════════════════════════════════
def log_device(device, message):
    text = f'[{datetime.now():%H:%M:%S}] {message}\n'
    print(f'[{device}]', message)
    if device in device_log_texts:
        txt = device_log_texts[device]
        txt.configure(state='normal')
        txt.insert('end', text)
        n = int(txt.index('end-1c').split('.')[0])
        if n > 500: txt.delete('1.0', f'{n-400}.0')
        txt.see('end'); txt.configure(state='disabled')
    tg_notify(device, str(message))


# ═══════════════════════════════════════════════════════════════════════════════
# PYTHON FILE RUNNER
# ═══════════════════════════════════════════════════════════════════════════════
def run_python_file_on_device(device):
    if device in device_python_thread and device_python_thread[device].is_alive():
        log_device(device, 'Đã có file .py đang chạy!'); return
    path = filedialog.askopenfilename(title=f'Chọn file .py cho {device}',
                                      filetypes=[('Python files','*.py'),('All files','*.*')])
    if not path: return
    device_python_file[device] = path
    fname = os.path.basename(path)
    def runner():
        log_device(device, f'Đang chạy: {fname}')
        subprocess.run(f'adb -s {device} push "{path}" /sdcard/{fname}', shell=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1)
        subprocess.Popen(f'adb -s {device} shell "python /sdcard/{fname}"',
                         shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).wait()
        device_python_thread.pop(device, None)
        log_device(device, f'Đã dừng: {fname}')
    t = threading.Thread(target=runner, daemon=True); t.start()
    device_python_thread[device] = t
    log_device(device, f'Bắt đầu chạy: {fname}')

def stop_python_file_on_device(device):
    if device not in device_python_thread:
        log_device(device, 'Không có file .py nào đang chạy'); return
    subprocess.run(f'adb -s {device} shell "pkill python || pkill python3"',
                   shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    log_device(device, 'ĐÃ TẮT file .py'); device_python_thread.pop(device,None); device_python_file.pop(device,None)


# ═══════════════════════════════════════════════════════════════════════════════
# ADB GLOBAL CONTROLS
# ═══════════════════════════════════════════════════════════════════════════════
def get_adb_devices():
    try:
        out = subprocess.check_output('adb devices', shell=True).decode()
        return [l.split('\t')[0].strip() for l in out.strip().split('\n')[1:] if '\tdevice' in l]
    except: return []

def disconnect_adb_all():
    if not messagebox.askyesno('Ngắt ADB', 'Ngắt toàn bộ kết nối ADB?'): return
    subprocess.run('adb kill-server', shell=True)
    messagebox.showinfo('Thành công', 'ADB đã ngắt!')
    global current_control_window
    if current_control_window and current_control_window.winfo_exists():
        current_control_window.destroy()
    for d in list(bot_running): bot_running[d] = False
    for d in [device_frames, bot_running, in_rest_mode, cycle_end_time,
              device_log_texts, device_python_file, device_python_thread]: d.clear()
    current_control_window = None

def reconnect_adb_all():
    if not messagebox.askyesno('Khởi động lại ADB', 'Bật lại ADB và quét thiết bị?'): return
    subprocess.run('adb start-server', shell=True)
    messagebox.showinfo('Đang khởi động...', 'Đang khởi động ADB... chờ 9s')
    time.sleep(9)
    if current_control_window and current_control_window.winfo_exists():
        current_control_window.destroy()
    select_adb_devices()

def update_global_duration():
    global RUN_DURATION, REST_DURATION
    try:
        h = int(run_hours_var.get()); m = int(run_mins_var.get()); s = int(rest_secs_var.get())
        if any(x < 0 for x in (h,m,s)) or m > 59 or s > 3600: raise ValueError
        RUN_DURATION = h*3600 + m*60; REST_DURATION = s
        messagebox.showinfo('OK', f'Đã cập nhật!\nFarm: {h}h{m:02d}m\nNghỉ: {s}s')
    except: messagebox.showerror('Lỗi', 'Nhập số hợp lệ!')

def reset_all_config():
    if not messagebox.askyesno('Reset', 'Reset toàn bộ cấu hình về mặc định?'): return
    global name11_images,name1_clicks,name1_image,name2_images,name3_images,name12_image,name12_extra
    name11_images = ['khoday.png','khoday1.png']
    name1_clicks  = [(29,854),(263,183),(357,85),(300,123),(276,334),(270,470),
                     (235,118),(276,334),(270,470),(276,334),(270,470),(29,854)]
    name1_image   = ['baotien.png','baotien1.png','baotien2.png','baotien4.png']
    name2_images  = ['luombaotien.png','luombaotien1.png','luombaotien2.png','luombaotien3.png','luombaotien4.png']
    name3_images  = ['xacnhanbaotien.png','nhattieptheo.png']
    name12_image  = 'bantatca.png'; name12_extra = (26,300)
    ADB.clear_template_cache(); messagebox.showinfo('OK', 'Reset thành công!')

def toggle_auto_reset():
    global auto_reset_enabled, auto_reset_thread, auto_reset_btn
    if auto_reset_enabled:
        auto_reset_enabled = False
        auto_reset_btn.config(text='BẬT TỰ ĐỘNG RESET', bg='#1a1a2e', fg=C['text'])
        return
    hrs = simpledialog.askinteger('Auto Reset', 'Cứ bao nhiêu giờ reset 1 lần?', minvalue=1, maxvalue=24)
    if not hrs: return
    auto_reset_enabled = True
    auto_reset_btn.config(text=f'AUTO RESET ({hrs}h)', bg='#8e44ad', fg='yellow')
    def loop():
        while auto_reset_enabled:
            time.sleep(hrs*3600)
            if auto_reset_enabled: reset_all_config()
    auto_reset_thread = threading.Thread(target=loop, daemon=True); auto_reset_thread.start()


# ═══════════════════════════════════════════════════════════════════════════════
# BOT STATE MACHINE
# ═══════════════════════════════════════════════════════════════════════════════
def run_bot_state_machine(d):
    dev = d.handle
    state = 'check_kho'
    retries = 0; MAX_RETRY = 8

    while bot_running.get(dev, False):
        try:
            retries += 1
            if retries > MAX_RETRY:
                log_device(dev, f'⚠ Quá {MAX_RETRY} lần thử, reset → check_kho')
                state = 'check_kho'; retries = 0; sleep(2); continue

            if state == 'check_kho':
                log_device(dev, '🔍 Kiểm tra kho...')
                img, hits = d.find_any(name11_images + ['chiendau.png'], threshold=0.78)
                if img:
                    d.click(*hits[0]); log_device(dev, f'✅ Kho đầy [{img}] → Bán')
                    sleep(random.uniform(0.8,1.5)); state = 'ban_tat_ca'
                else:
                    log_device(dev, '📦 Chưa đầy → Nhận bảo'); state = 'nhan_bao'
                retries = 0

            elif state == 'ban_tat_ca':
                log_device(dev, '🔍 Tìm "Bán tất cả"...')
                r = d.find_best('bantatca.png', 0.76)
                if r:
                    cx, cy, sc = r
                    log_device(dev, f'✅ Bán (score={sc:.2f}) @ ({cx},{cy})')
                    d.click(cx,cy); sleep(1.0); d.click(cx,cy); sleep(5.0)
                    d.click(29,303); sleep(0.3); d.click(29,303)
                    sleep(random.uniform(0.8,1.5)); state = 'thoat_ban'; retries = 0
                else:
                    log_device(dev, '❌ Không thấy nút bán'); sleep(1)

            elif state == 'thoat_ban':
                log_device(dev, '🔍 Chờ thoát màn bán...')
                r = d.find_best('thoatbantatca.png', 0.76)
                if r:
                    log_device(dev, f'✅ Thoát (score={r[2]:.2f})')
                    sleep(random.uniform(0.8,1.5)); state = 'check_kho'; retries = 0
                else:
                    log_device(dev, '⚠ Không thấy nút thoát → về kho'); sleep(1); state = 'check_kho'

            elif state == 'nhan_bao':
                log_device(dev, '🚶 Di chuyển nhận bảo...')
                for x,y in name1_clicks:
                    if not bot_running.get(dev,False): return
                    d.click(x,y); sleep(0.35)
                img, hits = d.find_any(name1_image, 0.76)
                if img:
                    d.click(*hits[0]); log_device(dev, f'✅ Nhận bảo [{img}]')
                    sleep(random.uniform(0.8,1.5)); state = 'luom_bao'; retries = 0
                else:
                    log_device(dev, '❌ Không thấy bảo tiền'); sleep(1)

            elif state == 'luom_bao':
                log_device(dev, '🔍 Tìm "Luôm bảo"...')
                img, hits = d.find_any(name2_images, 0.76)
                if img:
                    d.click(*hits[0]); log_device(dev, f'✅ Luôm bảo [{img}]')
                    sleep(random.uniform(0.8,1.5)); state = 'xac_nhan'; retries = 0
                else:
                    log_device(dev, '❌ Không thấy nút luôm → check kho'); sleep(1); state = 'check_kho'; retries = 0

            elif state == 'xac_nhan':
                log_device(dev, '🔍 Chờ xác nhận...')
                r2 = d.find_best('nhattieptheo.png', 0.76)
                r1 = d.find_best('xacnhanbaotien.png', 0.76)
                if r2:
                    d.click(r2[0],r2[1]); sleep(0.3); d.click(r2[0],r2[1])
                    log_device(dev, f'✅ Nhất tiếp theo (score={r2[2]:.2f})')
                    sleep(random.uniform(0.8,1.5)); state = 'luom_bao'; retries = 0
                elif r1:
                    d.click(r1[0],r1[1]); sleep(0.3); d.click(r1[0],r1[1])
                    log_device(dev, f'✅ Xác nhận bảo (score={r1[2]:.2f}) → Kho')
                    sleep(random.uniform(0.8,1.5)); state = 'check_kho'; retries = 0
                else:
                    log_device(dev, '⏳ Chưa thấy nút xác nhận...'); sleep(1.2)

        except Exception as e:
            err = f'⚠ Lỗi state={state}: {e}'
            log_device(dev, err); tg_alert(dev, err); sleep(2); state = 'check_kho'; retries = 0


# ═══════════════════════════════════════════════════════════════════════════════
# BOT CYCLE
# ═══════════════════════════════════════════════════════════════════════════════
def run_bot_cycle(device):
    d = ADB(device); start_screenshot_loop(device, d); tg_status_msg(device, True)
    while bot_running.get(device, False):
        t0 = time.time()
        h, m = RUN_DURATION//3600, (RUN_DURATION%3600)//60
        log_device(device, f'Bat dau farm {h}h{m:02d}m')
        cycle_end_time[device] = datetime.now() + timedelta(seconds=RUN_DURATION)
        in_rest_mode[device] = False
        farm_until = time.time() + RUN_DURATION
        while bot_running.get(device, False) and time.time() < farm_until:
            try: run_bot_state_machine(d)
            except Exception as e:
                em = f'Loi vong farm: {e}'; log_device(device, em); tg_alert(device, em); sleep(2)
            break
        tg_cycle_report(device, int(time.time()-t0), 'done' if bot_running.get(device,False) else 'stopped')
        if not bot_running.get(device, False): break
        log_device(device, f'Nghi {REST_DURATION}s')
        cycle_end_time[device] = datetime.now() + timedelta(seconds=REST_DURATION)
        in_rest_mode[device] = True
        for i in range(REST_DURATION):
            if not bot_running.get(device, False): return
            if i % 10 == 0 or i < 10: log_device(device, f'Dang nghi... con {REST_DURATION-i}s')
            time.sleep(1)

def update_countdown(device):
    card = device_frames[device]
    timer_lbl = card.children['timer_lbl']
    status_lbl = card.children['status_lbl']
    dot = card.children.get('dot')
    while True:
        if not bot_running.get(device, False):
            timer_lbl.config(text='--:--:--', fg=C['muted'])
            status_lbl.config(text='DỪNG', fg=C['muted'], bg='#1a1a22')
            if dot: dot.config(fg=C['muted']); break
        if device in cycle_end_time:
            rem = (cycle_end_time[device]-datetime.now()).total_seconds()
            if rem > 0:
                if in_rest_mode.get(device):
                    timer_lbl.config(text=f'NGHỈ  {int(rem):>4}s', fg=C['orange'])
                    status_lbl.config(text='NGHỈ', fg=C['orange'], bg='#1a1200')
                    if dot: dot.config(fg=C['orange'])
                else:
                    h,m,s = int(rem//3600), int((rem%3600)//60), int(rem%60)
                    timer_lbl.config(text=f'{h:02d}:{m:02d}:{s:02d}', fg=C['green'])
                    status_lbl.config(text='FARM', fg=C['green'], bg='#001a0d')
                    if dot: dot.config(fg=C['green'])
        time.sleep(1)


# ═══════════════════════════════════════════════════════════════════════════════
# UI HELPERS
# ═══════════════════════════════════════════════════════════════════════════════
def _style_entry(e):
    e.configure(bg=C['entry_bg'], fg=C['entry_fg'], insertbackground=C['accent'],
                relief='flat', highlightthickness=1, highlightcolor=C['accent'],
                highlightbackground=C['border'], font=FM)

def _mk_btn(parent, text, cmd, color=None, w=None):
    bg = color or C['border']
    btn = tk.Button(parent, text=text, command=cmd, bg=bg, fg=C['text'],
                    activebackground=C['accent'], activeforeground=C['bg'],
                    relief='flat', bd=0, font=FBN, cursor='hand2', padx=10, pady=4,
                    **({"width":w} if w else {}))
    btn.bind('<Enter>', lambda e: btn.config(bg=C['accent'], fg=C['bg']))
    btn.bind('<Leave>', lambda e: btn.config(bg=bg, fg=C['text']))
    return btn

def _mk_danger_btn(parent, text, cmd, w=None):
    bg = '#2a1a1a'
    btn = tk.Button(parent, text=text, command=cmd, bg=bg, fg=C['red'],
                    activebackground=C['red'], activeforeground=C['bg'],
                    relief='flat', bd=0, font=FBN, cursor='hand2', padx=10, pady=4,
                    **({"width":w} if w else {}))
    btn.bind('<Enter>', lambda e: btn.config(bg=C['red'], fg=C['bg']))
    btn.bind('<Leave>', lambda e: btn.config(bg=bg, fg=C['red']))
    return btn

def _sep(parent): tk.Frame(parent, bg=C['border'], height=1).pack(fill='x', padx=12, pady=6)
def _sec(parent, text): tk.Label(parent, text=f'  {text}', font=('Segoe UI',8,'bold'),
                                  fg=C['muted'], bg=C['panel'], anchor='w').pack(fill='x', padx=12, pady=(8,2))


# ═══════════════════════════════════════════════════════════════════════════════
# TOGGLE DEVICE
# ═══════════════════════════════════════════════════════════════════════════════
def _refresh_toggle_btn(device, running):
    card = device_frames.get(device)
    if not card: return
    btn = card.children.get('toggle_btn'); dot = card.children.get('dot')
    if running:
        btn.config(text='■  TAT BOT', bg='#2a0d0d', fg=C['red'])
        btn.bind('<Enter>', lambda e: btn.config(bg=C['red'],   fg=C['bg']))
        btn.bind('<Leave>', lambda e: btn.config(bg='#2a0d0d',  fg=C['red']))
        if dot: dot.config(fg=C['green'])
    else:
        btn.config(text='▶  BAT BOT', bg='#0d2a14', fg=C['green'])
        btn.bind('<Enter>', lambda e: btn.config(bg=C['green'], fg=C['bg']))
        btn.bind('<Leave>', lambda e: btn.config(bg='#0d2a14',  fg=C['green']))
        if dot: dot.config(fg=C['muted'])

def toggle_device(device):
    if bot_running.get(device, False):
        bot_running[device] = False; _refresh_toggle_btn(device, False)
        log_device(device, 'BOT DA TAT'); tg_status_msg(device, False)
    else:
        bot_running[device] = True; in_rest_mode[device] = False
        _refresh_toggle_btn(device, True); log_device(device, 'BOT DA BAT')
        threading.Thread(target=run_bot_cycle,    args=(device,), daemon=True).start()
        threading.Thread(target=update_countdown, args=(device,), daemon=True).start()


# ═══════════════════════════════════════════════════════════════════════════════
# CONFIG POPUP BUILDER
# ═══════════════════════════════════════════════════════════════════════════════
def _config_win(title, fields_fn):
    win = tk.Toplevel(); win.title(title); win.configure(bg=C['bg']); win.resizable(False,False)
    tk.Label(win, text=f'  {title}', font=FT, fg=C['accent'], bg=C['panel']).pack(fill='x', ipady=10)
    tk.Frame(win, bg=C['border'], height=1).pack(fill='x')
    body = tk.Frame(win, bg=C['bg'], padx=20, pady=14); body.pack(fill='both', expand=True)
    save_fn = fields_fn(body)
    tk.Frame(win, bg=C['border'], height=1).pack(fill='x')
    footer = tk.Frame(win, bg=C['panel']); footer.pack(fill='x')
    def _save(): save_fn(); ADB.clear_template_cache(); win.destroy()
    _mk_btn(footer, '✓  LƯU LẠI', _save, C['accent2']).pack(side='right', padx=12, pady=8)
    _mk_danger_btn(footer, 'Huỷ', win.destroy).pack(side='right', pady=8)

def _lbl(p,t,r,c,cs=1): tk.Label(p,text=t,font=FL,fg=C['muted'],bg=C['bg']).grid(row=r,column=c,columnspan=cs,sticky='w',pady=3,padx=(0,8))
def _ent(p,v,r,c,w=18):
    var = tk.StringVar(value=str(v)); e = tk.Entry(p,textvariable=var,width=w); _style_entry(e); e.grid(row=r,column=c,pady=3,sticky='w'); return var

def edit_name11():
    def f(body):
        _lbl(body,'Ảnh kho đầy 1',0,0); v1=_ent(body,name11_images[0],0,1)
        _lbl(body,'Ảnh kho đầy 2',1,0); v2=_ent(body,name11_images[1],1,1)
        def s():
            global name11_images; name11_images=[v1.get().strip(),v2.get().strip()]
        return s
    _config_win('Kho đầy — name11', f)

def edit_name1():
    def f(body):
        _lbl(body,'Tọa độ click (x, y)',0,0,3); entries=[]
        for i,(x,y) in enumerate(name1_clicks):
            tk.Label(body,text=f'#{i+1}',font=FM,fg=C['accent'],bg=C['bg']).grid(row=i+1,column=0,pady=2,padx=(0,6),sticky='e')
            vx=_ent(body,x,i+1,1,6); vy=_ent(body,y,i+1,2,6); entries.append((vx,vy))
        r=len(name1_clicks)+2; _lbl(body,'Ảnh tìm (list)',r,0); img_v=_ent(body,str(name1_image),r,1,30)
        def s():
            global name1_clicks,name1_image
            name1_clicks=[(int(vx.get()),int(vy.get())) for vx,vy in entries]; name1_image=img_v.get().strip()
        return s
    _config_win('Di chuyển + Bảo — name1', f)

def edit_name2():
    def f(body):
        vs=[]; 
        for i,img in enumerate(name2_images): _lbl(body,f'Ảnh {i+1}',i,0); vs.append(_ent(body,img,i,1))
        def s():
            global name2_images; name2_images=[v.get().strip() for v in vs if v.get().strip()]
        return s
    _config_win('Luôm bảo — name2', f)

def edit_name3():
    def f(body):
        vs=[]
        for i,img in enumerate(name3_images): _lbl(body,f'Ảnh {i+1}',i,0); vs.append(_ent(body,img,i,1))
        def s():
            global name3_images; name3_images=[v.get().strip() for v in vs if v.get().strip()]
        return s
    _config_win('Xác nhận — name3', f)

def edit_name12():
    def f(body):
        _lbl(body,'Ảnh bán tất cả',0,0); vi=_ent(body,name12_image,0,1)
        _lbl(body,'Click thêm X',1,0); vx=_ent(body,name12_extra[0],1,1,8)
        _lbl(body,'Click thêm Y',2,0); vy=_ent(body,name12_extra[1],2,1,8)
        def s():
            global name12_image,name12_extra; name12_image=vi.get().strip(); name12_extra=(int(vx.get()),int(vy.get()))
        return s
    _config_win('Bán tất cả — name12', f)


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN CONTROL WINDOW
# ═══════════════════════════════════════════════════════════════════════════════
def select_adb_devices():
    global run_hours_var, run_mins_var, rest_secs_var, current_control_window, auto_reset_btn
    devs = get_adb_devices()
    if not devs: messagebox.showerror('Lỗi', 'Không tìm thấy thiết bị ADB!'); return

    win = tk.Toplevel(); current_control_window = win
    win.title('BOT FARM PRO'); win.geometry('1280x820'); win.configure(bg=C['bg']); win.resizable(True,True)

    # Topbar
    topbar = tk.Frame(win, bg=C['panel'], height=52); topbar.pack(fill='x', side='top'); topbar.pack_propagate(False)
    tk.Label(topbar, text='⬡  BOT FARM PRO', font=('Consolas',14,'bold'), fg=C['accent'], bg=C['panel']).pack(side='left', padx=18, pady=12)
    clock_lbl = tk.Label(topbar, text='', font=FM, fg=C['muted'], bg=C['panel']); clock_lbl.pack(side='right', padx=18)
    def _tick(): clock_lbl.config(text=datetime.now().strftime('%H:%M:%S  %d/%m/%Y')); win.after(1000,_tick)
    _tick()

    # Sidebar
    sidebar = tk.Frame(win, bg=C['panel'], width=240); sidebar.pack(side='left', fill='y'); sidebar.pack_propagate(False)
    tk.Frame(win, bg=C['border'], width=1).pack(side='left', fill='y')

    _sec(sidebar, 'THỜI GIAN FARM')
    tf = tk.Frame(sidebar, bg=C['panel']); tf.pack(fill='x', padx=12, pady=4)
    run_hours_var = tk.StringVar(value=str(RUN_DURATION//3600))
    run_mins_var  = tk.StringVar(value=str((RUN_DURATION%3600)//60))
    rest_secs_var = tk.StringVar(value=str(REST_DURATION))
    for i,(lbl,var,unit) in enumerate([('Farm giờ',run_hours_var,'h'),('Farm phút',run_mins_var,'ph'),('Nghỉ',rest_secs_var,'s')]):
        tk.Label(tf,text=lbl,font=FL,fg=C['muted'],bg=C['panel']).grid(row=i,column=0,sticky='w',pady=3)
        e=tk.Entry(tf,textvariable=var,width=5); _style_entry(e); e.grid(row=i,column=1,padx=6)
        tk.Label(tf,text=unit,font=FL,fg=C['muted'],bg=C['panel']).grid(row=i,column=2,sticky='w')
    _mk_btn(sidebar,'▶  ÁP DỤNG',update_global_duration,C['accent2']).pack(fill='x',padx=12,pady=(8,4))

    _sep(sidebar); _sec(sidebar,'ĐIỀU KHIỂN HỆ THỐNG')
    auto_reset_btn = _mk_btn(sidebar,'↻  AUTO RESET',toggle_auto_reset,'#1a1a2e'); auto_reset_btn.pack(fill='x',padx=12,pady=3)
    _mk_btn(sidebar,'⟳  RESET CẤU HÌNH',reset_all_config,'#1a1a1f').pack(fill='x',padx=12,pady=3)

    _sep(sidebar); _sec(sidebar,'KẾT NỐI ADB')
    _mk_danger_btn(sidebar,'✕  NGẮT ADB',disconnect_adb_all).pack(fill='x',padx=12,pady=3)
    _mk_btn(sidebar,'⟳  KẾT NỐI LẠI',reconnect_adb_all,'#0d2a1a').pack(fill='x',padx=12,pady=3)

    _sep(sidebar)
    tk.Label(sidebar,text=f'  {len(devs)} thiết bị kết nối',font=FL,fg=C['green'],bg=C['panel']).pack(anchor='w',padx=12,pady=6)

    _sep(sidebar); _sec(sidebar,'TELEGRAM MONITOR')
    tg_lbl = tk.Label(sidebar, text='🔴 Chưa cấu hình' if TG_TOKEN=='PASTE_BOT_TOKEN_HERE' else '🟢 Đã kết nối',
                      font=('Segoe UI',8), fg=C['muted'], bg=C['panel']); tg_lbl.pack(anchor='w',padx=14,pady=(2,4))

    def open_tg_config():
        w=tk.Toplevel(); w.title('Cấu hình Telegram'); w.configure(bg=C['bg']); w.resizable(False,False)
        tk.Label(w,text='  TELEGRAM MONITOR',font=FT,fg=C['accent'],bg=C['panel']).pack(fill='x',ipady=10)
        tk.Frame(w,bg=C['border'],height=1).pack(fill='x')
        body=tk.Frame(w,bg=C['bg'],padx=20,pady=14); body.pack(fill='both')
        def row(lbl,val,r):
            tk.Label(body,text=lbl,font=FL,fg=C['muted'],bg=C['bg']).grid(row=r,column=0,sticky='w',pady=4,padx=(0,10))
            v=tk.StringVar(value=val); e=tk.Entry(body,textvariable=v,width=38); _style_entry(e); e.grid(row=r,column=1,pady=4); return v
        vt=row('Bot Token',TG_TOKEN,0); vc=row('Chat ID',TG_CHAT_ID,1); vi=row('Chụp ảnh mỗi (giây)',str(TG_CFG['screenshot_every']),2)
        tf2=tk.Frame(body,bg=C['bg']); tf2.grid(row=3,column=0,columnspan=2,pady=8,sticky='w')
        tvars={}
        for i,(k,lbl) in enumerate([('send_errors','🚨 Cảnh báo lỗi'),('send_cycle_report','📊 Báo cáo chu kỳ'),('send_screenshot','📸 Ảnh định kỳ'),('send_log_lines','📝 Mọi dòng log')]):
            v=tk.BooleanVar(value=TG_CFG.get(k,False)); tvars[k]=v
            tk.Checkbutton(tf2,text=lbl,variable=v,bg=C['bg'],fg=C['text'],selectcolor=C['panel'],activebackground=C['bg'],font=FL).grid(row=i//2,column=i%2,sticky='w',padx=8,pady=2)
        tk.Frame(w,bg=C['border'],height=1).pack(fill='x'); footer2=tk.Frame(w,bg=C['panel']); footer2.pack(fill='x')
        def save_tg():
            global TG_TOKEN,TG_CHAT_ID,tg
            TG_TOKEN=vt.get().strip(); TG_CHAT_ID=vc.get().strip()
            try: TG_CFG['screenshot_every']=int(vi.get())
            except: pass
            for k,v in tvars.items(): TG_CFG[k]=v.get()
            tg=TelegramMonitor(TG_TOKEN,TG_CHAT_ID)
            tg_lbl.config(text='🟢 Đã kết nối' if TG_TOKEN!='PASTE_BOT_TOKEN_HERE' else '🔴 Chưa cấu hình')
            tg.send(f'✅ <b>Bot Farm Pro</b> đã kết nối!\n{datetime.now():%H:%M  %d/%m/%Y}'); w.destroy()
        _mk_btn(footer2,'✓  LƯU & GỬI TEST',save_tg,C['accent2']).pack(side='right',padx=12,pady=8)
        _mk_danger_btn(footer2,'Huỷ',w.destroy).pack(side='right',pady=8)
    _mk_btn(sidebar,'⚙  CÀI TELEGRAM',open_tg_config,'#1a1a2a').pack(fill='x',padx=12,pady=3)
    tk.Label(sidebar,text='Bot Farm Pro v3.1',font=('Consolas',8),fg=C['muted'],bg=C['panel']).pack(side='bottom',pady=10)

    # Main area - device cards
    main_area=tk.Frame(win,bg=C['bg']); main_area.pack(side='left',fill='both',expand=True)
    ch=tk.Frame(main_area,bg=C['bg']); ch.pack(fill='x',padx=18,pady=(14,6))
    tk.Label(ch,text='THIẾT BỊ',font=('Consolas',10,'bold'),fg=C['muted'],bg=C['bg']).pack(side='left')
    tk.Label(ch,text=f'{len(devs)} online',font=FL,fg=C['green'],bg=C['bg']).pack(side='left',padx=12)

    canvas=tk.Canvas(main_area,bg=C['bg'],highlightthickness=0)
    sb=tk.Scrollbar(main_area,orient='vertical',command=canvas.yview,bg=C['panel'],troughcolor=C['bg'],relief='flat')
    scroll_frame=tk.Frame(canvas,bg=C['bg'])
    scroll_frame.bind('<Configure>',lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
    canvas.create_window((0,0),window=scroll_frame,anchor='nw'); canvas.configure(yscrollcommand=sb.set)
    canvas.bind_all('<MouseWheel>',lambda e: canvas.yview_scroll(int(-1*(e.delta/120)),'units'))
    canvas.pack(side='left',fill='both',expand=True,padx=(18,0),pady=6); sb.pack(side='right',fill='y',pady=6)

    for dev in devs:
        card=tk.Frame(scroll_frame,bg=C['panel'],highlightthickness=1,highlightbackground=C['border'])
        card.pack(fill='x',padx=4,pady=6)
        top=tk.Frame(card,bg=C['panel']); top.pack(fill='x',padx=14,pady=(10,6))

        dot=tk.Label(top,text='●',font=('Consolas',11),fg=C['muted'],bg=C['panel']); dot.pack(side='left')
        tk.Label(top,text=f'  {dev}',font=FB,fg=C['text'],bg=C['panel']).pack(side='left')
        status_lbl=tk.Label(top,text='DỪNG',font=('Consolas',8,'bold'),fg=C['muted'],bg='#1a1a22',padx=8,pady=2); status_lbl.pack(side='left',padx=10)
        timer_lbl=tk.Label(top,text='--:--:--',font=('Consolas',12,'bold'),fg=C['muted'],bg=C['panel'],width=16); timer_lbl.pack(side='left',padx=10)

        btn_group=tk.Frame(top,bg=C['panel']); btn_group.pack(side='right')

        def _mb(parent, text, cmd, bg, fg):
            b=tk.Button(parent,text=text,command=cmd,bg=bg,fg=fg,activebackground=fg,activeforeground=C['bg'],
                        relief='flat',bd=0,font=FBN,cursor='hand2',padx=8,pady=3)
            b.bind('<Enter>',lambda e,_b=b,_fg=fg: _b.config(bg=_fg,fg=C['bg']))
            b.bind('<Leave>',lambda e,_b=b,_bg=bg,_fg=fg: _b.config(bg=_bg,fg=_fg))
            return b

        _mb(btn_group,'◼ TẮT .PY',lambda d=dev: stop_python_file_on_device(d),'#2a1212',C['red']).pack(side='right',padx=(4,0))
        _mb(btn_group,'▶ BẬT .PY',lambda d=dev: run_python_file_on_device(d),'#12122a',C['accent2']).pack(side='right',padx=4)

        toggle_btn=tk.Button(btn_group,text='▶  BẬT BOT',command=lambda d=dev: toggle_device(d),
                             bg='#0d2a14',fg=C['green'],activebackground=C['green'],activeforeground=C['bg'],
                             relief='flat',bd=0,font=('Consolas',9,'bold'),cursor='hand2',padx=12,pady=3)
        toggle_btn.bind('<Enter>',lambda e,b=toggle_btn: b.config(bg=C['green'],fg=C['bg']))
        toggle_btn.bind('<Leave>',lambda e,b=toggle_btn: b.config(bg='#0d2a14',fg=C['green']))
        toggle_btn.pack(side='right',padx=(8,0))

        tk.Frame(card,bg=C['border'],height=1).pack(fill='x',padx=14)
        lw=tk.Frame(card,bg=C['log_bg']); lw.pack(fill='x',padx=14,pady=(0,12))
        txt=tk.Text(lw,height=7,bg=C['log_bg'],fg=C['log_fg'],font=FM,relief='flat',bd=0,
                    selectbackground=C['accent2'],insertbackground=C['accent'],padx=8,pady=6)
        txt.pack(side='left',fill='both',expand=True)
        sbt=tk.Scrollbar(lw,command=txt.yview,bg=C['panel'],troughcolor=C['log_bg'],relief='flat',width=8); sbt.pack(side='right',fill='y')
        txt.config(yscrollcommand=sbt.set,state='disabled')

        device_frames[dev]=card; device_log_texts[dev]=txt
        card.children.update({'toggle_btn':toggle_btn,'timer_lbl':timer_lbl,'status_lbl':status_lbl,'dot':dot})
        bot_running[dev]=False
        log_device(dev,'Sẵn sàng — nhấn BẬT BOT để bắt đầu')


# ═══════════════════════════════════════════════════════════════════════════════
# LAUNCHER
# ═══════════════════════════════════════════════════════════════════════════════
if __name__ == '__main__':
    root = tk.Tk(); root.title('BOT FARM PRO'); root.geometry('320x430')
    root.configure(bg=C['bg']); root.resizable(False,False)

    hf=tk.Frame(root,bg=C['panel']); hf.pack(fill='x')
    tk.Label(hf,text='⬡',font=('Consolas',28),fg=C['accent'],bg=C['panel']).pack(pady=(18,0))
    tk.Label(hf,text='BOT FARM PRO',font=('Consolas',13,'bold'),fg=C['text'],bg=C['panel']).pack()
    tk.Label(hf,text='ADB Automation Tool',font=('Segoe UI',8),fg=C['muted'],bg=C['panel']).pack(pady=(2,14))
    tk.Frame(root,bg=C['border'],height=1).pack(fill='x')

    body=tk.Frame(root,bg=C['bg']); body.pack(fill='both',expand=True,padx=24,pady=16)
    tk.Label(body,text='  CẤU HÌNH NHẬN DIỆN',font=('Segoe UI',8,'bold'),fg=C['muted'],bg=C['bg'],anchor='w').pack(fill='x',pady=(0,8))

    for lbl,cmd in [('  Kho đầy          →  name11',edit_name11),('  Di chuyển + Bảo  →  name1',edit_name1),
                    ('  Luôm bảo         →  name2',edit_name2),('  Xác nhận         →  name3',edit_name3),
                    ('  Bán tất cả       →  name12',edit_name12)]:
        b=tk.Button(body,text=lbl,command=cmd,bg=C['panel'],fg=C['text'],activebackground=C['border'],
                    activeforeground=C['accent'],relief='flat',bd=0,font=('Consolas',9),cursor='hand2',
                    anchor='w',padx=10,pady=6,highlightthickness=1,highlightbackground=C['border'])
        b.pack(fill='x',pady=3)
        b.bind('<Enter>',lambda e,_b=b: _b.config(bg=C['border'],fg=C['accent']))
        b.bind('<Leave>',lambda e,_b=b: _b.config(bg=C['panel'],fg=C['text']))

    tk.Frame(root,bg=C['border'],height=1).pack(fill='x',padx=24)
    footer=tk.Frame(root,bg=C['bg']); footer.pack(fill='x',padx=24,pady=14)
    scan=tk.Button(footer,text='▶  QUÉT VÀ KẾT NỐI THIẾT BỊ',command=select_adb_devices,
                   bg=C['accent2'],fg='white',activebackground=C['accent'],activeforeground=C['bg'],
                   relief='flat',bd=0,font=('Consolas',10,'bold'),cursor='hand2',pady=8)
    scan.pack(fill='x')
    scan.bind('<Enter>',lambda e: scan.config(bg=C['accent'])); scan.bind('<Leave>',lambda e: scan.config(bg=C['accent2']))
    tk.Label(root,text='v3.1  •  cv2 multi-scale',font=('Consolas',7),fg=C['muted'],bg=C['bg']).pack(side='bottom',pady=6)

    threading.Thread(target=select_adb_devices, daemon=True).start()
    root.mainloop()