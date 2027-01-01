param(
    [switch]$OneDir,
    [switch]$IncludeLocalClassicAudio,
    [string]$PythonExe,
    [string]$Name = 'StargateDialer',
    [string]$DistPath = 'dist'
)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
if (!$PythonExe) {
    $projectPython = Join-Path $root '.venv-design\Scripts\python.exe'
    $PythonExe = if (Test-Path -LiteralPath $projectPython) { $projectPython } else { 'python' }
}
if ($Name -notmatch '^[A-Za-z0-9_-]+$') { throw 'Invalid build name' }
$dist = if ([IO.Path]::IsPathRooted($DistPath)) { $DistPath } else { Join-Path $root $DistPath }
$work = Join-Path $root ("build\" + $Name)
$icon = Join-Path $root 'assets\stargate_icon.ico'
$assetItems = @(
    @('assets\fonts','assets/fonts'),
    @('assets\sounds_cinematic','assets/sounds_cinematic'),
    @('assets\dhd_original.png','assets'),
    @('assets\ATTRIBUTION.md','assets')
)
# Only an explicitly requested personal build includes the already-present legacy FX.
if ($IncludeLocalClassicAudio) {
    $classic = @('symbol_beep.mp3','symbol_engaging.mp3','ring.mp3','chev_lock.mp3','ring_fail.mp3','shutdown.mp3','kawoosh.mp3','sequence_complete.mp3','iris_open.mp3','iris_close.mp3')
    foreach ($file in $classic) {
        $assetItems += ,@("assets\sounds\$file",'assets/sounds')
    }
}
$assetArgs = @()
foreach ($item in $assetItems) {
    $asset = Join-Path $root $item[0]
    if (!(Test-Path -LiteralPath $asset)) { throw "Required asset missing: $asset" }
    $assetArgs += @('--add-data',("$asset;" + $item[1]))
}
Write-Host 'Installing verified runtime and build dependencies in selected Python...'
& $PythonExe -m pip install -r (Join-Path $root 'requirements.txt') -r (Join-Path $root 'requirements-build.txt')
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
$mode = if ($OneDir) { '--onedir' } else { '--onefile' }
& $PythonExe -m PyInstaller --noconfirm --clean --windowed $mode --name $Name --icon $icon --collect-submodules glcontext --hidden-import glcontext.wgl --distpath $dist --workpath $work --specpath $work @assetArgs (Join-Path $root 'stargate_app.py')
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
Write-Host "Build complete: $dist"
