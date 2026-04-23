import uiautomator2 as u2
d = u2.connect()
print(d.info)
d.xpath('//android.widget.FrameLayout[1]').click()