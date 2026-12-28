"""Generate masks and native editing primitives from the same centerlines."""
from pathlib import Path
from collections import defaultdict
from shapely import from_wkb,union_all,Polygon,LineString,STRtree
from engine import draw,buf,parts,disk,preview
def prepare(name):
    global H,base,holes,primitives,board
    board=b=draw(name)
    H,base,holes=b.H,b.base,b.holes
    primitives=[]
    cut=union_all(getattr(b,'eyes',[]))
    data=defaultdict(list)
    groups=defaultdict(list)
    for item in b.items:groups[item[-1]].append(item)
    for i,group in groups.items():
        tag=group[0][2]
        metal=[]; masked=[]
        if tag=='frame':
            primitives.append((i,tag,1,'fill',b.cartouche))
            data[1].append(b.cartouche)
        for q,c,sub,kind,arg,_ in group:
            if c=='g':
                metal.append(q)
                if tag in ['frame','type']:continue
                if kind=='pad':
                    x,y,r,inner,dr=arg
                    cu=disk(x,y,r+.06)
                    if inner>=.43:cu-=disk(x,y,inner-.06)
                else:cu=buf(q,.06)
                layer=1
            elif c=='b':cu=q;layer=1
            else:cu=q;layer=3
            if kind=='trace':
                points,width=arg
                width+=.12 if c=='g' else 0
                cu=buf(LineString(points),width/2)
                primitives.append((i,tag,layer,'route',(points,width)))
            else:
                primitives.append((i,tag,layer,'fill',cu))
            data[layer].append(cu)
        if metal:
            mask=union_all(metal)-cut
            data[5].append(mask)
            if len(group)==1 and group[0][3]=='trace' and not cut.intersects(group[0][0]):
                primitives.append((i,tag,5,'route',group[0][4]))
            else:primitives.append((i,tag,5,'fill',mask))
    data[2]=[base.buffer(-.68)]
    data[4]=[from_wkb(Path(name+'_back.wkb').read_bytes())]
    if name=='night':
        from shapely.affinity import translate
        # Keep the reverse legend away from the revised hole field.
        legend=data[4][0]-disk(49,42,5.2)
        mark=(disk(49,42,4.37)-disk(49,42,4.09)) | (disk(49,42,3.4)-disk(48.59,42.19,1.95))
        data[4]=[translate(legend|mark,0,3.35)]
    data[6]=[disk(x,y,d/2+.26) for x,y,d in holes]
    for k in [2,4,6]:
        primitives.append((0,'back',k,'fill',union_all(data[k])))
    layers={key:union_all(data[layer]) for key,layer in [('GTL',1),('GTS',5),('GTO',3),('GBL',2),('GBS',6),('GBO',4)]}
    layers['holes']=union_all([disk(x,y,d/2) for x,y,d in holes])
    return layers

# continue
