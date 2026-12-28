"""Build distinct native projects, fabrication Gerbers, and artwork at 1:1."""
import fabrication as a
from pathlib import Path
from shapely import set_precision,orient_polygons
from shapely.geometry import Polygon
from shapely.affinity import scale
import json, sys, time, secrets, zipfile, math
def js(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def mil(x):return round(x/.0254,4)
def pts(r):return [(round(x,5),round(a.H-y,5)) for x,y in r.coords]
def route(p):
    xy=[mil(z) for x,y in p for z in (x,a.H-y)]
    return xy[:2]+['L']+xy[2:]
def path(r):
    xy=[mil(z) for xy in pts(r) for z in xy]
    return xy[:2]+['L']+xy[2:]
def polys(g):
    return sorted(a.parts(g),key=lambda p:-Polygon(p.exterior).area)
def rs(g):
    return [r for p in polys(g) for r in [p.exterior,*p.interiors]]
def gerber(g,outline=False):
    t=['G04 Copper Art - units mm*','%FSLAX46Y46*%','%MOMM*%','%ADD10C,0.100*%','%LPD*%','G01*','D10*']
    for p in polys(g):
        for j,r in enumerate([p.exterior,*p.interiors]):
            t+=['%LPC*%' if j else '%LPD*%']
            if not outline:t.append('G36*')
            for k,(x,y) in enumerate(pts(r)):
                t.append('X%dY%dD0%d*'%(round(x*1e6),round(y*1e6),1 if k else 2))
            if not outline:t.append('G37*')
    return '\n'.join(t+['M02*',''])
def drill():
    ds=sorted(set(d for x,y,d in a.holes))
    l=['M48','; #@! TF.FileFunction,Plated,1,2,PTH',';FILE_FORMAT=3:3','METRIC,TZ']
    for i,d in enumerate(ds):l.append('T%02dC%.3f'%(i+1,d))
    l+=['%','G05']
    for i,d in enumerate(ds):
        l.append('T%02d'%(i+1))
        l.extend('X%.3fY%.3f'%(x,a.H-y) for x,y,di in a.holes if di==d)
    return '\n'.join(l+['M30',''])
def svg(o,layers):
    t=[f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="98mm" height="{a.H}mm" viewBox="0 0 98 {a.H}">']
    for name,g,color in layers:
        t.append(f'<g id="{name}" inkscape:groupmode="layer" inkscape:label="{name}" fill="#{color}" fill-rule="evenodd">')
        for p in polys(g):
            d=''.join('M'+' '.join(f'{x:g},{y:g}' for x,y in r.coords)+'Z' for r in [p.exterior,*p.interiors])
            t.append('<path d="'+d+'"/>')
        t.append('</g>')
    o.write_text('\n'.join(t+['</svg>']),encoding='utf8')
def native(o,name,title,D,cache):
    uid=lambda:secrets.token_hex(8)
    b,p,client=uid(),uid(),uid()
    lines=[]
    def add(t,val,id=None):
        h={'type':t,'ticket':len(lines)+1}
        if t!='DOCHEAD':h['id']=id or uid()
        lines.append(js(h)+'||'+js(val)+'|')
    for tag,id in [('BOARD',b),('PCB',p)]:
        stamp=int(time.time()*1000)
        add('DOCHEAD',dict(docType=tag,client=client,uuid=id,updateTime=stamp,version=str(stamp)))
        if tag=='BOARD':add('META',dict(title=title,zIndex=-1),'META')
    add('CANVAS',dict(originX=0,originY=0,unit='mm',gridXSize=mil(1),gridYSize=mil(1),snapXSize=mil(.1),snapYSize=mil(.1),altSnapXSize=.01,altSnapYSize=.01,gridType='NONE',multiGridType='NONE',multiGridRatio=5,highlightValue=.5,layerBrightness='NORMAL'),'CANVAS')
    add('META',dict(board=b,parent='',title=title,source='',zIndex=None),'META')
    for tag,id,body in json.loads(Path('stack.json').read_text(encoding='utf8')):add(tag,body,id)
    groups={}
    def common(i=0):return dict(partitionId='',groupId=groups.get(i,'0'),netName='',locked=False,zIndex=len(lines)+1)
    add('POLY',dict(**common(),layerId=11,width=mil(.1),path=path(a.base.exterior),polyType='BOARD_OUTLINE'))
    center=[]
    for i,tag,layer,kind,data in a.primitives:
        if i and i not in groups:
            groups[i]=uid()
            add('GROUP',dict(groupName=f'{tag} {i:03d}'),groups[i])
        if kind=='route':
            p,w=data
            add('POLY',dict(**common(i),layerId=layer,width=mil(w),path=route(p),polyType='NORMAL'))
            center.append([i,layer,tag,w,p])
        else:
            for q in polys(data):
                paths=[path(r) for r in [q.exterior,*q.interiors]]
                add('FILL',dict(**common(i),layerId=layer,width=0,fillStyle='SOLID',path=paths,isBridgingCopper=False,networkList=[],refs=[]))
    (o/(name+'_routes.json')).write_text(js(center))
    for layer,key in [(2,'GBL'),(1,'GTL'),(5,'GTS'),(6,'GBS'),(3,'GTO'),(4,'GBO')]:
        data=[]
        for q in polys(D[key]):
            paths=[path(r) for r in [q.exterior,*q.interiors]]
            data.extend(paths)
            # The live project receives the identical silhouettes by layer.
        (cache/f'{name}{layer}.json').write_text(js(data))
        print(key,len(data),len(js(data)),max(map(len,data)))
    for x,y,d in a.holes:
        add('VIA',dict(**common(),ruleName='',centerX=mil(x),centerY=mil(a.H-y),holeDiameter=mil(d),viaDiameter=mil(d+.52),viaType='NORMAL',topSolderExpansion=None,bottomSolderExpansion=None,unusedInnerLayers=[],propagationDelay=0))
    epru='\n'.join(lines)+'\n'
    (cache/(name+'.epru')).write_text(epru,encoding='utf8',newline='\n')
    with zipfile.ZipFile(o/(name+'.epro2'),'x',zipfile.ZIP_DEFLATED) as z:
        z.writestr('project2.json',js(dict(title='铜迹 · '+title,cbb_project=False,editorVersion='4.1.140',introduction=title,description='2L FR4 1.6 mm / Blue / ENIG / White',tags='[]')))
        z.writestr(name+'.epru',epru)
def build(name,o,cache):
    title='星月夜' if name=='night' else '神奈川冲浪里'
    D={k:orient_polygons(set_precision(v,.00001)) for k,v in a.prepare(name).items()}
    (cache/(name+'.json')).write_text(js(a.holes))
    with zipfile.ZipFile(o/(name+'_Gerber.zip'),'x',zipfile.ZIP_DEFLATED) as z:
        for k,v in D.items():
            if k!='holes':z.writestr(name+'.'+k,gerber(v))
        z.writestr(name+'.GKO',gerber(a.base,True))
        z.writestr(name+'-PTH.DRL',drill())
    native(o,name,title,D,cache)
    for side in ['F','B']:
        front=side=='F'
        lay=[('Outline',a.base,'082844')]+[(key,D[key],col) for key,col in zip(['GTL','GTS','GTO','holes'] if front else ['GBL','GBS','GBO','holes'],['0D4261','F6C56E','FFF8E8','191719'])]
        if not front:lay=[(tag,scale(g,-1,1,origin=(49,0)),col) for tag,g,col in lay]
        svg(o/(name+'_'+side+'.svg'),lay)
        a.preview(o/(name+'_'+side+'.png'),[(v,c) for k,v,c in lay],a.H,32)
        a.preview(cache/(name+side+'.png'),[(v,c) for k,v,c in lay],a.H,10)
if __name__=='__main__':
    o=Path(sys.argv[1]);o.mkdir()
    cache=Path(o.name+'_QA');cache.mkdir()
    for name in ('night','wave'):build(name,o,cache)

# continue
