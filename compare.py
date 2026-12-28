"""Offline vector comparison using the two production previews."""
import sys,base64
from pathlib import Path
here=Path(sys.argv[1])
previous=Path(sys.argv[2])
def uri(p):
    return 'data:image/svg+xml;base64,'+base64.b64encode(p.read_bytes()).decode()
page="""<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>铜迹 · 两版对照</title>
<style>
*{box-sizing:border-box}body{font:15px system-ui,'Microsoft YaHei',sans-serif;color:#efeae1;background:#0b1119;margin:0}
main{max-width:1320px;padding:18px 4vw;margin:auto}header,footer,nav,section{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
header,footer,section{justify-content:space-between}h1{font:500 23px 'SimSun',serif;letter-spacing:.12em;margin:6px 0}
button{background:#192431;border:1px solid #34414f;color:#efebe6;cursor:pointer;font:inherit;border-radius:6px;padding:7px 12px}
button[aria-pressed=true]{color:#181617;background:#edcb91;border-color:#edcb91}
section{margin:14px 0 10px;color:#e3bd87;font-size:14px}footer{margin-top:12px;color:#c8cdd6;font-size:13px}
#stage{width:100%;max-width:90vh;aspect-ratio:98/78;margin:auto;position:relative;overflow:hidden;cursor:ew-resize;touch-action:none}
#stage img{height:100%;width:100%;position:absolute;pointer-events:none;left:0;top:0}
#before{clip-path:inset(0 65% 0 0)}#split{position:absolute;top:0;bottom:0;left:35%;width:2px;background:#f3d29e;box-shadow:0 0 4px #111}
#split:before{content:'↔';position:absolute;top:50%;background:#f3d29e;color:#1b2026;border-radius:50%;width:31px;line-height:31px;text-align:center;transform:translate(-48%,-50%)}
input{accent-color:#edcb91;flex:1;min-width:100px}#shell{margin:auto;max-width:90vh}small{color:#9fa8b3}
</style>
<main><header><h1>铜迹 · 两版对照</h1><nav><button id="n">星月夜</button><button id="w">神奈川冲浪里</button></nav></header>
<div id="shell"><section><span>第一版</span><input id="slide" min="0" max="100" value="35" type="range" aria-label="左右拖动比较两版"><span>第二版</span></section>
<div id="stage"><img id="after" alt="第二版"><img id="before" alt="第一版"><div id="split"></div></div>
<footer><span>拖动分界线对照同一位置。双击画面切换局部放大。</span>
<nav><button id="old">第一版</button><button id="half">对照</button><button id="new">第二版</button></nav></footer>
<small>采用同一套平色图层预览，便于比对线路。实物反光请参考沉金效果图。</small></div></main>
<script>const sets=DATA;
const el=id=>document.getElementById(id),s=el('stage'),slider=el('slide'),topimg=el('before'),bottom=el('after');
function move(v){slider.value=v;topimg.style.clipPath='inset(0 '+(100-v)+'% 0 0)';el('split').style.left=v+'%';el('split').hidden=(v==0||v==100)}
function select(i){zoom(0,0,false);el('n').setAttribute('aria-pressed',i===0);el('w').setAttribute('aria-pressed',i===1);
topimg.src=sets[i][0];bottom.src=sets[i][1];s.style.aspectRatio=i?'98/68':'98/78';el('shell').style.maxWidth=s.style.maxWidth=i?'100vh':'90vh';move(35)}
let enlarged=false;function zoom(x,y,flag){enlarged=flag;for(const a of [topimg,bottom]){a.style.width=a.style.height=flag?'250%':'100%';a.style.left=flag?-150*x+'%':'0';a.style.top=flag?-150*y+'%':'0'}move(slider.value)}
const clip=()=>{let v=+slider.value;let pct=(s.getBoundingClientRect().left+s.clientWidth*v/100-topimg.getBoundingClientRect().left)*100/topimg.getBoundingClientRect().width;topimg.style.clipPath='inset(0 '+(100-pct)+'% 0 0)'};
slider.oninput=()=>{move(slider.value);clip()};function drag(e){move(Math.max(0,Math.min(100,100*(e.clientX-s.getBoundingClientRect().left)/s.clientWidth)));clip()}
s.onpointerdown=e=>{s.setPointerCapture(e.pointerId);drag(e)};s.onpointermove=e=>{if(s.hasPointerCapture(e.pointerId))drag(e)};
s.ondblclick=e=>{let r=s.getBoundingClientRect();zoom((e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height,!enlarged);clip()};
el('n').onclick=()=>select(0);el('w').onclick=()=>select(1);for(const [id,v] of [['old',100],['new',0],['half',50]])el(id).onclick=()=>{move(v);clip()};select(0)
</script></html>"""
import json
images=[[uri(f/(n+'_F.svg')) for f in (previous,here)] for n in ('night','wave')]
(here/'两版对照.html').write_text(page.replace('DATA',json.dumps(images)),encoding='utf8')

# continue
