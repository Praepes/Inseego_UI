import os,struct,time,sys
x,y=map(int,sys.argv[1:3])
if not (0<=x<320 and 0<=y<240): raise ValueError('outside display')
fd=os.open('/dev/input/event2',os.O_WRONLY)
try:
    for events in ([(3,0,x),(3,1,y),(1,330,1),(0,0,0)],[(1,330,0),(0,0,0)]):
        os.write(fd,b''.join(struct.pack('llHHi',0,0,*e) for e in events))
        time.sleep(.1)
finally: os.close(fd)
time.sleep(.5)
