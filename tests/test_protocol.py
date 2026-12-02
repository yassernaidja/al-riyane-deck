from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'desktop'))
from deck.protocol import *

class ProtocolTests(unittest.TestCase):
    def test_fragmented_frame(self):
        parser=JsonLines();self.assertEqual(parser.feed(b'{"type":"po'),[])
        self.assertEqual(parser.feed(b'ng"}\n'),[{'type':'pong'}])
    def test_multiple_frames_and_boot_noise(self):
        p=JsonLines();self.assertEqual(p.feed(b'ets Jun 8 2016\r\n{"type":"hello"}\n{"type":"pong"}\n'),[{'type':'hello'},{'type':'pong'}]);self.assertEqual(p.rejected,1)
    def test_overlong_frame_recovers(self):
        p=JsonLines(20);self.assertEqual(p.feed(b'x'*100+b'\n{"type":"pong"}\n'),[{'type':'pong'}]);self.assertEqual(p.rejected,1)
    def test_no_unbounded_buffer(self):
        p=JsonLines(32);p.feed(b'x'*100000);self.assertLessEqual(len(p.buffer),32)
    def test_non_objects_rejected(self):
        p=JsonLines();self.assertEqual(p.feed(b'[]\nnull\ntrue\n{"x":1}\n'),[]);self.assertEqual(p.rejected,4)
    def test_invalid_utf8_rejected(self):
        p=JsonLines();self.assertEqual(p.feed(b'\xff\n'),[])
    def test_encode_roundtrip(self):
        packet={'type':'config','label':'Test'};self.assertEqual(JsonLines().feed(encode(packet)),[packet])
    def test_encode_limit(self):
        with self.assertRaises(ValueError):encode({'type':'test','data':'x'*9000})
    def test_gate_duplicate_and_wrong_profile(self):
        gate=EventGate();gate.reset('boot');p={'type':'press','id':0,'trigger':'tap','seq':1,'boot':'boot','profile':'creator'}
        self.assertTrue(gate.accepts(p,'creator'));self.assertFalse(gate.accepts(p,'creator'))
        p['seq']=2;self.assertFalse(gate.accepts(p,'focus'));self.assertTrue(gate.accepts(p,'creator'))
    def test_gate_rejects_invalid_fields(self):
        p={'type':'press','id':0,'trigger':'tap','seq':1,'boot':'boot','profile':'creator'}
        for key,value in [('id',True),('id',6),('id',-1),('trigger','double'),('boot','other'),('seq',True),('seq','1')]:
            gate=EventGate();gate.reset('boot')
            with self.subTest(key=key,value=value):self.assertFalse(gate.accepts({**p,key:value},'creator'))
    def test_new_boot_resets_sequence(self):
        gate=EventGate();gate.reset('a');gate.last_seq=100;gate.reset('b')
        self.assertTrue(gate.accepts({'type':'press','id':1,'trigger':'hold','seq':1,'boot':'b','profile':'creator'},'creator'))
