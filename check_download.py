import urllib.request
html=urllib.request.urlopen("http://127.0.0.1:5000/download",timeout=10).read().decode("utf-8")
for name in ["脑卒中病灶分割_期末汇报.pptx","实验报告.pdf","完整代码与结果.zip","微信小程序源码.zip","汇报讲稿.md"]:
    print(name, name in html)
print("len",len(html))
