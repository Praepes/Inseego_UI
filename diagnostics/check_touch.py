import os,struct,time
fd=os.open('/dev/input/event2',os.O_RDWR|os.O_NONBLOCK)
events=[(3,0,230),(3,1,220),(1,330,1),(0,0,0)]
print('press',os.write(fd,b''.join(struct.pack('llHHi',0,0,*e) for e in events)))
time.sleep(.1)
print('release',os.write(fd,b''.join(struct.pack('llHHi',0,0,*e) for e in [(1,330,0),(0,0,0)])))
time.sleep(.1)
try:
    b=os.read(fd,4096)
    print('events', [struct.unpack('llHHi',b[i:i+16])[2:] for i in range(0,len(b),16)])
except BlockingIOError: print('No events delivered')
os.close(fd)
