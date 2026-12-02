"""Local action executor. No eval, shell execution, remote API, or telemetry."""
from __future__ import annotations
import copy
import ctypes
import os
from pathlib import Path
import queue
import subprocess
import threading
import time
import webbrowser
from .model import parse_hotkey

VK={'ctrl':0x11,'shift':0x10,'alt':0x12,'win':0x5B,'enter':0x0D,'tab':0x09,'space':0x20,'esc':0x1B,'backspace':0x08,'delete':0x2E,'insert':0x2D,'home':0x24,'end':0x23,'pageup':0x21,'pagedown':0x22,'up':0x26,'down':0x28,'left':0x25,'right':0x27,'printscreen':0x2C,'capslock':0x14,'plus':0xBB,'minus':0xBD}
VK.update({f'f{i}':0x6F+i for i in range(1,25)})
VK.update({c:ord(c.upper()) for c in 'abcdefghijklmnopqrstuvwxyz0123456789'})
MEDIA_VK={'play_pause':0xB3,'next':0xB0,'previous':0xB1,'volume_up':0xAF,'volume_down':0xAE,'mute':0xAD}
EXTENDED={0x5B,0x2E,0x2D,0x24,0x23,0x21,0x22,0x26,0x28,0x25,0x27,0x2C,*MEDIA_VK.values()}

class WindowsInput:
    def __init__(self):
        if os.name!='nt':raise RuntimeError('Computer shortcuts, typing, and media actions require Windows. Use Dry run for editor testing on this OS.')
        from ctypes import wintypes as w
        ULONG_PTR=ctypes.c_size_t
        class KeyInput(ctypes.Structure):_fields_=[('wVk',w.WORD),('wScan',w.WORD),('dwFlags',w.DWORD),('time',w.DWORD),('dwExtraInfo',ULONG_PTR)]
        class MouseInput(ctypes.Structure):_fields_=[('dx',w.LONG),('dy',w.LONG),('mouseData',w.DWORD),('dwFlags',w.DWORD),('time',w.DWORD),('dwExtraInfo',ULONG_PTR)]
        class HardwareInput(ctypes.Structure):_fields_=[('uMsg',w.DWORD),('wParamL',w.WORD),('wParamH',w.WORD)]
        class InputUnion(ctypes.Union):_fields_=[('ki',KeyInput),('mi',MouseInput),('hi',HardwareInput)]
        class Input(ctypes.Structure):_anonymous_=('u',);_fields_=[('type',w.DWORD),('u',InputUnion)]
        self.Input=Input;self.KeyInput=KeyInput;self.user=ctypes.WinDLL('user32',use_last_error=True)
        self.user.SendInput.argtypes=[w.UINT,ctypes.POINTER(Input),ctypes.c_int];self.user.SendInput.restype=w.UINT
        self.user.GetAsyncKeyState.argtypes=[ctypes.c_int];self.user.GetAsyncKeyState.restype=w.SHORT
    def _send(self,vk=0,scan=0,flags=0):
        item=self.Input();item.type=1;item.ki=self.KeyInput(vk,scan,flags,0,0)
        if self.user.SendInput(1,ctypes.byref(item),ctypes.sizeof(item))!=1:
            raise OSError('Windows blocked the keystroke. Elevated apps cannot be controlled by a non-elevated companion.')
    def hotkey(self,value,cancel):
        keys=[VK[k] for k in parse_hotkey(value)];pressed=[]
        if any(self.user.GetAsyncKeyState(k)&0x8000 for k in (0x10,0x11,0x12,0x5B,0x5C)):
            raise RuntimeError('Release held keyboard modifiers before running a macro.')
        try:
            for vk in keys:
                if cancel.is_set():return
                self._send(vk=vk,flags=1 if vk in EXTENDED else 0);pressed.append(vk)
            cancel.wait(0.025)
        finally:
            for vk in reversed(pressed):
                try:self._send(vk=vk,flags=2|(1 if vk in EXTENDED else 0))
                except OSError:pass
    def media(self,name,cancel):
        if cancel.is_set():return
        vk=MEDIA_VK[name];self._send(vk=vk,flags=1)
        try:pass
        finally:self._send(vk=vk,flags=3)
    def text(self,value,cancel):
        # UTF-16 code units support non-ASCII text, including surrogate pairs.
        raw=value.encode('utf-16-le')
        for i in range(0,len(raw),2):
            if cancel.is_set():return
            unit=raw[i]|raw[i+1]<<8
            if unit==10:
                self._send(vk=0x0D)
                try:pass
                finally:self._send(vk=0x0D,flags=2)
            elif unit!=13:
                self._send(scan=unit,flags=4)
                try:pass
                finally:self._send(scan=unit,flags=6)
            if i%64==0:cancel.wait(0.001)

class ActionRunner(threading.Thread):
    def __init__(self,events,input_factory=WindowsInput):
        super().__init__(daemon=True,name='AlRiyaneDeck actions');self.events=events;self.jobs=queue.Queue(maxsize=4)
        self.stopping=threading.Event();self.cancel=threading.Event();self.generation=0;self.lock=threading.Lock()
        self.input_factory=input_factory;self.input=None
    def submit(self,actions,label,dry_run=False,delay=0):
        with self.lock:gen=self.generation
        try:self.jobs.put_nowait((copy.deepcopy(actions),label,dry_run,delay,gen));return True
        except queue.Full:self.events.put({'kind':'log','text':'Macro queue full; this press was ignored.'});return False
    def stop_all(self):
        with self.lock:self.generation+=1;self.cancel.set()
        while not self.jobs.empty():
            try:self.jobs.get_nowait()
            except queue.Empty:break
    def shutdown(self):self.stopping.set();self.stop_all()
    def run(self):
        while not self.stopping.is_set():
            try:actions,label,dry,delay,gen=self.jobs.get(timeout=.1)
            except queue.Empty:continue
            with self.lock:
                if gen!=self.generation:continue
                self.cancel=threading.Event();cancel=self.cancel
            try:
                self.events.put({'kind':'log','text':('Dry run: ' if dry else 'Running: ')+label})
                if cancel.wait(delay):continue
                for a in actions:
                    if cancel.is_set():break
                    kind=a['type']
                    if dry:
                        # Do not log typed text, URLs, paths or arguments.
                        self.events.put({'kind':'log','text':f'  {kind}: validated (not executed)'})
                        continue
                    if kind=='delay':cancel.wait(a['ms']/1000)
                    elif kind=='profile':self.events.put({'kind':'switch_profile','profile':a['value'],'generation':gen})
                    elif kind=='url':
                        if not webbrowser.open(a['value'],new=2):raise OSError('No default browser could open the URL.')
                    elif kind=='app':
                        if os.name!='nt':raise RuntimeError('Application launching in this build targets Windows .exe files.')
                        path=Path(a['value'])
                        if not path.is_file():raise FileNotFoundError('The configured application does not exist.')
                        subprocess.Popen([str(path),*a.get('args',[])],shell=False,cwd=str(path.parent),close_fds=True)
                    else:
                        if self.input is None:self.input=self.input_factory()
                        getattr(self.input,kind)(a['value'],cancel)
                self.events.put({'kind':'log','text':('Canceled: ' if cancel.is_set() else 'Finished: ')+label})
            except Exception as exc:self.events.put({'kind':'error','text':f'{label}: {exc}'})

class PanicWatcher(threading.Thread):
    """Windows Ctrl+Alt+F12 emergency stop; no key logging or hooks."""
    def __init__(self,events):super().__init__(daemon=True);self.events=events;self.stopping=threading.Event()
    def run(self):
        if os.name!='nt':return
        user=ctypes.WinDLL('user32');user.GetAsyncKeyState.restype=ctypes.c_short
        previous=False
        while not self.stopping.wait(.05):
            down=all(user.GetAsyncKeyState(k)&0x8000 for k in (0x11,0x12,0x7B))
            if down and not previous:self.events.put({'kind':'panic'})
            previous=down
