from pathlib import Path
import subprocess
import os, shutil, contextlib, tempfile

def link_or_copy(src, dst):
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)

@contextlib.contextmanager
def compiler():
    gcc = shutil.which('gcc')
    if not gcc:
        raise RuntimeError('GCC missing')
    root = Path(gcc).resolve().parents[1]
    if os.name != 'nt' or (str(root).isascii() and ' ' not in str(root) and len(str(root)) < 70):
        yield gcc, os.environ.copy()
        return
    parents = [Path(root.anchor), Path(tempfile.gettempdir()).resolve(), Path.home().resolve()]
    for parent in parents:
        if ' ' in str(parent) or not str(parent).isascii() or len(str(parent)) > 65:
            continue
        try:
            work = tempfile.TemporaryDirectory(prefix='MRK_', dir=parent)
        except OSError:
            continue
        break
    else:
        raise RuntimeError('Extract the project to a short writable path such as C:/ARK and run START.cmd')
    with work as name:
        folder = Path(name)
        short = folder/'mingw64'
        print('Temporary physical GCC directory:',short,flush=True)
        shutil.copytree(root, short, copy_function=link_or_copy)
        exe = short/'bin'/'gcc.exe'
        env = os.environ.copy()
        env['PATH'] = os.pathsep.join([str(exe.parent)] + [p for p in env['PATH'].split(os.pathsep) if os.path.normcase(p)!=os.path.normcase(str(root/'bin'))])
        for key in ('TEMP','TMP','TMPDIR'):
            env[key] = name
        for key in ('GCC_EXEC_PREFIX','COMPILER_PATH','LIBRARY_PATH','CPATH','C_INCLUDE_PATH'):
            env.pop(key,None)
        manifest = subprocess.check_output([str(exe),'-print-file-name=default-manifest.o'],env=env,text=True).strip()
        print('Manifest lookup:',manifest,flush=True)
        yield str(exe),env


def preflight():
    with tempfile.TemporaryDirectory(dir='.',prefix='probe_') as tmp, compiler() as (gcc,env):
        for flags in (['-O2','-fno-tree-vectorize'],['-O3','-march=native']):
            exe=Path(tmp)/'probe.exe'
            subprocess.run([gcc,*flags,'inputs/MRK_dastur.c','-o',str(exe)],env=env,check=True)
            if not exe.stat().st_size:raise RuntimeError('Empty executable')
    print('GCC preflight OK: scalar + vector',flush=True)
