param([switch]$Quick,[switch]$Full)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
Set-Location -LiteralPath $PSScriptRoot
$root=Join-Path $PSScriptRoot '.runtime'
$log=Join-Path $PSScriptRoot 'setup.log'
function Note([string]$line) {
  Write-Host $line
  Add-Content -LiteralPath $log -Value $line -Encoding UTF8
}
function Asset([string]$repo,[string]$pattern,[string]$file) {
  $meta=Invoke-RestMethod -Uri "https://api.github.com/repos/$repo/releases/latest" -Headers @{'User-Agent'='ARC-Local-Lab'}
  $a=$meta.assets | Where-Object { $_.name -match $pattern } | Sort-Object size | Select-Object -First 1
  if (!$a -or $a.digest -notmatch '^sha256:[0-9a-f]{64}$') {throw "No verified matching release for $repo. Check setup.log."}
  Note ("Downloading " + $a.name + " (" + [math]::Ceiling($a.size/1MB) + " MB)")
  $expected=$a.digest.Substring(7)
  if (!(Test-Path -LiteralPath $file) -or (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $expected) {
    $client=New-Object System.Net.WebClient
    $client.Headers['User-Agent']='ARC-Local-Lab'
    try { $client.DownloadFile($a.browser_download_url,$file) } finally { $client.Dispose() }
  }
  if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $expected) { throw 'Archive SHA256 mismatch. Retry START.cmd.' }
  Note "Verified SHA256 $expected"
}
function Unpack([string]$file,[string]$dir) {
  if (Test-Path -LiteralPath $dir) { Remove-Item -LiteralPath $dir -Recurse -Force }
  New-Item -ItemType Directory -Path $dir -Force | Out-Null
  & "$env:SystemRoot\System32\tar.exe" -xf $file -C $dir
  if ($LASTEXITCODE -ne 0) { throw "Extraction failed. Use a short writable path like C:\ARC_Full." }
}
try {
  Note ("ARC local setup " + (Get-Date -Format s))
  if (![Environment]::Is64BitOperatingSystem) { throw 'Windows x64 required' }
  [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12
  New-Item -ItemType Directory -Force -Path $root | Out-Null
  foreach ($key in 'PYTHONPATH','PYTHONHOME','PYTHONOPTIMIZE','VIRTUAL_ENV','TCL_LIBRARY','TK_LIBRARY','GCC_EXEC_PREFIX','COMPILER_PATH','LIBRARY_PATH','CPATH','C_INCLUDE_PATH') {
    [Environment]::SetEnvironmentVariable($key,$null,'Process')
  }
  $env:PYTHONNOUSERSITE='1'
  $env:PYTHONUTF8='1'
  $env:ARC_LOCAL='1'
  $env:PIP_CACHE_DIR="$root\pip-cache"
  $env:PIP_CONFIG_FILE='NUL'
  $env:PATH="$env:SystemRoot\System32;$env:SystemRoot;$env:SystemRoot\System32\WindowsPowerShell\v1.0"
  $py="$root\cpython\python\python.exe"
  $bin="$root\compiler\mingw64\bin"
  if (!(Test-Path "$root\python.ok") -or !(Test-Path $py)) {
    Get-ChildItem -LiteralPath $root -Filter 'packages-*.ok' | Remove-Item -Force
    Note '[1/3] Preparing local Python 3.12 x64'
    Asset 'astral-sh/python-build-standalone' '^cpython-3\.12\.\d+\+\d+-x86_64-pc-windows-msvc-install_only(_stripped)?\.tar\.gz$' "$root\python.tar.gz"
    Unpack "$root\python.tar.gz" "$root\cpython"
    if (!(Test-Path $py)) { throw 'Local python.exe missing' }
    & $py -c "import sys,struct; assert sys.version_info[:2]==(3,12) and struct.calcsize('P')==8"
    if ($LASTEXITCODE) { throw 'Local Python validation failed' }
    'ok' | Set-Content "$root\python.ok"
    Remove-Item "$root\python.tar.gz"
  }
  if (!(Test-Path "$root\compiler.ok") -or !(Test-Path "$bin\gcc.exe")) {
    Note '[2/3] Preparing local WinLibs GCC x64'
    Asset 'brechtsanders/winlibs_mingw' '^winlibs-x86_64-.*\.zip$' "$root\compiler.zip"
    Unpack "$root\compiler.zip" "$root\compiler"
    if (!(Test-Path "$bin\gcc.exe")) { throw 'GCC missing after extraction' }
    'ok' | Set-Content "$root\compiler.ok"
    Remove-Item "$root\compiler.zip"
  }
  $env:PATH="$bin;$root\cpython\python;$env:PATH"
  $tcl=Get-ChildItem "$root\cpython\python" -Recurse -Filter init.tcl | Select-Object -First 1
  $tk=Get-ChildItem "$root\cpython\python" -Recurse -Filter tk.tcl | Select-Object -First 1
  if ($tcl) { $env:TCL_LIBRARY=$tcl.DirectoryName }
  if ($tk) { $env:TK_LIBRARY=$tk.DirectoryName }
  $hash=(Get-FileHash 'requirements.txt').Hash
  $marker="$root\packages-$hash.ok"
  if (!(Test-Path $marker)) {
    Note '[3/3] Installing local packages'
    & $py -m pip --version
    if ($LASTEXITCODE) { & $py -m ensurepip }
    & $py -m pip --isolated install --disable-pip-version-check --no-user --cache-dir "$root\pip-cache" --only-binary=:all: --no-warn-script-location --log "$root\pip.log" -r requirements.txt
    if ($LASTEXITCODE) { throw 'pip failed. See .runtime\pip.log' }
    'ok' | Set-Content $marker
  }
  & $py -c "import numpy,psutil,sys; print(sys.executable,sys.version)"
  if ($LASTEXITCODE) { Remove-Item $marker -ErrorAction SilentlyContinue; throw 'Package check failed. Retry START.cmd.' }
  & "$bin\gcc.exe" --version
  if ($LASTEXITCODE) { throw 'Local GCC check failed' }
  if ($Quick) { & $py lab.py --quick }
  elseif ($Full) { & $py lab.py }
  else {
    $ErrorActionPreference="Continue"
    & $py -c "import tkinter as t; w=t.Tk();w.withdraw();w.destroy()" 2>$null
    $tkExit=$LASTEXITCODE
    $ErrorActionPreference="Stop"
    if ($tkExit) { Note 'Using console mode'; & $py console.py }
    else { & $py gui.py }
  }
  if ($LASTEXITCODE) { throw "Lab exit code $LASTEXITCODE. Check runs and the console." }
} catch {
  Note ("ERROR: " + $_.Exception.Message + " at line " + $_.InvocationInfo.ScriptLineNumber)
  exit 1
}
