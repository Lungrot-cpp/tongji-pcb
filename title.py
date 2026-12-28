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
def sign(b):
    f=TTFont('C:/Windows/Fonts/simfang.ttf')
    gs=f.getGlyphSet()
    rect=box(2,2,7.34,27.8)
    outline=rect-box(2.24,2.24,7.10,27.56)
    b.poly('g',outline,'frame')
    b.cartouche=rect.buffer(.08)
    for j,ch in enumerate('神奈川沖浪里'):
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
        b.poly('g',translate(g,4.67,4.88+j*4.0),'type')

# continue
