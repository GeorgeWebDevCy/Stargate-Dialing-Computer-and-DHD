"""Optional actual OpenGL acceptance test; run with STARGATE_TEST_GPU=1."""
import os
import pathlib
import tempfile
import unittest
from unittest.mock import patch
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import pygame
import stargate_app as sg

@unittest.skipUnless(os.environ.get("STARGATE_TEST_GPU")=="1","requires a working OpenGL GPU")
class GpuRoomTest(unittest.TestCase):
    def test_native_gpu_scene_catalog_controls_and_audio(self):
        with tempfile.TemporaryDirectory() as d,patch.object(sg,"_runtime_dir",return_value=pathlib.Path(d)):
            os.environ.pop("STARGATE_DISABLE_3D",None)
            app=sg.StargateApp()
            self.assertTrue(app.use_3d)
            self.assertEqual(app.audio.profile,"classic")
            self.assertTrue(app.audio.classic_available)
            app._handle_key(pygame.K_p); self.assertEqual(len([s for s in app.audio.loaded_from.values() if s.startswith("cinematic/")]),13)
            app._handle_key(pygame.K_p); self.assertEqual(app.audio.profile,"classic")
            for size in [(900,640),(1500,920),(1920,1080)]:
                app.screen=pygame.display.set_mode(size,pygame.RESIZABLE);app._rebuild_layout()
                self.assertTrue(all(app.panel_rect.contains(btn.rect) for btn in app.aux_controls))
                app._draw();self.assertTrue(app.use_3d)
            app.screen=pygame.display.set_mode((1500,920));app._rebuild_layout()
            app._handle_click(app.catalog_button.center);self.assertTrue(app.show_catalog)
            app._draw();app._handle_key(pygame.K_RETURN)
            self.assertEqual(app.entered_symbols,sg.KNOWN_ADDRESSES["Abydos"])
            app._handle_click(app.aux_controls[-1].rect.center)
            self.assertTrue(app.audio_muted);self.assertTrue(all(s.get_volume()==0 for s in app.audio.sounds.values()))
            app._handle_key(pygame.K_m);self.assertFalse(app.audio_muted)
            app._start_dial();app.locked_count=7;app.state="CONNECTED";app.connected_since=pygame.time.get_ticks()
            app._draw()
            before=pygame.image.tobytes(app.screen,"RGB")
            app._handle_click(app.aux_controls[2].rect.center);app._draw()
            self.assertEqual(app.gate_room.camera,1);self.assertNotEqual(before,pygame.image.tobytes(app.screen,"RGB"))
            app._handle_click(app.aux_controls[0].rect.center);app._update(.5);app._draw()
            self.assertEqual(app.iris_angle,1);self.assertTrue(app.use_3d)
            app._handle_key(pygame.K_F6);self.assertFalse(app.use_3d);app._draw()
            app._handle_key(pygame.K_F6);self.assertTrue(app.use_3d);app._draw()
            app._close_gate();self.assertEqual(app.state,"IDLE")
            self.assertNotIn("GPU frame failed", app.logger.log_path.read_text(encoding="utf-8"))
            pygame.quit()
