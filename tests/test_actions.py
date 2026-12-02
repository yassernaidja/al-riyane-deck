import os
from pathlib import Path
import queue
import sys
import threading
import time
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'desktop'))
from deck.actions import ActionRunner,WindowsInput

class FakeInput:
    def __init__(self):self.calls=[]
    def hotkey(self,value,cancel):self.calls.append(('hotkey',value))
    def media(self,value,cancel):self.calls.append(('media',value))
    def text(self,value,cancel):self.calls.append(('text',value))

class ActionTests(unittest.TestCase):
    def setUp(self):self.events=queue.Queue();self.fake=FakeInput();self.runner=ActionRunner(self.events,input_factory=lambda:self.fake);self.runner.start()
    def tearDown(self):self.runner.shutdown();self.runner.join(1)
    def wait_finished(self,timeout=2):
        end=time.monotonic()+timeout;messages=[]
        while time.monotonic()<end:
            try:event=self.events.get(timeout=.05);messages.append(event)
            except queue.Empty:continue
            if event.get('text','').startswith(('Finished:','Canceled:')):return messages
        self.fail('Action runner did not finish.')
    def test_actions_in_order(self):
        self.runner.submit([{'type':'hotkey','value':'ctrl+c'},{'type':'delay','ms':10},{'type':'media','value':'mute'}],'Test')
        self.wait_finished();self.assertEqual(self.fake.calls,[('hotkey','ctrl+c'),('media','mute')])
    def test_dry_run_executes_nothing(self):
        self.runner.submit([{'type':'text','value':'private text'},{'type':'url','value':'https://example.com'}],'Test',dry_run=True)
        messages=self.wait_finished();self.assertEqual(self.fake.calls,[]);self.assertNotIn('private text',str(messages));self.assertNotIn('https://',str(messages))
    def test_cancel_interrupts_delay(self):
        self.runner.submit([{'type':'delay','ms':10000},{'type':'text','value':'should not type'}],'Cancel')
        self.events.get(timeout=1);self.runner.stop_all();self.wait_finished();self.assertEqual(self.fake.calls,[])
    def test_queued_actions_canceled(self):
        self.runner.submit([{'type':'delay','ms':10000}],'Wait');self.events.get(timeout=1)
        self.runner.submit([{'type':'text','value':'no'}],'Queued');self.runner.stop_all();time.sleep(.15);self.assertEqual(self.fake.calls,[])
    def test_profile_switch_emits_event(self):
        self.runner.submit([{'type':'profile','value':'focus'}],'Profile');messages=self.wait_finished()
        self.assertTrue(any(e.get('kind')=='switch_profile' and e.get('profile')=='focus' for e in messages))
    def test_submit_copies_actions(self):
        actions=[{'type':'text','value':'original'}];self.runner.submit(actions,'Snapshot',delay=.05);actions[0]['value']='changed';self.wait_finished()
        self.assertEqual(self.fake.calls,[('text','original')])
    @unittest.skipUnless(os.name=='nt','Win32 INPUT layout is tested on Windows CI, not Linux.')
    def test_windows_input_layout(self):
        import ctypes
        backend=WindowsInput();self.assertEqual(ctypes.sizeof(backend.Input),40 if ctypes.sizeof(ctypes.c_void_p)==8 else 28)
