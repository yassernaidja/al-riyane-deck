"""Serial I/O without third-party runtime dependencies.

Windows uses the documented Win32 communications APIs. POSIX support exists
for development and serial testing; desktop input automation targets Windows.
All I/O is owned by one worker thread; Tk is never touched from that thread.
"""
from __future__ import annotations
import glob
import os
import queue
import select
import threading
import time
import uuid
from .protocol import JsonLines, encode

BAUD=115200


def list_ports():
    if os.name=='nt':
        import winreg
        values=[]
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'HARDWARE\DEVICEMAP\SERIALCOMM') as key:
                for i in range(winreg.QueryInfoKey(key)[1]):
                    name,port,_=winreg.EnumValue(key,i);values.append((port,name.split('\\')[-1]))
        except FileNotFoundError:pass
        return sorted(set(values),key=lambda x:int(x[0][3:]) if x[0][3:].isdigit() else 0)
    ports=glob.glob('/dev/ttyUSB*')+glob.glob('/dev/ttyACM*')+glob.glob('/dev/cu.*')
    return [(p,'Serial device') for p in sorted(ports)]

class WinSerial:
    def __init__(self,port):
        import ctypes as c
        from ctypes import wintypes as w
        self.c=c;self.w=w;self.k=c.WinDLL('kernel32',use_last_error=True);self.handle=None
        class DCB(c.Structure):
            _fields_=[('DCBlength',w.DWORD),('BaudRate',w.DWORD),('flags',w.DWORD),('wReserved',w.WORD),('XonLim',w.WORD),('XoffLim',w.WORD),('ByteSize',w.BYTE),('Parity',w.BYTE),('StopBits',w.BYTE),('XonChar',c.c_char),('XoffChar',c.c_char),('ErrorChar',c.c_char),('EofChar',c.c_char),('EvtChar',c.c_char),('wReserved1',w.WORD)]
        class Timeouts(c.Structure):
            _fields_=[(n,w.DWORD) for n in ('ReadIntervalTimeout','ReadTotalTimeoutMultiplier','ReadTotalTimeoutConstant','WriteTotalTimeoutMultiplier','WriteTotalTimeoutConstant')]
        self.k.CreateFileW.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,c.c_void_p,w.DWORD,w.DWORD,w.HANDLE];self.k.CreateFileW.restype=w.HANDLE
        self.k.CloseHandle.argtypes=[w.HANDLE];self.k.CloseHandle.restype=w.BOOL
        for name,typ in [('GetCommState',DCB),('SetCommState',DCB),('SetCommTimeouts',Timeouts)]:
            getattr(self.k,name).argtypes=[w.HANDLE,c.POINTER(typ)];getattr(self.k,name).restype=w.BOOL
        for name in ['ReadFile','WriteFile']:
            getattr(self.k,name).argtypes=[w.HANDLE,c.c_void_p,w.DWORD,c.POINTER(w.DWORD),c.c_void_p];getattr(self.k,name).restype=w.BOOL
        self.k.EscapeCommFunction.argtypes=[w.HANDLE,w.DWORD];self.k.EscapeCommFunction.restype=w.BOOL
        self.k.PurgeComm.argtypes=[w.HANDLE,w.DWORD];self.k.PurgeComm.restype=w.BOOL
        self.handle=self.k.CreateFileW('\\\\.\\'+port,0xC0000000,0,None,3,0,None)
        if self.handle==c.c_void_p(-1).value:
            self.handle=None;raise c.WinError(c.get_last_error())
        try:
            dcb=DCB();dcb.DCBlength=c.sizeof(DCB)
            self.check(self.k.GetCommState(self.handle,c.byref(dcb)))
            dcb.BaudRate=BAUD;dcb.flags=1;dcb.ByteSize=8;dcb.Parity=0;dcb.StopBits=0
            self.check(self.k.SetCommState(self.handle,c.byref(dcb)))
            self.check(self.k.SetCommTimeouts(self.handle,c.byref(Timeouts(0xFFFFFFFF,0,50,0,1000))))
            # Neither DTR nor RTS is asserted: do not deliberately reset the board.
            self.check(self.k.EscapeCommFunction(self.handle,6))
            self.check(self.k.EscapeCommFunction(self.handle,4))
            self.check(self.k.PurgeComm(self.handle,12))
        except Exception:self.close();raise
    def check(self,result):
        if not result:raise self.c.WinError(self.c.get_last_error())
    def read(self,size=4096):
        buf=self.c.create_string_buffer(size);got=self.w.DWORD()
        self.check(self.k.ReadFile(self.handle,buf,size,self.c.byref(got),None))
        return buf.raw[:got.value]
    def write(self,data):
        buf=self.c.create_string_buffer(data);written=self.w.DWORD()
        self.check(self.k.WriteFile(self.handle,buf,len(data),self.c.byref(written),None))
        if written.value!=len(data):raise OSError('Serial write was incomplete.')
    def close(self):
        if self.handle is not None:self.k.CloseHandle(self.handle);self.handle=None

class PosixSerial:
    def __init__(self,port):
        import termios
        self.fd=os.open(port,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK)
        try:
            attrs=termios.tcgetattr(self.fd)
            attrs[0]=0;attrs[1]=0;attrs[2]=termios.CLOCAL|termios.CREAD|termios.CS8;attrs[3]=0
            attrs[4]=attrs[5]=termios.B115200;attrs[6][termios.VMIN]=0;attrs[6][termios.VTIME]=0
            termios.tcsetattr(self.fd,termios.TCSANOW,attrs);termios.tcflush(self.fd,termios.TCIOFLUSH)
        except Exception:os.close(self.fd);raise
    def read(self,size=4096):
        if select.select([self.fd],[],[],0.05)[0]:
            result=os.read(self.fd,size)
            if not result:raise OSError('Serial device disconnected.')
            return result
        return b''
    def write(self,data):
        view=memoryview(data);deadline=time.monotonic()+1
        while view:
            if time.monotonic()>deadline:raise TimeoutError('Serial write timed out.')
            if select.select([],[self.fd],[],0.05)[1]:
                try:view=view[os.write(self.fd,view):]
                except BlockingIOError:pass
    def close(self):
        if self.fd is not None:os.close(self.fd);self.fd=None

class SerialWorker(threading.Thread):
    def __init__(self,port,events,factory=None):
        super().__init__(daemon=True,name='AlRiyaneDeck serial')
        self.token=uuid.uuid4().hex;self.port=port;self.events=events;self.outgoing=queue.Queue(maxsize=64)
        self.stopping=threading.Event();self.armed=False
        self.factory=factory or (WinSerial if os.name=='nt' else PosixSerial)
    def send(self,obj):
        try:self.outgoing.put_nowait(obj)
        except queue.Full:raise OSError('Serial queue is full; disconnect and reconnect the device.')
    def stop(self):self.armed=False;self.stopping.set()
    def emit(self,kind,**kwargs):self.events.put({'kind':kind,'source':self.token,**kwargs})
    def run(self):
        while not self.stopping.is_set():
            conn=None;ready=False;parser=JsonLines()
            try:
                self.emit('connection',state='connecting',detail=f'Opening {self.port}')
                conn=self.factory(self.port);started=time.monotonic();last_tx=0.;last_rx=started
                while not self.stopping.is_set():
                    now=time.monotonic()
                    if now-last_tx>=1:
                        conn.write(encode({'type':'ping','armed':bool(self.armed)} if ready else {'type':'hello','protocol':1}))
                        last_tx=now
                    # Never drain user/configuration commands before product handshake.
                    if ready:
                        for _ in range(8):
                            try:obj=self.outgoing.get_nowait()
                            except queue.Empty:break
                            conn.write(encode(obj))
                    for msg in parser.feed(conn.read()):
                        if msg['type']=='hello':
                            if msg.get('product')!='al-riyane-deck' or msg.get('protocol')!=1:
                                raise OSError('This is not a compatible Al-Riyane Deck firmware (protocol 1).')
                            if not ready:
                                ready=True;self.emit('connection',state='online',detail=self.port)
                            last_rx=now;self.emit('message',message=msg)
                        elif ready:
                            last_rx=now;self.emit('message',message=msg)
                    if not ready and now-started>9:raise TimeoutError('No Al-Riyane Deck handshake. Flash firmware, then reconnect.')
                    if ready and now-last_rx>6:raise TimeoutError('Device heartbeat lost.')
            except Exception as exc:
                if not self.stopping.is_set():self.emit('connection',state='offline',detail=str(exc))
            finally:
                self.armed=False
                if conn:
                    try:conn.close()
                    except OSError:pass
                while not self.outgoing.empty():
                    try:self.outgoing.get_nowait()
                    except queue.Empty:break
            if not self.stopping.wait(2):self.emit('log',text='Reconnecting to the selected serial port…')
        self.emit('connection',state='disconnected',detail='Serial port released')
