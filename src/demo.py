"""Custom 320x240 Inseego screen; stdlib only on the device."""
import os, sys, json, gzip, base64, time, math, datetime, threading, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FONT_FILE = ROOT / 'fonts.json.gz'
if not FONT_FILE.exists():
    FONT_FILE = ROOT.parent / 'assets' / 'fonts.json.gz'
W, H = 320, 240
BG = (242, 246, 250)
CARD = (255, 255, 255)
FG = (28, 43, 61)
MUTED = (100, 117, 137)
CYAN = (0, 111, 150)
GREEN = (15, 132, 94)
RED = (180, 52, 63)
FONT = None
GLYPHS = {}
TEST_URL = 'https://www.gstatic.com/generate_204'

class Canvas:
    def __init__(self):
        self.buf = bytearray(bytes(BG) * (W * H))

    def rect(self, x, y, w, h, color, radius=0):
        for yy in range(max(0,y), min(H,y+h)):
            inset = 0
            if radius:
                dy = max(radius-(yy-y)-0.5, (yy-y)-(h-radius)+0.5, 0)
                inset = int(radius-math.sqrt(max(0,radius*radius-dy*dy)))
            left, right = max(0,x+inset), min(W,x+w-inset)
            if right > left:
                start = (yy*W+left)*3
                self.buf[start:start+(right-left)*3] = bytes(color)*(right-left)

    def text(self, x, y, text, size=14, color=FG):
        for ch in str(text):
            font=FONT[str(size)]
            actual=ch if ch in font else '?'
            g = font[actual]
            gw, gh, adv, encoded = g
            key=(size,actual)
            if key not in GLYPHS: GLYPHS[key]=base64.b64decode(encoded)
            pixels = GLYPHS[key]
            for yy in range(gh):
                if not 0 <= y+yy < H: continue
                for xx in range(gw):
                    if not 0 <= x+xx < W: continue
                    a = pixels[yy*gw+xx]
                    if not a: continue
                    p = ((y+yy)*W+x+xx)*3
                    if a == 255: self.buf[p:p+3] = bytes(color)
                    else:
                        self.buf[p:p+3] = bytes((color[k]*a+self.buf[p+k]*(255-a))//255 for k in range(3))
            x += adv
        return x

    def fit(self,x,y,text,width,size=12,color=FG):
        font=FONT[str(size)]; result=''; used=0
        for ch in str(text):
            advance=(font.get(ch) or font['?'])[2]
            if used+advance>width-10:
                result+='...'; break
            result+=ch; used+=advance
        return self.text(x,y,result,size,color)

    def button(self, x, y, w, h, label, selected=False, danger=False):
        color = (215, 237, 247) if selected else CARD
        if danger: color = (255, 227, 230)
        self.rect(x,y,w,h,color,8)
        size = 12
        tw = sum((FONT[str(size)].get(c) or FONT[str(size)]['?'])[2] for c in label)
        self.text(x+(w-tw)//2,y+(h-18)//2,label,size,CYAN if selected else FG)

def render(state, page=0):
    c = Canvas()
    c.text(14,7,('设备概览','Clash 控制','Wi-Fi 管理','代理组','节点选择')[page],16)
    if state.get('persistent'):
        c.text(173,10,'自定义',11,MUTED)
    else:
        c.text(153,10,'临时 '+str((state.get('remaining',600)+59)//60)+'分',11,MUTED)
    c.button(258,5,48,27,'退出')
    if page == 0:
        now = state.get('now') or datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
        c.text(15,34,now.strftime('%H:%M'),48)
        tech=state.get('technology') or '无服务'
        c.fit(224,51,tech,80,12,MUTED)
        bars=max(0,min(5,int(state.get('signal_bars') or 0)))
        for index in range(5):
            height=4+index*3
            c.rect(226+index*13,91-height,8,height,CYAN if index<bars else (211,220,231),2)
        day = '一二三四五六日'[now.weekday()]
        c.text(17,100,now.strftime('%Y / %m / %d')+'   周'+day,12,MUTED)
        c.rect(14,128,143,65,CARD,10)
        c.text(25,134,'Wi-Fi  >',12,CYAN)
        wifi = state.get('wifi')
        c.text(25,152,'已开启' if wifi is True else '已关闭' if wifi is False else '读取中',16,GREEN if wifi else MUTED)
        c.text(25,176,'连接 '+str(state.get('clients','--'))+' 台',11,MUTED)
        c.rect(164,128,142,65,CARD,10)
        c.text(175,134,'电池',12,MUTED)
        c.text(175,151,str(state.get('battery','--'))+'%',20,GREEN)
        c.text(175,177,'充电中' if state.get('charging') else '使用电池',11,MUTED)
    elif page == 1:
        c.rect(14,41,292,56,CARD,10)
        active = state.get('clash')
        c.rect(26,55,7,7,GREEN if active else RED,3)
        c.text(42,47,'运行中' if active else '已停止' if active is False else '读取中',16,GREEN if active else MUTED)
        c.text(26,76,state.get('version','Mihomo')[:18],11,MUTED)
        c.fit(166,76,state.get('message','选择运行模式'),130,11,CYAN)
        c.button(14,99,292,30,'节点选择 / 延迟测试  >')
        for x,mode,label in [(14,'rule','规则'),(113,'global','全局'),(212,'direct','直连')]:
            c.button(x,136,94,27,label,state.get('mode') == mode)
        c.button(14,170,143,29,'停止服务' if active else '启动服务',danger=bool(active))
        c.button(164,170,142,29,'重启 Clash')
    elif page == 2:
        wifi=state.get('wifi')
        busy=state.get('busy',False)
        c.rect(14,41,292,51,CARD,10)
        c.text(25,46,'Wi-Fi 已开启' if wifi else 'Wi-Fi 已关闭' if wifi is False else '读取中',14,GREEN if wifi else MUTED)
        c.text(25,69,state.get('wifi_message','连接 '+str(state.get('clients','--'))+' 台设备')[:17],11,MUTED)
        c.button(217,49,78,34,'操作中' if busy else '关闭' if wifi else '开启',selected=bool(wifi))
        devices=state.get('devices',[])
        c.text(16,97,'已连接设备',12,MUTED)
        if state.get('devices_error'):
            c.text(25,137,'设备列表读取失败',14,MUTED)
        elif not devices:
            c.text(25,137,'暂无已连接设备' if wifi else '开启 Wi-Fi 后查看设备',14,MUTED)
        else:
            pages=max(1,(len(devices)+1)//2)
            offset=min(state.get('device_page',0),pages-1)
            for index,device in enumerate(devices[offset*2:offset*2+2]):
                y=117+index*31
                c.rect(14,y,292,29,CARD,5)
                name=device.get('name') or '未命名设备'
                c.text(24,y+2,name[:23],12)
                c.text(24,y+17,device.get('network','Wi-Fi')[:30],11,MUTED)
            if pages>1:
                c.text(16,181,str(offset+1)+' / '+str(pages),11,MUTED)
                c.button(186,179,56,24,'上一页')
                c.button(250,179,56,24,'下一页')
    elif page == 3:
        groups=selector_groups(state)
        c.text(16,39,'请选择要控制的代理组',11,MUTED)
        if not groups:
            c.text(24,98,'暂无可切换的代理组',14,MUTED)
            c.text(24,124,'导入订阅后自动显示',12,MUTED)
        else:
            offset=state.get('group_page',0)%max(1,math.ceil(len(groups)/2))
            for index,name in enumerate(groups[offset*2:offset*2+2]):
                y=61+index*51
                c.rect(14,y,292,45,CARD,8)
                c.fit(25,y+3,name,267,14)
                c.fit(25,y+25,'当前: '+str(state.get('proxies',{}).get(name,{}).get('now','--')),267,11,MUTED)
            if len(groups)>2:
                c.text(16,177,str(offset+1)+' / '+str(math.ceil(len(groups)/2)),11,MUTED)
                c.button(186,173,56,29,'上一页'); c.button(250,173,56,29,'下一页')
    else:
        group=state.get('selected_group','')
        c.button(14,39,49,25,'返回')
        c.fit(74,41,group,232,12,MUTED)
        proxies=state.get('proxies',{}); item=proxies.get(group,{})
        nodes=item.get('all') or []
        offset=state.get('node_page',0)%max(1,math.ceil(len(nodes)/3))
        if not nodes: c.text(25,99,'此代理组没有节点',14,MUTED)
        for index,name in enumerate(nodes[offset*3:offset*3+3]):
            y=70+index*34
            current=item.get('now')==name
            c.rect(14,y,292,31,(215,237,247) if current else CARD,6)
            c.fit(23,y+1,('> ' if current else '')+name,179,12,CYAN if current else FG)
            delay=state.get('delays',{}).get(name)
            if delay is None:
                history=proxies.get(name,{}).get('history') or []
                if history: delay=history[-1].get('delay')
            subtitle='当前节点' if current else '点名称切换'
            if delay is not None: subtitle=str(delay)+' ms' if isinstance(delay,int) and delay>0 else '超时'
            c.text(24,y+15,subtitle,11,MUTED)
            c.button(224,y+2,72,27,'测试中' if state.get('testing_node')==name else '测延迟')
        c.fit(16,175,state.get('node_message',''),166,11,MUTED)
        if len(nodes)>3:
            c.button(186,174,56,28,'上一页'); c.button(250,174,56,28,'下一页')
    c.button(14,207,143,27,'概览',page == 0)
    c.button(164,207,142,27,'Clash',page == 1)
    return c

def selector_groups(state):
    return [name for name,item in state.get('proxies',{}).items()
            if item.get('type','').lower()=='selector' and item.get('all')]

def command(args, timeout=4):
    return subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,text=True)

def read_battery():
    p = Path('/sys/class/power_supply/battery')
    return {'battery':int((p/'capacity').read_text().strip()),'charging':(p/'status').read_text().strip() in ('Charging','Full')}

def wifi_devices(data):
    devices=[]
    for item in data.get('connectedDevicesList') or []:
        interface=str(item.get('interfaceType') or '').lower()
        if not any(token in interface for token in ('wi-fi','wifi','wlan','wireless')):
            continue
        devices.append({'name':str(item.get('hostname') or item.get('name') or '未命名设备'),
                        'network':str(item.get('networkType') or 'Wi-Fi')})
    return devices

def api(path, data=None, method=None, timeout=2):
    import urllib.request
    body = None if data is None else json.dumps(data).encode()
    req = urllib.request.Request('http://127.0.0.1:9090'+path,data=body,method=method or ('GET' if data is None else 'PATCH'),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        raw = response.read()
        return json.loads(raw) if raw else {}

def refresh(state, lock, stopped):
    import urllib.request
    while not stopped.is_set():
        values = {}
        try: values.update(read_battery())
        except Exception: pass
        try:
            with urllib.request.urlopen('http://127.0.0.1/srv/status',timeout=2) as r: stock=json.load(r)['statusData']
            if stock.get('statusBarWiFiEnabled') is not None: values['wifi']=str(stock['statusBarWiFiEnabled']) in ('1','True','true')
            values['clients']=stock.get('statusBarWiFiClientListSize','--')
            technology=stock.get('statusBarTechnology')
            values['technology']=technology if technology not in (None,'None','') else '无服务'
            values['signal_bars']=stock.get('statusBarSignalBars','0')
        except Exception: pass
        try:
            with urllib.request.urlopen('http://127.0.0.1/apps_home/devicesrefresh/',timeout=2) as r: data=json.load(r)
            values['devices']=wifi_devices(data)
            values['devices_error']=False
            if data.get('wifiDevicesCount') is not None: values['clients']=data['wifiDevicesCount']
        except Exception: values['devices_error']=True
        try: values['clash']=command(['systemctl','is-active','clash.service']).returncode == 0
        except Exception: pass
        if values.get('clash'):
            try:
                values['mode']=api('/configs').get('mode')
                values['version']=api('/version').get('version','Mihomo')
                values['proxies']=api('/proxies').get('proxies',{})
            except Exception: values['message']='控制接口不可用'
        with lock: state.update(values)
        stopped.wait(4)

def act(action, state, lock, stopped):
    try:
        if action in ('wifi_on','wifi_off'):
            enabled=action == 'wifi_on'
            import re
            def ap_enabled():
                result=command(['/opt/nvtl/bin/wifi_cli','get_ap_enable'],timeout=6)
                match=re.search(r'Wifi AP mode is\s*:\s*\[(\d+)\]',result.stdout)
                return None if not match else match.group(1) == '1'
            if ap_enabled() != enabled:
                if enabled:
                    feature=command(['/opt/nvtl/bin/wifi_cli','get_enable'],timeout=6)
                    if not re.search(r'Wifi feature is\s*:\s*\[1\]',feature.stdout):
                        command(['/opt/nvtl/bin/wifi_cli','set_enable','1'],timeout=10)
                command(['/opt/nvtl/bin/wifi_cli','set_ap_enable','1' if enabled else '0'],timeout=10)
                if ap_enabled() != enabled: raise RuntimeError('Wi-Fi readback failed')
            with lock: state.update(wifi=enabled,wifi_message='已开启' if enabled else '已关闭')
        elif action in ('rule','global','direct'):
            if not state.get('clash'): raise RuntimeError('服务未运行')
            api('/configs',{'mode':action})
            with lock: state.update(mode=action,message='模式已切换')
        else:
            r=command(['systemctl',action,'clash.service'],timeout=15)
            if r.returncode: raise RuntimeError('操作失败')
            with lock: state.update(clash=action != 'stop',message='操作完成')
    except Exception:
        with lock: state['wifi_message' if action.startswith('wifi_') else 'message']='操作失败，请重试'
    finally:
        with lock: state['busy']=False

def node_action(group,name,test,state,lock):
    from urllib.parse import quote,urlencode
    try:
        with lock:
            item=state.get('proxies',{}).get(group,{})
            if item.get('type','').lower()!='selector' or name not in item.get('all',[]):
                raise ValueError('Node is no longer available')
        if test:
            # Only a fixed empty-page endpoint is sent through the selected
            # proxy. No subscription URL or configuration is part of the probe.
            delay=api('/proxies/'+quote(name,safe='')+'/delay?'+urlencode({'url':TEST_URL,'timeout':4000}),timeout=6).get('delay')
            with lock:
                state.setdefault('delays',{})[name]=delay if isinstance(delay,int) and delay>0 else '超时'
                state['node_message']='延迟测试完成'
        else:
            api('/proxies/'+quote(group,safe=''),{'name':name},method='PUT')
            with lock:
                state['proxies'][group]['now']=name
                state['node_message']='节点已切换'
    except Exception:
        with lock:
            state['node_message']='测试超时或失败' if test else '节点切换失败'
            if test: state.setdefault('delays',{})[name]='超时'
    finally:
        with lock: state['node_busy']=False; state['testing_node']=None

class Framebuffer:
    def __init__(self):
        import mmap,fcntl,struct
        self.f=open('/dev/fb0','r+b',buffering=0)
        v=bytearray(160); fcntl.ioctl(self.f,0x4600,v,True)
        dims=struct.unpack_from('40I',v)
        if dims[:2] != (320,240) or dims[6] != 18: raise RuntimeError('Unexpected framebuffer format')
        self.mem=mmap.mmap(self.f.fileno(),960*240)
        # Qt RGB666 is three bytes per pixel, with 18 bits in big endian order.
    def show(self,c):
        b=c.buf
        out=bytearray(len(b))
        for i in range(0,len(b),3):
            n=((b[i]>>2)<<12)|((b[i+1]>>2)<<6)|(b[i+2]>>2)
            out[i]=n>>16; out[i+1]=(n>>8)&255; out[i+2]=n&255
        self.mem[:]=out
        # The NVTL LCD keeps its own panel memory: mmap writes alone never
        # present a frame. This is the same rectangle ioctl used by the stock
        # Qt linuxfb plugin and mifi_display_png: x, y, width, height.
        import fcntl,struct
        fcntl.ioctl(self.f,0x9999,struct.pack('4I',0,0,W,H))
    def close(self): self.mem.close(); self.f.close()

class Touch:
    def __init__(self):
        import struct,fcntl
        self.f=os.open('/dev/input/event2',os.O_RDONLY|os.O_NONBLOCK)
        self.x=struct.unpack('6i',fcntl.ioctl(self.f,0x80184540,bytes(24)))[0]
        self.y=struct.unpack('6i',fcntl.ioctl(self.f,0x80184541,bytes(24)))[0]
        self.down=False; self.pending=b''
        self.fmt='llHHi'; self.size=struct.calcsize(self.fmt)
    def poll(self):
        import struct
        clicks=[]
        try: self.pending+=os.read(self.f,4096)
        except BlockingIOError: return clicks
        while len(self.pending)>=self.size:
            sec,usec,kind,code,value=struct.unpack(self.fmt,self.pending[:self.size]); self.pending=self.pending[self.size:]
            if kind == 3 and code in (0,53): self.x=value
            elif kind == 3 and code in (1,54): self.y=value
            elif kind == 1 and code == 330:
                if value: self.down=True
                elif self.down:
                    self.down=False; clicks.append((self.x,self.y))
        return clicks
    def close(self): os.close(self.f)

def main():
    global FONT
    FONT=json.loads(gzip.decompress(FONT_FILE.read_bytes()))
    if '--preview' in sys.argv:
        from PIL import Image
        output=Path(os.environ.get('INSEEGO_PREVIEW_DIR',str(ROOT.parent/'artifacts'/'previews')))
        output.mkdir(parents=True,exist_ok=True)
        demo={'now':datetime.datetime(2026,12,6,18,5),'wifi':True,'clients':3,'battery':89,'charging':True,'clash':True,'version':'Mihomo v1.19','mode':'rule','remaining':600,'technology':'5G','signal_bars':4,'devices':[{'name':'Laptop','network':'Primary / Wi-Fi'},{'name':'Phone','network':'Primary / Wi-Fi'},{'name':'Tablet','network':'Guest / Wi-Fi'}], 'proxies':{'Proxy':{'type':'Selector','all':['Node A','Node B','Node C','Node D'],'now':'Node A'}},'selected_group':'Proxy','delays':{'Node A':86,'Node B':123,'Node C':'超时'}}
        for page in (0,1,2,3,4):
            image=Image.frombytes('RGB',(W,H),bytes(render(demo,page).buf))
            image.resize((960,720),Image.Resampling.NEAREST).save(output/('preview-%d.png'%page))
        return
    import signal
    persistent='--persistent' in sys.argv
    stop=threading.Event(); lock=threading.Lock(); state={}; page=0
    for sig in (signal.SIGTERM,signal.SIGINT): signal.signal(sig,lambda *_:stop.set())
    fb=Framebuffer(); touch=Touch()
    try:
        if command(['systemctl','stop','devui.service'],timeout=15).returncode:
            raise RuntimeError('Could not stop stock display')
        # Stock UI switches the LCD off on shutdown; wake it for this demo.
        Path('/sys/devices/platform/1b22000.lcd/on').write_text('1\n')
        Path('/sys/bus/i2c/devices/3-0024/on').write_text('1\n')
        threading.Thread(target=refresh,args=(state,lock,stop),daemon=True).start()
        end=None if persistent else time.monotonic()+600
        last_draw=0; signature=None
        while not stop.is_set() and (end is None or time.monotonic()<end):
            for x,y in touch.poll():
                if x>=255 and y<36: stop.set(); break
                if y>=204: page=0 if x<160 else 1; last_draw=0; signature=None
                elif page==0 and 14<=x<=157 and 128<=y<=193:
                    page=2; last_draw=0; signature=None
                elif page==2:
                    action=None
                    if 217<=x<=295 and 49<=y<=83 and not state.get('busy'):
                        if state.get('wifi') is not None:
                            action='wifi_off' if state['wifi'] else 'wifi_on'
                    elif 179<=y<=203 and x>=186:
                        with lock:
                            pages=max(1,(len(state.get('devices',[]))+1)//2)
                            state['device_page']=(state.get('device_page',0)+(-1 if x<246 else 1))%pages
                        last_draw=0; signature=None
                    if action:
                        with lock: state.update(busy=True,wifi_message='操作中')
                        threading.Thread(target=act,args=(action,state,lock,stop),daemon=True).start()
                elif page==1 and 14<=x<=306 and 99<=y<=129:
                    page=3;last_draw=0;signature=None
                elif page==1 and not state.get('busy'):
                    action=None
                    if 136<=y<=163 and 14<=x<=306: action=('rule','global','direct')[min(2,max(0,(x-14)//99))]
                    elif 170<=y<=199 and 14<=x<=306: action=('stop' if state.get('clash') else 'start') if x<160 else 'restart'
                    if action:
                        with lock: state.update(busy=True,message='操作中')
                        threading.Thread(target=act,args=(action,state,lock,stop),daemon=True).start()
                elif page==3:
                    groups=selector_groups(state)
                    if 61<=y<=157 and (y-61)%51<45 and 14<=x<=306:
                        pages=max(1,math.ceil(len(groups)/2))
                        index=(state.get('group_page',0)%pages)*2+(y-61)//51
                        if index<len(groups):
                            with lock: state.update(selected_group=groups[index],node_page=0,node_message='')
                            page=4;last_draw=0;signature=None
                    elif 173<=y<=202 and x>=186:
                        with lock: state['group_page']=(state.get('group_page',0)+(-1 if x<246 else 1))%max(1,math.ceil(len(groups)/2))
                        last_draw=0;signature=None
                elif page==4:
                    if 14<=x<=63 and 39<=y<=64:
                        page=3;last_draw=0;signature=None
                    elif 70<=y<=168 and (y-70)%34<31 and 14<=x<=306 and not state.get('node_busy'):
                        group=state.get('selected_group','')
                        nodes=state.get('proxies',{}).get(group,{}).get('all') or []
                        pages=max(1,math.ceil(len(nodes)/3))
                        index=(state.get('node_page',0)%pages)*3+(y-70)//34
                        if index<len(nodes):
                            test=x>=224
                            with lock: state.update(node_busy=True,testing_node=nodes[index] if test else None,node_message='测试中' if test else '切换中')
                            threading.Thread(target=node_action,args=(group,nodes[index],test,state,lock),daemon=True).start()
                    elif 174<=y<=202 and x>=186:
                        nodes=state.get('proxies',{}).get(state.get('selected_group',''),{}).get('all') or []
                        with lock: state['node_page']=(state.get('node_page',0)+(-1 if x<246 else 1))%max(1,math.ceil(len(nodes)/3))
                        last_draw=0;signature=None
            if time.monotonic()-last_draw>=1:
                with lock: snapshot=dict(state)
                snapshot['persistent']=persistent
                if end is not None:
                    snapshot['remaining']=max(0,math.ceil((end-time.monotonic())/60)*60)
                snapshot['now']=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).replace(second=0,microsecond=0)
                new_signature=(page,repr(snapshot))
                if signature != new_signature:
                    fb.show(render(snapshot,page)); signature=new_signature
                last_draw=time.monotonic()
            stop.wait(.05)
    finally:
        stop.set(); touch.close(); fb.close()
        if not persistent:
            command(['systemctl','start','devui.service'],timeout=15)

if __name__ == '__main__': main()
