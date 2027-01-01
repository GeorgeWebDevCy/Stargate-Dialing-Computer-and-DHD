"""Original, non-musical mechanical / energy sound design for the dialer.

No samples, recordings, external sources or musical material are used.
All signals are derived from deterministic seeded noise, physical-style
resonators, rotating machinery and modulation. Run from any directory.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import wave

import numpy as np

RATE = 44_100
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "sounds_cinematic"


def timeline(seconds):
    return np.arange(round(seconds * RATE), dtype=np.float64) / RATE


def rng_for(seed):
    return np.random.default_rng(seed)


def band_noise(t, low, high, seed):
    """Periodic band-limited noise. FFT synthesis guarantees loop continuity."""
    n = len(t)
    rng = rng_for(seed)
    f = np.fft.rfftfreq(n, 1 / RATE)
    # Smooth frequency-domain rolloff prevents aliasing and harsh ringing.
    skirt = np.clip(f / max(low, .1), 0, 1) ** 3
    skirt *= 1 / (1 + (f / high) ** 8)
    if low > 0:
        skirt *= 1 / (1 + (low / np.maximum(f, .001)) ** 6)
    coeff = (rng.standard_normal(len(f)) + 1j * rng.standard_normal(len(f))) * skirt
    coeff[0] = 0
    coeff[-1] = 0
    y = np.fft.irfft(coeff, n)
    return y / max(1e-12, np.sqrt(np.mean(y * y)))


def smooth(t, start, end):
    x = np.clip((t - start) / max(end - start, 1e-9), 0, 1)
    return x * x * (3 - 2 * x)


def fade(t, attack=.006, release=.045):
    return smooth(t, 0, attack) * (1 - smooth(t, t[-1] - release, t[-1]))


def dec(t, at, duration, attack=.002):
    """Impact energy envelope with a finite, de-clicked tail."""
    u = np.maximum(0, t - at)
    return smooth(t, at, at + attack) * np.exp(-u / duration)


def sine(t, hz, phase=0):
    return np.sin(2 * np.pi * hz * t + phase)


def sweep(t, first, last, length, phase=0):
    # The phase integrates a linear frequency ramp, not frequency * time.
    u = np.clip(t, 0, length)
    return np.sin(2 * np.pi * (first * u + .5 * (last-first) * u*u / length + last * np.maximum(t-length, 0)) + phase)


def stereo(center, side=None, width=.14):
    if side is None:
        side = np.zeros_like(center)
    return np.column_stack((center + side * width, center - side * width))


def metallic(t, at, seed, decay=.12, weight=1):
    """Inharmonic metal resonances with rough contact noise; not a melody."""
    u = np.maximum(0, t-at)
    freqs = (171, 413, 839, 1253, 2029, 3187)
    weights = (.38, .32, .20, .14, .09, .04)
    y = np.zeros(len(t))
    phases = rng_for(seed).uniform(0, 2 * np.pi, len(freqs))
    for j, (f, w, ph) in enumerate(zip(freqs, weights, phases)):
        y += w * sine(u, f, ph) * dec(t, at, decay / (1 + j*.34))
    y += .22 * band_noise(t, 700, 4600, seed + 100) * dec(t, at, .013)
    return y * weight


def press():
    t = timeline(.19)
    z = (.44 * band_noise(t, 600, 5600, 10) * dec(t, .003, .009)
         + .20 * metallic(t, .007, 11, .035)
         + .18 * band_noise(t, 100, 1600, 12) * dec(t, .073, .012))
    return stereo(z * fade(t, .003, .025), band_noise(t, 500, 3000, 14) * dec(t, .015, .018), .045)


def engage():
    t = timeline(.47)
    motor = .19 * sweep(t, 112, 62, .31) * dec(t, .04, .16)
    z = metallic(t, .004, 21, .078, .85)
    z += .37*band_noise(t, 55, 410, 22) * dec(t, .018, .075)
    z += metallic(t, .132, 23, .06, .48) + motor
    return stereo(z * fade(t), band_noise(t, 150, 1000, 24) * dec(t, .03,.07), .06)


def ring():
    # 6 s loop; all modulation frequencies are exact integral bins.
    t = timeline(6)
    dur = len(t)/RATE
    phase_t = t/dur
    revolutions = 37
    phase = 2*np.pi*revolutions*phase_t
    # Scraping contact / gear teeth, low engine harmonics, spatially varied air.
    ripple = .48 + .52 * (.5+.5*np.cos(phase))**3
    tooth = .06*(np.cos(phase*8) + .4*np.cos(phase*13+.4))
    rotor = .16*sine(t, 48) + .08*sine(t, 96) + .04*sine(t, 145.5, 1.4)
    center = (rotor + .17*band_noise(t, 55, 600, 31)
              + .12*band_noise(t, 440, 2900, 32)*ripple + tooth)
    center *= 1+.08*np.cos(2*np.pi*4*phase_t)
    side = .12*band_noise(t, 200, 1900, 33) * ripple
    return stereo(center, side, .27)


def lock():
    t = timeline(.78)
    # Mechanism moves then slams into a hard stop, followed by body ringing.
    z = .31 * band_noise(t, 130, 1800, 40)*dec(t,.004,.046)
    z += .30 * sweep(t, 190, 96, .14)*smooth(t,0,.01)*(1-smooth(t,.10,.17))
    z += .61*band_noise(t, 40, 440, 41)*dec(t,.143,.075)
    z += metallic(t,.143,42,.22,1.0)
    z += .38*sine(np.maximum(0,t-.143),55)*dec(t,.143,.16,.004)
    z += metallic(t,.217,43,.07,.28)
    side = band_noise(t, 260, 4400, 44)*dec(t,.143,.08)
    return stereo(z * fade(t,.003,.075), side,.08)


def error():
    t = timeline(.55)
    z = np.zeros(len(t))
    for at in (.005,.18):
        # Two clipped pressure releases and dirty electrical bursts.
        z += (.46*band_noise(t,170,1020,51+int(at*100))*dec(t,at,.045)
              + .22*np.sin(2*np.pi*81*(t-at)) * dec(t,at,.047)
              + .25*band_noise(t,1200,4200,61+int(at*100))*dec(t,at,.009))
    return stereo(z*fade(t),band_noise(t,250,1800,54)*dec(t,.018,.14),.09)


def kawoosh():
    t = timeline(1.80)
    build = smooth(t, .008,.40)*(1-smooth(t,.43,.59))
    settle = smooth(t,.35,.47)*(1-smooth(t,1.0,1.79))
    broadband = band_noise(t, 150, 3800, 71)
    pressure = band_noise(t, 34, 310, 72)
    rising = sweep(t,65,620,.43)*build
    front = .19*band_noise(t,900,4500,73)*build
    body = .37*pressure*settle + .34*broadband*settle
    shock = dec(t,.425,.19,.007)
    sub = .45*sine(np.maximum(0,t-.425),47)*shock
    boom = .60*band_noise(t,28,330,74)*shock + .45*metallic(t,.435,75,.22)
    z = .30*rising + front + body + boom + sub
    z += .17*band_noise(t,250,1450,76)*smooth(t,.72,1.0)*(1-smooth(t,1.45,1.799))
    side = .35*band_noise(t,200,3800,77)*(build+settle)
    return stereo(z * fade(t,.012,.08), side,.31)


def connected():
    t = timeline(.65)
    # Brief mechanical seating + hiss discharge, no pitched chime.
    z = metallic(t,.01,81,.13,.8)
    z += .38*band_noise(t,60,460,82)*dec(t,.025,.095)
    z += .24*band_noise(t,420,2100,83)*dec(t,.09,.11)
    return stereo(z*fade(t,.004,.09),band_noise(t,300,1900,84)*dec(t,.055,.12),.10)


def close():
    t = timeline(1.32)
    inverse = smooth(t,0,.08)*(1-smooth(t,.65,1.19))
    z = .24*sweep(t,290,38,.78)*inverse
    z += .38*band_noise(t,90,2800,91)*inverse
    z += .48*band_noise(t,28,350,92)*dec(t,.76,.13)
    z += metallic(t,.78,93,.19,.68)
    z += .24*sine(np.maximum(0,t-.78),46)*dec(t,.78,.14)
    side = .28*band_noise(t,250,2000,94)*inverse
    return stereo(z*fade(t,.018,.085),side,.23)


def ambience(seconds, mode):
    t = timeline(seconds)
    # Exact-bin amplitudes and frequencies for a silent-free seam.
    p = t / seconds
    if mode == "idle":
        center=(.20*sine(t,50)+.04*sine(t,100,1.4)+.04*sine(t,151,1.2)
                + .12*band_noise(t,42,240,101) +
                .065*band_noise(t,210,2100,102)*(1+.12*np.cos(2*np.pi*3*p)))
        side=.06*band_noise(t,140,900,103)
        center *= 1+.09*np.sin(2*np.pi*2*p)
        return stereo(center,side,.24)
    if mode == "active":
        # Busy electrical/mechanical room, but leaves space for key sounds.
        center=(.23*sine(t,66)+.07*sine(t,132,1)+.09*sine(t,91,.38)
                +.16*band_noise(t,35,300,111)+.09*band_noise(t,320,1050,112))
        center *= 1+.09*np.cos(2*np.pi*5*p)
        side=.08*band_noise(t,145,1600,113)
        return stereo(center,side,.31)
    # Continuous turbulent energy surface. Broadband movement, deep rumble.
    breathing=1+.14*np.sin(2*np.pi*3*p)+.09*np.cos(2*np.pi*7*p)
    center=.18*sine(t,42)+.12*sine(t,71,1.25)+.06*sine(t,118,.2)
    center += (.19*band_noise(t,33,240,121)+.21*band_noise(t,150,1550,122)
               +.075*band_noise(t,900,3800,123)) * breathing
    side=.20*band_noise(t,140,1400,124)*breathing
    return stereo(center,side,.48)


def iris(opening):
    t = timeline(.41)
    at=.31
    length=.29
    env=smooth(t,.006,.035)*(1-smooth(t,length,.32))
    direction=(92,188) if opening else (188,92)
    z=(.22*sweep(t,*direction,length)*env+.29*band_noise(t,280,2300,140+opening)*env)
    z+=metallic(t,at,142+opening,.035,.55)
    return stereo(z*fade(t,.003,.032),band_noise(t,150,1100,144+opening)*env,.08)


def level(samples, peak):
    """Remove DC and scale to a conservative, exact sample peak."""
    y=samples-np.mean(samples,axis=0,keepdims=True)
    # Soft pre-limiting preserves body without harsh clipping.
    y=np.tanh(y*1.7)
    y-=np.mean(y,axis=0,keepdims=True)
    return y * (peak/max(1e-9,np.max(np.abs(y))))


# peak targets account for the original mixer's simultaneous playback channels.
# All loops are generated cyclically, not with a silent fade.
SOUNDS = {
    "press": (press,.36,False,"Short tactile electrical key contact"),
    "engage": (engage,.49,False,"Weighted arm-and-seat mechanism"),
    "ring": (ring,.33,True,"Cyclic layered servo, contact grit and gears"),
    "lock": (lock,.62,False,"Heavy two-stage actuator with metal resonance"),
    "error": (error,.43,False,"Dry double pressure-release rejection"),
    "kawoosh": (kawoosh,.77,False,"Pressure rise, low-frequency shock, turbulent settling, 1.8 seconds"),
    "connected": (connected,.45,False,"Mechanical seating and dissipating discharge"),
    "close": (close,.64,False,"Falling energy field and heavy terminal release"),
    "ambient_idle": (lambda: ambience(12,"idle"),.12,True,"Quiet machine-room ventilation and motor bed"),
    "ambient_active": (lambda: ambience(12,"active"),.18,True,"Loaded machinery and electrical-room noise"),
    "ambient_wormhole": (lambda: ambience(12,"wormhole"),.24,True,"Spatially turbulent stable portal energy"),
    "iris_open": (lambda: iris(True),.34,False,"Quick retracting servo"),
    "iris_close": (lambda: iris(False),.38,False,"Quick closing servo and seated lock"),
}


def metrics(path, loop=False):
    with wave.open(str(path),"rb") as f:
        n=f.getnframes()
        data=np.frombuffer(f.readframes(n),dtype="<i2").astype(np.float64).reshape(-1,f.getnchannels())/32768
        assert f.getframerate()==RATE and f.getsampwidth()==2 and f.getnchannels()==2
    rms=float(np.sqrt(np.mean(data*data)))
    peak=float(np.max(np.abs(data)))
    adjacent=np.abs(np.diff(data,axis=0))
    return {
        "seconds":round(n/RATE,4),"sample_rate":RATE,"channels":2,"sample_width":2,
        "peak_dbfs":round(20*math.log10(max(peak,1e-12)),2),
        "rms_dbfs":round(20*math.log10(max(rms,1e-12)),2),
        "clipped_samples":int(np.count_nonzero(np.abs(data)>=.9999)),
        "dc_peak":round(float(np.max(np.abs(np.mean(data,axis=0)))),6),
        "loop":loop,
        "seam_delta":round(float(np.max(np.abs(data[0]-data[-1]))),6),
        "adjacent_delta_p99":round(float(np.percentile(adjacent,99)),6),
        "sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    manifest={"description":"Original synthesized nonmusical cinematic sound effects; no samples or music.","assets":{}}
    for key,(factory,peak,loop,description) in SOUNDS.items():
        path=OUT/(key+".wav")
        data=level(factory(),peak)
        # One-shots already have fades: DC removal can leave minuscule residual
        # at the edges, so enforce finite ramps after gain.
        if not loop:
            t=timeline(len(data)/RATE)
            env=fade(t,.002,.006)[:,None]
            data*=env
            data-=env*(np.sum(data,axis=0,keepdims=True)/np.sum(env))
            data*=peak/max(1e-9,np.max(np.abs(data)))
        pcm=np.clip(np.rint(data*32767),-32767,32767).astype("<i2")
        with wave.open(str(path),"wb") as w:
            w.setnchannels(2);w.setsampwidth(2);w.setframerate(RATE);w.writeframes(pcm.tobytes())
        entry=metrics(path,loop)
        entry["character"]=description
        manifest["assets"][key]=entry
        print(f"{key:18} {entry['seconds']:5.2f}s {entry['peak_dbfs']:6.1f} peak {entry['rms_dbfs']:6.1f} RMS seam={entry['seam_delta']:.4f}")
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
