# Stargate Dialing Computer + DHD (Cross-Platform)

A desktop fan-made SG-1 dialing simulator built with Python, Pygame and optional real-time ModernGL rendering. The cinematic 2.0 upgrade retains a 2.5D fallback for systems without OpenGL 3.3.

## Cinematic 2.0

- Actual GPU-rendered chamber: perspective camera, geometric gate and rotating glyph carrier, mechanical chevrons, textured surfaces, shadow maps, blue portal illumination and post-process bloom.
- Animated three-dimensional opening surge, procedural event horizon, and moving iris blades.
- Tactile, original DHD artwork with all 39 accurately mapped glyphs; colored selected/locked/hover states and a raised engage dome.
- Curated offline address archive: nine episode-referenced entries, seven Earth-origin dialable sequences, and explicit reference-only entries for Earth and unverified Dakara. Sources and episode references are displayed in the archive; no bulk fan database was copied.
- Thirteen original nonmusical stereo effects, including seamless machinery/ambient loops and synchronized opening, iris, and connection sounds. No franchise audio is required or included in the new build.
- Responsive layout, mouse and keyboard controls, simulated 38-minute auto-close and dial history. GPU mode automatically falls back to 2.5D if unsupported.

## Quick start

1. Install Python 3.10+.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run:

```bash
python stargate_app.py
```

## Design regression tests

Run `python -m unittest discover -s tests -v` for silent coverage of responsive layout, all 39 DHD hit regions, complete dial, archive, font mapping, original audio, iris/IDC and keyboard input. For an actual OpenGL acceptance test on Windows PowerShell, use `$env:STARGATE_TEST_GPU='1'; python -m unittest discover -s tests -p test_gpu_room.py -v`. The app uses fallback when OpenGL is unavailable.

Python 3.14+ uses Pygame Community Edition, which exposes the same `pygame` import.

## Build Windows EXE (GUI)

1. Install build tools:

```bash
pip install -r requirements-build.txt
```

2. Build the executable:

```powershell
powershell -ExecutionPolicy Bypass -File .\build_exe.ps1
```

3. Run:

```powershell
.\dist\StargateDialer.exe
```

Notes:
- The build is `--windowed` (GUI app, no terminal console).
- Default output is a single-file EXE in `dist/`.
- Required assets and the free OpenGL runtime are bundled into the EXE; older third-party sound files are excluded.
- Use `-OneDir` if you want a folder build:
  - `powershell -ExecutionPolicy Bypass -File .\build_exe.ps1 -OneDir`

### Custom icon

- The EXE uses `assets/stargate_icon.ico`.
- Source image is `assets/stargate_icon.png`.

## Build Windows Installer

1. Install Inno Setup (one-time):

```powershell
winget install --id JRSoftware.InnoSetup --accept-package-agreements --accept-source-agreements --scope user
```

2. Build installer (also rebuilds EXE):

```powershell
powershell -ExecutionPolicy Bypass -File .\build_installer.ps1
```

3. Output:

- `installer/output/StargateDialer-Setup-<version>.exe`
- Optional version override:
  - `powershell -ExecutionPolicy Bypass -File .\build_installer.ps1 -AppVersion 1.0.0`

## Controls

- Mouse: click symbols and controls.
- Keyboard:
  - `1`..`9`: quick symbols `01`..`09`
  - `Enter`: dial
  - `Backspace`: remove last symbol
  - `Delete`: clear address
  - `Esc`: close gate (or dismiss archive/IDC)
  - `A`: browse the address archive; Up/Down and Enter select a destination
  - `F1`–`F4`: Abydos, Chulak, Edora, Juna
  - `F5`: cycle real 3D camera angles
  - `F6`: switch between GPU and legacy 2.5D view
  - `I`: iris; when connected, enter the IDC to reopen (default 314)
  - `Tab`: dial history
  - `M`: mute/unmute audio

## Assets and Attribution

- This is a fan-made simulator and not affiliated with MGM or the Stargate IP owners.
- Asset source details are in `assets/ATTRIBUTION.md`.
- The cinematic build uses only the original `assets/sounds_cinematic/*.wav` bank; regenerate with `tools/generate_cinematic_sfx.py`. Older audio in the repository is retained locally for historical compatibility, but is not loaded or bundled.
- SG-1 glyph font is loaded from `assets/fonts/sg1-glyphs.ttf` when present.

## Logging

- Runtime logs are written to:
  - source run: `logs/stargate_app_YYYYMMDD_HHMMSS.log`
  - EXE run: `<exe-folder>/logs/stargate_app_YYYYMMDD_HHMMSS.log`
- Unhandled exceptions and frame failures are captured with traceback data.
- Log includes startup details and actual sound-file mapping used at runtime.
