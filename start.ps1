[CmdletBinding()]
param([switch]$CheckOnly)
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    $frontend = Join-Path $PSScriptRoot 'frontend'
    $history = if ($env:RESOLVEIQ_HISTORY_DB) { $env:RESOLVEIQ_HISTORY_DB } else { 'database\resolveiq.db' }
    $files = @($python, $history, 'frontend\node_modules\vite\bin\vite.js',
        'data-science\model_reports\metrics.json', 'data-science\model_reports\examples.json',
        'business-intelligence\dashboard.json', 'business-intelligence\eda_results.json',
        'business-intelligence\insights.md', 'backend\knowledge\articles.json')
    foreach ($model in 'ticket','sla','duration') {
        $files += "data-science\models\$model.joblib"
    }
    $demo = if ($env:RESOLVEIQ_DEMO_DB) { $env:RESOLVEIQ_DEMO_DB } else { 'backend\runtime\demo.db' }
    if (-not (Test-Path -LiteralPath $demo -PathType Leaf)) {
        $files += 'data\synthetic\employees.csv','data\synthetic\engineers.csv'
    }
    $missing = @($files | Where-Object { -not (Test-Path -LiteralPath $_ -PathType Leaf) })
    if ($missing.Count) { throw "Missing prerequisites. Follow README setup. Missing: $($missing -join ', ')" }
    if (-not (Get-Command node.exe -ErrorAction SilentlyContinue)) { throw 'Install Node.js 24 and run npm ci in frontend.' }
    & $python -c "from backend.app.main import app; import uvicorn, onnxruntime, tokenizers"
    if ($LASTEXITCODE) { throw 'Check backend configuration and install backend/requirements.txt.' }
    & node.exe -e "const p=require('./frontend/package.json');for(const dep of Object.keys(p.dependencies))require.resolve(dep,{paths:[require('path').resolve('frontend')]})"
    if ($LASTEXITCODE) { throw 'Missing frontend dependencies. Run npm ci in frontend.' }
    Write-Host 'ResolveIQ prerequisites found.'
    if ($CheckOnly) { return }
    $listeners = [System.Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners()
    $busy = @(8000,5173 | Where-Object { $listeners.Port -contains $_ })
    if ($busy.Count) { throw "Port(s) $($busy -join ', ') already in use. Check existing servers before restarting." }
    Start-Process -FilePath $python -WorkingDirectory $PSScriptRoot -ArgumentList '-m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000' -WindowStyle Normal
    Start-Process -FilePath (Get-Command node.exe).Source -WorkingDirectory $frontend -ArgumentList 'node_modules/vite/bin/vite.js' -WindowStyle Normal
    Write-Host 'Starting http://127.0.0.1:5173 and http://127.0.0.1:8000/docs. Press Ctrl+C in each server window to stop.'
} finally {
    Pop-Location
}
