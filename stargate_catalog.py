"""Curated SG-1 address references for the Earth-origin simulator.

Numerical glyph positions are original factual references, not copied images
or prose. The catalog deliberately distinguishes episode-referenced coordinates
from incomplete/legacy records. The simulation does not establish that a gate
is currently operational in the fiction.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import pygame


GLYPH_REFERENCE = "https://rdanderson.com/stargate/glyphs/"
ADDRESS_CROSSCHECK = "https://thestargateproject.com/address-book/"
GLYPH_NUMBERING = "https://stargate-sg1-solutions.com/wiki/Stargate_Glyphs"
LORE_REFERENCE = "https://www.gateworld.net/wiki/Address"
CATALOG_CLOSE = "__CLOSE__"
EARTH_ORIGIN = 0

# The existing bundled sg1-glyphs.ttf uses alphabetically ordered PUA
# codepoints. Its actual post/cmap glyph names were inspected; this is the
# corresponding RDA / StargateWiki ring order, NOT a sequential PUA range.
GLYPH_NAMES = (
    "earth", "crater", "virgo", "bootes", "centaurus", "libra",
    "serpens-caput", "norma", "scorpius", "corona-australis", "scutum",
    "sagittarius", "aquila", "microscopium", "capricorn", "pisces-austrinus",
    "equuleus", "aquarius", "pegasus", "sculptor", "pisces", "andromeda",
    "triangulum", "aries", "perseus", "cetus", "taurus", "auriga",
    "eridanus", "orion", "canis-minor", "monoceros", "gemini", "hydra",
    "lynx", "cancer", "sextans", "leo-minor", "leo",
)
GLYPH_CODEPOINTS = (
    0xF10E, 0xF10D, 0xF127, 0xF106, 0xF10A, 0xF115, 0xF123, 0xF119,
    0xF120, 0xF10C, 0xF122, 0xF11F, 0xF103, 0xF117, 0xF109, 0xF11D,
    0xF10F, 0xF102, 0xF11B, 0xF121, 0xF11E, 0xF101, 0xF126, 0xF104,
    0xF11C, 0xF10B, 0xF125, 0xF105, 0xF110, 0xF11A, 0xF108, 0xF118,
    0xF111, 0xF112, 0xF116, 0xF107, 0xF124, 0xF113, 0xF114,
)
CANONICAL_GLYPH_CHARS = tuple(chr(codepoint) for codepoint in GLYPH_CODEPOINTS)


@dataclass(frozen=True)
class Destination:
    name: str
    galaxy: str
    episode: str
    episode_url: str
    notes: str
    coordinates: tuple[int, ...] = ()
    confidence: str = "EPISODE-REFERENCED"
    dialable: bool = True
    address_sources: tuple[str, ...] = (GLYPH_REFERENCE, ADDRESS_CROSSCHECK)
    legacy_address: tuple[int, ...] = ()

    @property
    def address(self) -> Optional[tuple[int, ...]]:
        """Zero-based destination coordinates followed by Earth's local origin."""
        if not self.dialable or len(self.coordinates) not in (6, 7, 8):
            return None
        return (*self.coordinates, EARTH_ORIGIN)

    @property
    def chevrons(self) -> int:
        return len(self.address) if self.address else 0


def _coordinate(*numbers: int) -> tuple[int, ...]:
    """Convert 1-based reference numbers to the app's zero-based positions."""
    if any(not 1 <= number <= 39 for number in numbers):
        raise ValueError("Invalid reference glyph")
    return tuple(number - 1 for number in numbers)


CATALOG = (
    Destination(
        "Abydos", "Milky Way", "SG-1 S1 / Children of the Gods",
        "https://www.gateworld.net/sg1/s1/children-of-the-gods",
        "Desert world where the original Stargate expedition arrived and Daniel Jackson stayed.",
        _coordinate(27, 7, 15, 32, 12, 30),
    ),
    Destination(
        "Chulak", "Milky Way", "SG-1 S1 / Children of the Gods",
        "https://www.gateworld.net/sg1/s1/children-of-the-gods",
        "Jaffa homeworld and a key destination in the first SG-1 mission.",
        _coordinate(9, 2, 23, 15, 37, 20),
    ),
    Destination(
        "P3X-562", "Milky Way", "SG-1 S1 / Cold Lazarus",
        "https://www.gateworld.net/sg1/s1/cold-lazarus/",
        "The expedition discovers an unusual life form among the planet's shattered crystals.",
        _coordinate(3, 28, 9, 35, 24, 15),
    ),
    Destination(
        "Edora", "Milky Way", "SG-1 S3 / A Hundred Days",
        "https://www.gateworld.net/sg1/s3/a-hundred-days/",
        "A meteor storm interrupts the local gate connection and strands O'Neill for months.",
        _coordinate(28, 38, 35, 9, 15, 3),
    ),
    Destination(
        "Juna", "Milky Way", "SG-1 S4 / Double Jeopardy",
        "https://www.gateworld.net/sg1/s4/double-jeopardy/",
        "SG-1 meets its robotic counterparts during a return visit to the occupied world.",
        _coordinate(29, 8, 18, 22, 4, 25),
    ),
    Destination(
        "Othala", "Ida", "SG-1 S2 / The Fifth Race",
        "https://www.gateworld.net/sg1/s2/the-fifth-race",
        "Asgard destination reached using an eight-chevron intergalactic address.",
        _coordinate(11, 27, 23, 16, 33, 3, 9),
    ),
    Destination(
        "Proclarush Taonas", "Milky Way", "SG-1 S7 / Lost City, Part 2",
        "https://www.gateworld.net/sg1/s7/lost-city-part-2/",
        "Ancient outpost on a volcanic world. The episode decodes its address, then travels by ship; live gating is a simulation.",
        _coordinate(35, 3, 31, 29, 5, 17),
    ),
    Destination(
        "Earth", "Milky Way", "SG-1 S1 / Solitudes",
        "https://www.gateworld.net/sg1/s1/solitudes",
        "Return coordinates for an off-world caller. Earth is already the origin of this simulator, so self-dial is unavailable.",
        _coordinate(28, 26, 5, 36, 11, 29),
        confidence="OFF-WORLD ONLY", dialable=False,
    ),
    Destination(
        "Dakara", "Milky Way", "SG-1 S8 / Reckoning",
        "https://www.gateworld.net/wiki/Ta%27kara",
        "Sacred Jaffa world. Its complete coordinate order is not verified; the original app's legacy preset is not canon evidence.",
        confidence="UNVERIFIED", dialable=False,
        address_sources=("https://stargate-online.cz/adresy.php",),
        legacy_address=(17, 28, 4, 35, 9, 21, 2),
    ),
)

CATALOG_BY_NAME = {entry.name: entry for entry in CATALOG}
DIALABLE_ADDRESSES = {
    entry.name: list(entry.address)
    for entry in CATALOG if entry.address is not None
}
CATALOG_INFO = {
    entry.name: {
        "galaxy": entry.galaxy,
        "status": entry.confidence,
        "threat": "UNASSESSED",
        "notes": entry.notes,
        "episode": entry.episode,
        "episode_url": entry.episode_url,
    }
    for entry in CATALOG
}

# These colors keep the overlay readable alongside the dark SGC console.
BG = (8, 16, 25)
PANEL = (12, 25, 36)
CARD = (17, 34, 46)
BORDER = (45, 80, 95)
CYAN = (106, 225, 225)
WHITE = (230, 242, 245)
MUTED = (155, 175, 187)
AMBER = (253, 183, 85)


class CatalogOverlay:
    """Modal, keyboard- and mouse-accessible offline catalog browser.

    handle_key / handle_click return a destination name only for dialable
    records, CATALOG_CLOSE when dismissal is requested, else None. The caller
    owns visibility, gate state, and loading the selected address.
    """
    def __init__(self, glyph_font=None, glyph_chars=None):
        self.glyph_font = glyph_font
        self.glyph_chars = glyph_chars if glyph_chars is not None else CANONICAL_GLYPH_CHARS
        self.index = 0
        self.scroll = 0
        self._row_rects: list[tuple[int, pygame.Rect]] = []
        self._close_rect = pygame.Rect(0, 0, 0, 0)
        self._load_rect = pygame.Rect(0, 0, 0, 0)
        self._prev_rect = pygame.Rect(0, 0, 0, 0)
        self._next_rect = pygame.Rect(0, 0, 0, 0)
        self._visible_rows = len(CATALOG)
        self._font_cache = {}

    @property
    def selected(self) -> Destination:
        return CATALOG[self.index]

    def _font(self, size: int, bold=False):
        key = (size, bold)
        if key not in self._font_cache:
            self._font_cache[key] = pygame.font.SysFont("Segoe UI", size, bold=bold)
        return self._font_cache[key]

    @staticmethod
    def _fit(font, text: str, width: int) -> str:
        if font.size(text)[0] <= width:
            return text
        while text and font.size(text + "...")[0] > width:
            text = text[:-1]
        return text + "..."

    def _text(self, screen, value, pos, size=20, color=WHITE,
              bold=False, max_width=None):
        font = self._font(size, bold)
        if max_width is not None:
            value = self._fit(font, value, max(0, max_width))
        screen.blit(font.render(value, True, color), pos)

    def _wrap(self, screen, value, rect, size=17, color=MUTED):
        font = self._font(size)
        lines, line = [], ""
        for word in value.split():
            proposal = f"{line} {word}".strip()
            if line and font.size(proposal)[0] > rect.width:
                lines.append(line)
                line = word
            else:
                line = proposal
        if line:
            lines.append(line)
        line_h = font.get_linesize()
        for i, line in enumerate(lines):
            y = rect.top + i * line_h
            if y + line_h > rect.bottom:
                break
            self._text(screen, line, (rect.left, y), size, color,
                       max_width=rect.width)

    @staticmethod
    def _button(screen, rect, color, outline):
        pygame.draw.rect(screen, color, rect, border_radius=8)
        pygame.draw.rect(screen, outline, rect, 1, border_radius=8)

    def _focus(self, index):
        self.index = max(0, min(len(CATALOG) - 1, index))
        if self.index < self.scroll:
            self.scroll = self.index
        elif self.index >= self.scroll + self._visible_rows:
            self.scroll = self.index - self._visible_rows + 1

    def _choose(self):
        return self.selected.name if self.selected.address is not None else None

    def handle_key(self, key: int) -> Optional[str]:
        if key == pygame.K_ESCAPE:
            return CATALOG_CLOSE
        if key == pygame.K_UP:
            self._focus(self.index - 1)
        elif key == pygame.K_DOWN:
            self._focus(self.index + 1)
        elif key == pygame.K_HOME:
            self._focus(0)
        elif key == pygame.K_END:
            self._focus(len(CATALOG) - 1)
        elif key == pygame.K_PAGEUP:
            self._focus(self.index - self._visible_rows)
        elif key == pygame.K_PAGEDOWN:
            self._focus(self.index + self._visible_rows)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            return self._choose()
        return None

    def handle_click(self, pos) -> Optional[str]:
        if self._close_rect.collidepoint(pos):
            return CATALOG_CLOSE
        if self._load_rect.collidepoint(pos):
            return self._choose()
        if self._prev_rect.collidepoint(pos):
            self._focus(self.index - self._visible_rows)
        elif self._next_rect.collidepoint(pos):
            self._focus(self.index + self._visible_rows)
        else:
            for index, rect in self._row_rects:
                if rect.collidepoint(pos):
                    self._focus(index)
                    break
        return None

    def draw(self, screen: pygame.Surface) -> None:
        w, h = screen.get_size()
        scale = max(.65, min(1.15, w / 1150, h / 740))
        px = lambda n: max(1, round(n * scale))
        scrim = pygame.Surface((w, h), pygame.SRCALPHA)
        scrim.fill((0, 0, 0, 204))
        screen.blit(scrim, (0, 0))
        outer = pygame.Rect(0, 0, min(w - px(36), 1100),
                            min(h - px(36), 680))
        outer.center = (w // 2, h // 2)
        pygame.draw.rect(screen, PANEL, outer, border_radius=px(16))
        pygame.draw.rect(screen, BORDER, outer, 2, border_radius=px(16))
        pad = px(21)
        header_h, footer_h = px(77), px(70)
        x, y = outer.left + pad, outer.top + pad
        title_width = outer.width - 3 * pad - px(106)
        self._text(screen, "SGC // ADDRESS ARCHIVE", (x, y), px(26),
                   CYAN, True, title_width)
        self._text(screen, "Earth-origin reference library  |  Offline records",
                   (x, y + px(31)), px(15), MUTED, max_width=title_width)
        self._close_rect = pygame.Rect(outer.right - pad - px(96), y,
                                        px(96), px(38))
        self._button(screen, self._close_rect, CARD, BORDER)
        self._text(screen, "ESC  CLOSE", (self._close_rect.left + px(9),
                   self._close_rect.top + px(9)), px(14), WHITE, True,
                   self._close_rect.width - px(16))

        body_top = outer.top + header_h
        body_bottom = outer.bottom - footer_h
        body_h = body_bottom - body_top
        gap = px(13)
        left_w = round((outer.width - pad * 2 - gap) * .43)
        left = pygame.Rect(x, body_top, left_w, body_h)
        right = pygame.Rect(left.right + gap, body_top,
                            outer.right - pad - left.right - gap, body_h)
        for rect in (left, right):
            pygame.draw.rect(screen, BG, rect, border_radius=px(10))
            pygame.draw.rect(screen, BORDER, rect, 1, border_radius=px(10))
        inner = px(12)
        self._text(screen, f"DESTINATIONS  /  {len(CATALOG):02d}", (left.x + inner, left.y + inner),
                   px(15), MUTED, True, left.width - 2 * inner)
        row_height = px(50)
        row_top = left.top + inner + px(28)
        self._visible_rows = max(1, min(len(CATALOG),
            (left.bottom - px(40) - row_top) // row_height))
        self.scroll = max(0, min(self.scroll, len(CATALOG) - self._visible_rows))
        self._focus(self.index)
        self._row_rects = []
        for n in range(self.scroll, min(len(CATALOG), self.scroll + self._visible_rows)):
            entry = CATALOG[n]
            r = pygame.Rect(left.x + inner, row_top + (n - self.scroll) * row_height,
                            left.width - 2 * inner, row_height - px(4))
            self._row_rects.append((n, r))
            selected = n == self.index
            self._button(screen, r, (21, 58, 68) if selected else CARD,
                         CYAN if selected else BORDER)
            self._text(screen, entry.name, (r.left + px(10), r.top + px(5)),
                       px(18), WHITE, selected, r.width - px(72))
            self._text(screen, entry.galaxy, (r.left + px(10), r.top + px(27)),
                       px(13), MUTED, max_width=r.width - px(72))
            badge = f"{entry.chevrons:02d} CHV" if entry.chevrons else "REF"
            self._text(screen, badge, (r.right - px(61), r.centery - px(9)),
                       px(14), CYAN if entry.dialable else AMBER, True, px(57))
        self._prev_rect = pygame.Rect(left.x + inner, left.bottom - px(34),
                                       px(63), px(26))
        self._next_rect = pygame.Rect(left.right - inner - px(63),
                                       left.bottom - px(34), px(63), px(26))
        for button, caption in ((self._prev_rect, "PG UP"),
                                (self._next_rect, "PG DN")):
            self._button(screen, button, CARD, BORDER)
            self._text(screen, caption, (button.x + px(8), button.y + px(5)),
                       px(12), MUTED, True)
        self._text(screen, f"{self.index + 1:02}/{len(CATALOG):02}",
                   (left.centerx - px(19), left.bottom - px(28)), px(13), MUTED)

        entry = self.selected
        rx, ry = right.x + inner, right.y + inner
        rw = right.width - inner * 2
        status_color = CYAN if entry.address else AMBER
        self._text(screen, entry.name, (rx, ry), px(27), WHITE, True, rw)
        self._text(screen, entry.confidence, (rx, ry + px(34)),
                   px(14), status_color, True, rw)
        self._text(screen, entry.episode, (rx, ry + px(58)), px(17), WHITE,
                   max_width=rw)
        self._text(screen, f"GALAXY  /  {entry.galaxy.upper()}",
                   (rx, ry + px(82)), px(13), MUTED, True, rw)
        addr_y = ry + px(113)
        sequence = entry.address or entry.coordinates
        self._text(screen, "DIALING SEQUENCE" if entry.address else "REFERENCE COORDINATES",
                   (rx, addr_y), px(14), MUTED, True, rw)
        if sequence:
            tile_y = addr_y + px(25)
            tile_w = min(px(53), (rw - max(0, len(sequence) - 1) * px(4)) // len(sequence))
            for i, glyph in enumerate(sequence):
                tile = pygame.Rect(rx + i * (tile_w + px(4)), tile_y,
                                   tile_w, px(57))
                origin = entry.address is not None and i == len(sequence) - 1
                self._button(screen, tile, CARD, AMBER if origin else BORDER)
                if self.glyph_font is not None and self.glyph_chars is not None:
                    if 0 <= glyph < len(self.glyph_chars):
                        render = self.glyph_font.render(self.glyph_chars[glyph],
                                                        True, AMBER if origin else CYAN)
                        if render.get_width() > tile.width - 4 or render.get_height() > px(32):
                            ratio = min((tile.width - 4) / max(1, render.get_width()),
                                        px(32) / max(1, render.get_height()))
                            render = pygame.transform.smoothscale(render,
                                (max(1, round(render.get_width() * ratio)),
                                 max(1, round(render.get_height() * ratio))))
                        screen.blit(render, render.get_rect(center=(tile.centerx,
                                                                    tile.y + px(18))))
                else:
                    self._text(screen, "POO" if origin else str(i + 1),
                               (tile.x + px(4), tile.y + px(7)), px(13),
                               AMBER if origin else CYAN, True, tile.width - px(7))
                self._text(screen, f"{glyph + 1:02}", (tile.x + px(5),
                           tile.bottom - px(19)), px(12), MUTED, False,
                           tile.width - px(8))
        else:
            self._text(screen, "Incomplete coordinate record", (rx, addr_y + px(31)),
                       px(17), AMBER, False, rw)

        note_y = addr_y + px(103)
        available = max(px(25), min(px(90), right.bottom - note_y - px(80)))
        self._wrap(screen, entry.notes, pygame.Rect(rx, note_y, rw, available),
                   px(17), WHITE)
        provenance_y = note_y + available + px(8)
        if provenance_y + px(46) < right.bottom - px(70):
            if entry.address:
                self._text(screen, "ORIGIN  /  EARTH (AMBER)", (rx, provenance_y),
                           px(14), AMBER, True, rw)
                caveat = "Episode-referenced sequence; availability simulated."
            elif entry.coordinates:
                self._text(screen, "ORIGIN  /  REQUIRES OFF-WORLD CALLER", (rx, provenance_y),
                           px(14), AMBER, True, rw)
                caveat = "Reference coordinates cannot be loaded from Earth."
            else:
                self._text(screen, "ORIGIN  /  DATA INCOMPLETE", (rx, provenance_y),
                           px(14), AMBER, True, rw)
                caveat = "No complete source-verified address admitted."
            self._wrap(screen, caveat,
                       pygame.Rect(rx, provenance_y + px(24), rw, px(40)), px(14))
        source_y = right.bottom - px(67)
        self._text(screen, "SOURCE  /  EPISODE GUIDE", (rx, source_y),
                   px(13), MUTED, True, rw)
        self._text(screen, entry.episode_url.removeprefix("https://"),
                   (rx, source_y + px(19)), px(13), CYAN, False, rw)
        reference_label = ("Glyph references: RDA / Stargate Project"
                           if entry.coordinates else "Address source: Stargate-Online.CZ")
        self._text(screen, reference_label,
                   (rx, source_y + px(38)), px(12), MUTED, False, rw)

        footer_y = outer.bottom - footer_h + px(16)
        self._text(screen, "UP / DOWN  Browse     ENTER  Load destination",
                   (x, footer_y + px(8)), px(15), MUTED,
                   max_width=outer.width - pad * 3 - px(200))
        self._load_rect = pygame.Rect(outer.right - pad - px(187), footer_y,
                                       px(187), px(40))
        usable = entry.address is not None
        self._button(screen, self._load_rect,
                     (31, 100, 103) if usable else CARD, CYAN if usable else BORDER)
        self._text(screen, "LOAD ADDRESS" if usable else "REFERENCE ONLY",
                   (self._load_rect.left + px(14), self._load_rect.top + px(9)),
                   px(16), WHITE if usable else MUTED, True,
                   self._load_rect.width - px(24))
