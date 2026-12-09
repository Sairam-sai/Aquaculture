"""Step 3: label the shrimps in your browser.

Run:  python scripts/label_tool.py      then open http://localhost:8765
Saves every change to data/labels/<image>.json right away.
"""
import json
import re
import webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "data" / "images"
LABELS = ROOT / "data" / "labels"
PORT = 8765
SAFE = re.compile(r"^[\w\-. ]+$")

PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Shrimp disease labeler</title>
<style>
 body{margin:0;font:14px system-ui,sans-serif;display:flex;height:100vh;background:#1e2227;color:#e6e6e6}
 #side{width:230px;overflow:auto;border-right:1px solid #333;padding:8px;box-sizing:border-box}
 #side div{padding:3px 6px;cursor:pointer;border-radius:4px;white-space:nowrap;font-size:12px}
 #side div:hover{background:#2c323a}
 #side div.cur{background:#3a4552}
 #side div.done::before{content:"\2714  ";color:#5c5}
 #side div.todo::before{content:"\25CB  ";color:#888}
 #main{flex:1;display:flex;flex-direction:column;min-width:0}
 #bar{padding:8px 12px;border-bottom:1px solid #333;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
 #bar button{background:#2c323a;color:#eee;border:1px solid #444;border-radius:5px;padding:5px 10px;cursor:pointer}
 #bar button.cls{border-width:2px}
 #bar button:hover{background:#3a4552}
 #wrap{flex:1;position:relative;overflow:hidden}
 canvas{position:absolute;left:0;top:0;cursor:crosshair}
 #help{font-size:12px;color:#aaa;padding:6px 12px;border-top:1px solid #333}
 #status{margin-left:auto;font-weight:600}
 .warn{color:#f6a}
</style></head><body>
<div id="side"></div>
<div id="main">
 <div id="bar">
  <button id="prev">&larr; Prev (A)</button><button id="next">Next (D) &rarr;</button>
  <span id="name"></span>
  <button class="cls" data-c="0" style="border-color:#3c3">1 Healthy</button>
  <button class="cls" data-c="1" style="border-color:#ddd">2 White spot</button>
  <button class="cls" data-c="2" style="border-color:#e33">3 Red head</button>
  <button class="cls" data-c="3" style="border-color:#a4f">4 Black head</button>
  <button id="del">Delete box (Del)</button>
  <button id="done">Mark done (Enter)</button>
  <span id="status"></span>
 </div>
 <div id="wrap"><canvas id="cv"></canvas></div>
 <div id="help">Click a box to select it, then press <b>1</b>-<b>4</b> to set its disease. Drag on empty space to draw a new box
 (it takes the last disease you used). Drag a box to move it, drag its corner to resize. <b>Del</b> removes the selected box.
 When every shrimp in the photo has a coloured box, press <b>Enter</b> (marks done and goes to the next photo).
 Grey box = disease not set yet. Every change is saved automatically.</div>
</div>
<script>
const NAMES=["healthy","white_spot","red_head","black_head"];
const COLORS=["#33cc33","#f0f0f0","#ee3333","#aa44ff"];
const cv=document.getElementById('cv'),ctx=cv.getContext('2d'),wrap=document.getElementById('wrap');
let list=[],idx=0,lab=null,img=new Image(),scale=1,sel=-1,lastCls=0,drag=null;

async function loadList(){list=await (await fetch('/api/list')).json();renderSide();}
function renderSide(){
  const s=document.getElementById('side');s.innerHTML='';
  const nd=list.filter(x=>x.done).length;
  const h=document.createElement('p');h.style.cssText='margin:4px 6px 8px;font-weight:600';
  h.textContent=nd+' / '+list.length+' photos done';s.appendChild(h);
  list.forEach((it,i)=>{const d=document.createElement('div');
    d.textContent=it.name+'  ('+it.n+')';d.className=(it.done?'done':'todo')+(i===idx?' cur':'');
    d.onclick=()=>open(i);s.appendChild(d);});
  const c=s.querySelector('.cur');if(c)c.scrollIntoView({block:'nearest'});
}
async function open(i){
  if(i<0||i>=list.length)return; idx=i; sel=-1;
  const stem=list[i].name.replace(/\.[^.]+$/,'');
  lab=await (await fetch('/api/label/'+encodeURIComponent(stem))).json();
  img=new Image(); img.onload=()=>{fit();draw();}; img.src='/images/'+encodeURIComponent(list[i].name);
  document.getElementById('name').textContent=list[i].name; renderSide(); status();
}
function fit(){scale=Math.min(wrap.clientWidth/img.width,wrap.clientHeight/img.height);
  cv.width=img.width*scale;cv.height=img.height*scale;}
window.onresize=()=>{if(img.width){fit();draw();}};
function draw(){
  ctx.drawImage(img,0,0,cv.width,cv.height);
  lab.boxes.forEach((b,i)=>{
    const col=b.cls===null?'#888':COLORS[b.cls];
    const x=b.x1*scale,y=b.y1*scale,w=(b.x2-b.x1)*scale,h=(b.y2-b.y1)*scale;
    ctx.lineWidth=i===sel?4:2;ctx.strokeStyle=col;ctx.setLineDash(b.cls===null?[6,4]:[]);ctx.strokeRect(x,y,w,h);ctx.setLineDash([]);
    const t=(i+1)+' '+(b.cls===null?'?':NAMES[b.cls]);ctx.font='bold 13px system-ui';
    const tw=ctx.measureText(t).width+8;ctx.fillStyle=col;ctx.fillRect(x,y-18,tw,18);
    ctx.fillStyle=(b.cls===1||b.cls===null)?'#000':'#fff';ctx.fillText(t,x+4,y-5);
    if(i===sel){ctx.fillStyle=col;[[x,y],[x+w,y],[x,y+h],[x+w,y+h]].forEach(([a,c])=>ctx.fillRect(a-5,c-5,10,10));}
  });
  if(drag&&drag.mode==='new'){ctx.strokeStyle=COLORS[lastCls];ctx.lineWidth=2;
    ctx.strokeRect(drag.x0*scale,drag.y0*scale,(drag.x-drag.x0)*scale,(drag.y-drag.y0)*scale);}
}
function status(){
  const unset=lab.boxes.filter(b=>b.cls===null).length,el=document.getElementById('status');
  el.className=unset?'warn':'';
  el.textContent=(lab.done?'DONE  ·  ':'')+lab.boxes.length+' shrimp'+(unset?'  ·  '+unset+' without disease':'');
}
let saveT=null;
function save(){clearTimeout(saveT);saveT=setTimeout(async()=>{
  const stem=list[idx].name.replace(/\.[^.]+$/,'');
  await fetch('/api/label/'+encodeURIComponent(stem),{method:'POST',body:JSON.stringify(lab)});
  list[idx].done=lab.done;list[idx].n=lab.boxes.length;renderSide();},150);}
function changed(){draw();status();save();}
function pos(e){const r=cv.getBoundingClientRect();return{x:(e.clientX-r.left)/scale,y:(e.clientY-r.top)/scale};}
function hit(p){const tol=8/scale;
  if(sel>=0){const b=lab.boxes[sel];
    for(const [cx,cy,k] of [[b.x1,b.y1,'tl'],[b.x2,b.y1,'tr'],[b.x1,b.y2,'bl'],[b.x2,b.y2,'br']])
      if(Math.abs(p.x-cx)<tol&&Math.abs(p.y-cy)<tol)return{i:sel,corner:k};}
  for(let i=lab.boxes.length-1;i>=0;i--){const b=lab.boxes[i];
    if(p.x>=b.x1&&p.x<=b.x2&&p.y>=b.y1&&p.y<=b.y2)return{i};}
  return null;}
cv.onmousedown=e=>{const p=pos(e),h=hit(p);
  if(h){sel=h.i;const b=lab.boxes[sel];drag={mode:h.corner||'move',p0:p,b0:{...b}};}
  else{sel=-1;drag={mode:'new',x0:p.x,y0:p.y,x:p.x,y:p.y};}
  draw();};
cv.onmousemove=e=>{if(!drag)return;const p=pos(e);
  if(drag.mode==='new'){drag.x=p.x;drag.y=p.y;}
  else{const b=lab.boxes[sel],o=drag.b0,dx=p.x-drag.p0.x,dy=p.y-drag.p0.y;
    if(drag.mode==='move'){b.x1=o.x1+dx;b.x2=o.x2+dx;b.y1=o.y1+dy;b.y2=o.y2+dy;}
    else{if(drag.mode[0]==='t')b.y1=o.y1+dy;else b.y2=o.y2+dy;
         if(drag.mode[1]==='l')b.x1=o.x1+dx;else b.x2=o.x2+dx;}}
  draw();};
window.onmouseup=()=>{if(!drag)return;
  if(drag.mode==='new'){const x1=Math.min(drag.x0,drag.x),x2=Math.max(drag.x0,drag.x),y1=Math.min(drag.y0,drag.y),y2=Math.max(drag.y0,drag.y);
    if((x2-x1)*scale>8&&(y2-y1)*scale>8){lab.boxes.push({x1,y1,x2,y2,cls:lastCls});sel=lab.boxes.length-1;}}
  else{const b=lab.boxes[sel];[b.x1,b.x2]=[Math.min(b.x1,b.x2),Math.max(b.x1,b.x2)];[b.y1,b.y2]=[Math.min(b.y1,b.y2),Math.max(b.y1,b.y2)];
    b.x1=Math.max(0,b.x1);b.y1=Math.max(0,b.y1);b.x2=Math.min(lab.width,b.x2);b.y2=Math.min(lab.height,b.y2);}
  drag=null;changed();};
function setCls(c){lastCls=c;if(sel>=0){lab.boxes[sel].cls=c;
  const nxt=lab.boxes.findIndex(b=>b.cls===null);if(nxt>=0)sel=nxt;changed();}}
function del(){if(sel>=0){lab.boxes.splice(sel,1);sel=-1;changed();}}
function markDone(){const unset=lab.boxes.filter(b=>b.cls===null).length;
  if(unset){alert(unset+' box(es) still have no disease set (grey). Set them with 1-4 or delete them.');return;}
  lab.done=true;changed();setTimeout(()=>{const n=list.findIndex((x,i)=>i>idx&&!x.done);open(n>=0?n:idx+1);},200);}
document.querySelectorAll('.cls').forEach(b=>b.onclick=()=>setCls(+b.dataset.c));
document.getElementById('del').onclick=del;document.getElementById('done').onclick=markDone;
document.getElementById('prev').onclick=()=>open(idx-1);document.getElementById('next').onclick=()=>open(idx+1);
window.onkeydown=e=>{if(e.key>='1'&&e.key<='4')setCls(+e.key-1);
  else if(e.key==='Delete'||e.key==='Backspace')del();
  else if(e.key==='Enter')markDone();
  else if(e.key==='a'||e.key==='ArrowLeft')open(idx-1);
  else if(e.key==='d'||e.key==='ArrowRight')open(idx+1);
  else if(e.key==='Tab'&&lab.boxes.length){e.preventDefault();sel=(sel+1)%lab.boxes.length;draw();}};
loadList().then(()=>{const n=list.findIndex(x=>!x.done);open(n>=0?n:0);});
</script></body></html>"""


def label_path(stem):
    return LABELS / (stem + ".json")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = unquote(self.path.split("?")[0])
        if path == "/":
            return self.send(200, PAGE, "text/html; charset=utf-8")
        if path == "/api/list":
            out = []
            for img in sorted(IMAGES.glob("*.jpg")):
                lp = label_path(img.stem)
                d = json.loads(lp.read_text()) if lp.exists() else {"done": False, "boxes": []}
                out.append({"name": img.name, "done": d["done"], "n": len(d["boxes"])})
            return self.send(200, json.dumps(out))
        if path.startswith("/api/label/"):
            stem = path[len("/api/label/"):]
            if not SAFE.match(stem):
                return self.send(400, "{}")
            lp = label_path(stem)
            if lp.exists():
                return self.send(200, lp.read_text())
            from PIL import Image
            w, h = Image.open(IMAGES / (stem + ".jpg")).size
            return self.send(200, json.dumps({"image": stem + ".jpg", "width": w, "height": h,
                                              "done": False, "boxes": []}))
        if path.startswith("/images/"):
            name = path[len("/images/"):]
            f = IMAGES / name
            if SAFE.match(name) and f.is_file():
                return self.send(200, f.read_bytes(), "image/jpeg")
        self.send(404, "{}")

    def do_POST(self):
        path = unquote(self.path)
        if not path.startswith("/api/label/"):
            return self.send(404, "{}")
        stem = path[len("/api/label/"):]
        if not SAFE.match(stem) or not (IMAGES / (stem + ".jpg")).exists():
            return self.send(400, "{}")
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        for b in d["boxes"]:
            for k in ("x1", "y1", "x2", "y2"):
                b[k] = round(b[k], 1)
        LABELS.mkdir(parents=True, exist_ok=True)
        label_path(stem).write_text(json.dumps(d, indent=1))
        self.send(200, '{"ok":true}')


if __name__ == "__main__":
    url = f"http://localhost:{PORT}"
    print(f"Labeling tool running at {url}  (press Ctrl+C here to stop)")
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    webbrowser.open(url)
    srv.serve_forever()
