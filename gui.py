import tkinter as tk
from tkinter import ttk,messagebox
import queue,subprocess,threading,os,sys,re,time
from pathlib import Path
from lab import RUNS,ROOT,configure
app=tk.Tk();app.title('ARC Laboratory  |  Reproduction suite');app.geometry('840x600');app.minsize(720,530)
bg='#f1f5f8';ink='#112f47';teal='#08776d'
app.configure(bg=bg)
events=queue.Queue();proc=None;folder=None
def label(parent,text,size,fg=ink,background=bg):
    return tk.Label(parent,text=text,bg=background,fg=fg,font=('Segoe UI',size,'bold'),anchor='w')
top=tk.Frame(app,bg=ink,padx=26,pady=15);top.pack(fill='x')
label(top,'ARC   /   Research Laboratory',19,'white',ink).pack(fill='x')
label(top,'CPU   •   21 matrices   /   558 variants   /   24 layouts',10,'#9ae1d7',ink).pack(fill='x')
body=tk.Frame(app,bg=bg);body.pack(fill='both',expand=True,padx=24,pady=14)
buttons=tk.Frame(body,bg=bg);buttons.pack(fill='x')
def button(txt,cmd,color):
    b=tk.Button(buttons,text=txt,command=cmd,bg=color,fg='white',activebackground=ink,activeforeground='white',relief='flat',font=('Segoe UI',10,'bold'),padx=12,pady=9)
    b.pack(side='left',padx=(0,8));return b
def open_runs():
    RUNS.mkdir(exist_ok=True);os.startfile(str(RUNS))
def listen(p):
    for line in p.stdout:events.put(line.rstrip())
    events.put(p.wait())
def start(quick):
    global proc,started,folder
    try:
        configure()
        proc=subprocess.Popen([sys.executable,'-u','lab.py']+(['--quick'] if quick else []),cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace',creationflags=subprocess.CREATE_NO_WINDOW)
    except Exception as e:messagebox.showerror('ARC',str(e));return
    started=time.monotonic();folder=None
    for b in [full,test]:b.config(state='disabled')
    log.delete('1.0','end');bar['value']=0
    threading.Thread(target=listen,args=(proc,),daemon=True).start()
full=button('Full experiment',lambda:start(False),teal)
test=button('Quick test',lambda:start(True),ink)
button('Open results',open_runs,ink)
state=label(body,'Ready   /   Close other CPU-intensive applications before benchmarking.',11);state.pack(fill='x',pady=12)
bar=ttk.Progressbar(body,maximum=100);bar.pack(fill='x')
log=tk.Text(body,bg='white',fg=ink,relief='flat',padx=14,pady=12,font=('Consolas',10),wrap='word')
log.pack(fill='both',expand=True,pady=12)
log.insert('end','1. Run Quick test to check the local environment.\n2. Choose Full experiment to run all stages.\n3. Open results to find the raw measurements and ZIP archive.')
label(body,'Results stay on this computer. No data is uploaded to GitHub.',10,teal).pack(fill='x')
names=dict(comparisons='Reference layers and 1,000-state SPN',batch='Batch throughput for 31 components',verify='Bit branch numbers',results_study='558 variants and byte graphs',layouts='24 layouts',bench='Dependent-call timing',throughput='One and eight streams',certify='Verify results')
stage='Start'
def pump():
    global proc,folder,stage
    while not events.empty():
        item=events.get()
        if isinstance(item,int):
            proc=None
            for b in [full,test]:b.config(state='normal')
            if item==0:bar['value']=100
            state.config(text={0:'Finished. See the ZIP path below.',2:'Run stopped.'}.get(item,'Run failed. Check the log.'))
        else:
            log.insert('end',item+'\n');log.see('end')
            match=re.match(r'\[(\d+)/(\d+)\] (\w+)',item)
            if match:
                i,n,k=match.groups();stage=f'{i}/{n}   '+names.get(k,k);bar['value']=100*(int(i)-1)/int(n)
            if item.startswith('ZIP: '):folder=Path(item[5:].rsplit('_',1)[0]) if not item.endswith('TEST_ONLY.zip') else None
    if proc:state.config(text=f'{stage}    •    {int(time.monotonic()-started)} s')
    app.after(180,pump)
def close():
    if proc:
        if not messagebox.askyesno('ARC','Stop the experiment? Incomplete results will not be archived.'):return
        subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'],creationflags=subprocess.CREATE_NO_WINDOW)
    app.destroy()
app.protocol('WM_DELETE_WINDOW',close);pump();app.mainloop()
