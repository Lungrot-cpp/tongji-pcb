"""Render a blue mask and brushed gold material study directly from Gerber contours."""
import numpy as np,cv2,zipfile
from pathlib import Path
from gerbonara import GerberFile,ExcellonFile
import sys
def render(root,name):
    z=zipfile.ZipFile(root/(name+'_Gerber.zip'))
    def data(layer):return z.read(name+layer).decode()
    frame=GerberFile.from_string(data('.GKO')).objects
    h=round(max(r.y1 for r in frame))
    scale=25
    shape=h*scale,98*scale
    def xy(pts):
        return np.round([(x*scale,(h-y)*scale) for x,y in pts]).astype(np.int32)
    def mask(layer):
        m=np.zeros(shape,np.uint8)
        for r in GerberFile.from_string(data(layer)).objects:
            cv2.fillPoly(m,[xy(r.outline)],255 if r.polarity_dark else 0,cv2.LINE_AA)
        return m.astype('f')/255
    cu,gold,silk=map(mask,['.GTL','.GTS','.GTO'])
    y,x=np.ogrid[0:shape[0],0:shape[1]]
    x=x.astype('f')/shape[1]
    y=y.astype('f')/shape[0]
    b=x+.34*y
    rng=np.random.default_rng(h)
    def glow(d,w):return np.exp(-((b-d)/w)**2)
    level=.32+.34*glow(.28,.26)+.16*glow(.92,.34)
    light=.42*glow(.23,.155)+.35*glow(1.04,.22)+.22*glow(.65,.095)
    grain=rng.normal(0,1.25,shape).astype('f')
    def gradient(f):
        return cv2.Sobel(cv2.GaussianBlur(f,(5,5),.92),-1,1,0)+cv2.Sobel(cv2.GaussianBlur(f,(5,5),.92),-1,0,1)
    bevel=gradient(gold)*10+gradient(silk)*5+gradient(cu)*2.8
    channels=[]
    for k in range(3):
        base=([1,15,32][k]+[9,35,53][k]*level)+cu*([6,22,29][k]+6*level)
        metal=[175,103,40][k]+light*[220,330,315][k]+grain*2
        white=[216,216,205][k]+level*44
        val=base*(1-gold)+metal*gold
        channels.append(np.clip(val*(1-silk)+silk*white+grain+bevel,0,255).astype('uint8'))
    img=cv2.merge(channels[::-1])
    for d in ExcellonFile.from_string(data('-PTH.DRL')).objects:
        center=tuple(xy([(d.x,d.y)])[0])
        r=round(d.aperture.diameter*scale/2)
        cv2.circle(img,center,r,(22,44,77),-1,cv2.LINE_AA)
        cv2.circle(img,center,r-1,(16,16,21),-1,cv2.LINE_AA)
    alpha=np.zeros(shape,np.uint8)
    cv2.fillPoly(alpha,[xy([(r.x1,r.y1) for r in frame])],255,cv2.LINE_AA)
    def save(p,mat):cv2.imencode('.png',mat)[1].tofile(str(p))
    picture=np.dstack([img,alpha])
    save(root/(name+'_ENIG.png'),picture)
    save(root.parent/(root.name+'_QA')/(name+'_sample.png'),cv2.resize(picture,(1078,h*11),interpolation=cv2.INTER_AREA))
if __name__=='__main__':
    for n in ['night','wave']:render(Path(sys.argv[1]),n)

# continue
