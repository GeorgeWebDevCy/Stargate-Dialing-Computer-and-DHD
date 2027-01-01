"""Acceptance tests for the original cinematic audio bank; no audible playback."""
from array import array
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import unittest
import wave

os.environ["SDL_AUDIODRIVER"]="dummy"
os.environ["SDL_VIDEODRIVER"]="dummy"

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"assets"/"sounds_cinematic"
EXPECTED={"press":.19,"engage":.47,"ring":6,"lock":.78,"error":.55,
          "kawoosh":1.8,"connected":.65,"close":1.32,"ambient_idle":12,
          "ambient_active":12,"ambient_wormhole":12,"iris_open":.41,"iris_close":.41}
LOOPS={"ring","ambient_idle","ambient_active","ambient_wormhole"}


class CinematicSfxTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=json.loads((OUT/"manifest.json").read_text(encoding="utf-8"))["assets"]

    def test_asset_integrity_and_pcm_content(self):
        self.assertEqual(set(self.manifest),set(EXPECTED))
        for key,duration in EXPECTED.items():
            with self.subTest(key=key):
                path=OUT/(key+".wav")
                entry=self.manifest[key]
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),entry["sha256"])
                with wave.open(str(path),"rb") as wav:
                    self.assertEqual((wav.getnchannels(),wav.getsampwidth(),wav.getframerate()),(2,2,44100))
                    self.assertEqual(wav.getnframes(),round(duration*44100))
                    samples=array("h",wav.readframes(wav.getnframes()))
                    if sys.byteorder!="little":
                        samples.byteswap()
                peak=max(map(abs,samples))
                rms=math.sqrt(sum(v*v for v in samples)/len(samples))
                self.assertLess(peak,32766)
                self.assertGreater(rms,300)
                self.assertAlmostEqual(20*math.log10(peak/32768),entry["peak_dbfs"],places=1)
                self.assertAlmostEqual(20*math.log10(rms/32768),entry["rms_dbfs"],places=1)
                self.assertEqual(entry["clipped_samples"],0)
                # Mono compatibility: stereo channels cannot be in antiphase.
                left=samples[0::2]
                right=samples[1::2]
                mono_rms=math.sqrt(sum(((l+r)/2)**2 for l,r in zip(left,right))/len(left))
                self.assertGreater(mono_rms,rms*.80)
                self.assertLess(max(abs(sum(left)/len(left)),abs(sum(right)/len(right)))/32768,.0002)
                seam=max(abs(samples[0]-samples[-2]),abs(samples[1]-samples[-1]))/32768
                if key in LOOPS:
                    self.assertTrue(entry["loop"])
                    self.assertLessEqual(seam,entry["adjacent_delta_p99"]+1/32768)
                    # No silent seam: check first/last 100ms both have audible energy.
                    edge=2*4410
                    self.assertGreater(math.sqrt(sum(v*v for v in samples[:edge])/edge),300)
                    self.assertGreater(math.sqrt(sum(v*v for v in samples[-edge:])/edge),300)
                else:
                    self.assertFalse(entry["loop"])
                    self.assertEqual(tuple(samples[:2]),(0,0))
                    self.assertEqual(tuple(samples[-2:]),(0,0))

    def test_pygame_mixer_decodes_every_asset(self):
        # A separate dummy-audio process is intended for this test; do not
        # run it inside the live app.
        import pygame
        pygame.mixer.init(frequency=44100,size=-16,channels=2,buffer=512)
        try:
            self.assertEqual(pygame.mixer.get_init(),(44100,-16,2))
            for key,seconds in EXPECTED.items():
                with self.subTest(key=key):
                    sound=pygame.mixer.Sound(str(OUT/(key+".wav")))
                    self.assertAlmostEqual(sound.get_length(),seconds,places=3)
        finally:
            pygame.mixer.quit()


if __name__=="__main__":
    unittest.main()
