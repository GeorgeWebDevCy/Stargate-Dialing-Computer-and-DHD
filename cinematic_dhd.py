"""Original physically shaded DHD artwork, keyed to the existing circular hit map.

All materials are generated locally.  Only the existing glyph font is reused.
The dialer remains responsible for symbol positions, picking and state transitions.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math

import numpy as np
import pygame


def _clamp(v, lo=0.0, hi=1.0):
    return np.clip(v, lo, hi)


def _smooth(v):
    v=_clamp(v)
    return v*v*(3-2*v)


def _rgba(rgb, alpha):
    out=np.empty((*alpha.shape,4),dtype=np.uint8)
    out[:,:,:3]=_clamp(rgb,0,255).astype(np.uint8)
    out[:,:,3]=(_clamp(alpha)*255).astype(np.uint8)
    return pygame.image.frombuffer(out.tobytes(),(alpha.shape[1],alpha.shape[0]),"RGBA").copy()


def _lighting(height, roughness=.5):
    """Finite-difference normal map, directional key light and soft specular fill."""
    dy,dx=np.gradient(height)
    nx,ny,nz=-dx,-dy,np.ones_like(height)
    norm=np.sqrt(nx*nx+ny*ny+1)
    nx,ny,nz=nx/norm,ny/norm,nz/norm
    direction=_clamp(nx*(-.52)+ny*(-.60)+nz*.608)
    specular=_clamp(nx*(-.29)+ny*(-.34)+nz*.895)**(12+36*(1-roughness))
    return direction,specular


def _metal(base, height, grain, ambient=.38, diffuse=.68, spec=40, roughness=.5):
    direct,highlight=_lighting(height,roughness)
    return np.asarray(base)[None,None,:]*(ambient+diffuse*direct+grain)[...,None]+(spec*highlight)[...,None]


@dataclass
class _WheelArt:
    face: pygame.Surface
    offset: int
    # each sector contains the selected, locked and hover overlays in that order
    layers: tuple
    positions: tuple


@lru_cache(maxsize=3)
def _wheel_art(radius, geometry, center_button):
    # A few pixels of non-interactive rim and soft cast shadow around the hit map.
    pad=max(12,round(radius*.052))
    rad=radius+pad
    size=rad*2+1
    yy,xx=np.mgrid[-rad:rad+1,-rad:rad+1].astype(np.float32)
    rr=np.hypot(xx,yy); a=(np.degrees(np.arctan2(xx,-yy))+360)%360
    theta=np.arctan2(yy,xx)
    rnd=np.random.default_rng(radius*131+17)
    # Micro pitting, brushed and machined surface striations (no random frame noise).
    grain=(rnd.standard_normal((size,size)).astype(np.float32)*.028+
           np.sin(rr*2.7)*.013+np.sin(theta*109+rr*.17)*.009+
           np.sin(xx*.29+np.cos(yy*.15)*1.5)*.021+
           np.sin(yy*.61+xx*.032)*.012)
    face=pygame.Surface((size,size),pygame.SRCALPHA,32)
    # Contact shadow, wider at the foot of the tactile raised disk.
    sr=np.hypot(xx+1,yy-max(2,radius*.022))
    shadow=(_smooth((radius+pad-1-sr)/max(2,pad*.7))*.68)
    face.blit(_rgba(np.zeros((size,size,3)),shadow),(0,0))
    # Solid cast bronze/iron casing with curved outer flange.
    rim=max(5.5,radius*.032)
    outside=radius+rim
    rim_mask=_clamp(outside+.5-rr)
    rim_profile=np.interp(rr,[0,radius-3,radius+1,radius+rim*.58,outside],
                         [2,2,4.4,2.4,-3.0])
    base=_metal((88,78,59),rim_profile,grain,ambient=.36,diffuse=.80,spec=85,roughness=.38)
    # dark machined track beds and narrow polished annular shoulders
    tracks=((rr<radius-1)&(rr>center_button+max(2,radius*.012)))
    base[tracks]*=.58
    base += (np.exp(-((rr-(radius+1.35))/1.0)**2)*31)[...,None]
    base -= (np.exp(-((rr-(radius+rim*.72))/0.8)**2)*22)[...,None]
    # The inactive inner ring is a slightly recessed surface instead of flat black.
    inner_band=(rr<center_button+radius*.12)&(rr>center_button+1)
    warm=_metal((78,73,55),np.where(inner_band,1.0,0.0),grain,spec=28)
    base[inner_band]=warm[inner_band]
    # Narrow lathe grooves concentric with the precise existing ring boundaries.
    boundaries=sorted(set(float(g[3]) for g in geometry)|set(float(g[4]) for g in geometry))
    for boundary in boundaries+[center_button+radius*.09]:
        base-= (np.exp(-((rr-boundary)/max(.6,radius*.003))**2)*13)[...,None]
        base+= (np.exp(-((rr-boundary+1.35)/.8)**2)*11)[...,None]
    face.blit(_rgba(base,rim_mask),(0,0))
    # Shape-key textures: each key is a physically domed/beveled tile with the exact
    # original angular sector and radius.  Narrow visual gutters stay inside hit
    # regions; no change is made to wheel.hit_test or wheel.set_geometry.
    layer_list=[]; positions=[]
    gutter=max(.9,radius*.0065)
    bevel=max(1.9,radius*.016)
    for index,start,end,ri,ro in geometry:
        sweep=(end-start)%360
        mid=(start+sweep/2)%360
        ang=(a-start)%360
        angular=np.minimum(ang,sweep-ang)
        signed_angle=np.sin(np.radians(angular))*rr
        signed_angle=np.where(ang<=sweep,signed_angle,-1e3)
        distance=np.minimum(np.minimum(rr-ri,ro-rr),signed_angle)-gutter
        mask=_clamp(distance+.5)
        coords=np.nonzero(mask>0)
        if not coords[0].size:
            continue
        ymin=max(0,int(coords[0].min())-2); ymax=min(size,int(coords[0].max())+3)
        xmin=max(0,int(coords[1].min())-2); xmax=min(size,int(coords[1].max())+3)
        reg=np.s_[ymin:ymax,xmin:xmax]
        ds=distance[reg]; local_a=ang[reg]; local_r=rr[reg]; local_grain=grain[reg]
        local_mask=mask[reg]
        # Bevel height yields real directional highlights / dark edge shadow and an
        # inner curved surface.  The 1px contour gives individual tactile separation.
        curve=_smooth(ds/bevel)
        dome=(1-((local_r-(ri+ro)/2)/max(1,(ro-ri)/2))**2)*.7
        height=curve*(bevel*1.14+dome)
        edge_dark=1.0-.20*np.exp(-((ds-1.0)/.9)**2)
        direct,specular=_lighting(height,.47)
        # Exact material constants for bronze/stone keycaps, translucent selected and
        # locked keys, and a brighter hover material; matching stage semantics.
        colors=((100,97,77),(39,103,116),(151,77,34),(139,124,80))
        tiles=[]
        for variant,mat in enumerate(colors):
            rgb=(np.asarray(mat)[None,None,:]*(.40+.74*direct+local_grain)[...,None]+
                 (47*specular)[...,None])*edge_dark[...,None]
            if variant:
                emissive=(np.asarray((9,35,46) if variant==1 else (45,14,1) if variant==2 else (21,16,5)))
                rgb+=(_smooth(ds/max(2,bevel*1.2)))[...,None]*emissive
                # inside rim light, never leaks into neighbouring hit targets
                rgb+=(np.exp(-((ds-bevel*.7)/max(.7,bevel*.25))**2))[...,None]*emissive*.85
            # A very fine local radial brush or etched wear; subtle at small sizes.
            rgb+= (np.sin(local_r*1.68+local_a*.15)*1.5)[...,None]
            surface=_rgba(rgb,local_mask)
            tiles.append(surface)
        face.blit(tiles[0],(xmin,ymin))
        layer_list.append((index,(xmin,ymin),tuple(tiles[1:])))
        tangential=2*((ri+ro)/2)*math.sin(math.radians(sweep/2))
        radial=(ro-ri)
        fs=max(9,int(min(tangential*.73,radial*.56,radius*.115)))
        px=round(rad+math.sin(math.radians(mid))*((ri+ro)/2))
        py=round(rad-math.cos(math.radians(mid))*((ri+ro)/2))
        positions.append((index,px,py,fs,max(7,int(tangential*.86)),max(10,int(radial*.69))))
    # Tiny screw heads on the annular gap; not on the active keys or center dome.
    ring_gap=(geometry[0][3]+geometry[27][4])/2 if len(geometry)>27 else radius*.665
    screw_r=max(1,round(radius*.008))
    for i in range(12):
        t=math.radians(i*30)
        p=(round(rad+ring_gap*math.sin(t)),round(rad-ring_gap*math.cos(t)))
        if radius>90:
            pygame.draw.circle(face,(15,13,9),p,screw_r+1)
            pygame.draw.circle(face,(121,110,80),p,screw_r)
            pygame.draw.line(face,(38,33,25),(p[0]-screw_r,p[1]),(p[0]+screw_r,p[1]))
    return _WheelArt(face,rad,tuple(layer_list),tuple(positions))


@lru_cache(maxsize=32)
def _dome_art(radius, button_r, connected, phase):
    # The physical lens/rim is separately lit.  Emissive power pulses softly while
    # a bright overhead reflection remains fixed, giving a rounded glass appearance.
    margin=max(4,round(radius*.018)); rad=button_r+margin
    yy,xx=np.mgrid[-rad:rad+1,-rad:rad+1].astype(np.float32)
    rr=np.hypot(xx,yy); s=pygame.Surface((2*rad+1,2*rad+1),pygame.SRCALPHA,32)
    rnd=np.random.default_rng(radius*17)
    grain=rnd.standard_normal(rr.shape).astype(np.float32)*.02
    rim_profile=np.interp(rr,[0,button_r-1,button_r+1,button_r+margin*.55,rad],[3,3,1,3,-2])
    color=_metal((95,77,51),rim_profile,grain,.30,.80,97,.32)
    color-= (np.exp(-((rr-(button_r+1.6))/.75)**2)*25)[...,None]
    s.blit(_rgba(color,_clamp(rad+.5-rr)),(0,0))
    # Sphere normals and physically plausible broad diffuse, specular and internal
    # light falloff.  SG-style warm red-orange glass; connected state is gold-white.
    nx=xx/max(1,button_r); ny=yy/max(1,button_r)
    nz=np.sqrt(_clamp(1-nx*nx-ny*ny))
    d=_clamp(nx*(-.42)+ny*(-.58)+nz*.70)
    h=_clamp(nx*(-.25)+ny*(-.31)+nz*.917)
    pulse=.84+.16*phase/7
    base=np.array((255,102,19) if not connected else (255,156,40),dtype=np.float32)
    inner=(.23+.62*nz**.8+.16*d)*pulse
    rgb=inner[...,None]*base
    warm_glint=h**36
    broad=h**9
    edge=np.exp(-((rr-(button_r*.91))/max(1,button_r*.04))**2)
    rgb+=broad[...,None]*np.array((27,27,19))+warm_glint[...,None]*np.array((90,125,124))
    rgb+= (edge*(.40+.60*d))[...,None]*np.array((68,26,4))
    # Slightly darker border plus a very thin amber gasket, inside original hit map.
    rgb*= (1-.34*_smooth((rr-button_r*.94)/max(1,button_r*.05)))[...,None]
    s.blit(_rgba(rgb,_clamp(button_r+.5-rr)),(0,0))
    return s


@lru_cache(maxsize=24)
def _font(path,size):
    try:
        return pygame.font.Font(path,size) if path else pygame.font.SysFont("consolas",size,bold=True)
    except (OSError, pygame.error):
        return pygame.font.SysFont("consolas",size,bold=True)


@lru_cache(maxsize=1024)
def _glyph(path, size, glyph, fallback, max_w, max_h, variant):
    f=_font(path,size)
    colors=((221,213,181),(145,240,246),(255,202,105),(255,242,179))
    try:
        rendered_text=glyph if path else fallback
        img=f.render(rendered_text,True,colors[variant])
    except pygame.error:
        f=pygame.font.SysFont("consolas",size,bold=True)
        rendered_text=fallback
        img=f.render(rendered_text,True,colors[variant])
    shadow=f.render(rendered_text,True,(8,10,9))
    # Font metrics may differ with fallback; scale to keycap without clipping.
    scale=min(1.,max_w/max(1,img.get_width()),max_h/max(1,img.get_height()))
    if scale<1:
        dims=(max(1,round(img.get_width()*scale)),max(1,round(img.get_height()*scale)))
        img=pygame.transform.smoothscale(img,dims)
        shadow=pygame.transform.smoothscale(shadow,dims)
    # Recess engraving: a dark 1-pixel edge above, a slightly brighter reflection
    # beneath, then the crisp glyph; only the selected/locked states emit light.
    surf=pygame.Surface((img.get_width()+4,img.get_height()+4),pygame.SRCALPHA,32)
    surf.blit(shadow,(1,0)); surf.blit(shadow,(3,2)); surf.blit(shadow,(2,3))
    surf.blit(img,(2,2))
    return surf


@lru_cache(maxsize=24)
def _engage_label(size,max_w):
    f=pygame.font.SysFont("bahnschrift",size,bold=True)
    img=f.render("ENGAGE",True,(255,241,213))
    shadow=f.render("ENGAGE",True,(65,21,5))
    if img.get_width()>max_w-4:
        scale=(max_w-4)/img.get_width()
        dims=(max(1,max_w-4),max(1,round(img.get_height()*scale)))
        img=pygame.transform.smoothscale(img,dims)
        shadow=pygame.transform.smoothscale(shadow,dims)
    # Etched glass lettering with a slim dark contour, not an opaque plaque.
    surf=pygame.Surface((img.get_width()+4,img.get_height()+4),pygame.SRCALPHA,32)
    for dx,dy in ((1,1),(3,1),(1,3),(3,3),(2,0),(2,4),(0,2),(4,2)):
        surf.blit(shadow,(dx,dy))
    surf.blit(img,(2,2))
    return surf


def draw_dhd(app, now, stages):
    """Drop-in replacement for console_design.draw_dhd(app, now, stages)."""
    screen=app.screen; wheel=app.dhd; c=wheel.center; r=wheel.outer_radius
    geometry=tuple((key.index,key.start_angle,key.end_angle,key.inner_radius,key.outer_radius)
                   for key in wheel.sectors)
    art=_wheel_art(r,geometry,wheel.center_button_radius)
    off=(c[0]-art.offset,c[1]-art.offset)
    screen.blit(art.face,off)
    hovered=app.hovered_symbol
    variant_by_index={}
    for index,location,variants in art.layers:
        variant=3 if hovered==index else min(2,max(0,int(stages.get(index,0))))
        variant_by_index[index]=variant
        if variant:
            screen.blit(variants[variant-1],(off[0]+location[0],off[1]+location[1]))
    path=app._find_glyph_font_path()
    font_path=str(path) if path else ""
    for index,px,py,fs,w,h in art.positions:
        txt=app.glyph_chars[index] if path else f"{index+1:02d}"
        glyph=_glyph(font_path,fs,txt,f"{index+1:02d}",w,h,variant_by_index.get(index,0))
        screen.blit(glyph,glyph.get_rect(center=(off[0]+px,off[1]+py)))
    connected=app.state=="CONNECTED"
    phase=round((.5+.5*math.sin(now*(2.5 if connected else 1.25)))*7)
    dome=_dome_art(r,wheel.center_button_radius,connected,phase)
    screen.blit(dome,dome.get_rect(center=c))
    text=_engage_label(max(10,round(r*.088)),max(8,wheel.center_button_radius*2-12))
    # Readable glass label placed below specular hot spot (the dome remains clickable).
    text_rect=text.get_rect(center=(c[0],c[1]+max(1,r//67)))
    screen.blit(text,text_rect)
