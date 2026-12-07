import sys,threading
sys.path.insert(0,'/data/inseego-screen-demo')
import demo
before=demo.command(['/opt/nvtl/bin/wifi_cli','get_ap_enable'],timeout=6).stdout
if '[0]' not in before:
    print('Wi-Fi is already active; left unchanged.')
    raise SystemExit(0)
state={};lock=threading.Lock();stop=threading.Event()
try:
    demo.act('wifi_on',state,lock,stop)
    print('Enable readback:',state,flush=True)
finally:
    demo.act('wifi_off',state,lock,stop)
    print('Restore disabled:',state,flush=True)
