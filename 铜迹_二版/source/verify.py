"""Independent Gerbonara read-back from distributed archives. Units mm."""
from pathlib import Path
import sys,zipfile,math,json
from gerbonara import GerberFile,ExcellonFile
from shapely import Polygon,Point,union_all,STRtree
from shapely.affinity import scale
from engine import parts,preview
def readlayer(t):
    regions=GerberFile.from_string(t).objects
    g=Polygon()
    dark=True
    batch=[]
    for r in regions:
        if r.polarity_dark!=dark:
            g=(g|union_all(batch)) if dark else (g-union_all(batch))
            dark=not dark
            batch=[]
        p=Polygon(r.outline)
        assert p.is_valid
        batch.append(p)
    return (g|union_all(batch)) if dark else (g-union_all(batch))
def gap(g):
    p=list(parts(g))
    if len(p)<2:return None
    tree=STRtree(p)
    return round(min(tree.query_nearest(p,exclusive=True,return_distance=True)[1]),5)
def verify(root,name):
    z=zipfile.ZipFile(root/(name+'_Gerber.zip'))
    t=lambda ext:z.read(name+ext).decode()
    outlines=GerberFile.from_string(t('.GKO')).objects
    assert all((a.x2,a.y2)==(b.x1,b.y1) for a,b in zip(outlines,outlines[1:]+outlines[:1]))
    board=Polygon([(r.x1,r.y1) for r in outlines])
    assert board.is_valid and board.bounds[2]<=100 and board.bounds[3]<=100
    drill=ExcellonFile.from_string(t('-PTH.DRL')).objects
    assert len(drill)==(9 if name=='night' else 12)
    holes=union_all([Point(r.x,r.y).buffer(r.aperture.diameter/2,quad_segs=64) for r in drill])
    sidewall=sum(math.pi*1.6*r.aperture.diameter for r in drill)
    result=dict(outline_mm=board.bounds,holes=len(drill),hole_wall_mm2=sidewall)
    total=sidewall
    for side in 'TB':
        c,m,s=[readlayer(t('.G'+side+k)) for k in 'LSO']
        assert min(board.boundary.distance(c),board.boundary.distance(m),board.boundary.distance(s))>.45
        assert board.covers(c|m|s) and (m-c).area<1e-5 and s.distance(m)>.15
        assert holes.buffer(.2).within(m)
        total+=m.area
        result[side]=dict(copper_area_mm2=c.area,open_mm2=m.area,exposed_excl_drill_mm2=(m-holes).area,silk_to_window_mm=m.distance(s),copper_edge_mm=board.boundary.distance(c),gap_distinct_islands_mm=[gap(i) for i in [c,m,s]],min_mask_copper_overlap_mm=m.distance(c.boundary))
        objects=[(board,'062343'),(c,'0c4263'),(m,'ffcf78'),(s,'fff9eb'),(holes,'15111a')]
        mid=(49,board.bounds[3]/2)
        preview(root.parent/(root.name+'_QA')/(name+'_read_'+side+'.png'),[(scale(g,1 if side=='T' else -1,-1,origin=mid),col) for g,col in objects],int(board.bounds[3]),11)
    result['upper_cm2']=total/100
    assert total<2000
    print(name,result)
    return result
if __name__=='__main__':
    r=Path(sys.argv[1])
    out={n:verify(r,n) for n in ['night','wave']}
    (r/'verification.json').write_text(json.dumps(out,indent=2))

# continue
