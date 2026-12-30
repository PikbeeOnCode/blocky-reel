"""Tiny software 3D renderer for box characters + Devanagari text (no browser, no GPU)."""
import math, os
from functools import lru_cache
from PIL import Image, ImageDraw
import uharfbuzz as hb, freetype

FONT = os.path.join(os.path.dirname(__file__), "..", "assets", "Mukta-Bold.ttf")
W, H, SS = 1080, 1920, 1.5

def add(a,b): return (a[0]+b[0],a[1]+b[1],a[2]+b[2])
def sub(a,b): return (a[0]-b[0],a[1]-b[1],a[2]-b[2])
def dot(a,b): return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(a):
    l=math.sqrt(dot(a,a)) or 1; return (a[0]/l,a[1]/l,a[2]/l)
def rot(p,rx=0,ry=0,rz=0):
    x,y,z=p
    if rx: y,z=y*math.cos(rx)-z*math.sin(rx), y*math.sin(rx)+z*math.cos(rx)
    if rz: x,y=x*math.cos(rz)-y*math.sin(rz), x*math.sin(rz)+y*math.cos(rz)
    if ry: x,z=x*math.cos(ry)+z*math.sin(ry), -x*math.sin(ry)+z*math.cos(ry)
    return (x,y,z)

# corner order per face: bottom-left, bottom-right, top-right, top-left seen from outside
FACES={"front":((-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)),
       "back":((1,-1,-1),(-1,-1,-1),(-1,1,-1),(1,1,-1)),
       "right":((1,-1,1),(1,-1,-1),(1,1,-1),(1,1,1)),
       "left":((-1,-1,-1),(-1,-1,1),(-1,1,1),(-1,1,-1)),
       "top":((-1,1,1),(1,1,1),(1,1,-1),(-1,1,-1)),
       "bottom":((-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1))}

class Scene:
    def __init__(self): self.faces=[]; self.boxes=[]; self.quads=[]; self.models=[]; self.use_models=()
    def box(self,center,size,color,tf=lambda p:p,decals=None,layer=1):
        hx,hy,hz=size[0]/2,size[1]/2,size[2]/2
        corners={}
        self.boxes.append((corners,color,decals or {},min(size)))
        for name,cs in FACES.items():
            v=[tf((center[0]+c[0]*hx,center[1]+c[1]*hy,center[2]+c[2]*hz)) for c in cs]
            corners[name]=v
            self.faces.append((layer,v,color,(decals or {}).get(name)))
    def quad(self,verts,color,layer=0,decals=None):
        self.faces.append((layer,verts,color,decals)); self.quads.append((layer,verts,color,decals))

class Camera:
    def __init__(self,pos,target,fov=38):
        self.pos=pos; self.f=norm(sub(target,pos))
        self.r=norm(cross(self.f,(0,1,0))); self.u=cross(self.r,self.f)
        self.k=(H*SS/2)/math.tan(math.radians(fov)/2)
    def view(self,p):
        d=sub(p,self.pos); return (dot(d,self.r),dot(d,self.u),dot(d,self.f))
    def proj(self,v): return (W*SS/2+v[0]*self.k/v[2], H*SS/2-v[1]*self.k/v[2])

def clip_near(vs,near=0.3):
    out=[]
    for i,a in enumerate(vs):
        b=vs[(i+1)%len(vs)]
        if a[2]>=near: out.append(a)
        if (a[2]>=near)!=(b[2]>=near):
            t=(near-a[2])/(b[2]-a[2]); out.append(tuple(a[j]+t*(b[j]-a[j]) for j in range(3)))
    return out

def render(scene,cam,sky,light=(1,1,1)):
    w,h=int(W*SS),int(H*SS)
    grad=Image.new("RGB",(1,2)); grad.putpixel((0,0),tuple(sky[0])); grad.putpixel((0,1),tuple(sky[1]))
    img=grad.resize((w,h),Image.BILINEAR); d=ImageDraw.Draw(img)
    sun=norm((0.4,0.8,0.6))
    def tint(c,s): return tuple(min(255,int(c[i]*s*light[i])) for i in range(3))
    todo=[]
    for layer,v,color,dec in scene.faces:
        n=norm(cross(sub(v[1],v[0]),sub(v[2],v[0])))
        cen=tuple(sum(p[i] for p in v)/len(v) for i in range(3))
        if layer>0 and dot(n,sub(cam.pos,cen))<=0: continue
        vv=[cam.view(p) for p in v]
        depth=sum(p[2] for p in vv)/len(vv)
        shade=0.66+0.38*max(0,dot(n,sun))
        todo.append((layer,-depth,v,vv,color,shade,dec))
    for layer,_,v,vv,color,shade,dec in sorted(todo,key=lambda t:(t[0],t[1])):
        c=clip_near(vv)
        if len(c)<3: continue
        d.polygon([cam.proj(p) for p in c],fill=tint(color,shade))
        if dec and all(p[2]>0.3 for p in vv):
            o=v[0]; ex=sub(v[1],v[0]); ey=sub(v[3],v[0])
            def at(x,y): return cam.proj(cam.view((o[0]+ex[0]*x+ey[0]*y,o[1]+ex[1]*x+ey[1]*y,o[2]+ex[2]*x+ey[2]*y)))
            for kind,pts,col in dec:   # pts in face space 0..1, y up
                p=[at(*q) for q in pts]
                if kind=="poly": d.polygon(p,fill=tint(col,max(shade,0.95)))
                else: d.line(p,fill=tint(col,1),width=max(2,int(cam.k*0.045/max(vv[0][2],1))),joint="curve")
    return img.resize((W,H),Image.LANCZOS)

@lru_cache(maxsize=256)
def text_img(text,size,fill=(255,255,255),stroke=(0,0,0),sw=8):
    """Shaped with HarfBuzz so Nepali matras/conjuncts are correct on every OS."""
    data=open(FONT,"rb").read()
    font=hb.Font(hb.Face(data)); font.scale=(size*64,size*64)
    buf=hb.Buffer(); buf.add_str(text); buf.guess_segment_properties(); hb.shape(font,buf)
    ft=freetype.Face(FONT); ft.set_char_size(size*64)
    total=sum(p.x_advance for p in buf.glyph_positions)/64
    mask=Image.new("L",(int(total)+4*sw+size, int(size*1.9)+4*sw),0)
    x=2*sw+size/2; base=int(size*1.3)+2*sw
    for info,pos in zip(buf.glyph_infos,buf.glyph_positions):
        ft.load_glyph(info.codepoint,freetype.FT_LOAD_RENDER)
        g=ft.glyph; b=g.bitmap
        if b.width and b.rows:
            gm=Image.frombytes("L",(b.width,b.rows),bytes(b.buffer))
            at=(int(x+pos.x_offset/64+g.bitmap_left), int(base-pos.y_offset/64-g.bitmap_top))
            mask.paste(255,at+(at[0]+b.width,at[1]+b.rows),gm)
        x+=pos.x_advance/64
    from PIL import ImageFilter
    out=Image.new("RGBA",mask.size,(0,0,0,0))
    if sw:
        edge=mask
        for _ in range(sw//2): edge=edge.filter(ImageFilter.MaxFilter(5))
        out.paste(stroke+(255,),(0,0),edge)
    out.paste(fill+(255,),(0,0),mask)
    return out.crop(out.getbbox())
