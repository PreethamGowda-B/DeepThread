$root = Split-Path -Parent $PSScriptRoot
$env:PYTHONPATH = "$root\Backend\src"
Set-Location "$root\Backend"
& "$root\Backend\.venv\Scripts\python.exe" run_server.py
