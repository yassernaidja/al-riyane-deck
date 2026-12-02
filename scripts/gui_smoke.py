#!/usr/bin/env python3
"""Exercise the real Tk UI without hardware or real computer actions.

Linux: xvfb-run -a python scripts/gui_smoke.py
Optional screenshot: add --screenshot PATH (development-only Pillow required).
"""
from pathlib import Path
import argparse
import copy
import sys
import tempfile
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'desktop'))
from deck.ui import DeckApp

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--screenshot',type=Path);args=parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        app=DeckApp(demo=True,config_path=Path(directory)/'test.json');app.update()
        assert len(app.tile_bounds)==6
        app.selected=2;app.load_button();assert app.label_var.get()=='Play / pause'
        app.label_var.set('Music');app.update();assert app.current_button()['label']=='Music' and app.dirty
        app.set_color('#E0465F');assert app.current_button()['color']=='#E0465F'
        app.save_sync();assert app.path.is_file() and not app.dirty
        app.dry_run()
        for _ in range(5):app.update();time.sleep(.1)
        assert 'not executed' in app.log_box.get('1.0','end')
        # A user stop must cancel an internal profile-switch rearm request.
        app.pending['test']={'rearm':True};app.disarm();assert not app.pending['test']['rearm'];app.pending.clear()
        # Unsolicited events from a stale serial worker must never update the app.
        old=copy.deepcopy(app.config);app.handle_event({'kind':'message','source':'stale','message':{'type':'hello','boot':'stale'}});assert old==app.config
        print('GUI smoke: selection, edit, save, dry-run, emergency stop, and stale-event guard passed.')
        if args.screenshot:
            from deck.model import default_config
            app.config=default_config();app.selected=0;app.load_profiles();app.load_button();app.update()
            from PIL import ImageGrab
            args.screenshot.parent.mkdir(parents=True,exist_ok=True)
            ImageGrab.grab(bbox=(app.winfo_rootx(),app.winfo_rooty(),app.winfo_rootx()+app.winfo_width(),app.winfo_rooty()+app.winfo_height())).save(args.screenshot)
        app.dirty=False;app.close()
if __name__=='__main__':main()
