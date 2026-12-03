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
from .i18n import ensure_font, is_arabic, load_language, set_language, t
from .model import (ICONS,COLORS,MEDIA,ACTION_TYPES,ValidationError,active_profile,action_summary,
                    config_directory,default_config,device_config,duplicate_profile,read_config,
                    screen_char,validate_action,validate_config,write_config)
from .protocol import EventGate
from .serial_io import SerialWorker,list_ports
from .actions import ActionRunner,PanicWatcher

BG='#101012';SURFACE='#161618';RAISED='#1C1C20';BORDER='#2A2A2E';TEXT='#E7E4DF';MUTED='#8C8882';PINK='#E0465F';PURPLE='#5A388C';GREEN='#7D9A86';AMBER='#C4A574'
FONT=ensure_font()
ASSETS=Path(__file__).resolve().parents[1]/'assets'
BITS=json.loads(Path(__file__).with_name('icon_data.json').read_text())

def blend(a,b=BG,t=.30):
    ca=tuple(int(a[i:i+2],16) for i in (1,3,5));cb=tuple(int(b[i:i+2],16) for i in (1,3,5))
    return '#'+''.join(f'{round(x*t+y*(1-t)):02x}' for x,y in zip(ca,cb))

def label(parent,text,size=10,color=TEXT,bg=None,bold=False,**kwargs):
    anchor=kwargs.pop('anchor','e' if is_arabic() else 'w')
    justify=kwargs.pop('justify','right' if is_arabic() else 'left')
    return tk.Label(parent,text=text,font=(FONT,size,'bold' if bold else 'normal'),fg=color,bg=bg or parent.cget('bg'),anchor=anchor,justify=justify,**kwargs)

def button(parent,text,command,primary=False,danger=False,**kwargs):
    bg=PINK if primary else RAISED
    b=tk.Button(parent,text=text,command=command,font=(FONT,10,'bold' if primary else 'normal'),bg=bg,fg='#F6F3EE' if not danger else '#D47A86',activebackground='#C73D52' if primary else '#26262B',activeforeground=TEXT,disabledforeground=MUTED,relief='flat',bd=0,highlightthickness=0,padx=12,pady=5,cursor='hand2',**kwargs)
    return b

def entry(parent,var=None):
    return tk.Entry(parent,textvariable=var,font=(FONT,11),bg=RAISED,fg=TEXT,insertbackground=TEXT,selectbackground='#3A3842',relief='flat',bd=0,highlightthickness=1,highlightbackground=BORDER,highlightcolor='#6E6A64')

def round_rect(canvas,x1,y1,x2,y2,r=12,**kw):
    return canvas.create_polygon(x1+r,y1,x2-r,y1,x2,y1,x2,y1+r,x2,y2-r,x2,y2,x2-r,y2,x1+r,y2,x1,y2,x1,y2-r,x1,y1+r,x1,y1,smooth=True,**kw)

class ActionDialog(tk.Toplevel):
    def __init__(self,parent,profiles,action=None):
        super().__init__(parent);self.result=None;self.profiles=profiles
        self.title(t('configure_action'));self.configure(bg=SURFACE);self.geometry('560x540');self.resizable(False,False);self.transient(parent);self.grab_set()
        self.kind=tk.StringVar(value=(action or {}).get('type','hotkey'))
        label(self,t('configure_action'),20,bold=True).pack(anchor='w',padx=24,pady=(22,12))
        row=tk.Frame(self,bg=SURFACE);row.pack(fill='x',padx=24)
        label(row,t('action_type'),9,MUTED,bold=True).pack(anchor='w',pady=(0,6))
        cb=ttk.Combobox(row,textvariable=self.kind,values=ACTION_TYPES,state='readonly');cb.pack(fill='x');cb.bind('<<ComboboxSelected>>',lambda e:self.render())
        footer=tk.Frame(self,bg=SURFACE);footer.pack(side='bottom',fill='x',padx=24,pady=(8,20))
        side='left' if is_arabic() else 'right'
        button(footer,t('cancel'),self.destroy).pack(side=side);button(footer,t('save_action'),self.save,primary=True).pack(side=side,padx=(8,0) if is_arabic() else (0,8))
        self.content=tk.Frame(self,bg=SURFACE);self.content.pack(fill='both',expand=True,padx=24,pady=14)
        self.initial=action or {};self.render()
        self.bind('<Escape>',lambda e:self.destroy());self.protocol('WM_DELETE_WINDOW',self.destroy)
    def render(self):
        for w in self.content.winfo_children():w.destroy()
        kind=self.kind.get();initial=self.initial if self.initial.get('type')==kind else {}
        hints={key:t('hint_'+key) for key in ('hotkey','text','media','url','app','delay','profile')}
        label(self.content,hints[kind],10,MUTED,wraplength=510).pack(anchor='e' if is_arabic() else 'w',pady=(0,15))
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
                button(self.content,t('browse'),lambda:self.value.set(filedialog.askopenfilename(parent=self,filetypes=[('Windows application','*.exe')]) or self.value.get())).pack(anchor='w',pady=8)
                label(self.content,t('args_hint'),9,MUTED).pack(anchor='w')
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
        except (ValueError,KeyError,IndexError) as exc:messagebox.showerror(t('check_action'),str(exc),parent=self)

class DeckApp(tk.Tk):
    def __init__(self,demo=False,config_path=None):
        super().__init__();self.title('Al-Riyane Deck Studio');self.minsize(960,600);self.configure(bg=BG)
        screen_w,screen_h=self.winfo_screenwidth(),self.winfo_screenheight()
        self.geometry(f'{min(1360,max(960,screen_w-40))}x{min(920,max(600,screen_h-80))}')
        self.demo=demo;self.path=config_path or config_directory()/'profiles.json';self.events=queue.Queue()
        self.config=default_config();load_error=None
        if not demo and self.path.exists():
            try:self.config=read_config(self.path)
            except (OSError,ValueError) as exc:load_error=str(exc)
        self.language=load_language();self.tr=[];self.save_key='local_only';self.save_color=MUTED;self.link_key='not_connected';self.link_detail=''
        self.selected=0;self.trigger=tk.StringVar(value='tap');self.worker=None;self.online=False;self.armed=False
        self.calibrated=False;self.synced=None;self.pending={};self.request=0;self.gate=EventGate();self.dirty=False;self.loading=False
        self.runner=ActionRunner(self.events);self.runner.start();self.panic=PanicWatcher(self.events);self.panic.start()
        self.icons={};self.logo=tk.PhotoImage(file=str(ASSETS/'logo-64.png'));self.small_logo=self.logo.subsample(2,2)
        self.iconphoto(True,self.logo)
        self.style=ttk.Style(self);self.style.theme_use('clam')
        self.style.configure('TCombobox',fieldbackground=BG,background=RAISED,foreground=TEXT,arrowcolor=MUTED,bordercolor=BORDER,lightcolor=BORDER,darkcolor=BORDER,padding=7,font=(FONT,10))
        self.style.map('TCombobox',fieldbackground=[('readonly',BG)],foreground=[('readonly',TEXT)],selectbackground=[('readonly',BG)],selectforeground=[('readonly',TEXT)])
        self.style.configure('Deck.Horizontal.TScale',background=TEXT,troughcolor='#2A2A2E',bordercolor=BG,lightcolor=TEXT,darkcolor='#B7B3AD',sliderlength=14)
        self.style.configure('Deck.Vertical.TScrollbar',background='#3A3A40',troughcolor=BG,bordercolor=BG,arrowcolor=MUTED,lightcolor='#3A3A40',darkcolor='#3A3A40',arrowsize=12)
        self.style.map('Deck.Vertical.TScrollbar',background=[('active','#4A4A52'),('pressed','#4A4A52')])
        self.style.configure('Deck.Horizontal.TScrollbar',background='#3A3A40',troughcolor=BG,bordercolor=BG,arrowcolor=MUTED,lightcolor='#3A3A40',darkcolor='#3A3A40',arrowsize=12)
        self.style.map('Deck.Horizontal.TScrollbar',background=[('active','#4A4A52'),('pressed','#4A4A52')])
        self.option_add('*TCombobox*Listbox.background',RAISED);self.option_add('*TCombobox*Listbox.foreground',TEXT);self.option_add('*TCombobox*Listbox.selectBackground','#2E2C34')
        self.make_ui();self.load_profiles();self.load_button();self.refresh_ports();self.bind('<Control-s>',lambda e:self.save_sync());self.bind('<Escape>',lambda e:self.disarm())
        self.protocol('WM_DELETE_WINDOW',self.close);self.after(80,self.pump)
        self.log(t('demo_log') if demo else t('ready_log'))
        self.log(t('example_log'))
        if load_error:self.after(200,lambda:messagebox.showwarning(t('config_not_loaded'),t('config_not_loaded_body')+load_error,parent=self))
    def make_ui(self):
        self.grid_columnconfigure(0,weight=1);self.grid_rowconfigure(0,weight=1)
        self._fitting=False;self._reflow_queued=False
        self.scroll=tk.Canvas(self,bg=BG,highlightthickness=0,bd=0)
        self.vbar=ttk.Scrollbar(self,orient='vertical',command=self.scroll.yview,style='Deck.Vertical.TScrollbar')
        self.hbar=ttk.Scrollbar(self,orient='horizontal',command=self.scroll.xview,style='Deck.Horizontal.TScrollbar')
        self.scroll.configure(yscrollcommand=self.vbar.set,xscrollcommand=self.hbar.set)
        self.page=tk.Frame(self.scroll,bg=BG)
        self.page_win=self.scroll.create_window((0,0),window=self.page,anchor='nw')
        self.page.bind('<Configure>',self.fit_page)
        self.scroll.bind('<Configure>',self.fit_page)
        self.bind_all('<MouseWheel>',self.on_mousewheel)
        self.bind_all('<Shift-MouseWheel>',self.on_shift_wheel)
        self.page.grid_rowconfigure(0,weight=1)
        sidebar=tk.Frame(self.page,bg=SURFACE);self.sidebar=sidebar;sidebar.grid(row=0,column=0,sticky='nsew')
        side=tk.Frame(sidebar,bg=SURFACE);side.pack(fill='both',expand=True,padx=16,pady=10)
        self.logo_label=tk.Label(side,image=self.small_logo,bg=SURFACE);self.logo_label.pack(anchor='w')
        self.brand_label=label(side,'Al-Riyane',16,bold=True);self.brand_label.pack(anchor='w',pady=(8,0));self.watch(label(side,t('studio'),8,MUTED),'studio').pack(anchor='w',pady=(1,14))
        self.langs=tk.Frame(side,bg=SURFACE);self.langs.pack(fill='x',pady=(0,12))
        self.lang_en=button(self.langs,'English',lambda:self.choose_language('en'));self.lang_en.pack(side='left',fill='x',expand=True,padx=(0,4))
        self.lang_ar=button(self.langs,'العربية',lambda:self.choose_language('ar'));self.lang_ar.pack(side='left',fill='x',expand=True)
        self.paint_language()
        self.watch(label(side,t('profiles'),9,MUTED),'profiles').pack(anchor='w',pady=(0,6))
        self.profiles_box=tk.Listbox(side,bg=SURFACE,fg=TEXT,selectbackground='#2A2830',selectforeground=TEXT,font=(FONT,11),height=3,bd=0,highlightthickness=0,activestyle='none',exportselection=False)
        self.profiles_box.pack(fill='x');self.profiles_box.bind('<<ListboxSelect>>',self.select_profile)
        self.profile_row=tk.Frame(side,bg=SURFACE);self.profile_row.pack(fill='x',pady=(10,4))
        self.new_btn=self.watch(button(self.profile_row,t('new'),self.new_profile),'new');self.new_btn.pack(side='left')
        self.copy_btn=self.watch(button(self.profile_row,t('copy'),self.copy_profile),'copy');self.copy_btn.pack(side='right')
        self.manage_row=tk.Frame(side,bg=SURFACE);self.manage_row.pack(fill='x',pady=(0,12))
        self.rename_btn=self.watch(button(self.manage_row,t('rename'),self.rename_profile),'rename');self.rename_btn.pack(side='left')
        self.delete_btn=self.watch(button(self.manage_row,t('delete'),self.delete_profile,danger=True),'delete');self.delete_btn.pack(side='right')
        tk.Frame(side,bg=BORDER,height=1).pack(fill='x',pady=(4,12));self.watch(label(side,t('connection'),9,MUTED),'connection').pack(anchor='w')
        self.connection_label=label(side,t('not_connected'),11,AMBER);self.connection_label.pack(anchor='w',pady=(9,12))
        self.port_var=tk.StringVar();self.port_combo=ttk.Combobox(side,textvariable=self.port_var,state='readonly',width=16);self.port_combo.pack(fill='x')
        self.connect_btn=button(side,t('connect'),self.toggle_connect);self.connect_btn.pack(fill='x',pady=(10,5))
        self.watch(button(side,t('refresh'),self.refresh_ports),'refresh').pack(fill='x',pady=(0,14))
        self.watch(button(side,t('calibrate'),self.calibrate),'calibrate').pack(fill='x')
        self.side_footer=tk.Frame(side,bg=SURFACE);self.side_footer.pack(side='bottom',fill='x')
        self.import_row=tk.Frame(self.side_footer,bg=SURFACE);self.import_row.pack(fill='x')
        self.import_btn=self.watch(button(self.import_row,t('import'),self.import_config),'import');self.import_btn.pack(side='left')
        self.export_btn=self.watch(button(self.import_row,t('export'),self.export_config),'export');self.export_btn.pack(side='right')
        self.local_note=self.watch(label(self.side_footer,t('local_note'),9,MUTED,wraplength=220),'local_note');self.local_note.pack(anchor='w',pady=(10,2));self.version_label=label(self.side_footer,'v'+__version__+'  •  '+t('companion'),8,MUTED);self.version_label.pack(anchor='w')
        main=tk.Frame(self.page,bg=BG);self.main=main;main.grid(row=0,column=1,sticky='nsew',padx=26,pady=14);main.grid_columnconfigure(0,weight=1);main.grid_rowconfigure(1,weight=1)
        header=tk.Frame(main,bg=BG);self.header=header;header.grid(row=0,column=0,sticky='ew',pady=(0,8));header.grid_columnconfigure(0,weight=1)
        self.kicker=label(header,'',1,BG);self.kicker.grid(row=0,column=0,sticky='w')
        self.editor_label=label(header,'',20,bold=True);self.editor_label.grid(row=1,column=0,sticky='w',pady=(0,2))
        self.editor_help=self.watch(label(header,t('editor_help'),10,MUTED,wraplength=560),'editor_help');self.editor_help.grid(row=2,column=0,columnspan=2,sticky='ew',pady=(2,0))
        controls=tk.Frame(header,bg=BG);self.controls=controls;controls.grid(row=0,column=1,rowspan=2,sticky='ne')
        self.arm_btn=button(controls,t('disarmed'),self.toggle_arm);self.arm_btn.pack(side='left',padx=(0,8));self.stop_btn=self.watch(button(controls,t('stop'),self.disarm,danger=True),'stop');self.stop_btn.pack(side='left')
        body=tk.Frame(main,bg=BG);self.body=body;body.grid(row=1,column=0,sticky='nsew');body.grid_columnconfigure(0,weight=1);body.grid_columnconfigure(1,minsize=360);body.grid_rowconfigure(0,weight=1)
        left=tk.Frame(body,bg=BG);self.left=left;left.grid(row=0,column=0,sticky='nsew',padx=(0,22));left.grid_columnconfigure(0,weight=1);left.grid_rowconfigure(4,weight=1,minsize=96)
        preview_head=tk.Frame(left,bg=BG);self.preview_head=preview_head;preview_head.grid(row=0,column=0,sticky='ew',pady=(0,8));preview_head.grid_columnconfigure(0,weight=1)
        self.profile_title=label(preview_head,'',1,BG)
        self.touch_meta=self.watch(label(preview_head,t('touch_meta'),9,MUTED),'touch_meta');self.touch_meta.grid(row=0,column=0,sticky='w')
        self.canvas=tk.Canvas(left,bg=BG,highlightthickness=0,height=360);self.canvas.grid(row=1,column=0,sticky='ew');self.canvas.bind('<Configure>',lambda e:self.draw_deck());self.canvas.bind('<ButtonPress-1>',self.deck_down);self.canvas.bind('<ButtonRelease-1>',self.deck_up)
        self.drag_help=self.watch(label(left,t('drag_help'),10,MUTED,wraplength=520),'drag_help');self.drag_help.grid(row=2,column=0,sticky='ew',pady=(6,8))
        bright=tk.Frame(left,bg=BG);self.bright=bright;bright.grid(row=3,column=0,sticky='ew',pady=(2,10));bright.grid_columnconfigure(0,weight=1);bright.grid_columnconfigure(1,weight=1)
        self.bright_label=self.watch(label(bright,t('brightness'),9,MUTED),'brightness');self.bright_label.grid(row=0,column=0,sticky='w')
        self.brightness_var=tk.IntVar(value=self.config['brightness']);self.bright_value=label(bright,str(self.config['brightness'])+'%',10,MUTED);self.bright_value.grid(row=0,column=1,sticky='e')
        self.brightness_scale=ttk.Scale(bright,variable=self.brightness_var,from_=15,to=100,orient='horizontal',command=self.change_brightness,style='Deck.Horizontal.TScale');self.brightness_scale.grid(row=1,column=0,columnspan=2,sticky='ew',pady=(10,2))
        activity=tk.Frame(left,bg=BG);activity.grid(row=4,column=0,sticky='nsew');self.watch(label(activity,t('activity'),9,MUTED),'activity').pack(anchor='w',pady=(0,4))
        self.log_wrap=tk.Frame(activity,bg=BG);self.log_wrap.pack(fill='both',expand=True)
        self.log_box=tk.Text(self.log_wrap,height=3,bg=BG,fg=MUTED,relief='flat',bd=0,font=(FONT,10),wrap='word',state='disabled',highlightthickness=0,padx=0,pady=2,spacing1=1,spacing3=2)
        self.log_y=ttk.Scrollbar(self.log_wrap,orient='vertical',command=self.log_box.yview,style='Deck.Vertical.TScrollbar');self.log_box.configure(yscrollcommand=self.log_y.set)
        self.log_box.pack(side='left',fill='both',expand=True);self.log_y.pack(side='right',fill='y')
        self.emergency_label=self.watch(label(left,t('emergency'),9,MUTED,wraplength=520),'emergency');self.emergency_label.grid(row=5,column=0,sticky='ew',pady=(8,0))
        inspector=tk.Frame(body,bg=SURFACE,padx=18,pady=12);self.inspector=inspector;inspector.grid(row=0,column=1,sticky='nsew');inspector.grid_columnconfigure(0,weight=1);inspector.grid_rowconfigure(10,weight=1)
        self.key_title=label(inspector,'KEY 01',9,MUTED);self.key_title.grid(row=0,column=0,sticky='w',pady=(0,2))
        self.watch(label(inspector,t('key_settings'),15,bold=True),'key_settings').grid(row=1,column=0,sticky='w',pady=(0,10))
        self.label_var=tk.StringVar();self.label_var.trace_add('write',self.change_label)
        field=tk.Frame(inspector,bg=SURFACE);field.grid(row=2,column=0,sticky='ew');self.watch(label(field,t('label_field'),9,MUTED,wraplength=320),'label_field').pack(anchor='w',pady=(0,6));entry(field,self.label_var).pack(fill='x',ipady=7)
        field=tk.Frame(inspector,bg=SURFACE);field.grid(row=3,column=0,sticky='ew',pady=(8,0));self.watch(label(field,t('icon_field'),9,MUTED),'icon_field').pack(anchor='w',pady=(0,6))
        self.icon_row=tk.Frame(field,bg=SURFACE);self.icon_row.pack(fill='x');self.icon_var=tk.StringVar();self.icon_combo=ttk.Combobox(self.icon_row,textvariable=self.icon_var,values=ICONS,state='readonly',width=15);self.icon_combo.pack(side='left',fill='x',expand=True);self.icon_combo.bind('<<ComboboxSelected>>',self.change_icon);self.png_btn=button(self.icon_row,'PNG',self.custom_icon);self.png_btn.pack(side='right',padx=(7,0))
        field=tk.Frame(inspector,bg=SURFACE);field.grid(row=4,column=0,sticky='ew',pady=(8,0));self.watch(label(field,t('color_field'),9,MUTED),'color_field').pack(anchor='w',pady=(0,7))
        swatches=tk.Frame(field,bg=SURFACE);self.swatches=swatches;swatches.pack(fill='x')
        self.swatch_buttons=[]
        for c in COLORS:
            swatch=tk.Button(swatches,bg=c,activebackground=c,width=2,bd=0,highlightthickness=0,cursor='hand2',command=lambda color=c:self.set_color(color))
            swatch.pack(side='left',padx=(0,6),ipady=4);self.swatch_buttons.append(swatch)
        self.plus_btn=button(swatches,'+',self.pick_color);self.plus_btn.pack(side='right',ipady=0)
        self.color_var=tk.StringVar();ce=entry(field,self.color_var);ce.pack(fill='x',ipady=5,pady=(8,0));ce.bind('<Return>',lambda e:self.set_color(self.color_var.get()));ce.bind('<FocusOut>',lambda e:self.set_color(self.color_var.get(),quiet=True))
        trigger_row=tk.Frame(inspector,bg=SURFACE);self.trigger_row=trigger_row;trigger_row.grid(row=5,column=0,sticky='ew',pady=(10,4))
        self.trigger_buttons={}
        for key,value in [('tap','tap'),('hold','hold')]:
            radio=tk.Radiobutton(trigger_row,text=t(key),variable=self.trigger,value=value,command=self.load_actions,indicatoron=False,font=(FONT,10),bg=BG,fg=MUTED,selectcolor=RAISED,activebackground=RAISED,activeforeground=TEXT,bd=0,padx=16,pady=6,highlightthickness=0)
            radio.pack(side='left',fill='x',expand=True,padx=1);self.trigger_buttons[key]=radio
        self.watch(label(inspector,t('sequence'),9,MUTED),'sequence').grid(row=6,column=0,sticky='w',pady=(8,6))
        self.action_wrap=tk.Frame(inspector,bg=SURFACE);self.action_wrap.grid(row=7,column=0,sticky='ew');self.action_wrap.grid_columnconfigure(0,weight=1);self.action_wrap.grid_rowconfigure(0,weight=1)
        self.action_box=tk.Listbox(self.action_wrap,bg=RAISED,fg=TEXT,selectbackground='#2E2C34',selectforeground=TEXT,font=(FONT,10),bd=0,highlightthickness=0,height=3,activestyle='none',exportselection=False)
        self.action_y=ttk.Scrollbar(self.action_wrap,orient='vertical',command=self.action_box.yview,style='Deck.Vertical.TScrollbar')
        self.action_x=ttk.Scrollbar(self.action_wrap,orient='horizontal',command=self.action_box.xview,style='Deck.Horizontal.TScrollbar')
        self.action_box.configure(yscrollcommand=self.action_y.set,xscrollcommand=self.action_x.set)
        self.action_box.grid(row=0,column=0,sticky='nsew',ipady=4);self.action_y.grid(row=0,column=1,sticky='ns');self.action_x.grid(row=1,column=0,sticky='ew')
        self.action_box.bind('<Double-Button-1>',lambda e:self.edit_action())
        tools=tk.Frame(inspector,bg=SURFACE);self.tools=tools;tools.grid(row=8,column=0,sticky='ew',pady=(6,0))
        self.add_btn=self.watch(button(tools,t('add'),self.add_action),'add');self.add_btn.pack(side='left',padx=(0,4))
        self.edit_btn=self.watch(button(tools,t('edit'),self.edit_action),'edit');self.edit_btn.pack(side='left',padx=(0,4))
        self.move_up=button(tools,'↑',lambda:self.move_action(-1));self.move_down=button(tools,'↓',lambda:self.move_action(1));self.remove_btn=button(tools,'×',self.remove_action)
        for widget in (self.move_up,self.move_down,self.remove_btn):widget.pack(side='left',padx=(0,4))
        tests=tk.Frame(inspector,bg=SURFACE);self.tests=tests;tests.grid(row=9,column=0,sticky='ew',pady=(10,0))
        self.dry_btn=self.watch(button(tests,t('dry'),self.dry_run),'dry');self.dry_btn.pack(side='left',fill='x',expand=True)
        self.run_btn=self.watch(button(tests,t('run'),self.live_test),'run');self.run_btn.pack(side='left',fill='x',expand=True,padx=(6,0))
        bottom=tk.Frame(inspector,bg=SURFACE);bottom.grid(row=11,column=0,sticky='ew',pady=(10,0));self.watch(button(bottom,t('save_sync'),self.save_sync,primary=True),'save_sync').pack(fill='x');self.save_status=label(bottom,t('local_only'),8,MUTED);self.save_status.pack(pady=(8,0))
        self.place_scrollbars();self.apply_direction()
    def watch(self,widget,key):
        self.tr.append((widget,key));return widget
    def place_scrollbars(self):
        rtl=self.language=='ar'
        for widget in (self.scroll,self.vbar,self.hbar):widget.grid_forget()
        self.grid_columnconfigure(0,weight=0 if rtl else 1,minsize=0)
        self.grid_columnconfigure(1,weight=1 if rtl else 0,minsize=0)
        self.grid_rowconfigure(0,weight=1);self.grid_rowconfigure(1,weight=0)
        self.scroll.grid(row=0,column=1 if rtl else 0,sticky='nsew')
        self.vbar.grid(row=0,column=0 if rtl else 1,sticky='ns')
        self.hbar.grid(row=1,column=0,columnspan=2,sticky='ew')
    def fit_page(self,event=None):
        if self._fitting:return
        self._fitting=True
        try:
            view_w=max(self.scroll.winfo_width(),1);view_h=max(self.scroll.winfo_height(),1)
            req_w=max(self.page.winfo_reqwidth(),1);req_h=max(self.page.winfo_reqheight(),1)
            width,height=max(view_w,req_w),max(view_h,req_h)
            self.scroll.itemconfigure(self.page_win,width=width,height=height)
            self.scroll.configure(scrollregion=(0,0,width,height))
            if not self._reflow_queued:
                self._reflow_queued=True;self.after_idle(self._reflow_now)
        except tk.TclError:return
        finally:self._fitting=False
    def _reflow_now(self):
        try:self.reflow()
        except tk.TclError:return
        finally:self._reflow_queued=False
    def reflow(self):
        view=self.scroll.winfo_width()
        if view<400:return
        def wrap(widget,length):
            length=max(220,int(length));current=int(widget.cget('wraplength') or 0)
            if abs(current-length)>8:widget.configure(wraplength=length)
        wrap(self.editor_help,min(560,view-80))
        wrap(self.drag_help,view-680)
        wrap(self.emergency_label,view-680)
        wrap(self.local_note,200)
        wrap(self.save_status,300)
    def on_mousewheel(self,event):
        try:
            if not self.scroll.winfo_exists():return
            widget=event.widget
            if isinstance(widget,(tk.Text,tk.Listbox)):
                if self.focus_get() is not widget:widget.yview_scroll(int(-event.delta/120),'units')
                return
            if isinstance(widget,(tk.Scale,ttk.Scale)):return
            self.scroll.yview_scroll(int(-event.delta/120),'units')
        except tk.TclError:return
    def on_shift_wheel(self,event):
        try:
            if self.scroll.winfo_exists():self.scroll.xview_scroll(int(-event.delta/120),'units')
        except tk.TclError:return
    def apply_direction(self):
        rtl=self.language=='ar';anchor='e' if rtl else 'w';justify='right' if rtl else 'left'
        self.place_scrollbars()
        side_col,main_col=(1,0) if rtl else (0,1)
        self.page.grid_columnconfigure(side_col,weight=0,minsize=240)
        self.page.grid_columnconfigure(main_col,weight=1,minsize=0)
        self.sidebar.grid(row=0,column=side_col,sticky='nsew')
        self.main.grid(row=0,column=main_col,sticky='nsew',padx=26,pady=14)
        preview,inspector=(1,0) if rtl else (0,1)
        self.body.grid_columnconfigure(preview,weight=1,minsize=480)
        self.body.grid_columnconfigure(inspector,weight=0,minsize=360)
        self.left.grid(row=0,column=preview,sticky='nsew',padx=(16,14) if rtl else (0,16))
        self.inspector.grid(row=0,column=inspector,sticky='nsew')
        for widget in (self.kicker,self.editor_label):widget.grid_configure(sticky=anchor)
        self.editor_help.grid_configure(sticky='ew',padx=(12,18))
        self.controls.grid_configure(sticky='nw' if rtl else 'ne')
        for widget in (self.logo_label,self.brand_label,self.version_label):widget.pack_configure(anchor=anchor)
        for widget,key in self.tr:
            if not isinstance(widget,tk.Label):continue
            widget.configure(anchor=anchor,justify=justify)
            manager=widget.winfo_manager()
            if manager=='pack':widget.pack_configure(anchor=anchor)
            elif manager=='grid' and widget.grid_info().get('sticky') in ('w','e',''):widget.grid_configure(sticky=anchor)
        for widget in self.page.winfo_children():
            pass
        self._justify_inputs(self.page,justify)
        self._repack(self.lang_en,fill='x',expand=True,padx=(0,4))
        self._repack(self.lang_ar,fill='x',expand=True)
        self._spread(self.new_btn,self.copy_btn)
        self._spread(self.rename_btn,self.delete_btn)
        self._spread(self.import_btn,self.export_btn)
        self._repack(self.arm_btn,padx=(0,8));self._repack(self.stop_btn)
        self.preview_head.grid_columnconfigure(0,weight=1)
        self.touch_meta.grid(row=0,column=0,sticky=anchor)
        label_col,value_col=(1,0) if rtl else (0,1)
        self.bright.grid_columnconfigure(0,weight=1);self.bright.grid_columnconfigure(1,weight=1)
        self.bright_label.grid(row=0,column=label_col,sticky=anchor)
        self.bright_value.grid(row=0,column=value_col,sticky='w' if rtl else 'e')
        self.brightness_scale.grid(row=1,column=0,columnspan=2,sticky='ew',pady=(10,2))
        self._place_log_scroll();self._place_action_scroll()
        self.icon_combo.pack_forget();self.png_btn.pack_forget()
        self.icon_combo.pack(side='right' if rtl else 'left',fill='x',expand=True)
        self.png_btn.pack(side='left' if rtl else 'right',padx=(0,7) if rtl else (7,0))
        for swatch in self.swatch_buttons:swatch.pack_forget()
        self.plus_btn.pack_forget()
        for swatch in self.swatch_buttons:swatch.pack(side='right' if rtl else 'left',padx=(6,0) if rtl else (0,6),ipady=4)
        self.plus_btn.pack(side='left' if rtl else 'right',ipady=0)
        for radio in self.trigger_buttons.values():radio.pack_forget()
        for radio in self.trigger_buttons.values():radio.pack(side='right' if rtl else 'left',fill='x',expand=True,padx=1)
        for widget in (self.add_btn,self.edit_btn,self.move_up,self.move_down,self.remove_btn):
            widget.pack_forget();widget.pack(side='right' if rtl else 'left',padx=(4,0) if rtl else (0,4))
        self.dry_btn.pack_forget();self.run_btn.pack_forget()
        self.dry_btn.pack(side='right' if rtl else 'left',fill='x',expand=True)
        self.run_btn.pack(side='left' if rtl else 'right',fill='x',expand=True,padx=(0,6) if rtl else (6,0))
        self.log_box.tag_configure('dir',justify=justify,lmargin1=4,lmargin2=4,rmargin=10);self.log_box.tag_add('dir','1.0','end')
        try:self.profiles_box.configure(justify=justify);self.action_box.configure(justify=justify)
        except tk.TclError:pass
        self.bright_value.configure(anchor=anchor,justify=justify)
        self.draw_deck();self.fit_page();self.after_idle(self._anchor_scroll)
    def _anchor_scroll(self):
        try:
            self.scroll.update_idletasks()
            self.scroll.xview_moveto(1 if self.language=='ar' else 0)
            self.scroll.yview_moveto(0)
        except tk.TclError:return
    def _place_log_scroll(self):
        self.log_box.pack_forget();self.log_y.pack_forget()
        if self.language=='ar':self.log_y.pack(side='left',fill='y');self.log_box.pack(side='right',fill='both',expand=True)
        else:self.log_box.pack(side='left',fill='both',expand=True);self.log_y.pack(side='right',fill='y')
    def _place_action_scroll(self):
        rtl=self.language=='ar';list_col,bar_col=(1,0) if rtl else (0,1)
        self.action_wrap.grid_columnconfigure(list_col,weight=1);self.action_wrap.grid_columnconfigure(bar_col,weight=0)
        self.action_box.grid(row=0,column=list_col,sticky='nsew',ipady=4)
        self.action_y.grid(row=0,column=bar_col,sticky='ns')
        self.action_x.grid(row=1,column=list_col,sticky='ew')
    def _justify_inputs(self,widget,justify):
        for child in widget.winfo_children():
            if isinstance(child,tk.Entry):
                try:child.configure(justify=justify)
                except tk.TclError:pass
            self._justify_inputs(child,justify)
    def _repack(self,widget,**options):
        widget.pack_forget();widget.pack(side='right' if self.language=='ar' else 'left',**options)
    def _spread(self,start,end):
        start.pack_forget();end.pack_forget()
        if self.language=='ar':start.pack(side='right');end.pack(side='left')
        else:start.pack(side='left');end.pack(side='right')
    def paint_language(self):
        self.lang_en.configure(bg=RAISED if self.language=='en' else SURFACE,fg=TEXT if self.language=='en' else MUTED)
        self.lang_ar.configure(bg=RAISED if self.language=='ar' else SURFACE,fg=TEXT if self.language=='ar' else MUTED)
    def choose_language(self,lang):
        if lang==self.language:return
        self.language=set_language(lang);self.apply_language();self.mark_dirty()
    def apply_language(self):
        for widget,key in self.tr:widget.configure(text=t(key))
        for key,radio in self.trigger_buttons.items():radio.configure(text=t(key))
        self.version_label.configure(text='v'+__version__+'  •  '+t('companion'))
        self.connect_btn.configure(text=t('disconnect') if self.worker else t('connect'))
        self.arm_btn.configure(text=t('armed') if self.armed else t('disarmed'),bg=PURPLE if self.armed else RAISED)
        self.save_status.configure(text=t(self.save_key),fg=self.save_color)
        self.paint_language();self.apply_direction();self.show_link();self.load_button()
    def show_link(self):
        if self.link_key=='connected':self.connection_label.configure(text=t('connected')+' · '+self.link_detail,fg=GREEN)
        else:self.connection_label.configure(text=t(self.link_key),fg=AMBER)
    def set_save(self,key,color):
        self.save_key=key;self.save_color=color;self.save_status.configure(text=t(key),fg=color)
    def current_button(self):return active_profile(self.config)['buttons'][self.selected]
    def log(self,text):
        self.log_box.configure(state='normal');self.log_box.insert('end',time.strftime('%H:%M:%S')+'  '+str(text)+'\n','dir')
        if int(self.log_box.index('end-1c').split('.')[0])>180:self.log_box.delete('1.0','30.0')
        self.log_box.see('end');self.log_box.configure(state='disabled')
    def mark_dirty(self):
        if self.loading:return
        self.dirty=True;self.disarm(quiet=True);self.set_save('unsaved',AMBER);self.draw_deck()
    def load_profiles(self):
        self.loading=True;self.profiles_box.delete(0,'end')
        for i,p in enumerate(self.config['profiles']):
            self.profiles_box.insert('end',p['name'])
            if p['id']==self.config['active_profile']:self.profiles_box.selection_set(i);self.profiles_box.activate(i)
        self.loading=False;name=active_profile(self.config)['name'];self.profile_title.configure(text=name);self.editor_label.configure(text=name)
    def select_profile(self,event=None):
        if self.loading or not self.profiles_box.curselection():return
        p=self.config['profiles'][self.profiles_box.curselection()[0]]
        if p['id']==self.config['active_profile']:return
        self.disarm(quiet=True);self.config['active_profile']=p['id'];self.selected=0;self.load_profiles();self.load_button();self.mark_dirty()
    def switch_profile(self,pid):
        if not any(p['id']==pid for p in self.config['profiles']):return
        rearm=self.armed;self.disarm(quiet=True);self.config['active_profile']=pid;self.selected=0;self.load_profiles();self.load_button();self.save_sync(rearm=rearm)
    def new_profile(self):
        name=simpledialog.askstring(t('new_profile_title'),t('new_profile_prompt'),parent=self)
        if name is None:return
        draft=copy.deepcopy(self.config);p=copy.deepcopy(active_profile(draft));p['id']=uuid.uuid4().hex[:12];p['name']=name
        for b in p['buttons']:b['tap']=[];b['hold']=[]
        draft['profiles'].append(p);draft['active_profile']=p['id'];self.accept_edit(draft)
    def copy_profile(self):
        try:self.accept_edit(duplicate_profile(self.config,self.config['active_profile']))
        except ValidationError as exc:messagebox.showerror(t('cannot_copy'),str(exc),parent=self)
    def rename_profile(self):
        name=simpledialog.askstring(t('rename_title'),t('rename_prompt'),initialvalue=active_profile(self.config)['name'],parent=self)
        if name is None:return
        draft=copy.deepcopy(self.config);active_profile(draft)['name']=name;self.accept_edit(draft)
    def delete_profile(self):
        if len(self.config['profiles'])==1:messagebox.showinfo(t('keep_one'),t('keep_one_body'),parent=self);return
        if not messagebox.askyesno(t('delete_title'),t('delete_prompt'),parent=self):return
        pid=self.config['active_profile'];draft=copy.deepcopy(self.config);draft['profiles']=[p for p in draft['profiles'] if p['id']!=pid];draft['active_profile']=draft['profiles'][0]['id']
        for p in draft['profiles']:
            for b in p['buttons']:
                for trigger in ('tap','hold'):b[trigger]=[a for a in b[trigger] if not(a['type']=='profile' and a['value']==pid)]
        self.accept_edit(draft)
    def accept_edit(self,draft):
        try:self.config=validate_config(draft);self.selected=0;self.load_profiles();self.load_button();self.mark_dirty()
        except ValidationError as exc:messagebox.showerror(t('check_profile'),str(exc),parent=self)
    def load_button(self):
        self.loading=True;b=self.current_button();self.label_var.set(b['label']);self.icon_var.set(b['icon']);self.color_var.set(b['color']);self.key_title.configure(text=f'{t("key")} {self.selected+1:02d}'+(('  /  '+t('custom_icon')) if b['bitmap'] else ''))
        self.loading=False;self.load_actions();self.draw_deck()
    def load_actions(self):
        self.action_box.delete(0,'end')
        for i,a in enumerate(self.current_button()[self.trigger.get()]):self.action_box.insert('end',f'{i+1:02d}  {action_summary(a)}')
        for key,radio in self.trigger_buttons.items():radio.configure(fg=TEXT if self.trigger.get()==key else MUTED)
    def change_label(self,*args):
        if self.loading:return
        value=self.label_var.get()
        if len(value)>12 or any(not screen_char(c) for c in value):
            self.loading=True;self.label_var.set(self.current_button()['label']);self.loading=False;self.bell();return
        self.current_button()['label']=value;self.mark_dirty()
    def change_icon(self,event=None):self.current_button()['icon']=self.icon_var.get();self.current_button()['bitmap']='';self.mark_dirty();self.load_button()
    def set_color(self,value,quiet=False):
        import re
        if not re.fullmatch(r'#[0-9a-fA-F]{6}',value or ''):
            if not quiet:messagebox.showerror(t('invalid_color'),t('invalid_color_body'),parent=self)
            self.color_var.set(self.current_button()['color']);return
        if value.upper()==self.current_button()['color']:return
        self.current_button()['color']=value.upper();self.color_var.set(value.upper());self.mark_dirty()
    def pick_color(self):
        value=colorchooser.askcolor(self.current_button()['color'],parent=self,title=t('choose_color'))[1]
        if value:self.set_color(value)
    def custom_icon(self):
        path=filedialog.askopenfilename(parent=self,title=t('icon_title'),filetypes=[('PNG images','*.png')])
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
            self.current_button()['bitmap']=bits.hex();self.mark_dirty();self.load_button();self.log(t('icon_imported'))
        except (OSError,ValueError,tk.TclError) as exc:messagebox.showerror(t('icon_fail'),str(exc),parent=self)
    def change_brightness(self,value=None):
        n=int(round(float(self.brightness_var.get())))
        if hasattr(self,'bright_value'):self.bright_value.configure(text=f'{n}%')
        if self.loading:return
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
            self.current_button()[self.trigger.get()]=before;messagebox.showerror(t('check_sequence'),str(exc),parent=self);return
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
            actions[idx],actions[idx+delta]=actions[idx+delta],actions[idx];messagebox.showerror(t('check_sequence'),str(exc),parent=self);return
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
        c=self.canvas;c.delete('all');w=max(420,c.winfo_width());h=max(360,c.winfo_height())
        rtl=self.language=='ar'
        scale=min((w-28)/320,(h-16)/240)
        dw,dh=320*scale,240*scale
        ox,oy=(w-dw)/2,(h-dh)/2
        round_rect(c,ox-7,oy-7,ox+dw+7,oy+dh+7,8,fill='#0C0C0E',outline=BORDER)
        c.create_rectangle(ox+dw+3,oy+dh*0.40,ox+dw+7,oy+dh*0.62,fill='#3A3A40',outline='')
        c.create_rectangle(ox,oy,ox+dw,oy+dh,fill='#08080A',outline='')
        self.tile_bounds=[]
        for i,b in enumerate(active_profile(self.config)['buttons']):
            x=ox+(8+(i%3)*104)*scale;y=oy+(44+(i//3)*89)*scale;tw,th=96*scale,79*scale
            self.tile_bounds.append((x,y,x+tw,y+th));selected=i==self.selected
            round_rect(c,x,y,x+tw,y+th,max(2,2*scale),fill=blend(b['color'],'#08080A',.34 if selected else .16),outline=b['color'] if selected else '#2A2A2E',width=1)
            c.create_line(x+7*scale,y+th-2,x+tw-7*scale,y+th-2,fill=b['color'],width=max(1,int(round(scale))))
            c.create_text(x+tw-7*scale if rtl else x+7*scale,y+9*scale,text=f'{i+1:02d}',anchor='e' if rtl else 'w',fill=MUTED,font=(FONT,max(7,int(8*scale))))
            if b['hold']:
                dot=x+6*scale if rtl else x+tw-10*scale
                c.create_oval(dot,y+6*scale,dot+4*scale,y+10*scale,fill=b['color'],outline='')
            c.create_image(x+tw/2,y+th*0.40,image=self.icon(b))
            c.create_text(x+tw/2,y+th*0.68,text=b['label'] or t('untitled'),fill=TEXT,font=(FONT,max(8,int(10*scale))),width=max(36,tw-12),justify='center')
            count=len(b[self.trigger.get()])
            c.create_text(x+tw/2,y+th*0.86,text=t('one_action') if count==1 else t('many_actions').format(n=count),fill=MUTED,font=(FONT,max(7,int(8*scale))),width=max(36,tw-12),justify='center')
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
        except ValidationError as exc:messagebox.showerror(t('check_profile'),str(exc),parent=self);return
        self.runner.submit(self.current_button()[self.trigger.get()],self.current_button()['label'],dry_run=True)
    def live_test(self):
        if not self.armed or not self.synced:messagebox.showinfo(t('arm_first'),t('arm_first_body'),parent=self);return
        if messagebox.askyesno(t('run_title'),t('run_prompt'),parent=self):
            self.runner.submit(self.synced['buttons'][self.selected][self.trigger.get()],self.current_button()['label'],delay=3);self.iconify()
    def refresh_ports(self):
        self.ports=list_ports();values=[p+'  ·  '+desc for p,desc in self.ports];self.port_combo.configure(values=values)
        if values and self.port_var.get() not in values:self.port_var.set(values[0])
        if not values:self.port_var.set(t('no_port'))
    def toggle_connect(self):
        if self.worker:
            self.disarm(quiet=True);worker=self.worker;worker.stop();worker.join(timeout=2);self.worker=None;self.online=False;self.synced=None;self.pending.clear();self.connect_btn.configure(text=t('connect'));self.link_key='not_connected';self.show_link();return
        if self.demo:messagebox.showinfo(t('demo_mode'),t('demo_info'),parent=self);return
        value=self.port_var.get();port=next((p for p,desc in self.ports if value.startswith(p+'  ·  ')),None)
        if not port:messagebox.showinfo(t('no_device'),t('no_device_body'),parent=self);return
        self.worker=SerialWorker(port,self.events);self.worker.start();self.connect_btn.configure(text=t('disconnect'))
    def next_request(self):self.request+=1;return str(self.request)
    def send(self,msg):
        if not self.worker or not self.online:raise OSError('Device is not connected.')
        self.worker.send(msg)
    def save_sync(self,rearm=False):
        try:
            self.config=validate_config(self.config);write_config(self.path,self.config);self.dirty=False
            if self.worker and self.online:
                self.disarm(quiet=True);self.pending.clear();req=self.next_request();self.pending[req]={'profile':copy.deepcopy(active_profile(self.config)),'sent':time.monotonic(),'message':device_config(self.config,req,self.language),'retry':0,'rearm':rearm}
                self.send(self.pending[req]['message']);self.set_save('syncing',AMBER)
            else:self.set_save('local_only',MUTED)
            self.log(t('saved_log'))
        except (ValueError,OSError) as exc:messagebox.showerror(t('save_fail'),str(exc),parent=self)
    def calibrate(self):
        if not self.online:messagebox.showinfo(t('calibrate_need'),t('calibrate_need_body'),parent=self);return
        self.disarm(quiet=True);self.calibrated=False;self.send({'type':'calibrate','request':self.next_request()});self.log(t('calibrate_log'))
    def toggle_arm(self):
        if self.armed:self.disarm();return
        if self.demo or not self.online or not self.synced or self.dirty or self.pending or not self.calibrated:
            messagebox.showinfo(t('not_ready'),t('not_ready_body'),parent=self);return
        self.armed=True;self.worker.armed=True;self.arm_btn.configure(text=t('armed'),bg=PURPLE);self.log(t('armed_log'))
    def disarm(self,quiet=False):
        was=self.armed;self.armed=False;self.runner.stop_all()
        for data in self.pending.values():data['rearm']=False
        if self.worker:self.worker.armed=False
        if hasattr(self,'arm_btn'):self.arm_btn.configure(text=t('disarmed'),bg=RAISED)
        if was and not quiet:self.log(t('stopped_log'))
    def import_config(self):
        path=filedialog.askopenfilename(parent=self,title=t('import_title'),filetypes=[('Al-Riyane Deck JSON','*.json')])
        if not path:return
        try:
            imported=read_config(Path(path))
            if not messagebox.askyesno(t('import_review'),t('import_prompt'),parent=self):return
            self.disarm();self.config=imported;self.selected=0;self.loading=True;self.brightness_var.set(imported['brightness']);self.loading=False;self.load_profiles();self.load_button();self.mark_dirty();self.log(t('imported_log'))
        except (OSError,ValueError) as exc:messagebox.showerror(t('import_fail'),str(exc),parent=self)
    def export_config(self):
        path=filedialog.asksaveasfilename(parent=self,title=t('export_title'),defaultextension='.json',initialfile='al-riyane-deck-profiles.json',filetypes=[('JSON','*.json')])
        if path:
            try:write_config(Path(path),self.config);self.log(t('exported_log'))
            except (OSError,ValueError) as exc:messagebox.showerror(t('export_fail'),str(exc),parent=self)
    def handle_event(self,event):
        kind=event['kind']
        if kind in ('connection','message') and (not self.worker or event.get('source')!=self.worker.token):return
        if kind=='connection':
            state=event['state'];self.online=state=='online';self.link_detail=event.get('detail','');self.link_key={'online':'connected','connecting':'opening','offline':'offline','disconnected':'not_connected'}.get(state,'offline');self.show_link()
            if not self.online:self.disarm(quiet=True);self.synced=None;self.pending.clear();self.set_save('offline_status',AMBER)
            self.log(event['detail'])
        elif kind=='message':
            msg=event['message'];typ=msg.get('type')
            if typ=='hello':
                if msg.get('boot')!=self.gate.boot:self.gate.reset(msg.get('boot'))
                self.calibrated=bool(msg.get('calibrated'));self.log('Firmware '+str(msg.get('version'))+' · '+str(msg.get('variant')));self.save_sync()
            elif typ=='ack':
                data=self.pending.pop(str(msg.get('request')),None)
                if data:
                    self.synced=data['profile'];self.set_save('synced',GREEN)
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
                else:self.pending.pop(req,None);self.synced=None;self.disarm(quiet=True);self.set_save('sync_fail',AMBER);self.log(t('sync_fail'))
        self.after(80,self.pump)
    def close(self):
        if self.dirty:
            answer=messagebox.askyesnocancel(t('unsaved_title'),t('unsaved_prompt'),parent=self)
            if answer is None:return
            if answer:
                try:write_config(self.path,self.config)
                except (OSError,ValueError) as exc:messagebox.showerror(t('save_fail'),str(exc),parent=self);return
        self.disarm(quiet=True);self.runner.shutdown();self.panic.stopping.set()
        if self.worker:self.worker.stop();self.worker.join(timeout=2)
        self.runner.join(timeout=1);self.destroy()
