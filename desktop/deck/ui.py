"""Native, dependency-free Tk desktop editor for Al-Riyane Deck."""
from __future__ import annotations
import copy
import json
import os
from pathlib import Path
import queue
import sys
import time
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, colorchooser, simpledialog
import uuid
from . import __version__
from .model import (ICONS,COLORS,MEDIA,ACTION_TYPES,ValidationError,active_profile,action_summary,
                    config_directory,default_config,device_config,duplicate_profile,read_config,
                    validate_action,validate_config,write_config)
from .protocol import EventGate
from .serial_io import SerialWorker,list_ports
from .actions import ActionRunner,PanicWatcher

BG='#111114';SURFACE='#19191E';RAISED='#222228';BORDER='#343139';TEXT='#F4F1F7';MUTED='#A5A0AC';PINK='#E0465F';PURPLE='#5A388C';GREEN='#79D5B0';AMBER='#EDBE7B'
FONT='Segoe UI' if os.name=='nt' else 'DejaVu Sans'
ASSETS=Path(__file__).resolve().parents[1]/'assets'
BITS=json.loads(Path(__file__).with_name('icon_data.json').read_text())

def blend(a,b=BG,t=.30):
    ca=tuple(int(a[i:i+2],16) for i in (1,3,5));cb=tuple(int(b[i:i+2],16) for i in (1,3,5))
    return '#'+''.join(f'{round(x*t+y*(1-t)):02x}' for x,y in zip(ca,cb))

def label(parent,text,size=10,color=TEXT,bg=None,bold=False,**kwargs):
    return tk.Label(parent,text=text,font=(FONT,size,'bold' if bold else 'normal'),fg=color,bg=bg or parent.cget('bg'),**kwargs)

def button(parent,text,command,primary=False,danger=False,**kwargs):
    bg=PINK if primary else RAISED
    b=tk.Button(parent,text=text,command=command,font=(FONT,10,'bold'),bg=bg,fg=TEXT if not danger else '#F390A4',activebackground=PURPLE,activeforeground=TEXT,disabledforeground=MUTED,relief='flat',bd=0,highlightthickness=1,highlightbackground=BORDER,padx=12,pady=8,cursor='hand2',**kwargs)
    return b

def entry(parent,var=None):
    return tk.Entry(parent,textvariable=var,font=(FONT,11),bg=BG,fg=TEXT,insertbackground=TEXT,selectbackground=PURPLE,relief='flat',bd=0,highlightthickness=1,highlightbackground=BORDER,highlightcolor=PINK)

def round_rect(canvas,x1,y1,x2,y2,r=12,**kw):
    return canvas.create_polygon(x1+r,y1,x2-r,y1,x2,y1,x2,y1+r,x2,y2-r,x2,y2,x2-r,y2,x1+r,y2,x1,y2,x1,y2-r,x1,y1+r,x1,y1,smooth=True,**kw)

class ActionDialog(tk.Toplevel):
    def __init__(self,parent,profiles,action=None):
        super().__init__(parent);self.result=None;self.profiles=profiles
        self.title('Configure action');self.configure(bg=SURFACE);self.geometry('560x540');self.resizable(False,False);self.transient(parent);self.grab_set()
        self.kind=tk.StringVar(value=(action or {}).get('type','hotkey'))
        label(self,'Configure action',20,bold=True).pack(anchor='w',padx=24,pady=(22,12))
        row=tk.Frame(self,bg=SURFACE);row.pack(fill='x',padx=24)
        label(row,'ACTION TYPE',9,MUTED,bold=True).pack(anchor='w',pady=(0,6))
        cb=ttk.Combobox(row,textvariable=self.kind,values=ACTION_TYPES,state='readonly');cb.pack(fill='x');cb.bind('<<ComboboxSelected>>',lambda e:self.render())
        footer=tk.Frame(self,bg=SURFACE);footer.pack(side='bottom',fill='x',padx=24,pady=(8,20))
        button(footer,'Cancel',self.destroy).pack(side='right');button(footer,'Save action',self.save,primary=True).pack(side='right',padx=(0,8))
        self.content=tk.Frame(self,bg=SURFACE);self.content.pack(fill='both',expand=True,padx=24,pady=14)
        self.initial=action or {};self.render()
        self.bind('<Escape>',lambda e:self.destroy());self.protocol('WM_DELETE_WINDOW',self.destroy)
    def render(self):
        for w in self.content.winfo_children():w.destroy()
        kind=self.kind.get();initial=self.initial if self.initial.get('type')==kind else {}
        hints={
            'hotkey':'Modifiers first, one key last. Example: ctrl+shift+m.\nConfigure matching hotkeys in OBS, Discord, or your target app.',
            'text':'Types into the currently focused window using Unicode input.\nAvoid saving passwords, secrets, or sensitive personal data.',
            'media':'Controls the Windows media session or system volume.',
            'url':'Open an http:// or https:// address in your default browser.',
            'app':'Launch a local Windows .exe. No command shell or script\ninterpreter is automatically added.',
            'delay':'Pause this sequence for 0–10000 milliseconds.',
            'profile':'Switch the deck to another profile. This must be the\nlast action in a multi-step sequence.'}
        label(self.content,hints[kind],10,MUTED,justify='left',wraplength=510).pack(anchor='w',pady=(0,15))
        if kind=='text':
            self.text=tk.Text(self.content,height=7,bg=BG,fg=TEXT,insertbackground=TEXT,font=(FONT,11),relief='flat',wrap='word',padx=10,pady=8)
            self.text.pack(fill='both',expand=True);self.text.insert('1.0',initial.get('value',''))
        elif kind in ('media','profile'):
            values=list(MEDIA) if kind=='media' else [p['name']+'  ['+p['id']+']' for p in self.profiles]
            self.value=tk.StringVar(value=initial.get('value',values[0]))
            if kind=='profile':self.value.set(next((p['name']+'  ['+p['id']+']' for p in self.profiles if p['id']==initial.get('value')),values[0]))
            ttk.Combobox(self.content,textvariable=self.value,values=values,state='readonly').pack(fill='x',ipady=5)
        else:
            self.value=tk.StringVar(value=str(initial.get('ms',250) if kind=='delay' else initial.get('value','')))
            field=entry(self.content,self.value);field.pack(fill='x',ipady=9);field.focus_set()
            if kind=='app':
                button(self.content,'Browse .exe',lambda:self.value.set(filedialog.askopenfilename(parent=self,filetypes=[('Windows application','*.exe')]) or self.value.get())).pack(anchor='w',pady=8)
                label(self.content,'Arguments (JSON string array, for example ["--new-window"])',9,MUTED).pack(anchor='w')
                self.args=tk.StringVar(value=json.dumps(initial.get('args',[])));entry(self.content,self.args).pack(fill='x',ipady=7,pady=6)
    def save(self):
        try:
            kind=self.kind.get();a={'type':kind}
            if kind=='text':a['value']=self.text.get('1.0','end-1c')
            elif kind=='delay':a['ms']=int(self.value.get())
            elif kind=='profile':a['value']=self.value.get().rsplit('[',1)[1].rstrip(']')
            else:a['value']=self.value.get()
            if kind=='app':a['args']=json.loads(self.args.get())
            self.result=validate_action(a,{p['id'] for p in self.profiles});self.destroy()
        except (ValueError,KeyError,IndexError) as exc:messagebox.showerror('Check this action',str(exc),parent=self)

class DeckApp(tk.Tk):
    def __init__(self,demo=False,config_path=None):
        super().__init__();self.title('Al-Riyane Deck Studio');self.geometry('1320x860');self.minsize(1140,760);self.configure(bg=BG)
        self.demo=demo;self.path=config_path or config_directory()/'profiles.json';self.events=queue.Queue()
        self.config=default_config();load_error=None
        if not demo and self.path.exists():
            try:self.config=read_config(self.path)
            except (OSError,ValueError) as exc:load_error=str(exc)
        self.selected=0;self.trigger=tk.StringVar(value='tap');self.worker=None;self.online=False;self.armed=False
        self.calibrated=False;self.synced=None;self.pending={};self.request=0;self.gate=EventGate();self.dirty=False;self.loading=False
        self.runner=ActionRunner(self.events);self.runner.start();self.panic=PanicWatcher(self.events);self.panic.start()
        self.icons={};self.logo=tk.PhotoImage(file=str(ASSETS/'logo-64.png'));self.small_logo=self.logo.subsample(2,2)
        self.iconphoto(True,self.logo)
        self.style=ttk.Style(self);self.style.theme_use('clam')
        self.style.configure('TCombobox',fieldbackground=BG,background=RAISED,foreground=TEXT,arrowcolor=MUTED,bordercolor=BORDER,lightcolor=BORDER,darkcolor=BORDER,padding=7,font=(FONT,10))
        self.style.map('TCombobox',fieldbackground=[('readonly',BG)],foreground=[('readonly',TEXT)],selectbackground=[('readonly',BG)],selectforeground=[('readonly',TEXT)])
        self.option_add('*TCombobox*Listbox.background',BG);self.option_add('*TCombobox*Listbox.foreground',TEXT);self.option_add('*TCombobox*Listbox.selectBackground',PURPLE)
        self.make_ui();self.load_profiles();self.load_button();self.refresh_ports();self.bind('<Control-s>',lambda e:self.save_sync());self.bind('<Escape>',lambda e:self.disarm())
        self.protocol('WM_DELETE_WINDOW',self.close);self.after(80,self.pump)
        self.log('Demo preview. No physical device is connected.' if demo else 'Ready. Connect your deck, review the actions, then arm it.')
        self.log('Mic / record defaults are example shortcuts. Match them in your target application.')
        if load_error:self.after(200,lambda:messagebox.showwarning('Configuration not loaded','Your saved file was preserved. Defaults are shown.\n\n'+load_error,parent=self))
    def make_ui(self):
        self.grid_columnconfigure(1,weight=1);self.grid_rowconfigure(0,weight=1)
        sidebar=tk.Frame(self,bg=SURFACE,width=214);sidebar.grid(row=0,column=0,sticky='nsew');sidebar.grid_propagate(False)
        side=tk.Frame(sidebar,bg=SURFACE);side.pack(fill='both',expand=True,padx=18,pady=24)
        tk.Label(side,image=self.logo,bg=SURFACE).pack(anchor='w')
        label(side,'Al-Riyane',19,bold=True).pack(anchor='w',pady=(9,0));label(side,'DECK STUDIO',8,MUTED).pack(anchor='w',pady=(4,28))
        label(side,'PROFILES',9,MUTED,bold=True).pack(anchor='w',pady=(0,10))
        self.profiles_box=tk.Listbox(side,bg=SURFACE,fg=TEXT,selectbackground=PURPLE,selectforeground=TEXT,font=(FONT,11),height=5,bd=0,highlightthickness=0,activestyle='none',exportselection=False)
        self.profiles_box.pack(fill='x');self.profiles_box.bind('<<ListboxSelect>>',self.select_profile)
        row=tk.Frame(side,bg=SURFACE);row.pack(fill='x',pady=(10,4))
        button(row,'+ New',self.new_profile).pack(side='left');button(row,'Copy',self.copy_profile).pack(side='right')
        row=tk.Frame(side,bg=SURFACE);row.pack(fill='x',pady=(0,20))
        button(row,'Rename',self.rename_profile).pack(side='left');button(row,'Delete',self.delete_profile,danger=True).pack(side='right')
        tk.Frame(side,bg=BORDER,height=1).pack(fill='x',pady=(0,20));label(side,'DEVICE CONNECTION',9,MUTED,bold=True).pack(anchor='w')
        self.connection_label=label(side,'Not connected',11,AMBER);self.connection_label.pack(anchor='w',pady=(9,12))
        self.port_var=tk.StringVar();self.port_combo=ttk.Combobox(side,textvariable=self.port_var,state='readonly',width=16);self.port_combo.pack(fill='x')
        self.connect_btn=button(side,'Connect via USB',self.toggle_connect);self.connect_btn.pack(fill='x',pady=(10,5))
        button(side,'Refresh ports',self.refresh_ports).pack(fill='x',pady=(0,14))
        self.calibrate_btn=button(side,'Calibrate touch',self.calibrate);self.calibrate_btn.pack(fill='x')
        footer=tk.Frame(side,bg=SURFACE);footer.pack(side='bottom',fill='x')
        row=tk.Frame(footer,bg=SURFACE);row.pack(fill='x')
        button(row,'Import',self.import_config).pack(side='left');button(row,'Export',self.export_config).pack(side='right')
        label(footer,'USB serial · Local profiles',9,MUTED,justify='left').pack(anchor='w',pady=(18,6));label(footer,'v'+__version__+'  •  Windows companion',8,MUTED).pack(anchor='w')
        main=tk.Frame(self,bg=BG);main.grid(row=0,column=1,sticky='nsew',padx=26,pady=24);main.grid_columnconfigure(0,weight=1);main.grid_rowconfigure(1,weight=1)
        header=tk.Frame(main,bg=BG);header.grid(row=0,column=0,sticky='ew',pady=(0,22));header.grid_columnconfigure(0,weight=1)
        label(header,'AL-RIYANE DECK',9,PINK,bold=True).grid(row=0,column=0,sticky='w')
        label(header,'Deck editor',25,bold=True).grid(row=1,column=0,sticky='w',pady=(5,4))
        label(header,'Select a key to edit its appearance and actions.',11,MUTED).grid(row=2,column=0,sticky='w')
        controls=tk.Frame(header,bg=BG);controls.grid(row=0,column=1,rowspan=3,sticky='e')
        self.arm_btn=button(controls,'○  Disarmed',self.toggle_arm);self.arm_btn.pack(side='left',padx=(0,8));button(controls,'STOP',self.disarm,danger=True).pack(side='left')
        body=tk.Frame(main,bg=BG);body.grid(row=1,column=0,sticky='nsew');body.grid_columnconfigure(0,weight=1);body.grid_columnconfigure(1,minsize=338);body.grid_rowconfigure(0,weight=1)
        left=tk.Frame(body,bg=BG);left.grid(row=0,column=0,sticky='nsew',padx=(0,22));left.grid_columnconfigure(0,weight=1);left.grid_rowconfigure(4,weight=1)
        preview_head=tk.Frame(left,bg=BG);preview_head.grid(row=0,column=0,sticky='ew',pady=(0,8))
        self.profile_title=label(preview_head,'Creator studio',15,bold=True);self.profile_title.pack(side='left');label(preview_head,'3 × 2  /  TOUCH',8,MUTED).pack(side='right')
        self.canvas=tk.Canvas(left,bg=BG,highlightthickness=0,height=340);self.canvas.grid(row=1,column=0,sticky='ew');self.canvas.bind('<Configure>',lambda e:self.draw_deck());self.canvas.bind('<ButtonPress-1>',self.deck_down);self.canvas.bind('<ButtonRelease-1>',self.deck_up)
        label(left,'Select a key to edit. Drag one key onto another to swap.',9,MUTED).grid(row=2,column=0,sticky='w',pady=(8,16))
        bright=tk.Frame(left,bg=SURFACE,padx=16,pady=10);bright.grid(row=3,column=0,sticky='ew',pady=(0,18))
        label(bright,'DISPLAY BRIGHTNESS',9,MUTED,bold=True).pack(side='left')
        self.brightness_var=tk.IntVar(value=self.config['brightness']);self.brightness_scale=tk.Scale(bright,variable=self.brightness_var,from_=15,to=100,orient='horizontal',bg=SURFACE,fg=TEXT,troughcolor=BORDER,activebackground=PINK,highlightthickness=0,bd=0,length=170,font=(FONT,9),command=self.change_brightness);self.brightness_scale.pack(side='right')
        activity=tk.Frame(left,bg=SURFACE,padx=16,pady=12);activity.grid(row=4,column=0,sticky='nsew');label(activity,'ACTIVITY',9,MUTED,bold=True).pack(anchor='w',pady=(0,8))
        self.log_box=tk.Text(activity,height=6,bg=SURFACE,fg=MUTED,relief='flat',bd=0,font=(FONT,9),wrap='word',state='disabled',highlightthickness=0);self.log_box.pack(fill='both',expand=True)
        label(left,'Emergency stop: Ctrl + Alt + F12  •  Close Studio to stop all macros.',8,MUTED).grid(row=5,column=0,sticky='w',pady=(12,0))
        inspector=tk.Frame(body,bg=SURFACE,width=338,padx=18,pady=18);inspector.grid(row=0,column=1,sticky='nsew');inspector.grid_propagate(False);inspector.grid_columnconfigure(0,weight=1);inspector.grid_rowconfigure(10,weight=1)
        self.key_title=label(inspector,'KEY 01',9,PINK,bold=True);self.key_title.grid(row=0,column=0,sticky='w',pady=(0,7))
        label(inspector,'Key settings',19,bold=True).grid(row=1,column=0,sticky='w',pady=(0,16))
        self.label_var=tk.StringVar();self.label_var.trace_add('write',self.change_label)
        field=tk.Frame(inspector,bg=SURFACE);field.grid(row=2,column=0,sticky='ew');label(field,'LABEL  /  MAX 12 CHARACTERS',8,MUTED,bold=True).pack(anchor='w',pady=(0,6));entry(field,self.label_var).pack(fill='x',ipady=8)
        field=tk.Frame(inspector,bg=SURFACE);field.grid(row=3,column=0,sticky='ew',pady=(12,0));label(field,'ICON',8,MUTED,bold=True).pack(anchor='w',pady=(0,6))
        row=tk.Frame(field,bg=SURFACE);row.pack(fill='x');self.icon_var=tk.StringVar();cb=ttk.Combobox(row,textvariable=self.icon_var,values=ICONS,state='readonly',width=15);cb.pack(side='left',fill='x',expand=True);cb.bind('<<ComboboxSelected>>',self.change_icon);button(row,'PNG',self.custom_icon).pack(side='right',padx=(7,0))
        field=tk.Frame(inspector,bg=SURFACE);field.grid(row=4,column=0,sticky='ew',pady=(12,0));label(field,'ACCENT COLOR',8,MUTED,bold=True).pack(anchor='w',pady=(0,7))
        swatches=tk.Frame(field,bg=SURFACE);swatches.pack(fill='x')
        for c in COLORS:tk.Button(swatches,bg=c,activebackground=c,width=2,bd=0,highlightthickness=0,cursor='hand2',command=lambda color=c:self.set_color(color)).pack(side='left',padx=(0,6),ipady=4)
        button(swatches,'+',self.pick_color).pack(side='right',ipady=0)
        self.color_var=tk.StringVar();ce=entry(field,self.color_var);ce.pack(fill='x',ipady=5,pady=(8,0));ce.bind('<Return>',lambda e:self.set_color(self.color_var.get()));ce.bind('<FocusOut>',lambda e:self.set_color(self.color_var.get(),quiet=True))
        trigger_row=tk.Frame(inspector,bg=SURFACE);trigger_row.grid(row=5,column=0,sticky='ew',pady=(16,6))
        for text,value in [('Tap','tap'),('Hold · 0.7s','hold')]:
            tk.Radiobutton(trigger_row,text=text,variable=self.trigger,value=value,command=self.load_actions,indicatoron=False,font=(FONT,10,'bold'),bg=RAISED,fg=TEXT,selectcolor=PURPLE,activebackground=PURPLE,activeforeground=TEXT,bd=0,padx=16,pady=8,highlightthickness=0).pack(side='left',fill='x',expand=True,padx=1)
        label(inspector,'ACTION SEQUENCE',8,MUTED,bold=True).grid(row=6,column=0,sticky='w',pady=(6,6))
        self.action_box=tk.Listbox(inspector,bg=BG,fg=TEXT,selectbackground=PURPLE,selectforeground=TEXT,font=(FONT,9),bd=0,highlightthickness=1,highlightbackground=BORDER,height=4,activestyle='none',exportselection=False);self.action_box.grid(row=7,column=0,sticky='ew',ipady=4);self.action_box.bind('<Double-Button-1>',lambda e:self.edit_action())
        tools=tk.Frame(inspector,bg=SURFACE);tools.grid(row=8,column=0,sticky='ew',pady=(6,0))
        for title,fn in [('+ Add',self.add_action),('Edit',self.edit_action),('↑',lambda:self.move_action(-1)),('↓',lambda:self.move_action(1)),('×',self.remove_action)]:button(tools,title,fn).pack(side='left',padx=(0,4))
        tests=tk.Frame(inspector,bg=SURFACE);tests.grid(row=9,column=0,sticky='ew',pady=(10,0));button(tests,'Dry run',self.dry_run).pack(side='left',fill='x',expand=True);button(tests,'Run in 3s',self.live_test).pack(side='left',fill='x',expand=True,padx=(6,0))
        bottom=tk.Frame(inspector,bg=SURFACE);bottom.grid(row=11,column=0,sticky='ew',pady=(15,0));self.save_btn=button(bottom,'Save & sync to deck',self.save_sync,primary=True);self.save_btn.pack(fill='x');self.save_status=label(bottom,'Local profile · no device',8,MUTED);self.save_status.pack(pady=(8,0))
    def current_button(self):return active_profile(self.config)['buttons'][self.selected]
    def log(self,text):
        self.log_box.configure(state='normal');self.log_box.insert('end',time.strftime('%H:%M:%S')+'  '+str(text)+'\n')
        if int(self.log_box.index('end-1c').split('.')[0])>180:self.log_box.delete('1.0','30.0')
        self.log_box.see('end');self.log_box.configure(state='disabled')
    def mark_dirty(self):
        if self.loading:return
        self.dirty=True;self.disarm(quiet=True);self.save_status.configure(text='Unsaved changes · save to apply',fg=AMBER);self.draw_deck()
    def load_profiles(self):
        self.loading=True;self.profiles_box.delete(0,'end')
        for i,p in enumerate(self.config['profiles']):
            self.profiles_box.insert('end',p['name'])
            if p['id']==self.config['active_profile']:self.profiles_box.selection_set(i);self.profiles_box.activate(i)
        self.loading=False;self.profile_title.configure(text=active_profile(self.config)['name'])
    def select_profile(self,event=None):
        if self.loading or not self.profiles_box.curselection():return
        p=self.config['profiles'][self.profiles_box.curselection()[0]]
        if p['id']==self.config['active_profile']:return
        self.disarm(quiet=True);self.config['active_profile']=p['id'];self.selected=0;self.load_profiles();self.load_button();self.mark_dirty()
    def switch_profile(self,pid):
        if not any(p['id']==pid for p in self.config['profiles']):return
        rearm=self.armed;self.disarm(quiet=True);self.config['active_profile']=pid;self.selected=0;self.load_profiles();self.load_button();self.save_sync(rearm=rearm)
    def new_profile(self):
        name=simpledialog.askstring('New profile','Profile name (18 English/ASCII characters maximum):',parent=self)
        if name is None:return
        draft=copy.deepcopy(self.config);p=copy.deepcopy(active_profile(draft));p['id']=uuid.uuid4().hex[:12];p['name']=name
        for b in p['buttons']:b['tap']=[];b['hold']=[]
        draft['profiles'].append(p);draft['active_profile']=p['id'];self.accept_edit(draft)
    def copy_profile(self):
        try:self.accept_edit(duplicate_profile(self.config,self.config['active_profile']))
        except ValidationError as exc:messagebox.showerror('Cannot copy profile',str(exc),parent=self)
    def rename_profile(self):
        name=simpledialog.askstring('Rename profile','Profile name:',initialvalue=active_profile(self.config)['name'],parent=self)
        if name is None:return
        draft=copy.deepcopy(self.config);active_profile(draft)['name']=name;self.accept_edit(draft)
    def delete_profile(self):
        if len(self.config['profiles'])==1:messagebox.showinfo('Keep one profile','At least one profile is required.',parent=self);return
        if not messagebox.askyesno('Delete profile','Delete this profile? Any actions that switch to it will also be removed.',parent=self):return
        pid=self.config['active_profile'];draft=copy.deepcopy(self.config);draft['profiles']=[p for p in draft['profiles'] if p['id']!=pid];draft['active_profile']=draft['profiles'][0]['id']
        for p in draft['profiles']:
            for b in p['buttons']:
                for trigger in ('tap','hold'):b[trigger]=[a for a in b[trigger] if not(a['type']=='profile' and a['value']==pid)]
        self.accept_edit(draft)
    def accept_edit(self,draft):
        try:self.config=validate_config(draft);self.selected=0;self.load_profiles();self.load_button();self.mark_dirty()
        except ValidationError as exc:messagebox.showerror('Check profile',str(exc),parent=self)
    def load_button(self):
        self.loading=True;b=self.current_button();self.label_var.set(b['label']);self.icon_var.set(b['icon']);self.color_var.set(b['color']);self.key_title.configure(text=f'KEY {self.selected+1:02d}'+('  /  CUSTOM ICON' if b['bitmap'] else ''))
        self.loading=False;self.load_actions();self.draw_deck()
    def load_actions(self):
        self.action_box.delete(0,'end')
        for i,a in enumerate(self.current_button()[self.trigger.get()]):self.action_box.insert('end',f'{i+1:02d}  {action_summary(a)}')
    def change_label(self,*args):
        if self.loading:return
        value=self.label_var.get()
        if len(value)>12 or any(ord(c)<32 or ord(c)>126 for c in value):
            self.loading=True;self.label_var.set(self.current_button()['label']);self.loading=False;self.bell();return
        self.current_button()['label']=value;self.mark_dirty()
    def change_icon(self,event=None):self.current_button()['icon']=self.icon_var.get();self.current_button()['bitmap']='';self.mark_dirty();self.load_button()
    def set_color(self,value,quiet=False):
        import re
        if not re.fullmatch(r'#[0-9a-fA-F]{6}',value or ''):
            if not quiet:messagebox.showerror('Invalid color','Use a six-digit hex color, such as #E0465F.',parent=self)
            self.color_var.set(self.current_button()['color']);return
        if value.upper()==self.current_button()['color']:return
        self.current_button()['color']=value.upper();self.color_var.set(value.upper());self.mark_dirty()
    def pick_color(self):
        value=colorchooser.askcolor(self.current_button()['color'],parent=self,title='Choose key accent')[1]
        if value:self.set_color(value)
    def custom_icon(self):
        path=filedialog.askopenfilename(parent=self,title='Import PNG icon',filetypes=[('PNG images','*.png')])
        if not path:return
        try:
            if Path(path).stat().st_size>2_000_000:raise ValueError('Use a PNG under 2 MB.')
            image=tk.PhotoImage(file=path)
            if image.width()>2048 or image.height()>2048:raise ValueError('Use an image no larger than 2048×2048.')
            # Fit into a 28×28 safe area. Alpha/luminance becomes a white icon.
            # Opaque white-background artwork should be removed before import.
            has_alpha=any(image.transparency_get(x,y) for x,y in [(0,0),(image.width()-1,0),(0,image.height()-1),(image.width()-1,image.height()-1)])
            scale=min(28/image.width(),28/image.height());w=max(1,round(image.width()*scale));h=max(1,round(image.height()*scale));ox=(32-w)//2;oy=(32-h)//2
            bits=bytearray(128)
            for y in range(h):
                for x in range(w):
                    sx=min(image.width()-1,int(x/scale));sy=min(image.height()-1,int(y/scale));rgb=image.get(sx,sy)
                    visible=not image.transparency_get(sx,sy)
                    if not has_alpha:visible=visible and (sum(rgb[:3])<600)
                    if visible:bits[(y+oy)*4+(x+ox)//8]|=1<<(7-(x+ox)%8)
            if not any(bits):raise ValueError('The image produced an empty icon. Use a transparent PNG or dark artwork on white.')
            self.current_button()['bitmap']=bits.hex();self.mark_dirty();self.load_button();self.log('Custom PNG converted to a 32×32 monochrome device icon.')
        except (OSError,ValueError,tk.TclError) as exc:messagebox.showerror('Could not import icon',str(exc),parent=self)
    def change_brightness(self,value=None):
        if self.loading:return
        n=self.brightness_var.get()
        if self.config['brightness']!=n:self.config['brightness']=n;self.mark_dirty()
    def action_index(self):
        sel=self.action_box.curselection();return sel[0] if sel else None
    def add_action(self):self.action_dialog(None)
    def edit_action(self):
        idx=self.action_index()
        if idx is not None:self.action_dialog(idx)
    def action_dialog(self,idx):
        actions=self.current_button()[self.trigger.get()]
        dlg=ActionDialog(self,self.config['profiles'],actions[idx] if idx is not None else None);self.wait_window(dlg)
        if dlg.result is None:return
        before=copy.deepcopy(actions)
        if idx is None:actions.append(dlg.result)
        else:actions[idx]=dlg.result
        try:validate_config(self.config)
        except ValidationError as exc:
            self.current_button()[self.trigger.get()]=before;messagebox.showerror('Check sequence',str(exc),parent=self);return
        self.load_actions();self.mark_dirty()
    def remove_action(self):
        idx=self.action_index()
        if idx is None:return
        self.current_button()[self.trigger.get()].pop(idx);self.load_actions();self.mark_dirty()
    def move_action(self,delta):
        idx=self.action_index();actions=self.current_button()[self.trigger.get()]
        if idx is None or not 0<=idx+delta<len(actions):return
        actions[idx],actions[idx+delta]=actions[idx+delta],actions[idx]
        try:validate_config(self.config)
        except ValidationError as exc:
            actions[idx],actions[idx+delta]=actions[idx+delta],actions[idx];messagebox.showerror('Check sequence',str(exc),parent=self);return
        self.load_actions();self.action_box.selection_set(idx+delta);self.mark_dirty()
    def icon(self,b):
        bits=b['bitmap'] or BITS[b['icon']]
        if bits not in self.icons:
            if len(self.icons)>100:self.icons.clear()
            image=tk.PhotoImage(width=32,height=32);raw=bytes.fromhex(bits)
            for y in range(32):
                for x in range(32):
                    if raw[y*4+x//8]&(1<<(7-x%8)):image.put(TEXT,(x,y))
            self.icons[bits]=image
        return self.icons[bits]
    def draw_deck(self):
        if not hasattr(self,'canvas'):return
        c=self.canvas;c.delete('all');w=max(400,c.winfo_width());h=340
        round_rect(c,0,0,w,h,6,fill=SURFACE,outline=BORDER)
        c.create_image(24,24,image=self.small_logo);c.create_text(46,23,text='LAYOUT',anchor='w',fill=TEXT,font=(FONT,9,'bold'))
        c.create_text(w-18,24,text='DEMO PREVIEW' if self.demo else 'LIVE LAYOUT PREVIEW',anchor='e',fill=MUTED,font=(FONT,8))
        gap=12;pad=16;tw=(w-pad*2-gap*2)/3;th=116;self.tile_bounds=[]
        for i,b in enumerate(active_profile(self.config)['buttons']):
            x=pad+(i%3)*(tw+gap);y=51+(i//3)*(th+12);self.tile_bounds.append((x,y,x+tw,y+th))
            round_rect(c,x,y,x+tw,y+th,6,fill=blend(b['color'],t=.24 if i==self.selected else .10),outline='#AC85CE' if i==self.selected else BORDER,width=2 if i==self.selected else 1)
            c.create_line(x+12,y+th-4,x+tw-12,y+th-4,fill=b['color'],width=2)
            c.create_text(x+12,y+14,text=f'{i+1:02d}',anchor='w',fill=MUTED,font=(FONT,8))
            if b['hold']:c.create_oval(x+tw-15,y+10,x+tw-9,y+16,fill=PINK,outline='')
            c.create_image(x+tw/2,y+48,image=self.icon(b));c.create_text(x+tw/2,y+82,text=b['label'] or 'Untitled',fill=TEXT,font=(FONT,10,'bold'))
            count=len(b[self.trigger.get()]);c.create_text(x+tw/2,y+101,text=f'{count} action'+('s' if count!=1 else ''),fill=MUTED,font=(FONT,8))
        c.create_text(18,322,text='ESP32 CYD  /  320 × 240',anchor='w',fill=MUTED,font=(FONT,8));c.create_text(w-18,322,text='USB SERIAL',anchor='e',fill=MUTED,font=(FONT,8,'bold'))
    def tile_at(self,x,y):
        return next((i for i,(x1,y1,x2,y2) in enumerate(getattr(self,'tile_bounds',[])) if x1<=x<=x2 and y1<=y<=y2),None)
    def deck_down(self,event):self.drag_from=self.tile_at(event.x,event.y)
    def deck_up(self,event):
        target=self.tile_at(event.x,event.y);source=getattr(self,'drag_from',None)
        if target is None:return
        if source is not None and source!=target:
            buttons=active_profile(self.config)['buttons'];buttons[source],buttons[target]=buttons[target],buttons[source];self.mark_dirty()
        self.selected=target;self.load_button()
    def dry_run(self):
        try:validate_config(self.config)
        except ValidationError as exc:messagebox.showerror('Check profile',str(exc),parent=self);return
        self.runner.submit(self.current_button()[self.trigger.get()],self.current_button()['label'],dry_run=True)
    def live_test(self):
        if not self.armed or not self.synced:messagebox.showinfo('Arm first','Save and sync, then arm the connected deck before running real actions.',parent=self);return
        if messagebox.askyesno('Run real actions?','Studio will minimize. Switch to the target application. The selected sequence will run after 3 seconds.\n\nCtrl+Alt+F12 stops queued actions.',parent=self):
            self.runner.submit(self.synced['buttons'][self.selected][self.trigger.get()],self.current_button()['label'],delay=3);self.iconify()
    def refresh_ports(self):
        self.ports=list_ports();values=[p+'  ·  '+desc for p,desc in self.ports];self.port_combo.configure(values=values)
        if values and self.port_var.get() not in values:self.port_var.set(values[0])
        if not values:self.port_var.set('No serial device found')
    def toggle_connect(self):
        if self.worker:
            self.disarm(quiet=True);worker=self.worker;worker.stop();worker.join(timeout=2);self.worker=None;self.online=False;self.synced=None;self.pending.clear();self.connect_btn.configure(text='Connect via USB');self.connection_label.configure(text='Not connected',fg=AMBER);return
        if self.demo:messagebox.showinfo('Demo mode','Restart without --demo to connect real hardware.',parent=self);return
        value=self.port_var.get();port=next((p for p,desc in self.ports if value.startswith(p+'  ·  ')),None)
        if not port:messagebox.showinfo('No device','Connect your CYD with a USB data cable, then refresh ports.',parent=self);return
        self.worker=SerialWorker(port,self.events);self.worker.start();self.connect_btn.configure(text='Disconnect')
    def next_request(self):self.request+=1;return str(self.request)
    def send(self,msg):
        if not self.worker or not self.online:raise OSError('Device is not connected.')
        self.worker.send(msg)
    def save_sync(self,rearm=False):
        try:
            self.config=validate_config(self.config);write_config(self.path,self.config);self.dirty=False
            if self.worker and self.online:
                self.disarm(quiet=True);self.pending.clear();req=self.next_request();self.pending[req]={'profile':copy.deepcopy(active_profile(self.config)),'sent':time.monotonic(),'message':device_config(self.config,req),'retry':0,'rearm':rearm}
                self.send(self.pending[req]['message']);self.save_status.configure(text='Saved locally · syncing…',fg=AMBER)
            else:self.save_status.configure(text='Local profile · no device',fg=MUTED)
            self.log('Profile saved. Configuration changes never run actions.')
        except (ValueError,OSError) as exc:messagebox.showerror('Could not save',str(exc),parent=self)
    def calibrate(self):
        if not self.online:messagebox.showinfo('Connect first','Connect the device before starting touch calibration.',parent=self);return
        self.disarm(quiet=True);self.calibrated=False;self.send({'type':'calibrate','request':self.next_request()});self.log('Touch each of the four targets on the device; hold briefly and lift.')
    def toggle_arm(self):
        if self.armed:self.disarm();return
        if self.demo or not self.online or not self.synced or self.dirty or self.pending or not self.calibrated:
            messagebox.showinfo('Not ready to arm','Connect your deck, finish touch calibration, and Save & sync before arming. Imported and edited profiles always start disarmed.',parent=self);return
        self.armed=True;self.worker.armed=True;self.arm_btn.configure(text='●  Armed',bg=PURPLE);self.log('Armed. Physical keys now execute their configured actions.')
    def disarm(self,quiet=False):
        was=self.armed;self.armed=False;self.runner.stop_all()
        for data in self.pending.values():data['rearm']=False
        if self.worker:self.worker.armed=False
        if hasattr(self,'arm_btn'):self.arm_btn.configure(text='○  Disarmed',bg=RAISED)
        if was and not quiet:self.log('Stopped. Actions disarmed and pending macros canceled.')
    def import_config(self):
        path=filedialog.askopenfilename(parent=self,title='Import profile collection',filetypes=[('Al-Riyane Deck JSON','*.json')])
        if not path:return
        try:
            imported=read_config(Path(path))
            if not messagebox.askyesno('Review imported actions','This replaces the current collection. Imported actions may launch applications, type text, or open websites.\n\nThe deck will be DISARMED. Review every action before arming. Continue?',parent=self):return
            self.disarm();self.config=imported;self.selected=0;self.loading=True;self.brightness_var.set(imported['brightness']);self.loading=False;self.load_profiles();self.load_button();self.mark_dirty();self.log('Profiles imported. Review actions, save and sync, then explicitly arm.')
        except (OSError,ValueError) as exc:messagebox.showerror('Import failed',str(exc),parent=self)
    def export_config(self):
        path=filedialog.asksaveasfilename(parent=self,title='Export profile collection',defaultextension='.json',initialfile='al-riyane-deck-profiles.json',filetypes=[('JSON','*.json')])
        if path:
            try:write_config(Path(path),self.config);self.log('Profiles exported. Do not share files containing sensitive typed text.')
            except (OSError,ValueError) as exc:messagebox.showerror('Export failed',str(exc),parent=self)
    def handle_event(self,event):
        kind=event['kind']
        if kind in ('connection','message') and (not self.worker or event.get('source')!=self.worker.token):return
        if kind=='connection':
            state=event['state'];self.online=state=='online';self.connection_label.configure(text=('Connected · '+event['detail']) if self.online else state.title(),fg=GREEN if self.online else AMBER)
            if not self.online:self.disarm(quiet=True);self.synced=None;self.pending.clear();self.save_status.configure(text='Device offline · actions paused',fg=AMBER)
            self.log(event['detail'])
        elif kind=='message':
            msg=event['message'];typ=msg.get('type')
            if typ=='hello':
                if msg.get('boot')!=self.gate.boot:self.gate.reset(msg.get('boot'))
                self.calibrated=bool(msg.get('calibrated'));self.log('Firmware '+str(msg.get('version'))+' · '+str(msg.get('variant')));self.save_sync()
            elif typ=='ack':
                data=self.pending.pop(str(msg.get('request')),None)
                if data:
                    self.synced=data['profile'];self.save_status.configure(text='Saved & synced to device',fg=GREEN)
                    if data['rearm'] and not self.dirty and not self.pending and self.calibrated:self.toggle_arm()
            elif typ=='press':
                if self.armed and self.online and self.synced and self.gate.accepts(msg,self.synced['id']):
                    b=self.synced['buttons'][msg['id']];self.runner.submit(b[msg['trigger']],b['label']+' / '+msg['trigger'])
            elif typ=='calibration':
                self.calibrated=msg.get('detail')=='complete';self.disarm(quiet=True);self.log('Touch calibration: '+str(msg.get('detail')))
            elif typ in ('error','warning'):
                self.pending.pop(str(msg.get('request')),None);self.log('Device '+typ+': '+str(msg.get('detail')));self.disarm(quiet=True)
        elif kind=='switch_profile':
            if self.armed and event.get('generation')==self.runner.generation:self.switch_profile(event['profile'])
        elif kind=='panic':self.disarm();self.log('Emergency stop triggered (Ctrl+Alt+F12).')
        elif kind in ('log','error'):self.log(event['text'])
    def pump(self):
        for _ in range(100):
            try:self.handle_event(self.events.get_nowait())
            except queue.Empty:break
            except Exception as exc:self.disarm(quiet=True);self.log('Companion error: '+str(exc))
        now=time.monotonic()
        for req,data in list(self.pending.items()):
            if now-data['sent']>2:
                if data['retry']<2 and self.online:
                    data['retry']+=1;data['sent']=now
                    try:self.send(data['message'])
                    except OSError as exc:self.log(str(exc))
                else:self.pending.pop(req,None);self.synced=None;self.disarm(quiet=True);self.save_status.configure(text='Sync failed · reconnect or retry',fg=AMBER);self.log('Device did not acknowledge configuration.')
        self.after(80,self.pump)
    def close(self):
        if self.dirty:
            answer=messagebox.askyesnocancel('Unsaved changes','Save your changes before closing?',parent=self)
            if answer is None:return
            if answer:
                try:write_config(self.path,self.config)
                except (OSError,ValueError) as exc:messagebox.showerror('Could not save',str(exc),parent=self);return
        self.disarm(quiet=True);self.runner.shutdown();self.panic.stopping.set()
        if self.worker:self.worker.stop();self.worker.join(timeout=2)
        self.runner.join(timeout=1);self.destroy()
