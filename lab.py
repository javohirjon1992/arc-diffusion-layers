"""ARK laboratory. No network access is needed after setup."""
import csv,datetime,hashlib,html,json,os,platform,shutil,statistics,subprocess,sys,time,zipfile
from pathlib import Path
import psutil,numpy as np
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'reproduce'))
from verify import cpu_name
RUNS=ROOT/'runs'
STEPS='check archive_audit verify algebra cells aligned structure extended comparator results_study layouts certify comparisons bench throughput batch'.split()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(path,value):path.write_text(json.dumps(value,indent=2),encoding='utf8')
def read(p):return json.loads(p.read_text(encoding='utf8'))
def configure():
    os.environ.update(PYTHONUTF8='1',PYTHONUNBUFFERED='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    os.environ.pop('PYTHONOPTIMIZE',None)
    os.environ['PYTHONIOENCODING']='utf-8'
    if os.name=='nt' and not os.environ.get('ARK_LOCAL'):
        for folder in [ROOT/'tools/ucrt64/bin',Path('C:/msys64/ucrt64/bin'),Path('C:/msys64/mingw64/bin')]:
            if (folder/'gcc.exe').exists():
                os.environ['PATH']=str(folder)+os.pathsep+os.environ['PATH']
                break
    if not shutil.which('gcc'):raise RuntimeError('GCC missing. Run START.cmd.')
def machine():
    def gcc(arg):return subprocess.check_output(['gcc',arg],text=True,errors='replace').splitlines()[0]
    target=gcc('-dumpmachine')
    if os.name=='nt' and not target.startswith('x86_64-w64-mingw'):raise RuntimeError('Use 64-bit MinGW-w64 GCC')
    info=dict(cpu=cpu_name(),physical_cores=psutil.cpu_count(False),logical_cpus=psutil.cpu_count(),
        ram_GiB=round(psutil.virtual_memory().total/2**30,2),os=platform.platform(),architecture=platform.machine(),
        python=platform.python_version(),gcc=gcc('--version'),target=target,numpy=np.__version__,
        psutil=psutil.__version__,clock=time.get_clock_info('perf_counter').implementation,engine='CPU, pinned scalar chains and GCC auto-vectorization benchmark')
    if os.name=='nt':
        try:
            command="""$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[Text.Encoding]::UTF8; [pscustomobject]@{CPU=(Get-CimInstance Win32_Processor | Select-Object Name,MaxClockSpeed,NumberOfCores,NumberOfLogicalProcessors);GPU=(Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion);RAM=(Get-CimInstance Win32_PhysicalMemory | Select-Object Capacity,ConfiguredClockSpeed);Windows=(Get-CimInstance Win32_OperatingSystem | Select-Object Caption,BuildNumber)} | ConvertTo-Json -Depth 4 -Compress"""
            info['hardware']=json.loads(subprocess.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],timeout=35,stderr=subprocess.DEVNULL).decode('utf-8-sig'))
        except Exception:info['hardware']='Optional CIM query unavailable'
    return info
def pack(d,status):
    files=sorted(p for p in d.rglob('*') if p.is_file() and p.name!='SHA256SUMS' and not set(p.parts)&{'_build','__pycache__'})
    manifest=d/'SHA256SUMS'
    manifest.write_text(''.join(digest(p)+'  '+p.relative_to(d).as_posix()+'\n' for p in files),encoding='utf8')
    out=d.parent/(d.name+'_'+status+'.zip')
    with zipfile.ZipFile(out,'w',8) as z:
        for p in files+[manifest]:z.write(p,p.relative_to(d))
    with zipfile.ZipFile(out) as z:
        if z.testzip():raise IOError('ZIP verification failed')
    print('ZIP:',out,flush=True)
def run(quick=False):
    configure()
    d=RUNS/datetime.datetime.now(datetime.timezone.utc).strftime('ARK_%Y%m%d_%H%M%S_%fZ')
    (d/'data').mkdir(parents=True)
    for name in ['inputs','reproduce']:shutil.copytree(ROOT/name,d/name,ignore=shutil.ignore_patterns('__pycache__'))
    for name in ['lab.py','requirements.txt']:shutil.copy(ROOT/name,d/name)
    shutil.copy(d/'inputs/parameters.json',d/'data')
    stages=['check','archive_audit','bench','throughput'] if quick else STEPS
    elapsed={}
    try:
        print('RUN:',d,flush=True)
        print('Checking batch compilation before experiments...',flush=True)
        subprocess.run([sys.executable,'-B','-c',"import sys;sys.path.insert(0,'reproduce');from mrkcompiler import preflight;preflight()"],cwd=d,check=True)
        info=machine();save(d/'machine.json',info)
        print(info['cpu'],info['gcc'],flush=True)
        for i,stage in enumerate(stages,1):
            print(f'[{i}/{len(stages)}] {stage}',flush=True)
            start=time.perf_counter()
            with (d/'log.txt').open('ab') as log:
                log.write(('\n### '+stage+'\n').encode())
                proc=subprocess.run([sys.executable,'-B','-u','reproduce/'+stage+'.py'],cwd=d,stdout=log,stderr=subprocess.STDOUT)
            if proc.returncode:
                print((d/'log.txt').read_text(errors='replace')[-1000:]);raise RuntimeError(stage+' failed')
            elapsed[stage]=round(time.perf_counter()-start,3);save(d/'durations_seconds.json',elapsed)
            shutil.rmtree(d/'_build',ignore_errors=True)
        status='TEST_ONLY' if quick else 'COMPLETE'
    except Exception as exc:
        (d/'ERROR.txt').write_text(str(exc),encoding='utf8');pack(d,'FAILED');raise
    pack(d,status)
    return status
if __name__=='__main__':
    if sys.flags.optimize:raise SystemExit('Assertions must be enabled')
    run('--quick' in sys.argv)
