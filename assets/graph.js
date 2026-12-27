const root=document.getElementById('literature-map');
const data=JSON.parse(document.getElementById('graph-data').textContent);

const $=s=>root.querySelector(s),field=$('.field'),svg=$('.surface'),panel=$('.reader'),reader=$('.reading'),tip=$('.hovercard'),menu=$('.results'),search=$('.search input'),jump=$('.jump');
const NS='http://www.w3.org/2000/svg';
document.title=$('.title').textContent=data.title;
$('.title').title=data.title;
const groups=data.groups;
const colors=groups.map((_,i)=>i<6?'var(--tint'+(i+1)+')':'light-dark(hsl('+i*137.5+' 58% 44%),hsl('+i*137.5+' 62% 65%))');
const N=data.nodes,E=data.edges,by=new Map(N.map(n=>[n.id,n]));
const el=(tag,cl,txt,parent)=>{let e=document.createElement(tag);if(cl)e.className=cl;if(txt!=null)e.textContent=txt;if(parent)parent.append(e);return e};
function mark(tag,cl,par,att={}){
 const m=document.createElementNS(NS,tag);m.setAttribute('class',cl);
 for(const [k,v] of Object.entries(att))m.setAttribute(k,v);
 par.append(m);return m;
}
const connect=(a,b)=>a===b.a?b.b:b.a;
const showYear=n=>n.yr!=='n.d.'&&!n.label.includes(n.yr);
const name=n=>n.label+(showYear(n)?' · '+n.yr:'');
const describe=e=>name(by.get(e.a))+(e.t==='cite'?' → ':' ··· ')+name(by.get(e.b));
const groupDot=(n,p)=>{const d=el('span','dotKey',null,p);d.style.setProperty('--nc',colors[n.g]);return d};
const visName=n=>name(n) +' · '+groups[n.g];
const countLabel=(n,unit)=>n+' '+unit+(n===1?'':'s');
$('.counter').textContent=countLabel(N.length,'paper')+' · '+countLabel(E.length,'link');
groups.forEach((s,i)=>{const a=el('span','legkey',null,$('.legend'));groupDot({g:i},a);a.append(s)});
const order=N.slice().sort((a,b)=>b.r-a.r||a.x-b.x);
for(let n of N){n.x0=n.x;n.y0=n.y;n.edges=[]}
const pairId=e=>[e.a,e.b].sort().join('|');
const buckets=new Map();
for(const e of E){
 const k=pairId(e);
 if(!buckets.has(k))buckets.set(k,[]);
 buckets.get(k).push(e);
}
let linkFilter='all';
const enabled=e=>linkFilter==='all'||linkFilter===e.t;
for(const [i,e] of E.entries()){
 e.i=i;e.left=by.get(e.a);e.right=by.get(e.b);
 e.left.edges.push(e);e.right.edges.push(e);
 e.path=mark('path','netPath'+(e.t==='related'?' indirect':''),$('.paths'));
 e.hit=mark('path','hotPath cursor-interaction',$('.hits'),{'data-edge':i,'aria-label':describe(e)+' '+e.short});

}
for(const n of [...order].reverse()){
 const p=mark('g','nPoint cursor-interaction',$('.points'),{'data-key':n.id,'aria-label':visName(n)});
 p.style.setProperty('--nc',colors[n.g]); n.p=p;

 n.f=mark('circle','focusMark',p);n.c=mark('circle','circleMark',p);
 n.touch=mark('circle','',p,{fill:'transparent'});
 n.l=mark('g','nLabel cursor-interaction',$('.labels'),{'data-key':n.id});
 n.bg=mark('rect','tagBack',n.l,{rx:4});
 n.t=mark('text','tagText',n.l,{'text-anchor':'middle'});
 n.search=[n.id,n.yr,n.by,n.title,n.label,groups[n.g],n.summary,n.note,n.doi,n.arxiv,...n.keywords].join(' ').toLowerCase();
}
for(const n of N.slice().sort((a,b)=>name(a).localeCompare(name(b)))){
 const option=el('option','',name(n),jump);option.value=n.id;
}
const fine=matchMedia('(pointer:fine)');
const clamp=(n,l,h)=>Math.max(l,Math.min(n,h)), hyp=Math.hypot;
let width=0,height=0,base=1,z=1,cx=0,cy=0,chosen=null,hover=null,history=[],fitted=true,renderID=0;
let moved=new Set(),lastsize=0,restoreLater=null;
function xyz(item){
 if(item.k){const a=by.get(item.k);return [a.x,a.y]}
 const e=E[item.e];return [(e.left.x+e.right.x)/2,(e.left.y+e.right.y)/2];
}
let rotated=false,fx=1,fy=1;
const vecX=(x,y)=>(rotated?-y:x)*fx,vecY=(x,y)=>(rotated?x:y)*fy;
const worldX=(x,y)=>rotated?y/fy:x/fx,worldY=(x,y)=>rotated?-x/fx:y/fy;
const toX=(x,y)=>vecX(x-cx,y-cy)*base*z+width/2,toY=(x,y)=>vecY(x-cx,y-cy)*base*z+height/2;
function fit(){
 const ext=[Math.min(...N.map(n=>n.x-n.r)),Math.min(...N.map(n=>n.y-n.r)),Math.max(...N.map(n=>n.x+n.r)),Math.max(...N.map(n=>n.y+n.r))];
 // Curved paths between two outer papers can extend past both nodes.
 for(const e of E){
  for(const t of [.25,.5,.75]){
   const x=e.left.x*(1-t)+e.right.x*t+2*t*(1-t)*e.ox;
   const y=e.left.y*(1-t)+e.right.y*t+2*t*(1-t)*e.oy;
   ext[0]=Math.min(ext[0],x);ext[1]=Math.min(ext[1],y);
   ext[2]=Math.max(ext[2],x);ext[3]=Math.max(ext[3],y);
  }
 }
 cx=(ext[0]+ext[2])/2;cy=(ext[1]+ext[3])/2;
 rotated=width<height*.95;
 const pad=Math.min(146,height*.27);
 const spanX=ext[2]-ext[0],spanY=ext[3]-ext[1];
 const sx=(width-Math.min(width*.19,180))/(rotated?spanY:spanX),sy=(height-pad)/(rotated?spanX:spanY);
 base=Math.max(.001,Math.min(1.65,sx,sy));
 fx=clamp(sx/base,1,1.28);fy=clamp(sy/base,1,1.38);
 z=1;fitted=true;
}
function size(){
 const w=field.clientWidth;
 const h=field.clientHeight;
 if(!w||!h||width===w&&height===h)return;
 width=w;height=h;svg.style.height=h+'px';svg.setAttribute('viewBox','0 0 '+w+' '+h);
 if(fitted||(!chosen&&Math.abs(z-1)<.0001&&((width<height*.95)!==rotated)))fit();
 if(restoreLater){const fn=restoreLater;restoreLater=null;fn()}
 paint();
}
function zoom(f,x=width/2,y=height/2){
 const old=z;z=clamp(z*f,.28,Math.max(6,4/base));fitted=false;
 cx+=worldX(x-width/2,y-height/2)*(1/old-1/z)/base;cy+=worldY(x-width/2,y-height/2)*(1/old-1/z)/base;
 hideHover();draw();
}
function curve(e){
 const a=e.left,b=e.right,dx=b.x-a.x,dy=b.y-a.y,L=hyp(dx,dy)||1;
 const nx=-dy/L,ny=dx/L;
 const others=[];
 for(const n of N){
  if(n===a||n===b)continue;
  let t=((n.x-a.x)*dx+(n.y-a.y)*dy)/(L*L);
  if(t<.01||t>.99)continue;
  const D=(n.x-a.x)*nx+(n.y-a.y)*ny;
  if(Math.abs(D)<240)others.push([t,D,n.r+8]);
 }
 let best=Infinity,bend=0,mag=Math.min(1,L/250),sign=(e.i%2==0?-1:1);
 for(const off of [7,-7,0,25,-25,49,-49,78,-78,115,-115,161,-161,213,-213]){
  let m=off*sign*mag;
  let cost=Math.abs(m)*.012+(m===0?.4:0);
  for(const [t,d,r] of others){
   const gap=Math.abs(d-2*t*(1-t)*m)-r;
   if(gap<0)cost+=3+(-gap)*.75;
   else if(gap<13)cost+=(13-gap)*.1;
  }
  if(cost<best){best=cost;bend=m}
 }
 const pair=buckets.get(pairId(e));
 if(pair.length>1){
  const lane=pair.indexOf(e)-(pair.length-1)/2;
  bend=(a.id<b.id?1:-1)*lane*Math.min(85,L*.57);
 }
 e.ox=nx*bend;e.oy=ny*bend;
}
const allCurves=()=>E.forEach(curve);allCurves();
const same=(a,b)=>a&&b&&(a.k?a.k===b.k:a.e===b.e);
function draw(){if(!renderID)renderID=requestAnimationFrame(()=>{renderID=0;paint()})}
const widthCanvas=document.createElement('canvas').getContext('2d');
const textWidth=new Map();
function measure(s,font,weight){
 const key=font+'-'+weight+'-'+s;
 if(!textWidth.has(key)){widthCanvas.font=weight+' '+font+'px "Segoe UI",Inter,system-ui,sans-serif';textWidth.set(key,Math.ceil(widthCanvas.measureText(s).width))}
 return textWidth.get(key)
}
function paint(){
 if(!width)return;
 const scale=base*z;
 const grid=24*Math.pow(2,Math.log2(z)%1);
 svg.style.backgroundSize=grid+'px '+grid+'px';
 svg.style.backgroundPosition=(width/2-vecX(cx,cy)*scale)%grid+'px '+(height/2-vecY(cx,cy)*scale)%grid+'px';
 $('.scale').textContent=Math.round(z*100)+'%';
 $('.returnlayout').hidden=!moved.size;
 const current=hover||chosen;
 const direct=new Set(),near=new Set();
 if(current){
  if(current.k){direct.add(current.k);for(const e of by.get(current.k).edges)if(enabled(e))near.add(connect(current.k,e))}
  else{direct.add(E[current.e].a);direct.add(E[current.e].b)}
 }
 for(const n of N){
  const px=n.px=toX(n.x,n.y),py=n.py=toY(n.x,n.y),r=n.s=Math.max(3.7,n.r*scale);
  const target=direct.has(n.id),neighbor=near.has(n.id);
  n.p.setAttribute('transform','translate('+px+' '+py+')');
  n.c.setAttribute('r',r); n.touch.setAttribute('r',Math.max(fine.matches?8:13,r+2));
  n.f.style.display=target?'':'none';n.f.setAttribute('r',r+4);
  n.p.style.opacity=current&&!target&&!neighbor?.22:1;
  n.l.style.display='none';
 }
 const hi=$('.highlight');hi.replaceChildren();
 const marks=[];
 for(const e of E){
  const visible=enabled(e);
  e.path.style.display=e.hit.style.display=visible?'':'none';
  if(!visible)continue;
  const a=e.left,b=e.right,ax=a.px,ay=a.py,bx=b.px,byy=b.py;
  let qx=(ax+bx)*.5+vecX(e.ox,e.oy)*scale,qy=(ay+byy)*.5+vecY(e.ox,e.oy)*scale;
  const active=current&&(current.k?(current.k===e.a||current.k===e.b):current.e===e.i);
  const d='M'+ax+' '+ay+'Q'+qx+' '+qy+' '+bx+' '+byy;
  e.path.setAttribute('d',d);e.hit.setAttribute('d',d);e.path.style.opacity=current?(active?0:.35):1;
  if(active){
   const tint=current.k?colors[by.get(current.k).g]:colors[a.g];
   const focus=mark('path','netPath'+(e.t==='related'?' indirect':''),hi,{d});
   focus.style.stroke='color-mix(in srgb,'+tint+' 76%,var(--foreground))';
   focus.style.strokeWidth=current.k?'1.65':'2.7';focus.style.opacity=current.k?.8:1;
   }
  if(e.t==='cite'&&(active||(!current&&N.length<46))){
    function head(to){
     const len=hyp(to.px-qx,to.py-qy)||1,ux=(to.px-qx)/len,uy=(to.py-qy)/len;
     const x=to.px-ux*(to.s+2),y=to.py-uy*(to.s+2);
     const ptr=mark('path','',hi,{d:'M'+x+' '+y+'l'+(-ux*8-uy*3.4)+' '+(-uy*8+ux*3.4)+'l'+(uy*6.8)+' '+(-ux*6.8)+'Z',fill:active?'var(--foreground)':'var(--hair)','pointer-events':'none'});
    }
    head(b)
   }
  const steps=clamp(Math.ceil(hyp(ax-bx,ay-byy)/22),3,38);
  for(let j=1;j<steps;j++){
   let t=j/steps,l=1-t;
   marks.push([l*l*ax+2*l*t*qx+t*t*bx,l*l*ay+2*l*t*qy+t*t*byy,1]);
  }
 }
 placeText(current,direct,near,marks,scale);
}
function placeText(cur,focus,near,marks,s){
 const blocks=[],disks=N.filter(n=>n.px+n.s>=0&&n.px-n.s<=width&&n.py+n.s>=0&&n.py-n.s<=height);
 const pinned=chosen?new Set(chosen.k?[chosen.k]:[E[chosen.e].a,E[chosen.e].b]):new Set();
 const adjacent=chosen?.k?new Set(by.get(chosen.k).edges.map(e=>connect(chosen.k,e))):new Set();
 const rank=n=>pinned.has(n.id)?2:adjacent.has(n.id)?1:0;
 const best=order.slice().sort((a,b)=>rank(b)-rank(a));
 const threshold=N.length<22?0:s>1.03?0:s>.68?10:s>.49?13:s>.41?16:22;
 for(const n of best){
  let x=n.px,y=n.py,r=n.s,important=pinned.has(n.id);
  if(x+r<0||y+r<0||x-r>width||y-r>height)continue;
  if(!important&&(!adjacent.has(n.id)&&n.r<threshold ||chosen&&!adjacent.has(n.id)&&n.r<19))continue;
  const large=n.r>=26,ft=clamp(Math.round((large?15:13)*Math.pow(s,.24)+(important?1:0)),11,17);
  const bold=large||important?600:450;
  const compact=s<.46;
  const text=n.label+(showYear(n)&&(!compact||important)&&(large||s>.68||rank(n)||N.some(m=>n.id!==m.id&&n.label===m.label))?' '+n.yr:'');
  const w=measure(text,ft,bold)+7,h=ft+5;
  const candidates=[];
  for(const [dx,dy] of [[0,1],[0,-1],[1,0],[-1,0],[.82,.79],[-.82,.79],[.82,-.79],[-.82,-.79],[0,1.55],[0,-1.55]]){
   const tx=x+dx*(r+(important?8:4))+(dx?Math.sign(dx)*w*.5:0);
   const ty=y+dy*(r+4+h*.5+(important?4:0));
   const box=[tx-w/2,ty-h/2,tx+w/2,ty+h/2];
   if(box[0]<1||box[1]<1||box[2]>width-1||box[3]>height-1)continue;
   if(((box[3]>height-56&&box[2]>width-196)||(box[1]<42&&box[0]<140)))continue;
   if(blocks.some(b=>b[0]<box[2]+3&&b[2]>box[0]-3&&b[1]<box[3]+1&&b[3]>box[1]-1))continue;
   if(disks.some(o=>n!==o&&hyp(Math.max(0,Math.abs(tx-o.px)-w*.5),Math.max(0,Math.abs(ty-o.py)-h*.5))<o.s+(compact?1:3)))continue;
   let cost=Math.abs(dy)>1?6:dx===0?(dy>0?0:1):(dy===0?1.3:2.7);
   for(const m of marks)if(m[0]>box[0]-2&&m[0]<box[2]+2&&m[1]>box[1]-1&&m[1]<box[3]+1)cost+=m[2]*.9;
   candidates.push([cost,tx,ty,box]);
  }
  if(!candidates.length)continue;
  const [,tx,ty,b]=candidates.sort((a,b)=>a[0]-b[0])[0];blocks.push(b);
  n.l.style.display='';n.l.setAttribute('transform','translate('+Math.round(tx)+' '+Math.round(ty)+')');
  n.bg.setAttribute('width',w);n.bg.setAttribute('height',h);n.bg.setAttribute('x',-w/2);n.bg.setAttribute('y',-h/2);
  n.t.textContent=text;n.t.setAttribute('font-size',ft);n.t.setAttribute('font-weight',bold);n.t.setAttribute('y',ft*.34);
  n.l.style.opacity=cur&&!focus.has(n.id)&&!near.has(n.id)?.34:1;
  n.t.style.fill=focus.has(n.id)?'var(--foreground)':large||near.has(n.id)?'var(--foreground)':'var(--dull)';
 }
}
