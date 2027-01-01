"""Silent headless regression for the independent cinematic DHD renderer."""
import math
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"]="dummy"
os.environ["SDL_AUDIODRIVER"]="dummy"
import pygame
import stargate_app as sg
import cinematic_dhd as cd
import console_design as design


class CinematicDHDTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.runtime=patch.object(sg,"_runtime_dir",return_value=Path(cls.temp.name))
        cls.runtime.start()
        cls.app=sg.StargateApp()

    @classmethod
    def tearDownClass(cls):
        pygame.quit()
        cls.runtime.stop()
        cls.temp.cleanup()

    def test_sizes_states_and_hit_targets(self):
        a=self.app
        for size in [(900,640),(1280,720),(1500,920),(1920,1080)]:
            a.screen=pygame.display.set_mode(size,pygame.RESIZABLE)
            a._rebuild_layout()
            wheel=a.dhd
            before=tuple((s.index,s.start_angle,s.end_angle,s.inner_radius,s.outer_radius) for s in wheel.sectors)
            a.screen.fill((11,21,28))
            a.state="IDLE"
            a.hovered_symbol=None
            cd.draw_dhd(a,0,{})
            idle=pygame.image.tobytes(a.screen,"RGB")
            a.state="CONNECTED"
            a.hovered_symbol=17
            cd.draw_dhd(a,1,{1:1,5:2,29:2})
            changed=pygame.image.tobytes(a.screen,"RGB")
            self.assertNotEqual(idle,changed)
            self.assertEqual(len(before),39)
            self.assertEqual(before,tuple((s.index,s.start_angle,s.end_angle,s.inner_radius,s.outer_radius) for s in wheel.sectors))
            for s in wheel.sectors:
                mid=(s.start_angle+(s.end_angle-s.start_angle)%360/2)%360
                rr=(s.inner_radius+s.outer_radius)/2
                p=(round(wheel.center[0]+math.sin(math.radians(mid))*rr),round(wheel.center[1]-math.cos(math.radians(mid))*rr))
                self.assertEqual(wheel.hit_test(p),("symbol",s.index))
            self.assertEqual(wheel.hit_test(wheel.center),("center",None))

    def test_hot_render_performance(self):
        a=self.app
        a.screen=pygame.display.set_mode((1920,1080),pygame.RESIZABLE)
        a._rebuild_layout()
        a.state="CONNECTED"
        stages={1:1,5:2,29:2,35:1}
        for frame in range(32): cd.draw_dhd(a,frame/30,stages)
        started=time.perf_counter()
        for frame in range(100): cd.draw_dhd(a,frame/30,stages)
        duration=time.perf_counter()-started
        print(f"Cached DHD only: {duration*10:.2f}ms/frame at 1920x1080")
        self.assertLess(duration,4.0)


if __name__=="__main__":
    unittest.main()
