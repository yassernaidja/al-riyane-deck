"""Entry point. Source mode: python desktop/main.py. Windows is the automation target."""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import sys
import traceback

def main():
    parser=argparse.ArgumentParser(description='Al-Riyane Deck Studio')
    parser.add_argument('--demo',action='store_true',help='Preview the editor without opening serial ports.')
    parser.add_argument('--config',type=Path,help='Use an explicit configuration file (development/testing).')
    args=parser.parse_args()
    if os.name=='nt':
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('AlRiyaneDeck.Studio.1')
        except (AttributeError,OSError):pass
    from deck.ui import DeckApp
    app=DeckApp(demo=args.demo,config_path=args.config);app.mainloop()

if __name__=='__main__':
    try:main()
    except Exception:
        error=traceback.format_exc();print(error,file=sys.stderr)
        try:
            from deck.model import config_directory
            log=config_directory()/'startup-error.log';log.parent.mkdir(parents=True,exist_ok=True);log.write_text(error,encoding='utf-8')
            import tkinter as tk
            from tkinter import messagebox
            root=tk.Tk();root.withdraw();messagebox.showerror('Al-Riyane Deck could not start',f'A startup error was recorded at:\n{log}\n\n{error.splitlines()[-1]}');root.destroy()
        except Exception:pass
        sys.exit(1)
