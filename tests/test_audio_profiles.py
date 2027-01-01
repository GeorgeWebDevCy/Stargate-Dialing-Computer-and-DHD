"""Verify classic audio uses the very same locally supplied sound files."""
import os
import pathlib
import tempfile
import unittest

os.environ["SDL_AUDIODRIVER"]="dummy"
os.environ["SDL_VIDEODRIVER"]="dummy"
import pygame
from stargate_app import GateAudio

ASSETS=pathlib.Path(__file__).resolve().parents[1]/"assets"

class AudioProfileTests(unittest.TestCase):
    def test_exact_local_classic_decodes_and_switches(self):
        audio=GateAudio(ASSETS)
        self.assertTrue(audio.enabled)
        self.assertTrue(audio.classic_available)
        self.assertEqual(audio.profile,"classic")
        expected={"press":"symbol_beep.mp3","engage":"symbol_engaging.mp3","ring":"ring.mp3",
                  "lock":"chev_lock.mp3","error":"ring_fail.mp3","close":"shutdown.mp3",
                  "kawoosh":"kawoosh.mp3","connected":"sequence_complete.mp3"}
        for key,name in expected.items():
            with self.subTest(key=key):
                self.assertEqual(audio.loaded_from[key],"classic/"+name)
                original=pygame.mixer.Sound(str(ASSETS/"sounds"/name))
                self.assertEqual(audio.sounds[key].get_raw(),original.get_raw())
        self.assertAlmostEqual(audio.sounds["ring"].get_volume(),.16,delta=.01)
        self.assertEqual(audio.select_profile("cinematic"),"cinematic")
        self.assertTrue(all(x.startswith("cinematic/") for x in audio.loaded_from.values()))
        self.assertEqual(audio.select_profile("classic"),"classic")
        self.assertEqual(audio.loaded_from["ring"],"classic/ring.mp3")
        audio.stop_loop();audio.stop_ambient()
        pygame.mixer.quit()

    def test_no_classic_files_falls_back_to_original_cinematic(self):
        with tempfile.TemporaryDirectory() as d:
            audio=GateAudio(ASSETS,classic_dir=pathlib.Path(d))
            self.assertFalse(audio.classic_available)
            self.assertEqual(audio.profile,"cinematic")
            self.assertEqual(len([s for s in audio.loaded_from.values() if s.startswith("cinematic/")]),13)
            audio.stop_loop();audio.stop_ambient()
            pygame.mixer.quit()
