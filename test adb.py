import os
from time import sleep
device_name ="emulator-5554"
init_adb = "adb.exe -s " + device_name+" shell "
def key_event(device_name,key):
	return init_adb+"input keyevent "+str(key)
def home(device_name):
	os.system(key_event(device_name,3))
def back(device_name):
	os.system(key_event(device_name,4))
def enter(device_name):
	os.system(key_event(device_name,66))
def copy(device_name):
	os.system(key_event(device_name,278))
def paste(device_name):
	os.system(key_event(device_name,279))
def scroll(device_name,x1,y1,x2,y2):
	os.system(init_adb+ f"input swipe {x1} {y1} {x2} {y2}")
def click(device_name,x,y):
	os.system(init_adb+"input tap "+str(x)+" "+str(y))
def write(device_name,value):
	os.system(init_adb+"input text '"+value+"'")
def Screenshot(device_name):
	os.system(init_adb+"screencap -p /sdcard/screenshot.png")
click("device_name",432,141)
sleep(5)
click("device_name",128,79)
sleep(5)
write(device_name,"https://app.buildonhybrid.com/faucet")
sleep(3)
Screenshot(device_name)
sleep(3)
enter(device_name)
sleep(8)
click("device_name",369,162)
sleep(3)
click("device_name",359,75)
sleep(3)




