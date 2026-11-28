<#
InterviewMind AI launcher (used by run.bat, stop.bat and check.bat).

  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\launcher.ps1 -Action check|run|stop

Rules: never overwrites .env files, never deletes data, installs dependencies only
when they are missing, never starts a second copy of a running server, and stop
only kills processes recorded in .launcher\pids.json by this launcher.
#>
param(
    [ValidateSet('check', 'run', 'stop')]
    [string]$Action = 'check'
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root 'backend'
$Frontend = Join-Path $Root 'frontend'
$StateDir = Join-Path $Root '.launcher'
$PidFile = Join-Path $StateDir 'pids.json'
$BackendPort = 8000
$FrontendPort = 3000
$script:Failures = 0
$script:Warnings = 0

function Ok($msg)   { Write-Host "  [OK]   $msg" -ForegroundColor Green }
function Warn($msg) { Write-Host "  [WARN] $msg" -ForegroundColor Yellow; $script:Warnings++ }
function Fail($msg) { Write-Host "  [FAIL] $msg" -ForegroundColor Red; $script:Failures++ }
function Info($msg) { Write-Host "         $msg" -ForegroundColor Gray }
function Section($msg) { Write-Host ""; Write-Host "== $msg" -ForegroundColor Cyan }

function Read-DotEnv([string]$path) {
    $values = @{}
    if (Test-Path -LiteralPath $path) {
        foreach ($line in Get-Content -LiteralPath $path) {
            if ($line -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)\s*$' -and $line -notmatch '^\s*#') {
                $values[$Matches[1]] = $Matches[2].Trim('"').Trim("'")
            }
        }
    }
    return $values
}

function Get-Python {
    $venvPy = Join-Path $Root '.venv\Scripts\python.exe'
    if (Test-Path -LiteralPath $venvPy) { return $venvPy }
    $venvPy = Join-Path $Backend '.venv\Scripts\python.exe'
    if (Test-Path -LiteralPath $venvPy) { return $venvPy }
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source -notlike '*WindowsApps*') { return $cmd.Source }
    $cmd = Get-Command py -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    return $null
}

function Get-Ollama {
    $cmd = Get-Command ollama -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $default = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
    if (Test-Path -LiteralPath $default) { return $default }
    return $null
}

function Test-PortListening([int]$port) {
    try {
        return [bool](Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction Stop)
    } catch {
        return [bool](netstat -ano | Select-String -Pattern "[:.]$port\s+\S+\s+LISTENING")
    }
}

function Test-Http([string]$url, [int]$timeoutSec = 3) {
    try {
        $r = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec $timeoutSec
        return $r.StatusCode -ge 200 -and $r.StatusCode -lt 500
    } catch { return $false }
}

# ---------------------------------------------------------------- checks
function Invoke-Checks([switch]$InstallMissing) {
    Section "Project"
    Ok "Root: $Root"
    foreach ($p in @($Backend, $Frontend, (Join-Path $Backend 'main.py'), (Join-Path $Frontend 'package.json'))) {
        if (-not (Test-Path -LiteralPath $p)) { Fail "Missing $p" }
    }

    Section "Python backend"
    $py = Get-Python
    if (-not $py) {
        Fail "Python not found. Install Python 3.10+ from https://www.python.org/downloads/ (tick 'Add to PATH')."
    } else {
        $ver = & $py -c "import sys; print('%d.%d' % sys.version_info[:2])"
        if ([version]$ver -lt [version]'3.10') { Fail "Python $ver found at $py; 3.10+ is required." }
        else { Ok "Python $ver ($py)" }
        $probe = "import importlib.util as u, sys; m=[x for x in ('fastapi','uvicorn','sqlalchemy','aiosqlite','asyncpg','pydantic_settings','langgraph','langchain_core','httpx','pypdf','numpy','multipart') if u.find_spec(x) is None]; print(','.join(m))"
        $missing = (& $py -c $probe).Trim()
        if ($missing) {
            if ($InstallMissing) {
                Warn "Missing Python packages: $missing. Installing from backend\requirements.txt (one time)..."
                & $py -m pip install -r (Join-Path $Backend 'requirements.txt')
                if ($LASTEXITCODE -ne 0) { Fail "pip install failed. Run: `"$py`" -m pip install -r backend\requirements.txt" }
                else { Ok "Backend dependencies installed" }
            } else {
                Fail "Missing Python packages: $missing. Run: `"$py`" -m pip install -r backend\requirements.txt"
            }
        } else { Ok "Backend dependencies present" }
    }

    Section "Node.js frontend"
    $node = Get-Command node -ErrorAction SilentlyContinue
    $npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if (-not $node -or -not $npm) {
        Fail "Node.js/npm not found. Install Node.js 18+ LTS from https://nodejs.org/"
    } else {
        $nv = (& node --version).TrimStart('v')
        if ([version]($nv.Split('-')[0]) -lt [version]'18.0') { Fail "Node $nv found; 18+ is required." } else { Ok "Node $nv, npm $(& npm.cmd --version)" }
        if (-not (Test-Path -LiteralPath (Join-Path $Frontend 'node_modules\vite'))) {
            if ($InstallMissing) {
                Warn "frontend\node_modules missing. Running npm install (one time)..."
                Push-Location $Frontend; try { & npm.cmd install } finally { Pop-Location }
                if ($LASTEXITCODE -ne 0) { Fail "npm install failed. Run it manually in the frontend folder." } else { Ok "Frontend dependencies installed" }
            } else { Fail "frontend\node_modules missing. Run: cd frontend && npm install" }
        } else { Ok "Frontend dependencies present" }
    }

    Section "Configuration (.env files are never modified)"
    $envFile = Join-Path $Backend '.env'
    $cfg = Read-DotEnv $envFile
    if (Test-Path -LiteralPath $envFile) { Ok "backend\.env found" }
    else { Warn "backend\.env not found: built-in defaults will be used (local SQLite, local Ollama). Template: backend\.env.example" }
    if ($cfg.ContainsKey('GEMINI_API_KEY') -or $cfg.ContainsKey('GEMINI_API_KEYS')) {
        Warn "backend\.env still contains GEMINI_* keys. They are unused; revoke them and delete those lines."
    }
    if (Test-Path -LiteralPath (Join-Path $Frontend '.env')) { Ok "frontend\.env found" }
    else { Info "frontend\.env not found: the frontend uses http://127.0.0.1:$BackendPort" }
    $script:Cfg = $cfg

    Section "Ollama (local AI)"
    $ollamaUrl = if ($cfg['OLLAMA_BASE_URL']) { $cfg['OLLAMA_BASE_URL'].TrimEnd('/') } else { 'http://localhost:11434' }
    $models = @(
        $(if ($cfg['OLLAMA_CHAT_MODEL']) { $cfg['OLLAMA_CHAT_MODEL'] } else { 'qwen3:4b' }),
        $(if ($cfg['OLLAMA_EMBEDDING_MODEL']) { $cfg['OLLAMA_EMBEDDING_MODEL'] } else { 'qwen3-embedding:0.6b' })
    )
    $fallback = if ($cfg.ContainsKey('OLLAMA_FALLBACK_CHAT_MODEL')) { $cfg['OLLAMA_FALLBACK_CHAT_MODEL'] } else { 'qwen3:1.7b' }
    $ollama = Get-Ollama
    if (-not $ollama) {
        Warn "Ollama not installed. AI evaluation will use labelled heuristic fallbacks. Install: winget install --id Ollama.Ollama"
    } else {
        Ok "Ollama: $ollama"
        if (-not (Test-Http "$ollamaUrl/api/version")) {
            if ($Action -eq 'run' -and $ollamaUrl -match 'localhost|127\.0\.0\.1') {
                Info "Ollama server not responding; starting 'ollama serve'..."
                $p = Start-Process -FilePath $ollama -ArgumentList 'serve' -WindowStyle Minimized -PassThru
                $script:Started += @(@{ name = 'ollama'; pid = $p.Id; process = $p.ProcessName; started = $p.StartTime.ToString('o') })
                for ($i = 0; $i -lt 20 -and -not (Test-Http "$ollamaUrl/api/version"); $i++) { Start-Sleep -Milliseconds 500 }
            }
        }
        if (Test-Http "$ollamaUrl/api/version") {
            Ok "Ollama server reachable at $ollamaUrl"
            $tags = (Invoke-RestMethod -Uri "$ollamaUrl/api/tags" -TimeoutSec 5).models.name
            foreach ($m in $models + @($fallback) | Where-Object { $_ }) {
                $full = if ($m -like '*:*') { $m } else { "${m}:latest" }
                if ($tags -contains $m -or $tags -contains $full) { Ok "Model installed: $m" }
                else { Warn "Model missing: $m. Run: ollama pull $m" }
            }
        } else {
            Warn "Ollama server not reachable at $ollamaUrl. Start the Ollama app; AI features fall back until then."
        }
    }

    Section "Ports"
    foreach ($port in @($BackendPort, $FrontendPort)) {
        if (Test-PortListening $port) { Info "Port $port is in use (server already running?)" } else { Ok "Port $port free" }
    }
}

function Show-DatasetStatus($h) {
    if ($h.dataset -and $h.dataset.loaded) {
        Ok "Dataset: $($h.dataset.source) (version $($h.dataset.dataset_version); $($h.dataset.counts.questions) questions, $($h.dataset.counts.roles) roles)"
        if ($h.dataset.source -ne 'database') { Info "Using the local development database, not Supabase. See docs\DATABASE.md." }
    } else {
        Fail "Dataset not loaded: $($h.dataset.error)"
        if ($h.checks.database -eq 'sqlite_fallback') {
            Info "Import it into the local development DB, then restart:  cd backend; python scripts\import_datasets.py --apply --target local"
        } else {
            Info "Import it into Supabase, then restart:  cd backend; python -m alembic upgrade head; python scripts\import_datasets.py --apply"
        }
    }
}

# ---------------------------------------------------------------- run / stop
function Save-Pids($entries) {
    New-Item -ItemType Directory -Force -Path $StateDir | Out-Null
    $existing = @()
    # Pipe through ForEach-Object: Windows PowerShell 5.1 returns a JSON array as one object otherwise.
    if (Test-Path -LiteralPath $PidFile) { $existing = @(Get-Content -LiteralPath $PidFile -Raw | ConvertFrom-Json | ForEach-Object { $_ }) }
    ConvertTo-Json @($existing + $entries) | Set-Content -LiteralPath $PidFile -Encoding utf8
}

function Start-Servers {
    $script:Started = @()
    Invoke-Checks -InstallMissing
    if ($script:Failures -gt 0) {
        Write-Host ""; Write-Host "Cannot start: fix the [FAIL] items above (or run check.bat)." -ForegroundColor Red
        if ($script:Started.Count) { Save-Pids $script:Started }
        exit 1
    }
    $py = Get-Python
    Section "Starting services"
    if (Test-PortListening $BackendPort) {
        if (Test-Http "http://127.0.0.1:$BackendPort/api/health" 5) { Ok "Backend already running on port $BackendPort; not starting a second copy" }
        else { Fail "Port $BackendPort is used by another program. Stop it first." }
    } else {
        $cmd = "title InterviewMind Backend && cd /d `"$Backend`" && `"$py`" -m uvicorn main:app --host 127.0.0.1 --port $BackendPort"
        $p = Start-Process -FilePath 'cmd.exe' -ArgumentList '/k', $cmd -PassThru
        $script:Started += @(@{ name = 'backend'; pid = $p.Id; process = $p.ProcessName; started = $p.StartTime.ToString('o') })
        Ok "Backend starting in a new window (PID $($p.Id))"
    }
    if (Test-PortListening $FrontendPort) {
        Ok "Frontend already running on port $FrontendPort; not starting a second copy"
    } else {
        $cmd = "title InterviewMind Frontend && cd /d `"$Frontend`" && npm.cmd run dev"
        $p = Start-Process -FilePath 'cmd.exe' -ArgumentList '/k', $cmd -PassThru
        $script:Started += @(@{ name = 'frontend'; pid = $p.Id; process = $p.ProcessName; started = $p.StartTime.ToString('o') })
        Ok "Frontend starting in a new window (PID $($p.Id))"
    }
    if ($script:Started.Count) { Save-Pids $script:Started }

    Info "Waiting for the backend health check (up to 60 s)..."
    $healthy = $false
    for ($i = 0; $i -lt 60; $i++) {
        if (Test-Http "http://127.0.0.1:$BackendPort/api/health" 2) { $healthy = $true; break }
        Start-Sleep -Seconds 1
    }
    if ($healthy) {
        $h = Invoke-RestMethod "http://127.0.0.1:$BackendPort/api/health" -TimeoutSec 10
        Ok "Backend healthy: status=$($h.status) database=$($h.checks.database) ai=$($h.checks.ai_provider)"
        Show-DatasetStatus $h
    } else { Warn "Backend did not answer /api/health within 60 s. Check the 'InterviewMind Backend' window for errors." }

    Write-Host ""
    Write-Host "  App:       http://localhost:$FrontendPort" -ForegroundColor Green
    Write-Host "  API docs:  http://127.0.0.1:$BackendPort/docs" -ForegroundColor Green
    Write-Host "  Health:    http://127.0.0.1:$BackendPort/api/health" -ForegroundColor Green
    Write-Host "  Stop with: stop.bat" -ForegroundColor Green
    if ($script:Failures -gt 0) { exit 1 }
}

function Stop-Servers {
    Section "Stopping services started by run.bat"
    if (-not (Test-Path -LiteralPath $PidFile)) { Info "Nothing recorded in .launcher\pids.json; nothing to stop."; return }
    $entries = @(Get-Content -LiteralPath $PidFile -Raw | ConvertFrom-Json | ForEach-Object { $_ })
    $remaining = @()
    foreach ($e in $entries) {
        $proc = Get-Process -Id $e.pid -ErrorAction SilentlyContinue
        if (-not $proc) { Info "$($e.name) (PID $($e.pid)) is not running"; continue }
        # Windows reuses PIDs: only stop the process this launcher actually started.
        $expected = if ($e.process) { $e.process } elseif ($e.name -eq 'ollama') { 'ollama' } else { 'cmd' }
        $sameStart = $true
        if ($e.started) {
            try { $sameStart = [Math]::Abs(($proc.StartTime - [datetime]::Parse($e.started)).TotalSeconds) -lt 2 } catch { $sameStart = $false }
        }
        if ($proc.ProcessName -ne $expected -or -not $sameStart) {
            Info "$($e.name): PID $($e.pid) now belongs to another process ($($proc.ProcessName)); not stopping it"
            continue
        }
        # /T stops the whole tree that this launcher created (cmd -> python/node children).
        & taskkill.exe /PID ([int]$e.pid) /T /F 2>&1 | Out-Null
        if ($LASTEXITCODE -eq 0) { Ok "Stopped $($e.name) (PID $($e.pid))" }
        else { Fail "Could not stop $($e.name) (PID $($e.pid)); close its window manually."; $remaining += $e }
    }
    if ($remaining.Count) { ConvertTo-Json @($remaining) | Set-Content -LiteralPath $PidFile -Encoding utf8 }
    else { Remove-Item -LiteralPath $PidFile -Force }
}

switch ($Action) {
    'check' {
        Invoke-Checks
        Section "Running services"
        if (Test-Http "http://127.0.0.1:$BackendPort/api/health") {
            Ok "Backend responding on $BackendPort"
            Show-DatasetStatus (Invoke-RestMethod "http://127.0.0.1:$BackendPort/api/health" -TimeoutSec 10)
        } else { Info "Backend not running (dataset status is reported once it runs)" }
        if (Test-Http "http://localhost:$FrontendPort") { Ok "Frontend responding on $FrontendPort" } else { Info "Frontend not running" }
        Write-Host ""
        Write-Host "Summary: $script:Failures failure(s), $script:Warnings warning(s)." -ForegroundColor $(if ($script:Failures) { 'Red' } elseif ($script:Warnings) { 'Yellow' } else { 'Green' })
        if ($script:Failures -gt 0) { exit 1 }
    }
    'run' { Start-Servers }
    'stop' { Stop-Servers; if ($script:Failures -gt 0) { exit 1 } }
}

