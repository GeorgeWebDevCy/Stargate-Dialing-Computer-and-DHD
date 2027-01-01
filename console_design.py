"""Original cinematic console artwork, drawn with Pygame (no external assets)."""
from __future__ import annotations

import math
import random
from functools import lru_cache

import pygame

INK = (8, 15, 23)
PANEL = (15, 25, 34)
BORDER = (49, 79, 91)
MUTED = (143, 169, 178)
WHITE = (220, 236, 237)
TEAL = (91, 222, 222)
AMBER = (255, 170, 72)
RED = (245, 106, 92)


def point(c, r, a):
    return (round(c[0] + r * math.cos(a)), round(c[1] + r * math.sin(a)))


def band(c, r0, r1, a0, a1, steps=7):
    angles = [a0 + (a1 - a0) * i / steps for i in range(steps + 1)]
    return [point(c, r1, a) for a in angles] + [point(c, r0, a) for a in reversed(angles)]


def shade(rgb, factor):
    return tuple(max(0, min(255, round(v * factor))) for v in rgb)


@lru_cache(maxsize=24)
def font(size, bold=False, mono=False):
    return pygame.font.SysFont("consolas" if mono else "bahnschrift", max(10, size), bold=bold)


@lru_cache(maxsize=512)
def label_image(f, text, color):
    return f.render(text, True, color)


@lru_cache(maxsize=16)
def glyph_font(path, size):
    try:
        return pygame.font.Font(str(path), size) if path else font(size,True,True)
    except pygame.error:
        return font(size,True,True)


def label(surface, text, pos, size=16, color=WHITE, bold=False, mono=False, max_width=None, align="left"):
    f = font(size, bold, mono)
    if max_width:
        while f.size(text)[0] > max_width and size > 10:
            size -= 1
            f = font(size, bold, mono)
        if f.size(text)[0] > max_width:
            while len(text) > 1 and f.size(text + "…")[0] > max_width:
                text = text[:-1]
            text += "…"
    img = label_image(f, text, color)
    rect = img.get_rect()
    if align == "center":
        rect.midtop = pos
    elif align == "right":
        rect.topright = pos
    else:
        rect.topleft = pos
    surface.blit(img, rect)
    return rect


def frame(surface, rect, fill=PANEL, edge=BORDER, radius=12):
    pygame.draw.rect(surface, fill, rect, border_radius=radius)
    pygame.draw.rect(surface, edge, rect, width=1, border_radius=radius)


@lru_cache(maxsize=4)
def chamber(width, height):
    """Static scene: a concrete portal chamber with a perspective ramp."""
    s = pygame.Surface((width, height)).convert()
    for y in range(height):
        t = y / height
        pygame.draw.line(s, shade((31, 48, 57), .40 + .43 * math.sin(t * math.pi)), (0, y), (width, y))
    h = int(height * .66)
    cx = width // 2
    # Recessed walls, structural ribs, and floor plane.
    for i in range(8):
        x = int(width * i / 7)
        pygame.draw.line(s, (12, 21, 28), (x, 0), (cx + int((x-cx)*.58), h), 5)
    for i in range(5):
        y = int(height * (.10 + i*.12))
        pygame.draw.line(s, (32, 46, 52), (0, y), (width, y), 1)
    pygame.draw.polygon(s, (15, 26, 32), [(0,h),(width,h),(width,height),(0,height)])
    for i in range(-9, 10):
        pygame.draw.line(s, (31, 45, 50), (cx+i*width//6,height), (cx+i*width//32,h), 1)
    for i in range(10):
        y = h + round((height-h)*(i/9)**1.8)
        pygame.draw.line(s,(27,42,49),(0,y),(width,y))
    # Industrial ramps with separators, recessed approach lane and hazard markings.
    ramp = [(int(width*.18),height),(int(width*.82),height),(int(width*.62),h),(int(width*.38),h)]
    pygame.draw.polygon(s,(42,51,54),ramp)
    pygame.draw.lines(s,(89,113,111),False,[ramp[0],ramp[3],ramp[2],ramp[1]],2)
    for i in range(12):
        t=i/12
        y=int(h+(height-h)*t*t)
        half=int(width*(.12+.20*t*t))
        pygame.draw.line(s,(25,34,37),(cx-half,y),(cx+half,y),2)
    for x in (int(width*.055), int(width*.945)):
        pygame.draw.rect(s,(12,19,23),(x-9,int(height*.12),18,int(height*.50)),border_radius=3)
        pygame.draw.rect(s,(60,120,128),(x-2,int(height*.17),4,int(height*.28)),border_radius=2)
    return s


@lru_cache(maxsize=4)
def ring_face(outer, ring, inner, pad):
    """Layered annular metal segments, bevels, engraved seams and rivets."""
    s = pygame.Surface((pad*2,pad*2),pygame.SRCALPHA)
    c=(pad,pad)
    pygame.draw.circle(s,(22,30,34),c,outer)
    for n in range(36):
        a0=math.tau*n/36
        a1=math.tau*(n+1)/36
        mid=(a0+a1)*.5
        light=.72+.40*max(0,math.cos(mid+2.1))
        pygame.draw.polygon(s,shade((109,125,126),light),band(c,ring+outer*.085,outer-2,a0+.009,a1-.009))
        pygame.draw.polygon(s,shade((154,168,164),light),band(c,outer-outer*.028,outer-2,a0+.009,a1-.009))
        pygame.draw.polygon(s,shade((64,80,83),light),band(c,ring+outer*.045,ring+outer*.085,a0+.007,a1-.007))
        bolt=point(c,outer*.96,mid)
        pygame.draw.circle(s,(23,32,36),bolt,max(1,outer//100)+1)
        pygame.draw.circle(s,shade((173,177,163),light),bolt,max(1,outer//100))
    pygame.draw.circle(s,(19,27,31),c,int(ring+outer*.047))
    pygame.draw.circle(s,(108,126,126),c,int(ring+outer*.04),max(2,outer//100))
    pygame.draw.circle(s,(64,79,84),c,int(ring+outer*.035))
    pygame.draw.circle(s,(49,61,65),c,int(ring-outer*.050))
    pygame.draw.circle(s,(119,140,141),c,int(ring-outer*.047),max(2,outer//100))
    pygame.draw.circle(s,(24,37,43),c,inner+max(4,outer//40))
    pygame.draw.circle(s,(115,133,130),c,inner+max(4,outer//40),2)
    pygame.draw.circle(s,(4,9,13),c,inner)
    # Highlight that follows a physical light source rather than a flat outline.
    for r,col in ((outer-2,(194,204,190)),(inner+3,(98,134,139))):
        rect=pygame.Rect(c[0]-r,c[1]-r,r*2,r*2)
        pygame.draw.arc(s,col,rect,math.radians(65),math.radians(155),max(2,outer//140))
    return s


@lru_cache(maxsize=4)
def ring_side(outer, ring, inner, pad):
    result=pygame.transform.smoothscale(ring_face(outer,ring,inner,pad),(pad*2,int(pad*2*.90)))
    result.fill((45,48,55,255),special_flags=pygame.BLEND_RGBA_MULT)
    return result


def draw_scene(app, now):
    s=app.screen
    s.fill(INK)
    rect=app.left_view_rect
    scene=chamber(rect.width,rect.height)
    s.blit(scene,rect.topleft)
    pygame.draw.rect(s,BORDER,rect,1,border_radius=10)


def draw_gate_hud(app, now):
    s=app.screen; r=app.left_view_rect
    active=app.state in ("CONNECTED","OPENING")
    accent=TEAL if active else AMBER if app.state=="DIALING" else MUTED
    header=pygame.Rect(r.x+1,r.y+1,r.width-2,70)
    pygame.draw.rect(s,(9,19,25),header)
    pygame.draw.line(s,BORDER,header.bottomleft,header.bottomright)
    label(s,"SGC  /  GATE ROOM", (r.x+19,r.y+12),20,WHITE,True,mono=True,max_width=r.width-150)
    label(s,("GPU 3D  /  F5 CAMERA  /  F6 VIEW" if getattr(app,'use_3d',False) else "MILKY WAY NETWORK  •  SIMULATION"), (r.x+19,r.y+39),12,MUTED,mono=True,max_width=r.width-155)
    pygame.draw.circle(s,accent,(r.right-22,r.y+24),5)
    label(s,app.state,(r.right-34,r.y+14),16,accent,True,mono=True,align="right")
    foot=pygame.Rect(r.x+1,r.bottom-104,r.width-2,103)
    pygame.draw.rect(s,(9,19,25),foot)
    pygame.draw.line(s,BORDER,foot.topleft,foot.topright)
    label(s,"CHEVRON TELEMETRY", (foot.x+16,foot.y+10),12,MUTED,True,mono=True)
    label(s,f"{app.locked_count:02d} / {len(app.current_address) or len(app.entered_symbols) or 7:02d}  LOCKED",(foot.right-16,foot.y+9),12,accent,True,mono=True,align="right")
    available=foot.width-32
    cell_w=(available-8*5)//9
    for i in range(9):
        cell=pygame.Rect(foot.x+16+i*(cell_w+5),foot.y+32,cell_w,24)
        locked=i<app.locked_count
        selected=i<len(app.entered_symbols)
        frame(s,cell,(63,40,22) if locked else (22,43,48) if selected else (13,24,30),AMBER if locked else (54,89,95) if selected else (38,55,61),5)
        label(s,f"{i+1:02d}",(cell.centerx,cell.y+4),12,AMBER if locked else TEAL if selected else MUTED,True,mono=True,align="center")
    status=app.status
    if active and app.state=="CONNECTED":
        elapsed=max(0,(pygame.time.get_ticks()-app.connected_since)//1000)
        remaining=max(0,38*60-elapsed)
        iris="IRIS SEALED" if app.iris_closed else "IRIS OPEN"
        status=f"EVENT HORIZON STABLE   •   {iris}   •   {remaining//60:02d}:{remaining%60:02d} UNTIL AUTO CLOSE"
    label(s,status,(foot.x+16,foot.y+63),14,accent,max_width=foot.width-32)
    destination=next((k for k,v in app.known_addresses.items() if v==app.current_address),None)
    info=app.destination_info.get(destination or "",{})
    if active and info:
        text=f"{info['galaxy']}  /  {info['status']}  /  THREAT: {info['threat']}  •  {info['notes']}"
        label(s,text,(foot.x+16,foot.y+83),11,MUTED,max_width=foot.width-32)
    else:
        label(s,"NETWORK TELEMETRY  /  SIMULATED SYSTEM",(foot.x+16,foot.y+83),11,MUTED,mono=True,max_width=foot.width-32)


def draw_dhd(app, now, stages):
    """Circular hit geometry is unchanged; original glyphs are rendered on beveled keys."""
    s=app.screen; wheel=app.dhd; c=wheel.center; r=wheel.outer_radius
    color=TEAL if app.state=="CONNECTED" else AMBER
    for z in range(max(4,r//13),0,-1):
        pygame.draw.circle(s,shade((57,70,72),.42+.4*(1-z/(r//13+1))), (c[0]+2,c[1]+z), r+8)
    pygame.draw.circle(s,(85,104,101),c,r+8)
    pygame.draw.circle(s,(24,39,43),c,r+5)
    pygame.draw.circle(s,(54,71,74),c,r+1)
    pygame.draw.circle(s,(14,24,28),c,r-2)
    glyph_size=max(11,int(r*.105))
    key_font=glyph_font(app._find_glyph_font_path(),glyph_size)
    for key in wheel.sectors:
        stage=stages.get(key.index,0)
        hover=app.hovered_symbol==key.index
        poly=wheel._sector_polygon(key,pad=max(2,r//80))
        # One outline, dark bevel, brighter center; never changes the hit regions.
        base=(42,56,59)
        if stage==1: base=(19,77,83)
        if stage==2: base=(111,65,28)
        if hover: base=(111,104,72)
        pygame.draw.polygon(s,(5,11,14),[(x+1,y+2) for x,y in poly])
        pygame.draw.polygon(s,base,poly)
        pygame.draw.polygon(s,(132,143,128) if hover else shade(base,1.7),poly,1)
        mid=(key.start_angle+((key.end_angle-key.start_angle)%360)/2)%360
        rr=(key.inner_radius+key.outer_radius)/2
        a=math.radians(mid-90)
        p=point(c,rr,a)
        gc=AMBER if stage==2 or hover else TEAL if stage==1 else (200,215,203)
        glyph=app._render_text_safe(key_font,app.glyph_chars[key.index],gc,fallback_text=f"{key.index+1:02d}",fallback_font=font(12,mono=True))
        s.blit(glyph,glyph.get_rect(center=p))
    br=wheel.center_button_radius
    pygame.draw.circle(s,(8,13,16),c,br+7)
    pygame.draw.circle(s,(122,127,107),c,br+4,2)
    # Glowing glass dome: gradient and specular highlight inside physical button.
    pulse=.83+.17*math.sin(now*2.8)
    for radius in range(br,0,-1):
        t=1-radius/br
        pygame.draw.circle(s,shade(color,(.48+.49*t)*pulse),c,radius)
    pygame.draw.circle(s,color,c,br,2)
    label(s,"ENGAGE",(c[0],c[1]-7),max(10,r//11),WHITE,True,mono=True,align="center",max_width=br*2-6)


def draw_button(app, btn, primary=False, danger=False):
    mouse=pygame.mouse.get_pos()
    hover=btn.rect.collidepoint(mouse)
    accent=RED if danger else AMBER if primary else TEAL
    fill=(71,39,35) if danger else (94,62,25) if primary else (24,46,53)
    if hover: fill=shade(fill,1.35)
    frame(app.screen,btn.rect,fill,accent if hover or primary or danger else BORDER,5)
    label(app.screen,btn.label,(btn.rect.centerx,btn.rect.centery-7),14,WHITE,True,align="center",max_width=btn.rect.width-8)


def draw_console(app, now):
    s=app.screen; p=app.panel_rect; pad=15
    frame(s,p,(11,21,28),BORDER,12)
    l=p.x+pad; right=p.right-pad; w=right-l
    label(s,"DIALING COMPUTER",(l,p.y+13),23,WHITE,True,max_width=w-94)
    frame(s,app.catalog_button,(24,46,53),TEAL,5)
    label(s,"ARCHIVE [A]",(app.catalog_button.centerx,app.catalog_button.y+8),12,TEAL,True,align="center",max_width=app.catalog_button.width-6)
    label(s,"DHD  /  ADDRESS CONTROL",(l,p.y+44),12,MUTED,mono=True)
    state_col=TEAL if app.state=="CONNECTED" else AMBER if app.state=="DIALING" else MUTED
    label(s,f"{len(app.entered_symbols):02d} / 09",(right,p.y+44),12,state_col,True,mono=True,align="right")
    # Nine fixed glyph slots always visible, even while connected.
    slot_y=p.y+65
    gap=4; sw=(w-gap*8)//9
    for i in range(9):
        cell=pygame.Rect(l+i*(sw+gap),slot_y,sw,43)
        filled=i<len(app.entered_symbols); locked=i<app.locked_count
        accent=AMBER if locked else TEAL if filled else BORDER
        frame(s,cell,(60,39,22) if locked else (20,47,51) if filled else (15,30,37),accent,5)
        if filled:
            idx=app.entered_symbols[i]
            img=app._render_text_safe(app.glyph_font_md,app.glyph_chars[idx],accent,fallback_text=str(idx+1),fallback_font=font(14,mono=True))
            if img.get_width()>sw-4 or img.get_height()>30:
                scale=min((sw-4)/max(1,img.get_width()),30/max(1,img.get_height()))
                img=pygame.transform.smoothscale(img,(max(1,int(img.get_width()*scale)),max(1,int(img.get_height()*scale))))
            s.blit(img,img.get_rect(center=(cell.centerx,cell.y+20)))
        else:
            label(s,str(i+1),(cell.centerx,cell.y+11),12,MUTED,mono=True,align="center")
    destination=next((k for k,v in app.known_addresses.items() if v==app.current_address or v==app.entered_symbols),None)
    label(s,("DESTINATION  /  "+destination.upper()) if destination else "DESTINATION  /  MANUAL ADDRESS", (l,p.y+115),12,state_col,True,mono=True,max_width=w)
    for btn in app.preset_buttons:
        draw_button(app,btn,primary=btn.action=="random")
    stages={sym:1 for sym in app.entered_symbols}
    for sym in app.current_address[:app.locked_count]: stages[sym]=2
    label(s,"MANUAL DHD  •  39 SYMBOLS",(p.centerx,app.dhd.center[1]-app.dhd.outer_radius-25),12,MUTED,mono=True,align="center")
    try:
        from cinematic_dhd import draw_dhd as tactile_dhd
        tactile_dhd(app,now,stages)
    except ImportError:
        draw_dhd(app,now,stages)
    app._draw_dhd_ripples(now)
    if app.hovered_symbol is not None:
        label(s,f"SYMBOL {app.hovered_symbol+1:02d}",(p.centerx,app.dhd.center[1]+app.dhd.outer_radius+14),12,AMBER,mono=True,align="center")
    for btn in app.controls:
        draw_button(app,btn,primary=btn.action=="dial",danger=btn.action=="close")
    # Keycaps are concise and avoid a hard-coded IDC secret.
    y=app.controls[0].rect.top-56
    for btn in app.aux_controls:
        title=btn.label
        if btn.action=="sound": title="MUTED [M]" if app.audio_muted else "SOUND [M]"
        if btn.action=="audio_profile": title="CLASSIC [P]" if app.audio.profile=="classic" else "CINEMA [P]"
        if btn.action=="iris" and app.iris_closed:title="SEALED [I]"
        fill=(36,56,60) if btn.rect.collidepoint(pygame.mouse.get_pos()) else (18,34,41)
        frame(s,btn.rect,fill,BORDER,4)
        label(s,title,(btn.rect.centerx,btn.rect.y+5),12,AMBER if btn.action=="iris" and app.iris_closed else MUTED,True,align="center",max_width=btn.rect.width-5)
    label(s,"F1–F4 Presets  •  ENTER Dial  •  DEL Clear  •  ESC Close",(p.centerx,y+28),12,MUTED,mono=True,align="center",max_width=w)


def chevron(target, center, radius, angle, illuminated, plunge):
    """Extruded trapezoid actuator with inset amber V light."""
    radial=(math.cos(angle),math.sin(angle)); tangent=(-radial[1],radial[0])
    bx=center[0]+radial[0]*(radius-plunge)
    by=center[1]+radial[1]*(radius-plunge)
    def xy(x,y):
        return (round(bx+tangent[0]*x+radial[0]*y),round(by+tangent[1]*x+radial[1]*y))
    w=radius*.115; d=radius*.16
    shell=[xy(-w,5),xy(w,5),xy(w*.9,-d*.37),xy(0,-d),xy(-w*.9,-d*.37)]
    pygame.draw.polygon(target,(9,15,18),[(x+3,y+4) for x,y in shell])
    pygame.draw.polygon(target,(86,101,100),shell)
    pygame.draw.polygon(target,(149,161,154),shell,2)
    inner=[xy(-w*.69,0),xy(w*.69,0),xy(w*.62,-d*.31),xy(0,-d*.77),xy(-w*.62,-d*.31)]
    pygame.draw.polygon(target,(25,37,42),inner)
    tube=[xy(-w*.62,-d*.14),xy(0,-d*.65),xy(w*.62,-d*.14)]
    if illuminated:
        # Compact soft halo around the light tube, not a featureless circular overlay.
        glow=pygame.Surface((int(w*3)+8,int(w*3)+8),pygame.SRCALPHA)
        rc=glow.get_rect(center=xy(0,-d*.35))
        for rad in range(glow.get_width()//2,1,-2):
            alpha=int(38*(1-rad/(glow.get_width()/2))**2)
            pygame.draw.circle(glow,(255,139,28,alpha),(glow.get_width()//2,glow.get_height()//2),rad)
        target.blit(glow,rc)
    pygame.draw.lines(target,(211,116,43) if illuminated else (91,66,43),False,tube,max(2,int(w*.23)))
    pygame.draw.lines(target,(255,220,146) if illuminated else (128,94,58),False,tube,max(1,int(w*.09)))


@lru_cache(maxsize=1)
def water_frames():
    """Generate an original periodic animated height-field caustic texture."""
    size=144; count=24; frames=[]
    grid=[]
    for y in range(size):
        for x in range(size):
            nx=(x+.5-size/2)/(size/2)
            ny=(y+.5-size/2)/(size/2)
            r=math.hypot(nx,ny)
            grid.append((nx,ny,r))
    for k in range(count):
        t=math.tau*k/count
        data=bytearray(size*size*4)
        for i,(x,y,r) in enumerate(grid):
            if r>1: continue
            # Interference of warped wave fronts, creating irregular bright caustics.
            u=x+.12*math.sin(5*y+t)+.06*math.sin(11*y-2*t)
            v=y+.16*math.sin(4*x-t)+.06*math.cos(10*x+t)
            a=math.sin(16*u+9*v+t)+.76*math.sin(10*u-17*v-t)+.45*math.cos(28*v+7*u+2*t)
            b=math.sin(12*u+22*v-2*t)+.64*math.cos(24*u-6*v+t)
            caustic=(1-min(1,abs(a)*.70))**5
            filament=(1-min(1,abs(b)*.85))**6
            wave=.5+.5*math.sin(9*v+4*u+t)
            light=min(1,.17+.18*wave+.57*caustic+.25*filament)
            edge=max(0,min(1,(1-r)*9))
            illumination=(.56+.44*edge)*(.88+.12*math.cos(x*2+y*2))
            light*=illumination
            al=int(255*max(0,min(1,(1-r)*size/1.5)))
            data[i*4:i*4+4]=bytes((int(8+145*light),int(48+185*light),int(86+165*light),al))
        frames.append(pygame.image.frombuffer(bytes(data),(size,size),"RGBA").copy())
    return tuple(frames)


def draw_water(target, center, radius, now, alpha):
    frames=water_frames()
    phase=(now*7)%len(frames)
    index=int(phase); blend=phase-index
    base=frames[index].copy()
    next_frame=frames[(index+1)%len(frames)].copy()
    next_frame.set_alpha(int(255*blend))
    base.blit(next_frame,(0,0))
    scaled=pygame.transform.smoothscale(base,(radius*2,radius*2))
    if alpha<255: scaled.set_alpha(max(0,alpha))
    target.blit(scaled,scaled.get_rect(center=center))
    pygame.draw.circle(target,(109,193,215),center,radius,2)
