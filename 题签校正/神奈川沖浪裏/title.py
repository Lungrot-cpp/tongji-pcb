"""A narrow vertical cartouche drawn as type on one mask-covered copper strip."""
from shapely import Polygon,box,union_all
from shapely.affinity import scale,translate
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
class Pen(BasePen):
    def __init__(self,g):super().__init__(g);self.shape=Polygon()
    def _moveTo(self,p):self.points=[p]
    def _lineTo(self,p):self.points.append(p)
    def _qCurveToOne(self,b,c):
        a=self.points[-1]
        for t in [.25,.5,.75,1.]:
            self.points.append(tuple((1-t)**2*x+2*(1-t)*t*y+t*t*z for x,y,z in zip(a,b,c)))
    def _closePath(self):
        if len(self.points)>2:self.shape=self.shape.symmetric_difference(Polygon(self.points).buffer(0))
    _endPath=_closePath
def ura():
    # Fine seal-sized strokes. Keep the four counters of 田 isolated.
    from shapely import LineString
    marks=[]
    def stroke(w,*pairs):
        marks.append(LineString(pairs).buffer(w/2,quad_segs=9))
    def bar(x0,x1,y,w):
        stroke(w,(x0,y+.052),(x1,y-.052))
    stroke(.208,(-.17,-1.65),(.015,-1.385))
    bar(-1.48,1.45,-1.32,.18)
    # Central grid leans very slightly to match FangSong.
    stroke(.19,(-.962,-.941),(-.897,-.169))
    stroke(.19,(-.962,-.915),(.960,-.985),(.888,-.19))
    stroke(.18,(-.914,-.537),(.902,-.603))
    stroke(.18,(-.898,-.16),(.896,-.225))
    stroke(.195,(.002,-.95),(.002,.59))
    bar(-1.16,1.11,.20,.18)
    bar(-1.52,1.49,.585,.186)
    stroke(.194,(-.24,.61),(-.54,.964),(-.94,1.243),(-1.55,1.512))
    stroke(.205,(-.544,.983),(-.541,1.692),(.166,1.373))
    stroke(.20,(.13,.603),(.53,.996),(.95,1.318),(1.54,1.559))
    stroke(.184,(1.086,.824),(.775,1.074))
    return union_all(marks).simplify(.002)
def sign(b):
    f=TTFont('C:/Windows/Fonts/simfang.ttf')
    gs=f.getGlyphSet()
    rect=box(2,2,7.34,27.8)
    outline=rect-box(2.24,2.24,7.10,27.56)
    b.poly('g',outline,'frame')
    b.cartouche=rect.buffer(.08)
    for j,ch in enumerate('神奈川沖浪裏'):
        if ch=='裏':
            b.poly('g',translate(ura(),4.67,24.88),'type')
            continue
        pen=Pen(gs)
        gs[f.getBestCmap()[ord(ch)]].draw(pen)
        g=pen.shape
        a,y,c,d=g.bounds
        s=3.40/max(c-a,d-y)
        g=scale(translate(g,-(a+c)/2,-(y+d)/2),s*1.05,-s,origin=(0,0))
        g=g.buffer(.051).buffer(-.098).buffer(.097).buffer(.068).buffer(-.068).simplify(.003)
        if j==0:
            # Separate the top dot of the radical from the main stroke.
            g=union_all([translate(p,-.15,-.057) if p.bounds[3]<-.89 else p for p in g.geoms])
        if ch=='川':
            mid=sorted(g.geoms,key=lambda q:q.centroid.x)[1]
            g=translate(g,-mid.centroid.x,0)
        b.poly('g',translate(g,4.67,4.88+j*4.0),'type')

# continue
