"""Planar octilinear routing. Coordinates are millimetres seen from front, origin upper left."""
import math,sys,os
from pathlib import Path
import numpy as np,cv2
from shapely import Point,LineString,Polygon,box,STRtree,union_all, get_parts
from shapely.ops import substring
from collections import Counter
from math import hypot, copysign, sqrt
def disk(x,y,r):
    return Point(x,y).buffer(r,quad_segs=max(12,round(10*sqrt(r))))
def buf(g,r):
    return g.buffer(r,quad_segs=9)
def parts(g):
    if g.geom_type=='Polygon':
        if g.area>1.e-7:yield g
    elif hasattr(g,'geoms'):
        for p in g.geoms:yield from parts(p)
def coords(p):
    return [tuple(map(float,pair.split(','))) for pair in p.split()] if isinstance(p,str) else list(p)
def octi(p,diag=True):
    p=coords(p)
    out=[p[0]]
    for (x,y),(u,v) in zip(p,p[1:]):
        dx,dy=u-x,v-y
        a=min(abs(dx),abs(dy))
        if a>1.e-6 and abs(abs(dx)-abs(dy))>1.e-6:
            h,k=copysign(a,dx),copysign(a,dy)
            out.append((x+h,y+k) if diag else (u-h,v-k))
        if max(abs(dx),abs(dy))>1.e-6:out.append((u,v))
    return out
def lines(g):
    if g.geom_type=='LineString' and not g.is_empty:yield g
    elif hasattr(g,'geoms'):
        for child in g.geoms:yield from lines(child)
def preview(dest,objects,h,px=15):
    img=np.zeros((int(px*h),px*98,3),np.uint8)
    for g,hexcol in objects:
        color=tuple(bytes.fromhex(hexcol)[::-1])
        for p in sorted(parts(g),key=lambda q:-Polygon(q.exterior).area):
            rings=[np.rint(np.asarray(r.coords)*px*32).astype(np.int32) for r in [p.exterior,*p.interiors]]
            cv2.fillPoly(img,rings,color,lineType=cv2.LINE_AA,shift=5)
    cv2.imencode('.png',img)[1].tofile(str(dest))
class Board:
    def __init__(self,h):
        self.H=h
        self.base=box(2,2,96,h-2).buffer(2,quad_segs=12)
        self.safe=buf(self.base,-.76)
        self.holes=[]
        self.items=[]
        self.fail=Counter()
        self.I=0
        self.tree=None
        self.serial=0
        self.audit=[]
    def nearby(self,g):
        if len(self.items)>self.I+36:
            self.tree=STRtree([item[0] for item in self.items])
            self.I=len(self.items)
        if self.I:
            for i in self.tree.query(g,predicate='dwithin',distance=1.35):yield self.items[i]
        yield from self.items[self.I:]
    def add(self,g,c,group,kind,data,serial):
        self.items.append((g,c,group,kind,data,serial))
    def sep(self,a,b):
        return .30 if a==b=='g' else .255 if 'g' in (a,b) and 'b' in (a,b) else .215 if 'g' in (a,b) else .192
    def fits(self,g,c,ignore=None):
        if not self.safe.covers(g):return False
        return not any(g.distance(q)<self.sep(c,k)-.000001 for q,k,*_,serial in self.nearby(g) if serial!=ignore)
    def pad(self,x,y,r,inner=0,c='g',drill=0,group='node',serial=None):
        if serial is None:self.serial+=1;serial=self.serial
        if drill:inner=0
        g=disk(x,y,r)
        if inner:g=g-disk(x,y,inner)
        if not self.fits(g,c,serial):
            self.fail[group+'-pad']+=1
            if drill:print('blocked hole',x,y,group)
            return False
        if drill:
            assert c=='g' and r>=drill*.5+.22,(x,y,r,drill)
            self.holes.append((x,y,drill))
        self.add(g,c,group,'pad',(x,y,r,inner,drill),serial)
        return True
    def poly(self,c,p,group='shape'):
        g=Polygon(coords(p)) if not hasattr(p,'geom_type') else p
        assert g.is_valid,(group,p)
        if self.fits(g,c):
            self.serial+=1
            self.add(g,c,group,'shape',None,self.serial)
            return True
        self.fail[group+'-poly']+=1
        return False
    def trace(self,c,p,w,start=None,end=None,group='line',diag=True,minlen=None):
        self.serial+=1
        sn=self.serial
        z=octi(p,diag)
        if len(z)<2:return False
        path=LineString(z).simplify(.0000001)
        if not path.is_simple:
            print('check self',group,sn,p)
            return False
        if not minlen:minlen=max(w*2.05,1.7 if c=='b' else .94)
        safe=buf(self.safe,-w/2)
        work=path.intersection(safe)
        cutters=[buf(q,w/2+self.sep(c,k)+.009) for q,k,*_ in self.nearby(path) if q.distance(path)<w/2+self.sep(c,k)]
        if cutters:work=work-union_all(cutters)
        total=0
        for ln in lines(work):
            # Retract a cut line end to keep free ends apart, even for a tangency.
            pull=w*.62+.20
            lo=pull if math.dist(ln.coords[0],z[0])>.002 else 0
            hi=ln.length-(pull if math.dist(ln.coords[-1],z[-1])>.002 else 0)
            if hi-lo<minlen:continue
            if lo or hi<ln.length:ln=substring(ln,lo,hi)
            a,b=list(ln.coords)[0],list(ln.coords)[-1]
            trim=[0,0]
            nodes=[]
            for i,(pt,spec,orig) in enumerate([(a,start,z[0]),(b,end,z[-1])]):
                if not spec or math.dist(pt,orig)>.005:continue
                col=c
                if isinstance(spec,(float,int)):r,inner=spec,0
                elif len(spec)==2:r,inner=spec
                else:col,r,inner=spec
                if not self.fits(disk(*pt,r),col):continue
                trim[i]=r+w/2+.225 if col!=c else inner+w/2+.015 if inner else 0
                if ln.length<sum(trim)+max(.35,w):trim[i]=0;continue
                if nodes and math.dist(a,b)<r+nodes[0][1]+.31:trim[i]=0;continue
                nodes.append((pt,r,inner,col))
            if sum(trim):ln=substring(ln,trim[0],ln.length-trim[1])
            if ln.length<=.2:continue
            pts=list(ln.coords)
            if len(pts)>2 and math.dist(pts[0],pts[1])<.17 and lo:pts.pop(0)
            if len(pts)>2 and math.dist(pts[-1],pts[-2])<.17 and hi<work.length:pts.pop()
            ln=LineString(pts)
            g=buf(ln,w/2)
            if any(col!=c and g.distance(disk(*pt,r))<.20 for pt,r,inner,col in nodes):continue
            self.add(g,c,group,'trace',(list(ln.coords),w),sn)
            for pt,r,inner,col in nodes:self.pad(*pt,r,inner,col,group=group,serial=sn)
            total+=ln.length
        if total<.01:self.fail[group+'-trace']+=1
        self.audit.append((sn,group,round(path.length,2),round(total,2),z))
        return total>0
    def show(self,dest,px=15):
        objs=[(self.base,'082744')]
        for k,col in [('b','104464'),('g','F6C77D'),('s','FFFAE8')]:
            objs.extend((q,col) for q,c,*_ in self.items if c==k)
        objs.extend((disk(x,y,d/2),'120E12') for x,y,d in self.holes)
        preview(dest,objs,self.H,px)
        print('features',Counter(x[3] for x in self.items),'vias',len(self.holes),'rejected',self.fail)
def draw(name):
    from importlib.util import spec_from_file_location,module_from_spec
    spec=spec_from_file_location('picture',Path(__file__).with_name(name+'.py'))
    m=module_from_spec(spec);spec.loader.exec_module(m)
    b=Board(78 if name=='night' else 68)
    if name=='wave' and Path(__file__).with_name('title.py').exists():
        from title import sign
        sign(b)
    getattr(m,name)(b)
    return b
if __name__=='__main__':
    name=sys.argv[1]
    b=draw(name)
    b.show('check_'+name+'.png',int(sys.argv[2]) if len(sys.argv)>2 else 15)
    Path('audit_'+name+'.txt').write_text('\n'.join(map(str,b.audit)),encoding='utf8')

# continue
