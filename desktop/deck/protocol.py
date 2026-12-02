"""Bounded JSON-lines framing; tolerate boot messages, never unbounded input."""
from __future__ import annotations
import json

MAX_LINE = 8192

class JsonLines:
    def __init__(self, limit=MAX_LINE):
        self.limit=limit; self.buffer=bytearray(); self.discarding=False; self.rejected=0

    def feed(self, data: bytes):
        messages=[]
        for b in data:
            if b==10:
                if self.discarding:
                    self.discarding=False; self.buffer.clear(); continue
                line=bytes(self.buffer).strip(); self.buffer.clear()
                if not line: continue
                try:
                    obj=json.loads(line.decode('utf-8'))
                    if isinstance(obj,dict) and isinstance(obj.get('type'),str): messages.append(obj)
                    else: self.rejected+=1
                except (UnicodeError,ValueError,RecursionError): self.rejected+=1
            elif not self.discarding:
                if len(self.buffer)>=self.limit:
                    self.buffer.clear();self.discarding=True;self.rejected+=1
                else:self.buffer.append(b)
        return messages

def encode(message: dict)->bytes:
    payload=json.dumps(message,separators=(',',':'),ensure_ascii=True).encode('ascii')
    if len(payload)>MAX_LINE: raise ValueError('Protocol message exceeds 8192 bytes.')
    return payload+b'\n'

class EventGate:
    """Accept only a new event from the currently synchronized device profile."""
    def __init__(self): self.boot=None;self.last_seq=-1
    def reset(self, boot): self.boot=boot;self.last_seq=-1
    def accepts(self,msg,profile_id):
        seq=msg.get('seq'); index=msg.get('id')
        valid=(msg.get('type')=='press' and msg.get('boot')==self.boot and msg.get('profile')==profile_id
               and type(seq) is int and seq>self.last_seq and type(index) is int and 0<=index<6
               and msg.get('trigger') in ('tap','hold'))
        if valid:self.last_seq=seq
        return valid
