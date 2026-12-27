function relButton(parent,n,go,small){
 const row=el('div','relentry',null,parent);
 const b=el('button','btn btn-block',null,row);b.type='button';b.onclick=go;
 groupDot(n,b);
 const s=el('span','relLab',null,b);
 el('strong','',name(n),s);
 el('span','text-muted mini',' '+small,s);
 el('span','text-muted','›',b).setAttribute('aria-hidden','true');
}
const sect=()=>el('section','section',null,reader);
function external(p,n,label){
 const link=el(n.source?'a':'span','evidenceLink',label+(n.source?' ↗':''),p);
 if(n.source){
  link.href=n.source;link.target='_blank';link.rel='noopener noreferrer';link.referrerPolicy='no-referrer';
 }
}
function summaryFor(p,n){
 el('p','abstractText',n.summary,p);
 external(p,n,'Source · '+n.where);
}
function noteView(n){
 const tag=$('.paneltag');tag.replaceChildren();
 groupDot(n,tag);tag.append(' '+groups[n.g]+' · Importance '+n.importance+'/5');
 el('h3','readtitle',n.title,reader);
 el('div','aux',n.by+' · '+n.yr,reader);
 const body=sect();
 el('h4','noteHead','Question and findings',body);
 summaryFor(body,n);
 const notes=sect();
 el('h4','noteHead','Reading notes',notes);
 el('p','noteP',n.note,notes);
 if(n.reason)el('div','aux','Why read it? '+n.reason,notes);
 const nearby=sect();
 const edges=n.edges.slice().sort((a,b)=>a.t.localeCompare(b.t)||by.get(connect(n.id,b)).r-by.get(connect(n.id,a)).r);
 el('h4','noteHead','Connections · '+edges.length,nearby);
 if(!edges.length)el('p','aux','No verified connections yet.',nearby);
 for(const e of edges){
  const other=by.get(connect(n.id,e));
  const prefix=e.t==='related'?'Related':e.a===n.id?'Cites':'Cited by';
  relButton(nearby,other,()=>select({e:e.i}),prefix+' · '+e.short);
 }
}
function edgeView(e){
 const cite=e.t==='cite';
 $('.paneltag').textContent=cite?'Direct citation':'Thematic link';
 el('h3','readtitle',e.short,reader);
 const endpoints=el('div','section pathNames',null,reader);
 relButton(endpoints,e.left,()=>select({k:e.a}),groups[e.left.g]);
 el('div','mini text-muted',cite?'↓ cites':'┆ compared with',endpoints);
 relButton(endpoints,e.right,()=>select({k:e.b}),groups[e.right.g]);
 const why=sect();
 el('h4','noteHead',cite?'How the paper is cited':'What connects these papers?',why);
 el('p','noteP',e.txt,why);
 el('div','aux','Evidence · '+e.ref,why);
 for(const other of buckets.get(pairId(e))){
  if(other!==e){
   const btn=el('button','btn btn-block', (other.t==='related'?'Thematic link':cite?'Reverse citation':'Direct citation')+' · '+other.short+' →',sect());
   btn.type='button';btn.onclick=()=>select({e:other.i});
  }
 }
 for(const n of [e.left,e.right]){
  const ref=sect();el('div','mini text-muted',name(n),ref);
  external(ref,n,n.title);
 }
}
function setFilter(kind){
 linkFilter=kind;
 for(const b of root.querySelectorAll('.filter'))b.setAttribute('aria-pressed',String(b.dataset.kind===kind));
 if(chosen?.e!=null&&!enabled(E[chosen.e]))exit();
 hideHover();draw();
}
for(const btn of root.querySelectorAll('.filter')){
 const kind=btn.dataset.kind;
 if(kind!=='all')btn.querySelector('span').textContent=E.filter(e=>e.t===kind).length;
 btn.onclick=()=>setFilter(kind);
}

function details(){
 panel.hidden=!chosen;
 if(!chosen){jump.value='';reader.replaceChildren();return}
 reader.replaceChildren();$('.back').hidden=!history.length;
 if(chosen.k){const n=by.get(chosen.k);jump.value=chosen.k;noteView(n);$('.live').textContent=visName(n)}
 else{jump.value='';const e=E[chosen.e];edgeView(e);$('.live').textContent=describe(e)+' '+e.short}
 panel.scrollTop=0;
}
let previous=null;
function snapshot(){return {fitted,cx,cy,z,base,fx,fy,rotated}}
function moveTo(item,auto){
 if(fitted&&N.length<32&&width>=490)return;
 const [x,y]=xyz(item);
 const margin=Math.min(width,height)*.19;
 if(auto||toX(x,y)<margin||toX(x,y)>width-margin||toY(x,y)<margin||toY(x,y)>height-margin){cx=x;cy=y;fitted=false}
 if(item.k&&width<540){cx=x;cy=y;fitted=false;z=Math.max(z,.61/base)}
 if(!item.k){
  const e=E[item.e],a=e.left,b=e.right;
  const lim=Math.min((width-40)/(Math.abs(vecX(a.x-b.x,a.y-b.y))+a.r+b.r+16),(height-40)/(Math.abs(vecY(a.x-b.x,a.y-b.y))+a.r+b.r+16));
  if(base*z>lim){z=Math.max(.05,lim/base);cx=x;cy=y;fitted=false}
 }
}
function select(item,go=false,back=false){
 if(chosen&&!same(chosen,item)&&!back)history.push(chosen);
 if(!chosen)previous=snapshot();
 if(item.e!=null&&!enabled(E[item.e]))setFilter('all');
 chosen=item;hideHover();closeMenu();$('.scopeInfo').open=false;
 details();size();moveTo(item,go||back);
 draw();persist();
}
function exit(){
 if(!chosen)return;
 chosen=null;history=[];hideHover();details();
 if(previous){({cx,cy,z,base,fitted,fx,fy,rotated}=previous);previous=null}
 size();if(fitted)fit();draw();persist();
}
function overview(){
 exit();fit();hideHover();draw();persist();
}
function back(){
 if(history.length)select(history.pop(),true,true);else exit();
}
const stateKey='literature-map:'+location.pathname+'|'+data.title;
function persist(){
 const moves=Array.from(moved,k=>{let n=by.get(k);return [k,Math.round(n.x*100)/100,Math.round(n.y*100)/100]});
 try{localStorage.setItem(stateKey,JSON.stringify({v:1,moves}))}catch{}
}
function restore(s){
 if(!s||s.v!==1||!Array.isArray(s.moves))return;
 for(const n of N){n.x=n.x0;n.y=n.y0}
 moved.clear();
 for(const a of s.moves){
  if(!Array.isArray(a)||!by.has(a[0])||!Number.isFinite(a[1])||!Number.isFinite(a[2]))continue;
  const n=by.get(a[0]);n.x=a[1];n.y=a[2];moved.add(n.id)
 }
 allCurves();fit();chosen=null;history=[];previous=null;
 details();draw();
}
function targetAt(t){
 const n=t.closest('[data-key]');if(n)return {k:n.dataset.key};
 const e=t.closest('[data-edge]');if(e)return {e:Number(e.dataset.edge)};
 return null
}
function point(e){const r=svg.getBoundingClientRect();return {x:e.clientX-r.left,y:e.clientY-r.top}}
function hideHover(){
 if(hover){hover=null;draw()}
 tip.hidden=true;
}
function preview(event){
 const item=targetAt(event.target);
 if(!item){hideHover();return}
 if(!same(item,hover)){
  hover=item;draw();tip.replaceChildren();
  if(item.k){
   const n=by.get(item.k);
   el('strong','',name(n),tip);el('span','mini text-muted',groups[n.g]+' · '+countLabel(n.edges.length,'link'),tip);
  }else{
   const e=E[item.e];el('strong','',e.short,tip);el('span','mini text-muted',describe(e),tip);
  }
  tip.hidden=false;
 }
 if(!tip.hidden){
  const {x,y}=point(event);
  tip.style.left=clamp(x+16+tip.offsetWidth>width?x-16-tip.offsetWidth:x+16,4,width-tip.offsetWidth-4)+'px';
  tip.style.top=clamp(y-tip.offsetHeight-12<0?y+18:y-tip.offsetHeight-12,3,height-tip.offsetHeight-4)+'px';
 }
}
const fingers=new Map();
let gesture=null;
function pair(){
 const [a,b]=[...fingers.values()];return {x:(a.x+b.x)/2,y:(a.y+b.y)/2,span:Math.max(1,hyp(a.x-b.x,a.y-b.y))};
}
svg.addEventListener('pointerdown',e=>{
 if(e.button!==0&&e.button!==1)return;
 closeMenu();$('.scopeInfo').open=false;
 const p=point(e),item=targetAt(e.target);
 fingers.set(e.pointerId,p);svg.setPointerCapture(e.pointerId);
 hideHover();
 if(fingers.size===1){
  const n=item?.k&&e.button===0?by.get(item.k):null;
  gesture={item,start:p,n,x:n?.x,y:n?.y,cx,cy,drag:false};
 }else if(fingers.size===2){
  gesture={pinch:pair(),drag:true};
 }
});
svg.addEventListener('pointermove',e=>{
 const p=point(e);
 if(!fingers.has(e.pointerId)||!gesture){if(!gesture&&e.pointerType!=='touch')preview(e);return}
 fingers.set(e.pointerId,p);
 if(fingers.size>=2){
  const b=pair(),a=gesture.pinch;
  if(a){
   cx-=worldX(b.x-a.x,b.y-a.y)/(base*z);cy-=worldY(b.x-a.x,b.y-a.y)/(base*z);
   zoom(b.span/a.span,b.x,b.y);
  }
  gesture.pinch=b;return;
 }
 const g=gesture,dx=p.x-g.start.x,dy=p.y-g.start.y;
 if(!g.drag&&hyp(dx,dy)<(e.pointerType==='touch'?7:4))return;
 g.drag=true;fitted=false;svg.classList.add('dragging');
 if(g.n){
  g.n.x=g.x+worldX(dx,dy)/(base*z);g.n.y=g.y+worldY(dx,dy)/(base*z);moved.add(g.n.id);
  g.n.edges.forEach(curve);
 }else{
  cx=g.cx-worldX(dx,dy)/(base*z);cy=g.cy-worldY(dx,dy)/(base*z);
 }
 draw();
});
function finish(e){
 if(!fingers.has(e.pointerId))return;
 fingers.delete(e.pointerId);
 if(fingers.size){if(fingers.size===1)gesture={start:[...fingers.values()][0],cx,cy,drag:true};return}
 svg.classList.remove('dragging');const g=gesture;gesture=null;
 if(!g)return;
 if(g.drag&&g.n){allCurves();draw()}
 if(e.type==='pointerup'&&!g.drag){
  if(g.item)select(g.item);
  else exit();
 }else persist();
}
for(const event of ['pointerup','pointercancel','lostpointercapture'])svg.addEventListener(event,finish);
svg.addEventListener('pointerleave',hideHover);
let timer;
svg.addEventListener('wheel',e=>{
 e.preventDefault();
 const p=point(e),dv=e.deltaY*(e.deltaMode===1?16:1);
 if(!dv&&e.deltaX){cx+=worldX(e.deltaX,0)/(base*z);cy+=worldY(e.deltaX,0)/(base*z);fitted=false;draw()}
 else zoom(Math.exp(-clamp(dv,-160,160)*(e.ctrlKey?.007:.0021)),p.x,p.y);
 clearTimeout(timer);timer=setTimeout(persist,180)
},{passive:false});
$('.more').onclick=()=>{zoom(1.32);persist()};
$('.less').onclick=()=>{zoom(1/1.32);persist()};
$('.fit').onclick=overview;
$('.returnlayout').onclick=()=>{
 for(const n of N){n.x=n.x0;n.y=n.y0}
 moved.clear();allCurves();overview()
};
$('.shut').onclick=exit;$('.back').onclick=back;
jump.addEventListener('change',()=>{if(jump.value)select({k:jump.value},true);else exit()});
function closeMenu(){menu.hidden=true}
let digestMode=false;
let openDigestItem=null;

function find(){
 const words=search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
 const entries=order.filter(n=>words.every(word=>n.search.includes(word)));
 menu.replaceChildren();menu.hidden=false;
 if(!entries.length)el('div','text-muted','No matching papers',menu);
 for(const n of entries){
  let row=el('button','',null,menu);row.type='button';
  const top=el('span','nrow',null,row);groupDot(n,top);el('strong','',visName(n),top);
  el('span','rtitle text-small text-muted',n.title,row);
  row.onclick=()=>{search.value='';search.blur();if(digestMode)openDigestItem(n);else select({k:n.id},true);closeMenu()};
 }
}
{
 search.oninput=find;search.onfocus=find;search.onclick=()=>{if(menu.hidden)find()};
 search.onkeydown=e=>{
  if(e.key==='Enter'){e.preventDefault();menu.querySelector('button')?.click()}
  if(e.key==='ArrowDown'){e.preventDefault();menu.querySelector('button')?.focus()}
 };
 menu.onkeydown=e=>{
  if(e.key==='ArrowDown'||e.key==='ArrowUp'){
   e.preventDefault();const next=e.key==='ArrowDown'?e.target.nextElementSibling:e.target.previousElementSibling;
   if(next)next.focus();else if(e.key==='ArrowUp')search.focus();
  }
 };
 root.addEventListener('focusout',e=>{if(!$('.search').contains(e.relatedTarget))closeMenu()});
 root.addEventListener('pointerdown',e=>{if(!$('.search').contains(e.target))closeMenu()});
}
document.addEventListener('keydown',e=>{
 if(e.defaultPrevented||e.metaKey||e.altKey||e.ctrlKey)return;
 if(e.key==='Escape'){
  if(!menu.hidden){search.value='';closeMenu();search.blur()}
  else if(digestMode)$('.viewmode').click();
  else if($('.scopeInfo').open)$('.scopeInfo').open=false;
  else back();
  return;
 }
 if(e.target.closest('input,select,textarea,button,details,a'))return;
 if(e.key==='/'){e.preventDefault();search.focus();return}
 if(digestMode)return;
 if(['+','=','-'].includes(e.key)){zoom(e.key==='-'?1/1.32:1.32);persist();return}
 if(e.key==='0'){overview();return}
 if(e.key.startsWith('Arrow')){
  e.preventDefault();
  const dx=((e.key==='ArrowRight')-(e.key==='ArrowLeft'))*62/(base*z);
  const dy=((e.key==='ArrowDown')-(e.key==='ArrowUp'))*62/(base*z);
  cx+=worldX(dx,dy);cy+=worldY(dx,dy);
  fitted=false;hideHover();draw();persist()
 }
});
size();new ResizeObserver(size).observe(field);
let init;
try{init=JSON.parse(localStorage.getItem(stateKey))}catch{}
if(init){if(width)restore(init);else restoreLater=()=>restore(init)}
if(document.fonts)document.fonts.ready.then(()=>{textWidth.clear();draw()});
