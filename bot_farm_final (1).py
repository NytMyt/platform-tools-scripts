from time import sleep
import threading
import os, time, sys
import random
import subprocess
import numpy as np
import cv2
import json
import urllib.request

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
from datetime import datetime, timedelta

# ==============================================
# TELEGRAM MONITOR
# 1. Nhan /newbot cho @BotFather -> BOT_TOKEN
# 2. Nhan gi do cho bot, vao URL -> CHAT_ID:
#    https://api.telegram.org/bot<TOKEN>/getUpdates
# ==============================================
TG_TOKEN   = 'PASTE_BOT_TOKEN_HERE'
TG_CHAT_ID = 'PASTE_CHAT_ID_HERE'

TG_CFG = {
    'enabled'          : True,
    'send_errors'      : True,
    'send_cycle_report': True,
    'send_screenshot'  : True,
    'screenshot_every' : 600,
    'send_log_lines'   : False,
    'log_filter'       : ['OK','LOI','CANH BAO','TAT','BAT','XONG'],
}


class TelegramMonitor:
    def __init__(self, token, chat_id):
        self.token   = token
        self.chat_id = str(chat_id)
        self.base    = 'https://api.telegram.org/bot' + token
        self._q, self._lock = [], threading.Lock()
        threading.Thread(target=self._loop, daemon=True).start()

    def send(self, text):
        if not self._ok(): return
        with self._lock: self._q.append((0, str(text)[:4096]))

    def send_photo(self, img_bytes, caption=''):
        if not self._ok(): return
        with self._lock: self._q.append((1, img_bytes, str(caption)[:1024]))

    def send_device_screenshot(self, adb_obj, caption=''):
        try:
            raw = adb_obj.screen_capture_bytes()
            if raw is None: return
            _, buf = cv2.imencode('.jpg', raw, [cv2.IMWRITE_JPEG_QUALITY, 72])
            self.send_photo(buf.tobytes(), caption)
        except Exception as err: print('[TG-SCR]', err)

    def _ok(self):
        return (TG_CFG.get('enabled', False)
                and self.token   not in ('8275046936:AAHDpPTbFbALl0tPVG4x0kOw8D8-1toOvJQ', '')
                and self.chat_id not in ('nyttytmytbot', '')
                and len(self.token) > 20)

    def _loop(self):
        while True:
            item = None
            with self._lock:
                if self._q: item = self._q.pop(0)
            if item:
                try:
                    if item[0] == 0: self._post_text(item[1])
                    else: self._post_photo(item[1], item[2])
                except Exception as err: print('[TG]', err)
                time.sleep(0.5)
            else: time.sleep(0.3)

    def _post_text(self, text):
        data = json.dumps({'chat_id': self.chat_id, 'text': text, 'parse_mode': 'HTML'}).encode('utf-8')
        req  = urllib.request.Request(self.base + '/sendMessage', data=data,
                                      headers={'Content-Type': 'application/json'}, method='POST')
        urllib.request.urlopen(req, timeout=10)

    def _post_photo(self, img_bytes, caption):
        bd = 'BotBound888'
        def f(n, v): return ('--'+bd+'\r\nContent-Disposition: form-data; name="'+n+'"\r\n\r\n'+v+'\r\n').encode('utf-8')
        ih = ('--'+bd+'\r\nContent-Disposition: form-data; name="photo"; filename="s.jpg"\r\nContent-Type: image/jpeg\r\n\r\n').encode()
        body = f('chat_id', self.chat_id) + f('caption', caption) + ih + img_bytes + ('\r\n--'+bd+'--\r\n').encode()
        req  = urllib.request.Request(self.base + '/sendPhoto', data=body,
                                      headers={'Content-Type': 'multipart/form-data; boundary='+bd}, method='POST')
        urllib.request.urlopen(req, timeout=20)


tg = TelegramMonitor(TG_TOKEN, TG_CHAT_ID)


def tg_notify(device, message, force=False):
    if not TG_CFG.get('send_log_lines') and not force:
        mu = str(message).upper()
        if not any(f.upper() in mu for f in TG_CFG.get('log_filter', [])): return
    tg.send('[' + str(device) + ']  ' + datetime.now().strftime('%H:%M:%S') + '\n' + str(message))


def tg_alert(device, message):
    if not TG_CFG.get('send_errors'): return
    tg.send('CANH BAO\nThiet bi: ' + str(device) + '  ' + datetime.now().strftime('%H:%M %d/%m') + '\n' + str(message))


def tg_cycle_report(device, duration_s, status='done'):
    if not TG_CFG.get('send_cycle_report'): return
    h = duration_s // 3600; m = (duration_s % 3600) // 60
    tg.send(('XONG' if status == 'done' else 'DUNG') + ' Chu ky hoan thanh\n'
            + 'Thiet bi: ' + str(device) + '\n'
            + 'Thoi gian: ' + str(h) + 'h' + str(m).zfill(2) + 'm\n'
            + datetime.now().strftime('%H:%M  %d/%m/%Y'))


def tg_status_msg(device, on):
    tg.send(('BAT BOT' if on else 'TAT BOT') + '\nThiet bi: ' + str(device) + '\n' + datetime.now().strftime('%H:%M  %d/%m/%Y'))


def start_screenshot_loop(device, adb_obj):
    if not TG_CFG.get('send_screenshot'): return
    ivl = int(TG_CFG.get('screenshot_every', 600))
    def _loop():
        time.sleep(30)
        while bot_running.get(device, False):
            try: tg.send_device_screenshot(adb_obj, str(device) + '  ' + datetime.now().strftime('%H:%M  %d/%m'))
            except Exception as err: print('[TG-SCR]', err)
            for _ in range(ivl):
                if not bot_running.get(device, False): return
                time.sleep(1)
    threading.Thread(target=_loop, daemon=True).start()


# ADB CLASS
# =============================================
class ADB:
    # Cache ảnh template để không đọc lại từ đĩa mỗi lần
    _template_cache = {}

    def __init__(self, handle):
        self.handle = handle

    def _run(self, cmd):
        """Dùng subprocess thay os.system → không mở cửa sổ CMD, nhanh hơn"""
        subprocess.run(cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def scroll(self, x1, y1, x2, y2):
        self._run(f"adb -s {self.handle} shell input swipe {x1} {y1} {x2} {y2}")

    def xoadulieu(self, package):
        self._run(f"adb -s {self.handle} shell pm clear {package}")

    def tatapp(self, package):
        self._run(f"adb -s {self.handle} shell am force-stop {package}")

    def write(self, value):
        self._run(f"adb -s {self.handle} shell input text {value}")

    def key(self, x):
        self._run(f"adb -s {self.handle} shell input keyevent {x}")

    def click(self, x, y):
        self._run(f"adb -s {self.handle} shell input tap {x} {y}")

    def screen_capture_bytes(self):
        """Chụp màn hình thẳng vào RAM, không ghi ra file → giảm lag I/O"""
        result = subprocess.run(
            f"adb -s {self.handle} exec-out screencap -p",
            shell=True, capture_output=True
        )
        if not result.stdout:
            return None
        buf = np.frombuffer(result.stdout, dtype=np.uint8)
        img = cv2.imdecode(buf, cv2.IMREAD_COLOR)
        return img

    def screen_capture(self, name):
        """Giữ lại để tương thích, nhưng dùng bytes nội bộ"""
        img = self.screen_capture_bytes()
        if img is not None:
            cv2.imwrite(f"{name}.png", img)

    # ── Cache ảnh đã xử lý sẵn (grayscale + các tỉ lệ thu phóng) ──
    _template_cache = {}          # {path: {'gray': img, 'color': img, 'scales': [...]}}
    _screen_cache   = {}          # {handle: (timestamp, img)} — tái dùng screen < 0.15s
    SCREEN_TTL      = 0.15        # giây — tái dùng screen nếu chụp cách đây < 150ms
    SCALES          = [1.0, 0.95, 0.90, 0.85, 1.05, 1.10]  # multi-scale tìm nút bị zoom

    def _load_template(self, img_path):
        """
        Load & tiền xử lý template 1 lần duy nhất:
        - Lưu bản grayscale (dùng chính)
        - Lưu bản màu gốc (fallback)
        - Tạo sẵn các bản thu/phóng để multi-scale matching
        """
        if img_path in ADB._template_cache:
            return ADB._template_cache[img_path]

        color = cv2.imread(img_path)
        if color is None:
            ADB._template_cache[img_path] = None
            return None

        gray = cv2.cvtColor(color, cv2.COLOR_BGR2GRAY)

        # Tạo sẵn các tỉ lệ thu phóng
        scaled = []
        for s in ADB.SCALES:
            if s == 1.0:
                scaled.append((s, gray))
                continue
            h, w = gray.shape
            nh, nw = max(1, int(h * s)), max(1, int(w * s))
            rs = cv2.resize(gray, (nw, nh), interpolation=cv2.INTER_AREA)
            scaled.append((s, rs))

        data = {'gray': gray, 'color': color, 'scales': scaled}
        ADB._template_cache[img_path] = data
        return data

    def _get_screen(self):
        """
        Trả về màn hình hiện tại (grayscale + màu).
        Tái dùng nếu chụp cách đây < SCREEN_TTL giây → tránh chụp nhiều lần
        liên tiếp khi gọi find() cho nhiều ảnh trong cùng 1 bước.
        """
        now = time.time()
        cached = ADB._screen_cache.get(self.handle)
        if cached and (now - cached[0]) < ADB.SCREEN_TTL:
            return cached[1], cached[2]

        raw = self.screen_capture_bytes()
        if raw is None:
            return None, None

        gray = cv2.cvtColor(raw, cv2.COLOR_BGR2GRAY)
        ADB._screen_cache[self.handle] = (now, raw, gray)
        return raw, gray

    def invalidate_screen_cache(self):
        """Gọi sau mỗi click/swipe để buộc chụp màn hình mới"""
        ADB._screen_cache.pop(self.handle, None)

    def find(self, img='', template_pic_name=False, threshold=0.75,
             multi_scale=True, nms_dist=10):
        """
        Nhận diện hình ảnh nâng cao:

        1. Grayscale matching  — nhanh, ít bị ảnh hưởng bởi màu sắc
        2. Multi-scale         — xử lý khi UI bị zoom khác template
        3. NMS (non-max suppression) — loại bỏ kết quả trùng lặp gần nhau
        4. Trả về tâm nút (center) thay vì góc trên-trái → click chính xác hơn
        5. Cache màn hình      — nhiều find() cùng 1 thời điểm chỉ chụp 1 lần

        Trả về: [(cx, cy), ...] — tọa độ TÂM của mỗi kết quả tìm được
        """
        tmpl_data = self._load_template(img)
        if tmpl_data is None:
            return []

        _, screen_gray = self._get_screen()
        if screen_gray is None:
            return []

        sh, sw = screen_gray.shape
        best_val   = -1.0
        best_loc   = None   # (x, y) góc trên-trái
        best_tw    = 0
        best_th    = 0

        scales_to_try = tmpl_data['scales'] if multi_scale else [(1.0, tmpl_data['gray'])]

        for scale, tmpl_gray in scales_to_try:
            th, tw = tmpl_gray.shape
            # Bỏ qua nếu template lớn hơn màn hình
            if th > sh or tw > sw:
                continue

            res = cv2.matchTemplate(screen_gray, tmpl_gray, cv2.TM_CCOEFF_NORMED)
            min_val, max_val, _, max_loc = cv2.minMaxLoc(res)

            if max_val > best_val:
                best_val  = max_val
                best_loc  = max_loc
                best_tw   = tw
                best_th   = th

        # Không tìm thấy với ngưỡng yêu cầu
        if best_val < threshold or best_loc is None:
            return []

        # Tìm TẤT CẢ vị trí vượt ngưỡng (dùng scale tốt nhất = 1.0 cho đa kết quả)
        tmpl_gray = tmpl_data['gray']
        th0, tw0  = tmpl_gray.shape
        if th0 <= sh and tw0 <= sw:
            res_full = cv2.matchTemplate(screen_gray, tmpl_gray, cv2.TM_CCOEFF_NORMED)
            ys, xs   = np.where(res_full >= threshold)
            raw_pts  = list(zip(xs.tolist(), ys.tolist()))
        else:
            raw_pts = [best_loc]
            tw0, th0 = best_tw, best_th

        if not raw_pts:
            return []

        # NMS đơn giản: loại điểm quá gần nhau, giữ điểm có score cao nhất
        # Sắp xếp theo score giảm dần
        scored = sorted(raw_pts,
                        key=lambda p: res_full[p[1], p[0]] if 'res_full' in dir() else 1.0,
                        reverse=True)
        kept = []
        for pt in scored:
            too_close = False
            for kpt in kept:
                if abs(pt[0]-kpt[0]) < nms_dist and abs(pt[1]-kpt[1]) < nms_dist:
                    too_close = True
                    break
            if not too_close:
                kept.append(pt)

        # Chuyển từ góc trên-trái → TÂM nút
        centers = [(x + tw0 // 2, y + th0 // 2) for x, y in kept]
        return centers

    def find_best(self, img='', threshold=0.75):
        """
        Trả về (cx, cy, score) của kết quả khớp tốt nhất — dùng khi chỉ cần 1 điểm.
        Score nằm trong [0, 1], càng cao càng chính xác.
        """
        tmpl_data = self._load_template(img)
        if tmpl_data is None:
            return None

        _, screen_gray = self._get_screen()
        if screen_gray is None:
            return None

        sh, sw = screen_gray.shape
        best_val, best_loc, best_tw, best_th = -1.0, None, 0, 0

        for scale, tmpl_gray in tmpl_data['scales']:
            th, tw = tmpl_gray.shape
            if th > sh or tw > sw:
                continue
            res = cv2.matchTemplate(screen_gray, tmpl_gray, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, max_loc = cv2.minMaxLoc(res)
            if max_val > best_val:
                best_val, best_loc, best_tw, best_th = max_val, max_loc, tw, th

        if best_val < threshold or best_loc is None:
            return None

        cx = best_loc[0] + best_tw // 2
        cy = best_loc[1] + best_th // 2
        return (cx, cy, best_val)

    def find_any(self, img_list, threshold=0.75):
        """
        Tìm ảnh đầu tiên trong danh sách xuất hiện trên màn hình.
        Chỉ chụp màn hình 1 lần cho toàn bộ danh sách (dùng screen cache).
        Trả về (img_path, [(cx,cy),...]) hoặc (None, [])
        """
        for img_path in img_list:
            result = self.find(img_path, threshold=threshold)
            if result:
                return img_path, result
        return None, []

    def click(self, x, y):
        self._run(f"adb -s {self.handle} shell input tap {x} {y}")
        self.invalidate_screen_cache()   # màn hình đã thay đổi sau click

    def click_center(self, img, threshold=0.75, delay=0.3):
        """
        Tìm ảnh rồi click vào tâm — shortcut tiện dùng trong bot logic.
        Trả về True nếu click được, False nếu không tìm thấy.
        """
        best = self.find_best(img, threshold=threshold)
        if best:
            cx, cy, score = best
            self._run(f"adb -s {self.handle} shell input tap {cx} {cy}")
            self.invalidate_screen_cache()
            if delay > 0:
                sleep(delay)
            return True
        return False

    @staticmethod
    def clear_template_cache():
        """Gọi khi muốn reload ảnh mới (sau khi thay file ảnh)"""
        ADB._template_cache.clear()
        ADB._screen_cache.clear()


# =============================================

# BIEN TOAN CUC
# BIẾN TOÀN CỤC
# =============================================
RUN_DURATION  = 2 * 3600
REST_DURATION = 30

bot_running      = {}
in_rest_mode     = {}
cycle_end_time   = {}
device_frames    = {}
device_log_texts = {}
device_python_file   = {}
device_python_thread = {}

run_hours_var = run_mins_var = rest_secs_var = None
current_control_window = None
auto_reset_btn = None
auto_reset_enabled = False
auto_reset_thread  = None

# =============================================
# CẤU HÌNH ẢNH
# =============================================
name11_images = ['khoday.png', 'khoday1.png']
name1_clicks  = [
    (29,854),(263,183),(357,85),(300,123),(276,334),(270,470),
    (235,118),(276,334),(270,470),(276,334),(270,470),(29,854)
]
name1_image   = ['baotien.png','baotien1.png']
name2_images  = ['luombaotien.png','luombaotien1.png','luombaotien2.png','luombaotien3.png']
name3_images  = ['xacnhanbaotien.png','nhattieptheo.png']
name12_image  = 'bantatca.png'
name12_extra  = (26, 300)


# =============================================
# LOG
# =============================================

# LOG
def log_device(device, message):
    ts   = datetime.now().strftime('%H:%M:%S')
    text = '[' + ts + '] ' + str(message) + '\n'
    print('[' + str(device) + ']', message)
    if device in device_log_texts:
        txt = device_log_texts[device]
        txt.configure(state='normal')
        txt.insert('end', text)
        n = int(txt.index('end-1c').split('.')[0])
        if n > 500: txt.delete('1.0', str(n - 400) + '.0')
        txt.see('end')
        txt.configure(state='disabled')
    tg_notify(device, str(message))


# CAC HAM HO TRO
# CHẠY FILE .PY TRÊN THIẾT BỊ
# =============================================
def run_python_file_on_device(device):
    if device in device_python_thread and isinstance(device_python_thread[device], threading.Thread) \
            and device_python_thread[device].is_alive():
        log_device(device, "Đã có file .py đang chạy!")
        return

    file_path = filedialog.askopenfilename(
        title=f"Chọn file .py cho {device}",
        filetypes=[("Python files", "*.py"), ("All files", "*.*")]
    )
    if not file_path:
        return

    device_python_file[device] = file_path
    file_name = os.path.basename(file_path)

    def runner():
        log_device(device, f"Đang chạy: {file_name}")
        subprocess.run(f'adb -s {device} push "{file_path}" /sdcard/{file_name}', shell=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1)
        process = subprocess.Popen(
            f'adb -s {device} shell "python /sdcard/{file_name}"',
            shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        process.wait()
        device_python_thread.pop(device, None)
        log_device(device, f"Đã dừng: {file_name}")

    thread = threading.Thread(target=runner, daemon=True)
    thread.start()
    device_python_thread[device] = thread
    log_device(device, f"Bắt đầu chạy file: {file_name}")


def stop_python_file_on_device(device):
    if device not in device_python_thread:
        log_device(device, "Không có file .py nào đang chạy")
        return
    subprocess.run(f'adb -s {device} shell "pkill python || pkill python3"',
                   shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    log_device(device, "ĐÃ TẮT file .py trên thiết bị")
    device_python_thread.pop(device, None)
    device_python_file.pop(device, None)


# =============================================
# ADB TOÀN CỤC
# =============================================
def disconnect_adb_all():
    if messagebox.askyesno("Ngắt ADB", "Ngắt toàn bộ kết nối ADB?"):
        subprocess.run("adb kill-server", shell=True)
        messagebox.showinfo("Thành công", "ADB đã ngắt!")
        global current_control_window
        if current_control_window and current_control_window.winfo_exists():
            current_control_window.destroy()
        for d in dict(bot_running): bot_running[d] = False
        device_frames.clear(); bot_running.clear(); in_rest_mode.clear()
        cycle_end_time.clear(); device_log_texts.clear()
        device_python_file.clear(); device_python_thread.clear()
        current_control_window = None

def reconnect_adb_all():
    if messagebox.askyesno("Khởi động lại ADB", "Bật lại ADB và quét thiết bị?"):
        subprocess.run("adb start-server", shell=True)
        messagebox.showinfo("Đang khởi động...", "Đang khởi động ADB... chờ 9s")
        time.sleep(9)
        if current_control_window and current_control_window.winfo_exists():
            current_control_window.destroy()
        select_adb_devices()

def get_adb_devices():
    try:
        result = subprocess.check_output("adb devices", shell=True).decode()
        lines = [l.split('\t')[0].strip() for l in result.strip().split('\n')[1:] if '\tdevice' in l]
        return [d for d in lines if d]
    except:
        return []

def update_global_duration():
    global RUN_DURATION, REST_DURATION
    try:
        hrs  = int(run_hours_var.get())
        mins = int(run_mins_var.get())
        secs = int(rest_secs_var.get())
        if hrs < 0 or mins < 0 or secs < 0 or mins > 59 or secs > 3600:
            raise ValueError
        RUN_DURATION  = hrs * 3600 + mins * 60
        REST_DURATION = secs
        messagebox.showinfo("OK", f"Đã cập nhật!\nFarm: {hrs}h{mins:02d}m\nNghỉ: {secs}s")
    except:
        messagebox.showerror("Lỗi", "Nhập số hợp lệ!")

def reset_all_config():
    if messagebox.askyesno("Reset", "Reset toàn bộ cấu hình về mặc định?"):
        global name11_images, name1_clicks, name1_image, name2_images, name3_images, name12_image, name12_extra
        name11_images = ['khoday.png', 'khoday1.png']
        name1_clicks  = [(29,854),(263,183),(357,85),(300,123),(276,334),(270,470),
                         (235,118),(276,334),(270,470),(276,334),(270,470),(29,854)]
        name1_image   = ['baotien.png','baotien1.png','baotien2.png','baotien4.png']
        name2_images  = ['luombaotien.png','luombaotien1.png','luombaotien2.png',
                         'luombaotien3.png','luombaotien4.png']
        name3_images  = ['xacnhanbaotien.png','nhattieptheo.png']
        name12_image  = 'bantatca.png'
        name12_extra  = (26, 300)
        ADB.clear_template_cache()   # Xóa cache ảnh cũ
        messagebox.showinfo("OK", "Reset thành công!")

def toggle_auto_reset():
    global auto_reset_enabled, auto_reset_thread, auto_reset_btn
    if auto_reset_enabled:
        auto_reset_enabled = False
        auto_reset_btn.config(text="BẬT TỰ ĐỘNG RESET", bg="#9b59b6", fg="white")
    else:
        hrs = simpledialog.askinteger("Auto Reset", "Cứ bao nhiêu giờ reset 1 lần?", minvalue=1, maxvalue=24)
        if not hrs:
            return
        auto_reset_enabled = True
        auto_reset_btn.config(text=f"AUTO RESET ({hrs}h)", bg="#8e44ad", fg="yellow")
        def loop():
            while auto_reset_enabled:
                time.sleep(hrs * 3600)
                if not auto_reset_enabled:
                    break
                reset_all_config()
                for d in list(device_frames):
                    log_device(d, "TỰ ĐỘNG RESET CẤU HÌNH")
        auto_reset_thread = threading.Thread(target=loop, daemon=True)
        auto_reset_thread.start()


# =============================================
# BOT LOGIC - DÙNG VÒNG LẶP THAY ĐỆ QUY
# =============================================
# Trạng thái máy trạng thái (state machine) để tránh đệ quy sâu gây stack overflow
STATE_CHECK_KHO  = 'check_kho'
STATE_BAN_TAT_CA = 'ban_tat_ca'
STATE_THOAT_BAN  = 'thoat_ban'
STATE_NHAN_BAO   = 'nhan_bao'
STATE_LUOM_BAO   = 'luom_bao'
STATE_XAC_NHAN   = 'xac_nhan'
STATE_DONE       = 'done'


# STATE MACHINE
def run_bot_state_machine(d):
    """
    State machine dùng API nhận diện mới:
    - find_any()     → tìm 1 trong nhiều ảnh, chụp màn hình 1 lần
    - find_best()    → lấy điểm khớp tốt nhất + score
    - click_center() → click đúng tâm nút, tự invalidate cache
    - Screen cache   → nhiều find trong cùng 1 bước = 1 lần chụp duy nhất
    """
    dev   = d.handle
    state = STATE_CHECK_KHO
    # Đếm số lần retry liên tiếp trên cùng 1 state để tránh vòng lặp vô tận
    retry_count = 0
    MAX_RETRY   = 8

    while bot_running.get(dev, False):
        try:
            # ── Bảo vệ retry ──────────────────────────────────────────
            retry_count += 1
            if retry_count > MAX_RETRY:
                log_device(dev, f'⚠ Quá {MAX_RETRY} lần thử state={state}, reset về CHECK_KHO')
                state = STATE_CHECK_KHO
                retry_count = 0
                sleep(2)
                continue

            # ══════════════ CHECK KHO ══════════════
            if state == STATE_CHECK_KHO:
                log_device(dev, '🔍 Kiểm tra kho...')
                # find_any chụp 1 lần, thử lần lượt từng ảnh → nhanh hơn 3x
                img_found, hits = d.find_any(
                    ['khoday.png', 'khoday1.png', 'chiendau.png'], threshold=0.78
                )
                if img_found:
                    cx, cy = hits[0]
                    d.click(cx, cy)
                    log_device(dev, f'✅ Kho đầy [{img_found}] → Bán tất cả')
                    sleep(random.uniform(0.8, 1.5))
                    state = STATE_BAN_TAT_CA
                    retry_count = 0
                else:
                    log_device(dev, '📦 Kho chưa đầy → Nhận bảo')
                    state = STATE_NHAN_BAO
                    retry_count = 0

            # ══════════════ BÁN TẤT CẢ ══════════════
            elif state == STATE_BAN_TAT_CA:
                log_device(dev, '🔍 Tìm nút "Bán tất cả"...')
                best = d.find_best('bantatca.png', threshold=0.76)
                if best:
                    cx, cy, score = best
                    log_device(dev, f'✅ Bán tất cả (score={score:.2f}) tại ({cx},{cy})')
                    d.click(cx, cy); sleep(1.0)
                    d.click(cx, cy); sleep(5.0)   # chờ animation bán xong
                    d.click(29, 303); sleep(0.3)
                    d.click(29, 303)
                    sleep(random.uniform(0.8, 1.5))
                    state = STATE_THOAT_BAN
                    retry_count = 0
                else:
                    log_device(dev, '❌ Không thấy "Bán tất cả", thử lại...')
                    sleep(1)

            # ══════════════ THOÁT BÁN ══════════════
            elif state == STATE_THOAT_BAN:
                log_device(dev, '🔍 Chờ thoát màn bán...')
                best = d.find_best('thoatbantatca.png', threshold=0.76)
                if best:
                    cx, cy, score = best
                    log_device(dev, f'✅ Thoát màn bán (score={score:.2f})')
                    sleep(random.uniform(0.8, 1.5))
                    state = STATE_CHECK_KHO
                    retry_count = 0
                else:
                    # Có thể màn đã tự thoát → thử check kho luôn
                    log_device(dev, '⚠ Không thấy nút thoát, kiểm tra lại kho...')
                    sleep(1)
                    state = STATE_CHECK_KHO

            # ══════════════ NHẬN BẢO ══════════════
            elif state == STATE_NHAN_BAO:
                log_device(dev, '🚶 Di chuyển đến chỗ nhận bảo...')
                for x, y in name1_clicks:
                    if not bot_running.get(dev, False):
                        return
                    d.click(x, y)
                    sleep(0.35)

                # Chụp 1 lần, kiểm tra tất cả ảnh bảo tiền
                img_found, hits = d.find_any(name1_image, threshold=0.76)
                if img_found:
                    cx, cy = hits[0]
                    d.click(cx, cy)
                    log_device(dev, f'✅ Nhận bảo [{img_found}] tại ({cx},{cy})')
                    sleep(random.uniform(0.8, 1.5))
                    state = STATE_LUOM_BAO
                    retry_count = 0
                else:
                    log_device(dev, '❌ Không thấy bảo tiền, thử lại...')
                    sleep(1)

            # ══════════════ LUÔM BẢO ══════════════
            elif state == STATE_LUOM_BAO:
                log_device(dev, '🔍 Tìm nút "Luôm bảo tiền"...')
                img_found, hits = d.find_any(name2_images, threshold=0.76)
                if img_found:
                    cx, cy = hits[0]
                    d.click(cx, cy)
                    log_device(dev, f'✅ Luôm bảo [{img_found}] tại ({cx},{cy})')
                    sleep(random.uniform(0.8, 1.5))
                    state = STATE_XAC_NHAN
                    retry_count = 0
                else:
                    log_device(dev, '❌ Không thấy nút luôm bảo → về kiểm tra kho')
                    sleep(1)
                    state = STATE_CHECK_KHO
                    retry_count = 0

            # ══════════════ XÁC NHẬN ══════════════
            elif state == STATE_XAC_NHAN:
                log_device(dev, '🔍 Chờ xác nhận...')
                # Chụp 1 lần cho cả 2 ảnh nhờ screen cache
                best2 = d.find_best('nhattieptheo.png',   threshold=0.76)
                best1 = d.find_best('xacnhanbaotien.png', threshold=0.76)

                if best2:
                    cx, cy, score = best2
                    d.click(cx, cy); sleep(0.3)
                    d.click(cx, cy)
                    log_device(dev, f'✅ Nhất tiếp theo (score={score:.2f})')
                    sleep(random.uniform(0.8, 1.5))
                    state = STATE_LUOM_BAO
                    retry_count = 0
                elif best1:
                    cx, cy, score = best1
                    d.click(cx, cy); sleep(0.3)
                    d.click(cx, cy)
                    log_device(dev, f'✅ Xác nhận bảo tiền (score={score:.2f}) → Về kho')
                    sleep(random.uniform(0.8, 1.5))
                    state = STATE_CHECK_KHO
                    retry_count = 0
                else:
                    log_device(dev, '⏳ Chưa thấy nút xác nhận, đợi thêm...')
                    sleep(1.2)   # UI chưa load xong → đợi lâu hơn chút

        except Exception as e:
            err = f'⚠ Lỗi state={state}: {e}'
            log_device(dev, err)
            tg_alert(dev, err)
            sleep(2)
            state = STATE_CHECK_KHO
            retry_count = 0


# =============================================
# BOT CYCLE
# =============================================

# BOT CYCLE
def run_bot_cycle(device):
    d_adb = ADB(device)
    start_screenshot_loop(device, d_adb)
    tg_status_msg(device, True)
    while bot_running.get(device, False):
        t0  = time.time()
        hrs = RUN_DURATION // 3600
        mns = (RUN_DURATION % 3600) // 60
        log_device(device, 'Bat dau farm ' + str(hrs) + 'h' + str(mns).zfill(2) + 'm')
        cycle_end_time[device] = datetime.now() + timedelta(seconds=RUN_DURATION)
        in_rest_mode[device]   = False
        farm_until = time.time() + RUN_DURATION
        while bot_running.get(device, False) and time.time() < farm_until:
            try: run_bot_state_machine(d_adb)
            except Exception as e:
                em = 'Loi vong farm: ' + str(e)
                log_device(device, em); tg_alert(device, em); sleep(2)
            break
        tg_cycle_report(device, int(time.time() - t0),
                        'done' if bot_running.get(device, False) else 'stopped')
        if not bot_running.get(device, False): break
        log_device(device, 'Nghi ' + str(REST_DURATION) + 's')
        cycle_end_time[device] = datetime.now() + timedelta(seconds=REST_DURATION)
        in_rest_mode[device]   = True
        for i in range(REST_DURATION):
            if not bot_running.get(device, False): return
            if i % 10 == 0 or i < 10:
                log_device(device, 'Dang nghi... con ' + str(REST_DURATION - i) + 's')
            time.sleep(1)


def update_countdown(device):
    """Cập nhật label đếm ngược + dot indicator theo theme mới"""
    card       = device_frames[device]
    timer_lbl  = card.children['timer_lbl']
    status_lbl = card.children['status_lbl']
    dot        = card.children.get('dot')
    while True:
        if not bot_running.get(device, False):
            timer_lbl.config(text='--:--:--', fg=C['muted'])
            status_lbl.config(text='DỪNG',    fg=C['muted'], bg='#1a1a22')
            if dot: dot.config(fg=C['muted'])
            break
        if device in cycle_end_time:
            rem = (cycle_end_time[device] - datetime.now()).total_seconds()
            if rem > 0:
                if in_rest_mode.get(device, False):
                    timer_lbl.config(text=f'NGHỈ  {int(rem):>4}s', fg=C['orange'])
                    status_lbl.config(text='NGHỈ', fg=C['orange'], bg='#1a1200')
                    if dot: dot.config(fg=C['orange'])
                else:
                    h = int(rem // 3600)
                    m = int((rem % 3600) // 60)
                    s = int(rem % 60)
                    timer_lbl.config(text=f'{h:02d}:{m:02d}:{s:02d}', fg=C['green'])
                    status_lbl.config(text='FARM', fg=C['green'], bg='#001a0d')
                    if dot: dot.config(fg=C['green'])
        time.sleep(1)



# THEME & STYLE CONSTANTS
# =============================================
C = {
    'bg'        : '#0d0f14',   # nền chính - gần đen
    'panel'     : '#13161e',   # card/panel
    'border'    : '#1f2535',   # viền card
    'accent'    : '#00c8ff',   # xanh cyan - màu nhấn chính
    'accent2'   : '#7c3aed',   # tím - nhấn phụ
    'green'     : '#00e676',   # trạng thái đang chạy
    'orange'    : '#ff9800',   # trạng thái nghỉ
    'red'       : '#ff3d71',   # nguy hiểm / tắt
    'text'      : '#e8eaf0',   # text chính
    'muted'     : '#4a5168',   # text mờ
    'log_bg'    : '#080a0f',   # nền log terminal
    'log_fg'    : '#39ff14',   # xanh lá neon log
    'entry_bg'  : '#1a1d27',   # nền ô nhập
    'entry_fg'  : '#00c8ff',   # text ô nhập
}
FONT_MONO  = ('Consolas', 9)
FONT_TITLE = ('Consolas', 11, 'bold')
FONT_BIG   = ('Consolas', 13, 'bold')
FONT_LABEL = ('Segoe UI', 9)
FONT_BTN   = ('Segoe UI', 9, 'bold')

def _style_entry(e):
    e.configure(
        bg=C['entry_bg'], fg=C['entry_fg'], insertbackground=C['accent'],
        relief='flat', highlightthickness=1,
        highlightcolor=C['accent'], highlightbackground=C['border'],
        font=FONT_MONO
    )

def _mk_btn(parent, text, cmd, color=None, w=None, h=1):
    """Nút phẳng với hover effect."""
    bg  = color or C['border']
    btn = tk.Button(
        parent, text=text, command=cmd,
        bg=bg, fg=C['text'], activebackground=C['accent'],
        activeforeground=C['bg'], relief='flat', bd=0,
        font=FONT_BTN, cursor='hand2',
        padx=10, pady=4,
        **({"width": w} if w else {}),
        **({"height": h} if h > 1 else {}),
    )
    btn.bind('<Enter>', lambda e: btn.config(bg=C['accent'], fg=C['bg']))
    btn.bind('<Leave>', lambda e: btn.config(bg=bg, fg=C['text']))
    return btn

def _mk_danger_btn(parent, text, cmd, w=None):
    bg = '#2a1a1a'
    btn = tk.Button(
        parent, text=text, command=cmd,
        bg=bg, fg=C['red'], activebackground=C['red'],
        activeforeground=C['bg'], relief='flat', bd=0,
        font=FONT_BTN, cursor='hand2', padx=10, pady=4,
        **({"width": w} if w else {}),
    )
    btn.bind('<Enter>', lambda e: btn.config(bg=C['red'], fg=C['bg']))
    btn.bind('<Leave>', lambda e: btn.config(bg=bg, fg=C['red']))
    return btn

def _separator(parent, pad=6):
    tk.Frame(parent, bg=C['border'], height=1).pack(fill='x', padx=12, pady=pad)

def _section_label(parent, text):
    tk.Label(parent, text=f'  {text}', font=('Segoe UI', 8, 'bold'),
             fg=C['muted'], bg=C['panel'], anchor='w').pack(fill='x', padx=12, pady=(8,2))


# =============================================
# GIAO DIỆN ĐIỀU KHIỂN CHÍNH
# =============================================
def select_adb_devices():
    global run_hours_var, run_mins_var, rest_secs_var, current_control_window
    devs = get_adb_devices()
    if not devs:
        messagebox.showerror("Lỗi", "Không tìm thấy thiết bị ADB nào kết nối!")
        return

    win = tk.Toplevel()
    current_control_window = win
    win.title("BOT FARM PRO")
    win.geometry("1280x820")
    win.configure(bg=C['bg'])
    win.resizable(True, True)

    # ── TOPBAR ────────────────────────────────────────────────────────
    topbar = tk.Frame(win, bg=C['panel'], height=52)
    topbar.pack(fill='x', side='top')
    topbar.pack_propagate(False)

    tk.Label(topbar, text='⬡  BOT FARM PRO', font=('Consolas', 14, 'bold'),
             fg=C['accent'], bg=C['panel']).pack(side='left', padx=18, pady=12)

    tk.Frame(topbar, bg=C['border'], width=1).pack(side='left', fill='y', pady=8)

    # Đồng hồ thời gian thực
    clock_lbl = tk.Label(topbar, text='', font=FONT_MONO,
                         fg=C['muted'], bg=C['panel'])
    clock_lbl.pack(side='right', padx=18)

    def _tick():
        clock_lbl.config(text=datetime.now().strftime('%H:%M:%S  %d/%m/%Y'))
        win.after(1000, _tick)
    _tick()

    # ── LEFT SIDEBAR ──────────────────────────────────────────────────
    sidebar = tk.Frame(win, bg=C['panel'], width=240)
    sidebar.pack(side='left', fill='y')
    sidebar.pack_propagate(False)

    tk.Frame(win, bg=C['border'], width=1).pack(side='left', fill='y')

    # Bộ đếm thời gian
    _section_label(sidebar, 'THỜI GIAN FARM')

    time_frame = tk.Frame(sidebar, bg=C['panel'])
    time_frame.pack(fill='x', padx=12, pady=4)

    def _row(parent, label, var, unit, r):
        tk.Label(parent, text=label, font=FONT_LABEL,
                 fg=C['muted'], bg=C['panel']).grid(row=r, column=0, sticky='w', pady=3)
        e = tk.Entry(parent, textvariable=var, width=5)
        _style_entry(e)
        e.grid(row=r, column=1, padx=6)
        tk.Label(parent, text=unit, font=FONT_LABEL,
                 fg=C['muted'], bg=C['panel']).grid(row=r, column=2, sticky='w')

    run_hours_var = tk.StringVar(value=str(RUN_DURATION // 3600))
    run_mins_var  = tk.StringVar(value=str((RUN_DURATION % 3600) // 60))
    rest_secs_var = tk.StringVar(value=str(REST_DURATION))

    _row(time_frame, 'Farm giờ', run_hours_var, 'h',  0)
    _row(time_frame, 'Farm phút', run_mins_var, 'ph', 1)
    _row(time_frame, 'Nghỉ',     rest_secs_var, 's',  2)

    apply_btn = _mk_btn(sidebar, '▶  ÁP DỤNG', update_global_duration, C['accent2'])
    apply_btn.pack(fill='x', padx=12, pady=(8, 4))

    _separator(sidebar)
    _section_label(sidebar, 'ĐIỀU KHIỂN HỆ THỐNG')

    global auto_reset_btn
    auto_reset_btn = _mk_btn(sidebar, '↻  AUTO RESET', toggle_auto_reset, '#1a1a2e')
    auto_reset_btn.pack(fill='x', padx=12, pady=3)

    _mk_btn(sidebar, '⟳  RESET CẤU HÌNH', reset_all_config, '#1a1a1f').pack(fill='x', padx=12, pady=3)

    _separator(sidebar)
    _section_label(sidebar, 'KẾT NỐI ADB')

    _mk_danger_btn(sidebar, '✕  NGẮT ADB',    disconnect_adb_all).pack(fill='x', padx=12, pady=3)
    _mk_btn(sidebar,        '⟳  KẾT NỐI LẠI', reconnect_adb_all, '#0d2a1a').pack(fill='x', padx=12, pady=3)

    # Số thiết bị
    _separator(sidebar)
    tk.Label(sidebar, text=f'  {len(devs)} thiết bị được tìm thấy',
             font=FONT_LABEL, fg=C['green'], bg=C['panel']).pack(anchor='w', padx=12, pady=6)

    # ── Telegram Settings button ────────────────────────────
    _separator(sidebar)
    _section_label(sidebar, 'TELEGRAM MONITOR')

    tg_status_lbl = tk.Label(
        sidebar,
        text='🔴 Chưa cấu hình' if TG_TOKEN == 'PASTE_BOT_TOKEN_HERE' else '🟢 Đã kết nối',
        font=('Segoe UI', 8), fg=C['muted'], bg=C['panel']
    )
    tg_status_lbl.pack(anchor='w', padx=14, pady=(2, 4))

    def open_tg_config():
        w = tk.Toplevel()
        w.title('Cấu hình Telegram')
        w.configure(bg=C['bg'])
        w.resizable(False, False)
        tk.Label(w, text='  TELEGRAM MONITOR', font=FONT_TITLE,
                 fg=C['accent'], bg=C['panel']).pack(fill='x', ipady=10)
        tk.Frame(w, bg=C['border'], height=1).pack(fill='x')
        body = tk.Frame(w, bg=C['bg'], padx=20, pady=14); body.pack(fill='both')

        def row(lbl, val, r):
            tk.Label(body, text=lbl, font=FONT_LABEL, fg=C['muted'], bg=C['bg']).grid(row=r, column=0, sticky='w', pady=4, padx=(0,10))
            v = tk.StringVar(value=val)
            e = tk.Entry(body, textvariable=v, width=38); _style_entry(e); e.grid(row=r, column=1, pady=4)
            return v

        v_token   = row('Bot Token',   TG_TOKEN,   0)
        v_chat    = row('Chat ID',     TG_CHAT_ID, 1)
        v_intv    = row('Chụp ảnh mỗi (giây)', str(TG_CFG['screenshot_every']), 2)

        # Toggles
        tf = tk.Frame(body, bg=C['bg']); tf.grid(row=3, column=0, columnspan=2, pady=8, sticky='w')
        vars_toggle = {}
        for i, (key, label) in enumerate([
            ('send_errors',       '🚨 Cảnh báo lỗi'),
            ('send_cycle_report', '📊 Báo cáo chu kỳ'),
            ('send_screenshot',   '📸 Ảnh định kỳ'),
            ('send_log_lines',    '📝 Mọi dòng log'),
        ]):
            v = tk.BooleanVar(value=TG_CFG.get(key, False))
            vars_toggle[key] = v
            cb = tk.Checkbutton(tf, text=label, variable=v,
                                bg=C['bg'], fg=C['text'], selectcolor=C['panel'],
                                activebackground=C['bg'], font=FONT_LABEL)
            cb.grid(row=i//2, column=i%2, sticky='w', padx=8, pady=2)

        tk.Frame(w, bg=C['border'], height=1).pack(fill='x')
        footer = tk.Frame(w, bg=C['panel']); footer.pack(fill='x')

        def save_tg():
            global TG_TOKEN, TG_CHAT_ID, tg
            TG_TOKEN   = v_token.get().strip()
            TG_CHAT_ID = v_chat.get().strip()
            try: TG_CFG['screenshot_every'] = int(v_intv.get())
            except: pass
            for key, v in vars_toggle.items():
                TG_CFG[key] = v.get()
            tg = TelegramMonitor(TG_TOKEN, TG_CHAT_ID)
            tg_status_lbl.config(
                text='🟢 Đã kết nối' if TG_TOKEN != 'PASTE_BOT_TOKEN_HERE' else '🔴 Chưa cấu hình'
            )
            # Gửi tin test
            _msg = ('\u2705 <b>Bot Farm Pro</b> da ket noi thanh cong!\n'
                    + f'\U0001f4f1 Theo doi {len(device_frames)} thiet bi\n'
                    + f'\U0001f550 {datetime.now().strftime("%H:%M  %d/%m/%Y")}')
            tg.send(_msg, parse_html=True)
            w.destroy()

        _mk_btn(footer, '✓  LƯU & GỬI TEST', save_tg, C['accent2']).pack(side='right', padx=12, pady=8)
        _mk_danger_btn(footer, 'Huỷ', w.destroy).pack(side='right', pady=8)

    _mk_btn(sidebar, '⚙  CÀI TELEGRAM', open_tg_config, '#1a1a2a').pack(fill='x', padx=12, pady=3)

    # Version / footer sidebar
    tk.Label(sidebar, text='Bot Farm Pro v3.0', font=('Consolas', 8),
             fg=C['muted'], bg=C['panel']).pack(side='bottom', pady=10)

    # ── MAIN CONTENT (danh sách thiết bị) ────────────────────────────
    main_area = tk.Frame(win, bg=C['bg'])
    main_area.pack(side='left', fill='both', expand=True)

    # Header content
    ch = tk.Frame(main_area, bg=C['bg'])
    ch.pack(fill='x', padx=18, pady=(14, 6))
    tk.Label(ch, text='THIẾT BỊ', font=('Consolas', 10, 'bold'),
             fg=C['muted'], bg=C['bg']).pack(side='left')
    tk.Label(ch, text=f'{len(devs)} online', font=FONT_LABEL,
             fg=C['green'], bg=C['bg']).pack(side='left', padx=12)

    # Scrollable device list
    canvas = tk.Canvas(main_area, bg=C['bg'], highlightthickness=0)
    sb = tk.Scrollbar(main_area, orient='vertical', command=canvas.yview,
                      bg=C['panel'], troughcolor=C['bg'], relief='flat')
    scroll_frame = tk.Frame(canvas, bg=C['bg'])

    scroll_frame.bind('<Configure>',
                      lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
    canvas.create_window((0, 0), window=scroll_frame, anchor='nw')
    canvas.configure(yscrollcommand=sb.set)

    # Mouse wheel scroll
    def _on_wheel(event):
        canvas.yview_scroll(int(-1 * (event.delta / 120)), 'units')
    canvas.bind_all('<MouseWheel>', _on_wheel)

    canvas.pack(side='left', fill='both', expand=True, padx=(18, 0), pady=6)
    sb.pack(side='right', fill='y', pady=6)

    # ── THẺ TỪNG THIẾT BỊ ────────────────────────────────────────────
    for dev in devs:
        # Card wrapper
        card = tk.Frame(scroll_frame, bg=C['panel'],
                        highlightthickness=1, highlightbackground=C['border'])
        card.pack(fill='x', padx=4, pady=6, ipady=0)

        # ── Header của card ──────────────────────
        card_top = tk.Frame(card, bg=C['panel'])
        card_top.pack(fill='x', padx=14, pady=(10, 6))

        # Chấm trạng thái (dot indicator)
        dot = tk.Label(card_top, text='●', font=('Consolas', 11),
                       fg=C['muted'], bg=C['panel'])
        dot.pack(side='left')

        tk.Label(card_top, text=f'  {dev}', font=FONT_BIG,
                 fg=C['text'], bg=C['panel']).pack(side='left')

        # Status badge
        status_lbl = tk.Label(card_top, text='DỪNG',
                              font=('Consolas', 8, 'bold'),
                              fg=C['muted'], bg='#1a1a22',
                              padx=8, pady=2)
        status_lbl.pack(side='left', padx=10)

        # Timer ở giữa
        timer_lbl = tk.Label(card_top, text='--:--:--',
                             font=('Consolas', 12, 'bold'),
                             fg=C['muted'], bg=C['panel'], width=16)
        timer_lbl.pack(side='left', padx=10)

        # Nhóm nút bên phải
        btn_group = tk.Frame(card_top, bg=C['panel'])
        btn_group.pack(side='right')

        # Nút TẮT FILE .PY (danger)
        stop_py_btn = tk.Button(
            btn_group, text='◼ TẮT .PY',
            command=lambda d=dev: stop_python_file_on_device(d),
            bg='#2a1212', fg=C['red'], activebackground=C['red'],
            activeforeground=C['bg'], relief='flat', bd=0,
            font=FONT_BTN, cursor='hand2', padx=8, pady=3
        )
        stop_py_btn.bind('<Enter>', lambda e, b=stop_py_btn: b.config(bg=C['red'], fg=C['bg']))
        stop_py_btn.bind('<Leave>', lambda e, b=stop_py_btn: b.config(bg='#2a1212', fg=C['red']))
        stop_py_btn.pack(side='right', padx=(4, 0))

        # Nút BẬT FILE .PY
        run_py_btn = tk.Button(
            btn_group, text='▶ BẬT .PY',
            command=lambda d=dev: run_python_file_on_device(d),
            bg='#12122a', fg=C['accent2'], activebackground=C['accent2'],
            activeforeground=C['bg'], relief='flat', bd=0,
            font=FONT_BTN, cursor='hand2', padx=8, pady=3
        )
        run_py_btn.bind('<Enter>', lambda e, b=run_py_btn: b.config(bg=C['accent2'], fg=C['bg']))
        run_py_btn.bind('<Leave>', lambda e, b=run_py_btn: b.config(bg='#12122a', fg=C['accent2']))
        run_py_btn.pack(side='right', padx=4)

        # Nút BẬT / TẮT BOT chính
        toggle_btn = tk.Button(
            btn_group, text='▶  BẬT BOT',
            command=lambda d=dev: toggle_device(d),
            bg='#0d2a14', fg=C['green'], activebackground=C['green'],
            activeforeground=C['bg'], relief='flat', bd=0,
            font=('Consolas', 9, 'bold'), cursor='hand2', padx=12, pady=3
        )
        _orig_on  = lambda e, b=toggle_btn: b.config(bg=C['green'], fg=C['bg'])
        _orig_off = lambda e, b=toggle_btn, c=bot_running.get(dev, False): \
            b.config(bg='#0d2a14' if not bot_running.get(dev, False) else '#2a0d0d',
                     fg=C['green'] if not bot_running.get(dev, False) else C['red'])
        toggle_btn.bind('<Enter>', _orig_on)
        toggle_btn.bind('<Leave>', _orig_off)
        toggle_btn.pack(side='right', padx=(8, 0))

        # Divider trong card
        tk.Frame(card, bg=C['border'], height=1).pack(fill='x', padx=14)

        # ── Log terminal ──────────────────────────
        log_wrapper = tk.Frame(card, bg=C['log_bg'])
        log_wrapper.pack(fill='x', padx=14, pady=(0, 12))

        txt = tk.Text(
            log_wrapper, height=7,
            bg=C['log_bg'], fg=C['log_fg'],
            font=FONT_MONO,
            relief='flat', bd=0,
            selectbackground=C['accent2'],
            insertbackground=C['accent'],
            padx=8, pady=6,
        )
        txt.pack(side='left', fill='both', expand=True)

        sbt = tk.Scrollbar(log_wrapper, command=txt.yview,
                           bg=C['panel'], troughcolor=C['log_bg'],
                           relief='flat', width=8)
        sbt.pack(side='right', fill='y')
        txt.config(yscrollcommand=sbt.set, state='disabled')

        # Lưu tham chiếu
        device_frames[dev]    = card
        device_log_texts[dev] = txt
        card.children['toggle_btn'] = toggle_btn
        card.children['timer_lbl']  = timer_lbl
        card.children['status_lbl'] = status_lbl
        card.children['dot']        = dot
        bot_running[dev] = False
        log_device(dev, 'Sẵn sàng — nhấn BẬT BOT để bắt đầu')


threading.Thread(target=select_adb_devices, daemon=True).start()


# =============================================

# =============================================
# CAP NHAT TRANG THAI NUT / DOT KHI TOGGLE
# =============================================
def _refresh_toggle_btn(device, running):
    card = device_frames.get(device)
    if not card: return
    btn = card.children.get('toggle_btn')
    dot = card.children.get('dot')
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
        bot_running[device] = False
        _refresh_toggle_btn(device, False)
        log_device(device, 'BOT DA TAT')
        tg_status_msg(device, False)
    else:
        bot_running[device] = True
        in_rest_mode[device] = False
        _refresh_toggle_btn(device, True)
        log_device(device, 'BOT DA BAT')
        threading.Thread(target=run_bot_cycle,    args=(device,), daemon=True).start()
        threading.Thread(target=update_countdown, args=(device,), daemon=True).start()


# CỬA SỔ CHỈNH SỬA CẤU HÌNH — REDESIGN
# =============================================
def _config_window(title, fields_fn):
    """Khung popup cấu hình chung — dark theme nhất quán."""
    win = tk.Toplevel()
    win.title(title)
    win.configure(bg=C['bg'])
    win.resizable(False, False)

    # Header
    tk.Label(win, text=f'  {title}', font=FONT_TITLE,
             fg=C['accent'], bg=C['panel']).pack(fill='x', ipady=10)
    tk.Frame(win, bg=C['border'], height=1).pack(fill='x')

    body = tk.Frame(win, bg=C['bg'], padx=20, pady=14)
    body.pack(fill='both', expand=True)

    save_fn = fields_fn(body)

    tk.Frame(win, bg=C['border'], height=1).pack(fill='x')
    footer = tk.Frame(win, bg=C['panel'])
    footer.pack(fill='x')

    def _save():
        save_fn()
        ADB.clear_template_cache()
        win.destroy()

    _mk_btn(footer, '✓  LƯU LẠI', _save, C['accent2']).pack(side='right', padx=12, pady=8)
    _mk_danger_btn(footer, 'Huỷ', win.destroy).pack(side='right', pady=8)

def _lbl(parent, text, r, c, cs=1):
    tk.Label(parent, text=text, font=FONT_LABEL,
             fg=C['muted'], bg=C['bg']).grid(row=r, column=c, columnspan=cs,
                                              sticky='w', pady=3, padx=(0, 8))
def _ent(parent, val, r, c, w=18):
    var = tk.StringVar(value=str(val))
    e = tk.Entry(parent, textvariable=var, width=w)
    _style_entry(e)
    e.grid(row=r, column=c, pady=3, sticky='w')
    return var

def edit_name11():
    def fields(body):
        _lbl(body, 'Ảnh kho đầy 1', 0, 0)
        v1 = _ent(body, name11_images[0], 0, 1)
        _lbl(body, 'Ảnh kho đầy 2', 1, 0)
        v2 = _ent(body, name11_images[1], 1, 1)
        def save():
            global name11_images
            name11_images = [v1.get().strip(), v2.get().strip()]
        return save
    _config_window('Kho đầy — name11', fields)

def edit_name1():
    def fields(body):
        _lbl(body, 'Tọa độ click (x, y)', 0, 0, 3)
        entries = []
        for i, (x, y) in enumerate(name1_clicks):
            tk.Label(body, text=f'#{i+1}', font=FONT_MONO,
                     fg=C['accent'], bg=C['bg']).grid(row=i+1, column=0, pady=2, padx=(0,6), sticky='e')
            vx = _ent(body, x, i+1, 1, 6)
            vy = _ent(body, y, i+1, 2, 6)
            entries.append((vx, vy))
        r = len(name1_clicks) + 2
        _lbl(body, 'Ảnh tìm (list)', r, 0)
        img_v = _ent(body, str(name1_image), r, 1, 30)
        def save():
            global name1_clicks, name1_image
            name1_clicks = [(int(vx.get()), int(vy.get())) for vx, vy in entries]
            name1_image  = img_v.get().strip()
        return save
    _config_window('Di chuyển + Bảo — name1', fields)

def edit_name2():
    def fields(body):
        vs = []
        for i, img in enumerate(name2_images):
            _lbl(body, f'Ảnh {i+1}', i, 0)
            vs.append(_ent(body, img, i, 1))
        def save():
            global name2_images
            name2_images = [v.get().strip() for v in vs if v.get().strip()]
        return save
    _config_window('Luôm bảo — name2', fields)

def edit_name3():
    def fields(body):
        vs = []
        for i, img in enumerate(name3_images):
            _lbl(body, f'Ảnh {i+1}', i, 0)
            vs.append(_ent(body, img, i, 1))
        def save():
            global name3_images
            name3_images = [v.get().strip() for v in vs if v.get().strip()]
        return save
    _config_window('Xác nhận — name3', fields)

def edit_name12():
    def fields(body):
        _lbl(body, 'Ảnh bán tất cả', 0, 0)
        v_img = _ent(body, name12_image, 0, 1)
        _lbl(body, 'Click thêm X', 1, 0)
        v_x = _ent(body, name12_extra[0], 1, 1, 8)
        _lbl(body, 'Click thêm Y', 2, 0)
        v_y = _ent(body, name12_extra[1], 2, 1, 8)
        def save():
            global name12_image, name12_extra
            name12_image = v_img.get().strip()
            name12_extra = (int(v_x.get()), int(v_y.get()))
        return save
    _config_window('Bán tất cả — name12', fields)


# =============================================
# GIAO DIỆN CHÍNH (launcher)
# =============================================

# GIAO DIEN CHINH
if __name__ == "__main__":
    root = tk.Tk()
    root.title('BOT FARM PRO')
    root.geometry('320x430')
    root.configure(bg=C['bg'])
    root.resizable(False, False)

    # Logo / header
    hf = tk.Frame(root, bg=C['panel'])
    hf.pack(fill='x')
    tk.Label(hf, text='⬡', font=('Consolas', 28), fg=C['accent'], bg=C['panel']).pack(pady=(18, 0))
    tk.Label(hf, text='BOT FARM PRO', font=('Consolas', 13, 'bold'),
             fg=C['text'], bg=C['panel']).pack()
    tk.Label(hf, text='ADB Automation Tool', font=('Segoe UI', 8),
             fg=C['muted'], bg=C['panel']).pack(pady=(2, 14))

    tk.Frame(root, bg=C['border'], height=1).pack(fill='x')

    body = tk.Frame(root, bg=C['bg'])
    body.pack(fill='both', expand=True, padx=24, pady=16)

    tk.Label(body, text='  CẤU HÌNH NHẬN DIỆN', font=('Segoe UI', 8, 'bold'),
             fg=C['muted'], bg=C['bg'], anchor='w').pack(fill='x', pady=(0, 8))

    cfg_items = [
        ('  Kho đầy          →  name11', edit_name11),
        ('  Di chuyển + Bảo  →  name1',  edit_name1),
        ('  Luôm bảo         →  name2',  edit_name2),
        ('  Xác nhận         →  name3',  edit_name3),
        ('  Bán tất cả       →  name12', edit_name12),
    ]
    for label, cmd in cfg_items:
        btn = tk.Button(
            body, text=label, command=cmd,
            bg=C['panel'], fg=C['text'], activebackground=C['border'],
            activeforeground=C['accent'], relief='flat', bd=0,
            font=('Consolas', 9), cursor='hand2', anchor='w',
            padx=10, pady=6,
            highlightthickness=1, highlightbackground=C['border'],
        )
        btn.pack(fill='x', pady=3)
        btn.bind('<Enter>', lambda e, b=btn: b.config(bg=C['border'], fg=C['accent']))
        btn.bind('<Leave>', lambda e, b=btn: b.config(bg=C['panel'],  fg=C['text']))

    tk.Frame(root, bg=C['border'], height=1).pack(fill='x', padx=24)

    footer = tk.Frame(root, bg=C['bg'])
    footer.pack(fill='x', padx=24, pady=14)

    scan_btn = tk.Button(
        footer, text='▶  QUÉT VÀ KẾT NỐI THIẾT BỊ',
        command=select_adb_devices,
        bg=C['accent2'], fg='white', activebackground=C['accent'],
        activeforeground=C['bg'], relief='flat', bd=0,
        font=('Consolas', 10, 'bold'), cursor='hand2',
        pady=8,
    )
    scan_btn.pack(fill='x')
    scan_btn.bind('<Enter>', lambda e: scan_btn.config(bg=C['accent']))
    scan_btn.bind('<Leave>', lambda e: scan_btn.config(bg=C['accent2']))

    tk.Label(root, text='v3.0  •  cv2 multi-scale', font=('Consolas', 7),
             fg=C['muted'], bg=C['bg']).pack(side='bottom', pady=6)

    root.mainloop()
