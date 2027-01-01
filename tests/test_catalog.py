"""Regression checks for the episode-reference catalog and its modal UI."""
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame
from stargate_catalog import (
    CATALOG, CATALOG_BY_NAME, CATALOG_CLOSE, CATALOG_INFO,
    DIALABLE_ADDRESSES, CatalogOverlay, GLYPH_NAMES, GLYPH_CODEPOINTS, CANONICAL_GLYPH_CHARS,
)


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_exact_reference_addresses_and_origin(self):
        self.assertEqual(DIALABLE_ADDRESSES["Abydos"], [26, 6, 14, 31, 11, 29, 0])
        self.assertEqual(DIALABLE_ADDRESSES["Chulak"], [8, 1, 22, 14, 36, 19, 0])
        self.assertEqual(DIALABLE_ADDRESSES["Othala"], [10, 26, 22, 15, 32, 2, 8, 0])
        self.assertEqual(CATALOG_BY_NAME["Earth"].coordinates, (27, 25, 4, 35, 10, 28))
        self.assertNotIn("Earth", DIALABLE_ADDRESSES)
        self.assertNotIn("Dakara", DIALABLE_ADDRESSES)
        self.assertEqual(len(DIALABLE_ADDRESSES), 7)
        for name, address in DIALABLE_ADDRESSES.items():
            self.assertIn(len(address), (7, 8, 9))
            self.assertEqual(address[-1], 0)
            self.assertTrue(all(0 <= n < 39 for n in address))
            self.assertEqual(len(set(address)), len(address))
            self.assertIn("gateworld.net", CATALOG_INFO[name]["episode_url"])
            self.assertTrue(CATALOG_BY_NAME[name].address_sources)

    def test_font_mapping_matches_bundled_font_glyph_names(self):
        # Independent check of the actual user-provided TTF's cmap and post
        # tables, using only Python's standard library.
        import struct
        from pathlib import Path
        data = (Path(__file__).parent.parent / "assets/fonts/sg1-glyphs.ttf").read_bytes()
        u16 = lambda p: struct.unpack_from(">H", data, p)[0]
        u32 = lambda p: struct.unpack_from(">I", data, p)[0]
        tables = {data[12+i*16:16+i*16]:
                  struct.unpack_from(">II", data, 20+i*16)
                  for i in range(u16(4))}
        p, sz = tables[b"post"]
        self.assertEqual(u32(p), 0x20000)
        n = u16(p+32)
        indices = [u16(p+34+2*i) for i in range(n)]
        j = p+34+2*n
        post_names = []
        while j < p+sz:
            ln = data[j]
            post_names.append(data[j+1:j+1+ln].decode("ascii"))
            j += ln+1
        cmap, _ = tables[b"cmap"]
        candidates = [
            cmap + u32(cmap+4+8*i+4)
            for i in range(u16(cmap+2))
        ]
        p = next(p for p in candidates if u16(p) == 4)
        segs = u16(p+6)//2
        ends = p+14
        starts = ends+2*segs+2
        dels = starts+2*segs
        ranges = dels+2*segs
        actual = []
        for cp in GLYPH_CODEPOINTS:
            i = next(i for i in range(segs)
                     if u16(starts+2*i) <= cp <= u16(ends+2*i))
            delta = u16(dels+2*i)
            ro = u16(ranges+2*i)
            if ro:
                gid = u16(ranges+2*i+ro+2*(cp-u16(starts+2*i)))
                gid = (gid+delta)%65536 if gid else 0
            else:
                gid = (cp+delta)%65536
            actual.append(post_names[indices[gid]-258])
        self.assertEqual(tuple(actual), GLYPH_NAMES)
        self.assertEqual(CANONICAL_GLYPH_CHARS[0], chr(0xF10E))

    def test_overlay_keyboard_navigation_and_reference_restriction(self):
        overlay = CatalogOverlay()
        overlay.draw(pygame.Surface((900, 640)))
        self.assertEqual(overlay.handle_key(pygame.K_RETURN), "Abydos")
        overlay.handle_key(pygame.K_DOWN)
        self.assertEqual(overlay.handle_key(pygame.K_RETURN), "Chulak")
        overlay.handle_key(pygame.K_END)
        self.assertEqual(overlay.selected.name, "Dakara")
        self.assertIsNone(overlay.handle_key(pygame.K_RETURN))
        overlay.handle_key(pygame.K_UP)
        self.assertEqual(overlay.selected.name, "Earth")
        self.assertIsNone(overlay.handle_key(pygame.K_RETURN))
        overlay.handle_key(pygame.K_HOME)
        self.assertEqual(overlay.selected.name, "Abydos")
        self.assertEqual(overlay.handle_key(pygame.K_ESCAPE), CATALOG_CLOSE)

    def test_mouse_hit_regions_at_four_window_sizes(self):
        for size in ((900,640),(1280,720),(1500,920),(1920,1080)):
            with self.subTest(size=size):
                screen = pygame.Surface(size)
                overlay = CatalogOverlay()
                overlay.draw(screen)
                self.assertGreater(len(overlay._row_rects), 2)
                for _, rect in overlay._row_rects:
                    self.assertTrue(screen.get_rect().contains(rect))
                row_index, row_rect = overlay._row_rects[1]
                self.assertIsNone(overlay.handle_click(row_rect.center))
                self.assertEqual(overlay.selected, CATALOG[row_index])
                overlay.draw(screen)
                self.assertEqual(overlay.handle_click(overlay._load_rect.center),
                                 overlay.selected.name)
                overlay.handle_key(pygame.K_END)
                overlay.draw(screen)
                self.assertIsNone(overlay.handle_click(overlay._load_rect.center))
                self.assertEqual(overlay.handle_click(overlay._close_rect.center),
                                 CATALOG_CLOSE)


if __name__ == "__main__":
    unittest.main()
