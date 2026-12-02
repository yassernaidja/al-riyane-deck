import json
import os
from pathlib import Path
import queue
import sys
import time
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'desktop'))
from deck.serial_io import SerialWorker,PosixSerial
from deck.protocol import encode

class FakeSerial:
    def __init__(self,port):self.incoming=queue.Queue();self.writes=[];self.closed=False
    def read(self,size=4096):
        try:return self.incoming.get(timeout=.02)
        except queue.Empty:return b''
    def write(self,data):
        obj=json.loads(data);self.writes.append(obj)
        if obj['type']=='hello':self.incoming.put(encode({'type':'hello','product':'al-riyane-deck','protocol':1,'boot':'test'}))
        if obj['type']=='ping':self.incoming.put(encode({'type':'pong'}))
        if obj['type']=='config':self.incoming.put(encode({'type':'ack','request':obj['request']}))
    def close(self):self.closed=True

class SerialTests(unittest.TestCase):
    def test_handshake_config_ack_and_close(self):
        events=queue.Queue();fake=FakeSerial('test');worker=SerialWorker('test',events,factory=lambda port:fake);worker.start()
        try:
            online=False;end=time.monotonic()+2
            while time.monotonic()<end:
                e=events.get(timeout=1)
                if e.get('state')=='online':online=True;break
            self.assertTrue(online);worker.send({'type':'config','request':'123'})
            ack=False
            while time.monotonic()<end:
                e=events.get(timeout=1)
                if e.get('message',{}).get('type')=='ack':ack=e['message']['request']=='123';break
            self.assertTrue(ack);self.assertTrue(all(e.get('type') in ('hello','ping','config') for e in fake.writes))
        finally:worker.stop();worker.join(2)
        self.assertTrue(fake.closed);self.assertFalse(worker.is_alive())
    def test_wrong_product_rejected(self):
        class WrongSerial(FakeSerial):
            def write(self,data):self.incoming.put(encode({'type':'hello','product':'other','protocol':1}))
        events=queue.Queue();worker=SerialWorker('test',events,factory=WrongSerial);worker.start()
        try:
            while True:
                event=events.get(timeout=2)
                if event.get('state')=='offline':break
            self.assertIn('not a compatible',event['detail'])
        finally:worker.stop();worker.join(2)
    @unittest.skipIf(os.name=='nt','POSIX pseudo-terminal integration test.')
    def test_real_posix_serial_read_write(self):
        import pty
        master,slave=pty.openpty();port=os.ttyname(slave);conn=PosixSerial(port)
        try:
            os.write(master,b'{"type":"pong"}\n');self.assertEqual(conn.read(),b'{"type":"pong"}\n')
            conn.write(b'test\n');self.assertEqual(os.read(master,5),b'test\n')
        finally:conn.close();os.close(master);os.close(slave)
