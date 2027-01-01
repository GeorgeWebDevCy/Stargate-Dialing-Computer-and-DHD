"""Silent, deterministic acceptance tests for the rendered console."""
import math
import os
import pathlib
import tempfile
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
import pygame
import stargate_app as sg

class DesignTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.runtime=patch.object(sg,"_runtime_dir",return_value=pathlib.Path(cls.temp.name))
        cls.runtime.start()
        cls.app=sg.StargateApp()

    @classmethod
    def tearDownClass(cls):
        pygame.quit()
        cls.runtime.stop()
        cls.temp.cleanup()

    def setUp(self):
        self.app._close_gate()
        self.app._clear_symbols()
        self.app.iris_closed=False
        self.app.iris_target=self.app.iris_angle=0
        self.app.idc_mode=False
        self.app.show_log=False

    def test_responsive_and_all_39_hit_targets(self):
        a=self.app
        for size in [(900,640),(1280,720),(1500,920),(1920,1080)]:
            with self.subTest(size=size):
                a.screen=pygame.display.set_mode(size,pygame.RESIZABLE)
                a._rebuild_layout()
                self.assertTrue(all(a.panel_rect.contains(b.rect) for b in a.preset_buttons+a.controls))
                self.assertGreater(a.dhd.center[1]-a.dhd.outer_radius,a.preset_buttons[0].rect.bottom+20)
                self.assertLess(a.dhd.center[1]+a.dhd.outer_radius+18,a.controls[0].rect.top-56)
                for key in a.dhd.sectors:
                    mid=(key.start_angle+((key.end_angle-key.start_angle)%360)/2)%360
                    rr=(key.inner_radius+key.outer_radius)/2
                    pos=(round(a.dhd.center[0]+math.sin(math.radians(mid))*rr),round(a.dhd.center[1]-math.cos(math.radians(mid))*rr))
                    self.assertEqual(a.dhd.hit_test(pos),("symbol",key.index))
                self.assertEqual(a.dhd.hit_test(a.dhd.center),("center",None))
                a._draw()

    def test_full_dial_state_sequence_and_iris(self):
        a=self.app
        a.screen=pygame.display.set_mode((1500,920),pygame.RESIZABLE)
        a._rebuild_layout()
        now=1000
        with patch.object(pygame.time,"get_ticks",side_effect=lambda: now):
            a._handle_click(a.preset_buttons[0].rect.center)
            self.assertEqual(a.entered_symbols,sg.KNOWN_ADDRESSES["Abydos"])
            a._handle_click(a.dhd.center)
            self.assertEqual(a.state,"DIALING")
            for _ in range(5000):
                now+=100
                a._update(.1)
                if a.state=="CONNECTED": break
            self.assertEqual(a.state,"CONNECTED")
            self.assertEqual(a.locked_count,7)
            self.assertEqual(a.dial_log[-1]["dest"],"Abydos")
            a._draw()
            a._handle_key(pygame.K_i)
            self.assertTrue(a.iris_closed)
            a._update(.5); a._draw()
            a._handle_key(pygame.K_i)
            self.assertTrue(a.idc_mode)
            for digit in a.idc_correct:
                a._handle_key(getattr(pygame,"K_"+digit))
            self.assertFalse(a.idc_mode)
            self.assertFalse(a.iris_closed)
            a._handle_key(pygame.K_TAB)
            self.assertTrue(a.show_log); a._draw()
            a._handle_key(pygame.K_ESCAPE)
            self.assertEqual(a.state,"IDLE")

    def test_input_back_clear(self):
        a=self.app
        a._handle_key(pygame.K_1)
        a._handle_key(pygame.K_2)
        self.assertEqual(a.entered_symbols,[0,1])
        a._handle_key(pygame.K_BACKSPACE)
        self.assertEqual(a.entered_symbols,[0])
        a._handle_key(pygame.K_DELETE)
        self.assertEqual(a.entered_symbols,[])

if __name__=="__main__":
    unittest.main()
