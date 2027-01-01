"""Original real-time GPU-rendered gate chamber. No external 3D assets."""
from __future__ import annotations

import math
import struct
import numpy as np
import pygame
import moderngl

TAU=math.tau
CENTER=3.0
OUTER=2.70
INNER=1.89


def normal(v):
    v=np.asarray(v,dtype='f4')
    return v/max(1e-8,np.linalg.norm(v))


def look_at(eye, target):
    e=np.asarray(eye,dtype='f4'); f=normal(np.asarray(target)-e)
    r=normal(np.cross(f,[0,1,0])); u=np.cross(r,f)
    out=np.eye(4,dtype='f4')
    out[:3,:3]=np.array([r,u,-f])
    out[:3,3]=-out[:3,:3]@e
    return out


def perspective(fov, aspect, near=.1, far=150):
    f=1/math.tan(math.radians(fov)/2)
    return np.array([[f/aspect,0,0,0],[0,f,0,0],[0,0,(far+near)/(near-far),2*far*near/(near-far)],[0,0,-1,0]],dtype='f4')


def transform(x=0,y=0,z=0,angle=0):
    c=math.cos(angle);s=math.sin(angle)
    return np.array([[c,-s,0,x],[s,c,0,y],[0,0,1,z],[0,0,0,1]],dtype='f4')


def polar(radius, angle, z):
    return (radius*math.cos(angle),radius*math.sin(angle),z)


class Mesh:
    def __init__(self): self.data=[]
    def tri(self,a,b,c,mat,n=None):
        n=normal(np.cross(np.subtract(b,a),np.subtract(c,a))) if n is None else n
        for p in (a,b,c): self.data.extend((*p,*n,float(mat)))
    def quad(self,a,b,c,d,mat,n=None):
        self.tri(a,b,c,mat,n);self.tri(a,c,d,mat,n)
    def box(self,x,y,z,w,h,d,m):
        X=x-w/2;Y=y-h/2;Z=z-d/2;A=x+w/2;B=y+h/2;C=z+d/2
        self.quad((X,Y,C),(A,Y,C),(A,B,C),(X,B,C),m,(0,0,1))
        self.quad((A,Y,Z),(X,Y,Z),(X,B,Z),(A,B,Z),m,(0,0,-1))
        self.quad((X,Y,Z),(X,Y,C),(X,B,C),(X,B,Z),m,(-1,0,0))
        self.quad((A,Y,C),(A,Y,Z),(A,B,Z),(A,B,C),m,(1,0,0))
        self.quad((X,B,C),(A,B,C),(A,B,Z),(X,B,Z),m,(0,1,0))
        self.quad((X,Y,Z),(A,Y,Z),(A,Y,C),(X,Y,C),m,(0,-1,0))
    def ring(self,profile,materials,segments=160,start=0,end=TAU,flip=False):
        for i in range(segments):
            a=start+(end-start)*i/segments;b=start+(end-start)*(i+1)/segments
            for j in range(len(profile)-1):
                r,z=profile[j];R,Z=profile[j+1]
                # Surfaces are axisymmetric: a profile normal is perpendicular to its tangent.
                nx=z-Z;nz=R-r
                n=normal((nx*math.cos((a+b)/2),nx*math.sin((a+b)/2),nz))*(-1 if flip else 1)
                self.quad(polar(r,a,z),polar(r,b,z),polar(R,b,Z),polar(R,a,Z),materials[j],n)
    def prism(self,points,z0,z1,front,side):
        pts=[(x,y,z1) for x,y in points]
        for j in range(1,len(pts)-1):self.tri(pts[0],pts[j],pts[j+1],front,(0,0,1))
        for i,p in enumerate(points):
            q=points[(i+1)%len(points)]
            n=normal((q[1]-p[1],p[0]-q[0],0))
            self.quad((*p,z0),(*q,z0),(*q,z1),(*p,z1),side,n)
    def upload(self,ctx,program):
        data=np.asarray(self.data,dtype='f4')
        b=ctx.buffer(data.tobytes())
        return (b,ctx.vertex_array(program,[(b,'3f 3f 1f','in_pos','in_normal','in_mat')]))


VERT='''#version 330
in vec3 in_pos; in vec3 in_normal; in float in_mat;
uniform mat4 u_model, u_vp;
out vec3 v_world; out vec3 v_normal; flat out int v_mat;
void main(){ vec4 w=u_model*vec4(in_pos,1.0); v_world=w.xyz;
v_normal=normalize(mat3(u_model)*in_normal); v_mat=int(in_mat+0.5); gl_Position=u_vp*w; }
'''
FRAG='''#version 330
in vec3 v_world; in vec3 v_normal; flat in int v_mat; out vec4 out_color;
uniform vec3 u_eye; uniform float u_portal,u_time; uniform int u_lock;
uniform mat4 u_light_vp;uniform sampler2D u_shadow;
float hash(vec3 p){p=fract(p*0.3183099+vec3(.11,.37,.71))*17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float noise(vec3 p){vec3 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
return mix(mix(mix(hash(i),hash(i+vec3(1,0,0)),f.x),mix(hash(i+vec3(0,1,0)),hash(i+vec3(1,1,0)),f.x),f.y),
mix(mix(hash(i+vec3(0,0,1)),hash(i+vec3(1,0,1)),f.x),mix(hash(i+vec3(0,1,1)),hash(i+vec3(1,1,1)),f.x),f.y),f.z);}
vec3 light(vec3 p,vec3 n,vec3 v,vec3 base,float rough,float metal,vec3 lp,vec3 col,float power){
vec3 d=lp-p;float dist=length(d);vec3 l=d/max(.01,dist);vec3 h=normalize(l+v);
float ndl=max(0.,dot(n,l));float ndh=max(0.,dot(n,h));float sp=pow(ndh,mix(100.,9.,rough));
vec3 f0=mix(vec3(.045),base,metal);return col*power/(1.+dist*dist*.32)*(base*ndl*(1.-metal*.65)+f0*sp*(1.+metal*2.2));}
float visibility(vec3 p,vec3 n){
vec4 v=u_light_vp*vec4(p+n*.025,1.);vec3 c=v.xyz/v.w*.5+.5;
if(any(lessThan(c,vec3(0.)))||any(greaterThan(c,vec3(1.))))return 1.;
vec2 texel=1./vec2(textureSize(u_shadow,0));float sum=0.;
for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++)sum+=step(c.z-.0015,texture(u_shadow,c.xy+vec2(x,y)*texel*1.5).r);
return .20+.80*sum/9.;
}
void main(){
vec3 p=v_world,n=normalize(v_normal),v=normalize(u_eye-p);vec3 base;float metal=0.,rough=.72,em=0.;
if(v_mat==0){base=vec3(.13,.15,.16);rough=.96;}
else if(v_mat==1){base=vec3(.22,.24,.25);rough=.9;}
else if(v_mat==2){base=vec3(.14,.20,.21);metal=.55;rough=.43;}
else if(v_mat==3){base=vec3(.55,.55,.49);metal=.82;rough=.30;}
else if(v_mat==4){base=vec3(.24,.25,.23);metal=.78;rough=.42;}
else if(v_mat==5){base=vec3(.32,.35,.34);metal=.72;rough=.52;}
else if(v_mat==6){base=vec3(.025,.034,.038);metal=.35;rough=.64;}
else if(v_mat==7){base=vec3(.31,.22,.11);metal=.64;rough=.47;}
else if(v_mat==8){base=u_lock!=0?vec3(1.,.32,.045):vec3(.17,.064,.012);em=u_lock!=0?2.9:0.;rough=.28;}
else if(v_mat==9){base=vec3(.34,.53,.58);em=1.15;}
else if(v_mat==10){base=vec3(.72,.49,.09);rough=.78;}
else if(v_mat==11){base=vec3(.38,.57,.60);metal=.20;rough=.44;}
else {base=vec3(.40,.42,.43);metal=.76;rough=.35;}
float coarse=noise(p*3.1),fine=noise(p*72.);
float streak=noise(vec3(p.x*3.,p.y*95.,p.z*8.));
base*=.67+.40*coarse+.17*fine+(metal>.5?.22*streak:0.);
if(v_mat==0||v_mat==1){float joints=step(.987,max(fract(p.x*.44),fract(p.y*.54)));base*=1.-joints*.32;}
vec3 c=base*(vec3(.19,.22,.25)+max(n.y,0.)*.095);
c+=visibility(p,n)*light(p,n,v,base,rough,metal,vec3(-4.,7.,6.),vec3(.98,.94,.85),5.4);
c+=light(p,n,v,base,rough,metal,vec3(4.,4.,4.),vec3(.53,.69,.79),2.3);
c+=light(p,n,v,base,rough,metal,vec3(0.,6.,-2.),vec3(.70,.78,.85),2.8);
c+=light(p,n,v,base,rough,metal,vec3(0.,3.,1.5),vec3(.12,.65,1.),u_portal*9.);
float floorShade=1.-.56*exp(-dot((p.xz-vec2(0.,.04))*vec2(.34,2.),(p.xz-vec2(0.,.04))*vec2(.34,2.)));
if(v_mat==0&&p.y<.27)c*=floorShade;
float rim=pow(1.-max(0.,dot(n,v)),4.)*metal*.10; c+=rim*vec3(.40,.54,.60);
c+=em*base;
float fog=1.-exp(-length(u_eye-p)*.014);c=mix(c,vec3(.025,.040,.048),fog);
c=c/(c+vec3(.85));c=pow(c,vec3(.80));out_color=vec4(c,1.);
}'''

GLYPH_VERT='''#version 330
in vec3 in_pos; in vec2 in_uv; in float in_index;
uniform mat4 u_vp,u_model;
out vec2 v_uv; flat out int v_index;
void main(){v_uv=in_uv;v_index=int(in_index+.5);gl_Position=u_vp*u_model*vec4(in_pos,1.);}
'''
GLYPH_FRAG='''#version 330
in vec2 v_uv; flat in int v_index; out vec4 out_color;
uniform sampler2D u_atlas; uniform int u_stage[39];
void main(){float a=texture(u_atlas,v_uv).r;if(a<.10)discard;
int s=u_stage[v_index];vec3 c=s==2?vec3(1.,.63,.19):s==1?vec3(.43,.86,.95):v_index==0?vec3(.41,.78,.52):vec3(.68,.77,.78);
out_color=vec4(c*(.70+.30*a),a);}
'''

PORTAL_VERT='''#version 330
in vec3 in_pos; uniform mat4 u_vp,u_model;uniform float u_burst,u_time;
out vec2 v_uv;out vec3 v_world;
void main(){vec3 p=in_pos; float r=length(p.xy)/1.89;
p.z+=u_burst*max(0.,1.-r*r)*3.1+(.025*sin(r*22.-u_time*2.5))*max(0.,1.-r);
v_uv=p.xy/1.89;vec4 w=u_model*vec4(p,1.);v_world=w.xyz;gl_Position=u_vp*w;}
'''
PORTAL_FRAG='''#version 330
in vec2 v_uv;in vec3 v_world;out vec4 out_color;uniform float u_time,u_burst;uniform vec3 u_eye;
float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);}
float fbm(vec2 p){float v=0.,a=.5;for(int i=0;i<5;i++){v+=a*noise(p);p=mat2(1.6,-1.2,1.2,1.6)*p;a*=.5;}return v;}
void main(){vec2 p=v_uv;float r=length(p);if(r>1.003)discard;
float t=u_time*.48;
vec2 q=vec2(fbm(p*3.5+vec2(t,-t*.65)),fbm(p*4.1-vec2(t*.3,t*.7)));
vec2 z=p*5.2+q*2.7;
float a=sin(5.2*z.x+3.1*z.y+t*2.)+.70*sin(4.5*z.x-5.7*z.y-t*2.2)+.48*cos(8.*z.y-3.*z.x+t);
float b=sin(4.1*z.x+7.3*z.y-t*1.6)+.63*cos(7.7*z.x-2.7*z.y+t);
float c=pow(1.-clamp(abs(a)*.64,0.,1.),5.)*.65+pow(1.-clamp(abs(b)*.8,0.,1.),6.)*.29;
float small=fbm(z*3.3+t*.4);float edge=pow(clamp(r,0.,1.),18.);
vec3 color=mix(vec3(.012,.065,.13),vec3(.055,.36,.57),q.x*.65+small*.35);
color+=c*vec3(.18,.58,.77);color+=edge*vec3(.12,.53,.66);color=mix(color,vec3(.75,.91,1.),u_burst*.65);
color*=1.1+.08*sin(t*4.);out_color=vec4(color,1.);}
'''


def chamber_mesh():
    m=Mesh()
    m.box(0,-.15,1,18,.3,22,0)
    m.box(0,4.0,-3.6,18,8,.35,1)
    m.box(-8.5,4,0,.4,8,14,0);m.box(8.5,4,0,.4,8,14,0)
    m.box(0,8,-.4,18,.3,16,0)
    for x in (-7.6,-5.7,-3.8,3.8,5.7,7.6):
        m.box(x,3.8,-3.18,.38,7.6,.44,2)
        m.box(x,3.7,-2.91,.56,.27,.12,3)
        m.box(x,6.65,-2.88,.18,.90,.09,9)
    for y in (1.05,3.2,5.45,7.05): m.box(0,y,-3.05,16,.14,.33,2)
    for z in (-2.4,.8,4,7):
        m.box(0,7.6,z,17,.42,.45,2)
        for x in (-5.8,5.8): m.box(x,7.31,z,.45,.12,2.1,9)
    # A short industrial stair/ramp leads to the portal pedestal.
    m.box(0,.14,.12,6.0,.28,2.0,2)
    m.box(0,.31,.20,4.95,.36,1.12,3)
    for i in range(7):
        z=.9+i*.43;h=.32*(1-i/7)
        m.box(0,h/2,z,4.65,h,.44,2)
        m.box(0,h+.016,z+.19,4.5,.026,.072,3)
    for x in (-2.58,2.58):
        m.box(x,.12,2.0,.09,.04,3.1,10)
        for z in (1.2,2.4,3.6):
            m.box(x,.58,z,.09,1.12,.09,2)
        m.box(x,1.12,2.4,.11,.11,3.0,3)
    # Tall equipment banks behind gate, cable channels and small indicator panels.
    for x in (-5.3,5.3):
        m.box(x,1.65,-2.25,1.40,3.30,.92,2)
        m.box(x,2.28,-1.75,1.1,.65,.085,6)
        for i in range(8):
            m.box(x,1.2+i*.11,-1.72,.88,.04,.045,4)
        for i in range(4):m.box(x-.39+i*.26,2.52,-1.68,.09,.055,.05,9)
    return m


def housing_mesh():
    m=Mesh()
    # Thick machined cylinder with distinct rear edge, beveled face, inner tunnel.
    profile=[(OUTER-.09,-.46),(OUTER,-.32),(OUTER,.18),(OUTER-.055,.31),
             (2.43,.34),(2.39,.27),(2.34,.24),(2.31,.10),
             (INNER-.025,.08),(INNER,-.02),(INNER,-.40),(INNER+.07,-.46),(OUTER-.09,-.46)]
    m.ring(profile,[4,4,3,5,4,3,6,6,4,3,4,4],flip=True)
    for i in range(39):
        a=TAU*i/39+.009;b=TAU*(i+1)/39-.009
        m.ring([(2.45,.335),(2.48,.382),(2.625,.382),(2.665,.32)],
               [4,3,5],5,a,b)
        mid=(a+b)/2
        m.ring([(2.55,.384),(2.56,.405),(2.59,.405),(2.60,.384)],[4,12,4],3,mid-.014,mid+.014)
    return m


def rotating_mesh():
    m=Mesh()
    m.ring([(1.95,.12),(1.99,.29),(2.32,.29),(2.39,.22)],[3,5,3],180)
    for i in range(39):
        a=TAU*i/39-.071;b=TAU*i/39+.071
        m.ring([(2.01,.29),(2.035,.328),(2.28,.328),(2.305,.29)],[4,4,3],6,a,b)
    return m


def chevron_mesh():
    m=Mesh()
    # Canon-inspired, original mechanical housings with thick inset V channels.
    p=[(-.36,2.72),(.36,2.72),(.35,2.48),(0,2.18),(-.35,2.48)]
    m.prism(p,.03,.43,4,3)
    p2=[(-.285,2.66),(.285,2.66),(.27,2.49),(0,2.26),(-.27,2.49)]
    m.prism(p2,.43,.475,5,3)
    m.prism([(-.22,2.62),(-.14,2.62),(0,2.43),(0,2.31)],.475,.501,8,7)
    m.prism([(0,2.43),(.14,2.62),(.22,2.62),(0,2.31)],.475,.501,8,7)
    for x in (-.22,.22):m.box(x,2.69,.485,.08,.07,.07,12)
    return m


def iris_mesh(progress):
    m=Mesh()
    inner=max(0.,INNER*(1-progress)*.95)
    # Dark backing guarantees that the fully sealed iris has no wormhole leaks.
    m.ring([(inner,.155),(INNER,.155)],[6],160)
    count=18
    for i in range(count):
        a=TAU*i/count
        for j in range(12):
            r=inner+(INNER-inner)*j/12
            R=inner+(INNER-inner)*(j+1)/12
            turn=lambda radius: .76*(1-radius/INNER)
            angle0=a+turn(r);angle1=a+turn(R)
            span=TAU/count-.021
            # Curved overlapping shutter segments with machined edge strips.
            for k in range(4):
                x=k*span/4;y=(k+1)*span/4
                m.quad(polar(r,angle0+x,.217),polar(R,angle1+x,.217),
                       polar(R,angle1+y,.217),polar(r,angle0+y,.217),
                       12 if i%2 else 4,(0,0,1))
            m.quad(polar(r,angle0,.22),polar(R,angle1,.22),
                   polar(R,angle1+.022,.22),polar(r,angle0+.022,.22),3,(0,0,1))
    return m


class GateRoom3D:
    def __init__(self, app):
        self.ctx=moderngl.create_standalone_context(require=330)
        self.renderer=self.ctx.info.get('GL_RENDERER','OpenGL')
        self.post=self.ctx.program(vertex_shader="#version 330\nin vec2 in_pos;out vec2 uv;void main(){uv=in_pos*.5+.5;gl_Position=vec4(in_pos,0,1);}",fragment_shader="#version 330\nin vec2 uv;out vec4 out_color;uniform sampler2D scene;void main(){vec3 c=texture(scene,uv).rgb;vec2 px=1./vec2(textureSize(scene,0));vec3 bloom=vec3(0);for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec3 b=texture(scene,uv+vec2(x,y)*px*6.).rgb;float s=smoothstep(.55,.95,max(b.r,max(b.g,b.b)));bloom+=b*s;}float v=1.-.19*pow(length((uv-.5)*vec2(1.1,.95)),1.6);out_color=vec4((c+bloom*.041)*v,1.);}")
        buf=self.ctx.buffer(np.asarray([-1,-1,1,-1,-1,1,-1,1,1,-1,1,1],dtype='f4').tobytes())
        self.post_buf=buf;self.post_vao=self.ctx.vertex_array(self.post,[(buf,'2f','in_pos')])
        self.p=self.ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
        self.g=self.ctx.program(vertex_shader=GLYPH_VERT,fragment_shader=GLYPH_FRAG)
        self.w=self.ctx.program(vertex_shader=PORTAL_VERT,fragment_shader=PORTAL_FRAG)
        self.meshes=[m.upload(self.ctx,self.p) for m in (chamber_mesh(),housing_mesh(),rotating_mesh(),chevron_mesh())]
        self.shadow_prog=self.ctx.program(vertex_shader="#version 330\nin vec3 in_pos;uniform mat4 u_mvp;void main(){gl_Position=u_mvp*vec4(in_pos,1.);}",fragment_shader="#version 330\nvoid main(){}")
        self.shadow_vaos=[self.ctx.vertex_array(self.shadow_prog,[(b,'3f 16x','in_pos')]) for b,_ in self.meshes]
        self.shadow_tex=self.ctx.depth_texture((1536,1536))
        self.shadow_tex.compare_func=''
        self.shadow_tex.filter=(moderngl.NEAREST,moderngl.NEAREST)
        self.shadow_fb=self.ctx.framebuffer(depth_attachment=self.shadow_tex)
        self.light_vp=np.array([[1/7.8,0,0,0],[0,1/6.5,0,0],[0,0,-2/22,-(22+.2)/(22-.2)],[0,0,0,1]],dtype='f4')@look_at((-4,7,6),(0,2.3,0))

        self.atlas,self.glyphbuf,self.glyphvao=self.make_glyphs(app)
        self.waterbuf,self.watervao=self.make_portal()
        self.fb=None; self.color=None; self.depth=None;self.size=(0,0)
        self.iris=None;self.iris_value=-1
        self.shadow_key=None
        self.post_fb=None;self.post_color=None
        self.camera=0
        self.ctx.enable(moderngl.DEPTH_TEST)
        self.ctx.disable(moderngl.CULL_FACE)
    def make_glyphs(self,app):
        path=app._find_glyph_font_path()
        f=pygame.font.Font(str(path),48) if path else pygame.font.SysFont('consolas',42,bold=True)
        atlas=pygame.Surface((64*8,64*5),pygame.SRCALPHA)
        data=[]
        for i in range(39):
            ix=i%8;iy=i//8;img=f.render(app.glyph_chars[i],True,(255,255,255))
            if img.get_width()>55 or img.get_height()>55:
                ratio=min(55/img.get_width(),55/img.get_height())
                img=pygame.transform.smoothscale(img,(max(1,int(img.get_width()*ratio)),max(1,int(img.get_height()*ratio))))
            atlas.blit(img,img.get_rect(center=(ix*64+32,iy*64+32)))
            a=-i*TAU/39;r=2.155;cx=math.cos(a)*r;cy=math.sin(a)*r
            # Upright glyphs follow the curved glyph carrier, facing the viewer.
            tangent=(-math.sin(a),math.cos(a)); radial=(math.cos(a),math.sin(a))
            u0=ix/8;u1=(ix+1)/8;v0=iy/5;v1=(iy+1)/5
            pts=[(cx-.147,cy-.147,.34,u0,v1,i),(cx+.147,cy-.147,.34,u1,v1,i),(cx+.147,cy+.147,.34,u1,v0,i),(cx-.147,cy+.147,.34,u0,v0,i)]
            for j in (0,1,2,0,2,3):data.extend(pts[j])
        alpha=pygame.image.tobytes(atlas,'RGBA')
        pixels=np.frombuffer(alpha,dtype=np.uint8).reshape((320,512,4))[:,:,3].copy()
        tex=self.ctx.texture((512,320),1,pixels.tobytes());tex.filter=(moderngl.LINEAR,moderngl.LINEAR)
        b=self.ctx.buffer(np.asarray(data,dtype='f4').tobytes())
        return tex,b,self.ctx.vertex_array(self.g,[(b,'3f 2f 1f','in_pos','in_uv','in_index')])
    def make_portal(self):
        points=[]
        # Dense disc supports a genuine curved, opening bulge rather than a flat overlay.
        for ring in range(28):
            r=INNER*ring/28;R=INNER*(ring+1)/28
            for j in range(100):
                a=j*TAU/100;b=(j+1)*TAU/100
                points.extend((*polar(r,a,.045),*polar(R,a,.045),*polar(R,b,.045),
                               *polar(r,a,.045),*polar(R,b,.045),*polar(r,b,.045)))
        buf=self.ctx.buffer(np.asarray(points,dtype='f4').tobytes())
        return buf,self.ctx.vertex_array(self.w,[(buf,'3f','in_pos')])
    def resize(self,width,height):
        if self.size==(width,height):return
        for obj in (self.fb,self.color,self.depth,self.post_fb,self.post_color):
            if obj is not None:obj.release()
        self.color=self.ctx.texture((width,height),4); self.depth=self.ctx.depth_renderbuffer((width,height))
        self.fb=self.ctx.framebuffer(self.color,self.depth);self.size=(width,height)
        self.post_color=self.ctx.texture((width,height),4);self.post_fb=self.ctx.framebuffer(self.post_color)
    @staticmethod
    def matrix(uniform,value):uniform.write(value.T.astype('f4').tobytes())
    def render(self,app,now,width,height):
        scale=min(1.2,1200/max(width,height));w=max(1,int(width*scale));h=max(1,int(height*scale))
        self.resize(w,h)
        CHEVRON_LOCK_ORDER=app.chevron_lock_order
        active=app.locked_count
        chevron_models=[]
        for i in range(9):
            lock=i in CHEVRON_LOCK_ORDER[:active]
            if app.state=='DIALING' and app.dial_phase=='CHEVRON_ACTUATE' and i==CHEVRON_LOCK_ORDER[min(active,8)]:
                dt=max(1,app.top_chevron_anim_until-app.chevron_phase_started_at)
                t=max(0.,min(1.,(now*1000-app.chevron_phase_started_at)/dt));plunge=.11*(1-abs(2*t-1));lock=True
            else:plunge=0.
            a=-math.radians(i*40)
            chevron_models.append((transform(plunge*math.sin(a),CENTER-plunge*math.cos(a),0,angle=a),lock))
        shadow_key=(int(app.ring_angle//15) if app.state=='DIALING' else int(app.ring_angle),app.locked_count)
        if shadow_key!=self.shadow_key:
            self.shadow_key=shadow_key
            self.shadow_fb.use();self.ctx.viewport=(0,0,1536,1536);self.shadow_fb.clear(depth=1.)
            for mesh,model in zip(self.shadow_vaos[:3],(transform(),transform(y=CENTER),transform(y=CENTER,angle=-math.radians(app.ring_angle)))):
                self.matrix(self.shadow_prog['u_mvp'],self.light_vp@model);mesh.render()
            for model,_ in chevron_models:
                self.matrix(self.shadow_prog['u_mvp'],self.light_vp@model);self.shadow_vaos[3].render()
        self.fb.use();self.ctx.viewport=(0,0,w,h);self.fb.clear(.013,.022,.028,1.,depth=1.)
        self.shadow_tex.use(1);self.p['u_shadow'].value=1
        self.matrix(self.p['u_light_vp'],self.light_vp)
        aspect=w/h
        # Slightly offset physical perspective shows the gate's actual thickness.
        distance=max(8.8,9.3/max(.8,aspect))
        if self.camera==1:eye=(3.0,2.6,distance+.15)
        elif self.camera==2:eye=(-3.0,3.35,distance+.15)
        else:eye=(1.75,2.75,distance)
        vp=perspective(39,aspect)@look_at(eye,(0,3.05,0))
        for program in (self.p,self.g,self.w):self.matrix(program['u_vp'],vp)
        portal=1. if app.state=='CONNECTED' else .8 if app.state=='OPENING' else 0.
        self.p['u_eye'].value=eye;self.p['u_portal'].value=portal
        if 'u_time' in self.p:self.p['u_time'].value=now
        self.p['u_lock'].value=0
        self.matrix(self.p['u_model'],transform());self.meshes[0][1].render()
        self.matrix(self.p['u_model'],transform(y=CENTER));self.meshes[1][1].render()
        self.matrix(self.p['u_model'],transform(y=CENTER,angle=-math.radians(app.ring_angle)));self.meshes[2][1].render()
        for model,lock in chevron_models:
            self.matrix(self.p['u_model'],model)
            self.p['u_lock'].value=int(lock);self.meshes[3][1].render()
        if portal:
            self.matrix(self.w['u_model'],transform(y=CENTER))
            elapsed=max(0.,(now*1000-app.opening_started_at)/max(1,app.open_finish_at-app.opening_started_at))
            burst=(math.sin(math.pi*min(1.,elapsed))**2) if app.state=='OPENING' else 0.
            self.w['u_burst'].value=burst;self.w['u_time'].value=now
            if 'u_eye' in self.w:self.w['u_eye'].value=eye
            self.watervao.render()
        # Transparent glyph atlas rendered in front of the metal carrier.
        self.ctx.enable(moderngl.BLEND);self.ctx.blend_func=moderngl.SRC_ALPHA,moderngl.ONE_MINUS_SRC_ALPHA
        self.matrix(self.g['u_model'],transform(y=CENTER,angle=-math.radians(app.ring_angle)))
        stages=[2 if app._gate_symbol_stage(i)=='locked' else 1 if app._gate_symbol_stage(i) in ('active','selected') else 0 for i in range(39)]
        self.g['u_stage'].write(struct.pack('39i',*stages));self.atlas.use(0);self.g['u_atlas'].value=0;self.glyphvao.render()
        self.ctx.disable(moderngl.BLEND)
        if app.iris_angle>.005:
            amount=round(app.iris_angle*50)/50
            if amount!=self.iris_value:
                if self.iris:
                    self.iris[1].release();self.iris[0].release()
                self.iris=iris_mesh(amount).upload(self.ctx,self.p);self.iris_value=amount
            self.p['u_lock'].value=0;self.matrix(self.p['u_model'],transform(y=CENTER))
            self.iris[1].render()
        self.post_fb.use();self.ctx.viewport=(0,0,w,h)
        self.ctx.disable(moderngl.DEPTH_TEST)
        self.color.use(0);self.post['scene'].value=0;self.post_vao.render()
        self.ctx.enable(moderngl.DEPTH_TEST)
        rgb=self.post_fb.read(components=3,alignment=1)
        image=pygame.image.frombytes(rgb,(w,h),'RGB',True)
        return pygame.transform.smoothscale(image,(width,height)) if (w,h)!=(width,height) else image
