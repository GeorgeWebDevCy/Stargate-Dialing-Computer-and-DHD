# Original cinematic SFX

This sound bank is new, deterministic, locally synthesized nonmusical sound
design. It contains no imported samples, external recordings, or reconstructed
franchise melodies, hooks, or effects. The legacy `assets/sounds` folder is
unchanged.

Every WAV is signed 16-bit PCM, 44.1 kHz, stereo. The four loops are cyclically
synthesized with periodic frequency-domain noise and integral-bin modulation,
rather than faded to silence at each repeat. All one-shots have finite edges.
The portal opening is synchronized to the app's existing 1800 ms opening window.

## Integration

| Name | Duration | Playback | Recommended mixer volume |
|---|---:|---|---:|
| press | 0.19 s | one-shot | 0.58 |
| engage | 0.47 s | one-shot | 0.74 |
| ring | 6 s | loop during spinning | 0.34 |
| lock | 0.78 s | one-shot | 0.76 |
| error | 0.55 s | one-shot | 0.70 |
| kawoosh | 1.80 s | one-shot | 0.95 |
| connected | 0.65 s | one-shot | 0.72 |
| close | 1.32 s | one-shot | 0.70 |
| ambient_idle | 12 s | loop | 0.70 |
| ambient_active | 12 s | loop while dialing | 0.70 |
| ambient_wormhole | 12 s | loop after connection | 0.63 |
| iris_open | 0.41 s | one-shot on successful opening | 0.60 |
| iris_close | 0.41 s | one-shot on actual closure | 0.60 |

Load the named files as `assets/sounds_cinematic/<key>.wav`, keep fallback audio
for absent assets, and do not overwrite a successfully loaded original ambience
with a synthesized fallback. The idle bed is intentionally quiet. The active
bed should change to `ambient_wormhole` when the portal reaches CONNECTED, and
back to `ambient_idle` on close/error. Use distinct reserved mixer channels
for the ring and ambience, and restart/fade only the corresponding loop.

Keep user master and ambient volume settings. When mixing, the loudest
opening transient plus active ambience has conservative peak headroom.
No user system or mixer settings need changing globally.

To regenerate locally, install NumPy in a project-local build environment
(e.g. `.venv-design`), then run:

    python tools/generate_cinematic_sfx.py
    python -m unittest discover -s tests -p test_cinematic_sfx.py -v

NumPy is only used for offline design and is not required to decode the WAVs.
See `manifest.json` for hashes, durations, peak/RMS, seam and clip measurements.
