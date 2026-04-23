import pyautogui as pag
import time
time.sleep(2)
for _ in range (200):
    time.sleep(0.1)
    pos=pag.position()
    print(pos)
    pag.click(pos)