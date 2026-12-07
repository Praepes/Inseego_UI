import mmap
from pathlib import Path
with open('/dev/fb0','rb',buffering=0) as f:
    with mmap.mmap(f.fileno(),960*240,access=mmap.ACCESS_READ) as m:
        raw=m[:]
rgb=bytearray(len(raw))
for i in range(0,len(raw),3):
    value=(raw[i]<<16)|(raw[i+1]<<8)|raw[i+2]
    rgb[i]=((value>>12)&63)*255//63
    rgb[i+1]=((value>>6)&63)*255//63
    rgb[i+2]=(value&63)*255//63
Path('/data/inseego-screen-demo/live.rgb').write_bytes(rgb)
