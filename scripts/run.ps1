# Pass arguments directly to Python. Optional machine-local state lives outside Git.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$settings = Join-Path $root "local-runtime.txt"
$runtime = $env:TVV_HOME
if (-not $runtime -and (Test-Path -LiteralPath $settings)) {
    $runtime = (Get-Content -LiteralPath $settings -Raw -Encoding UTF8).Trim()
}
$python = "python"
$defaults = @{ PYTHONUTF8 = "1"; PYTHONIOENCODING = "utf-8"; OMP_NUM_THREADS = "5" }
if ($runtime) {
    $runtime = (Resolve-Path -LiteralPath $runtime).Path
    $python = Join-Path $runtime ".venv\Scripts\python.exe"
    $defaults["TVV_WORK"] = $runtime
    $defaults["HF_HOME"] = Join-Path $runtime "models"
    $defaults["NUMBA_CACHE_DIR"] = Join-Path $runtime "numba"
}
$changed = @()
try {
    foreach ($key in $defaults.Keys) {
        if (-not [Environment]::GetEnvironmentVariable($key, "Process")) {
            [Environment]::SetEnvironmentVariable($key, $defaults[$key], "Process")
            $changed += $key
        }
    }
    & $python (Join-Path $PSScriptRoot "threads.py") @args
    $code = $LASTEXITCODE
} finally {
    foreach ($key in $changed) {
        Remove-Item -LiteralPath "Env:$key" -ErrorAction SilentlyContinue
    }
}
exit $code
