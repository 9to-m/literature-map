{
 const toggle=el('button','viewmode','Summaries',$('.mast'));
 toggle.type='button';
 const digest=el('main','digest',null,root);
 digest.hidden=true;
 const frame=el('div','digestFrame',null,digest);
 const toc=el('nav','digestTOC',null,frame);
 toc.setAttribute('aria-label','Read by topic');
 el('div','tocName','Topics',toc);
 const mobileTOC=el('select','mobileTOC',null,toc);
 mobileTOC.setAttribute('aria-label','Read by topic');
 const content=el('div','digestBody',null,frame);
 const chapters=[],tocLinks=[],articles=new Map();
 let index=0,active=-1,fromReading=false,pos=0;
 function scrollToEntry(target){
  const dy=target.getBoundingClientRect().top-digest.getBoundingClientRect().top;
  const extra=mobileTOC.offsetWidth?toc.offsetHeight+12:25;
  digest.scrollTop+=dy-extra;
  updateTopic();
 }
 function updateTopic(){
  if(!digestMode)return;
  const header=digest.getBoundingClientRect().top+(mobileTOC.offsetWidth?toc.offsetHeight:0)+52;
  let i=0;
  chapters.forEach((chapter,j)=>{if(chapter.getBoundingClientRect().top<=header)i=j});
  if(digest.scrollTop+digest.clientHeight>=digest.scrollHeight-3)i=chapters.length-1;
  if(active===i)return;
  active=i;
  mobileTOC.value=String(i);
  tocLinks.forEach((b,j)=>b.setAttribute('aria-current',j===i?'location':'false'));
 }
 for(const [i,topic] of groups.entries()){
  const members=N.filter(n=>n.g===i);
  const section=el('section','digestGroup',null,content);
  section.style.setProperty('--nc',colors[i]);
  chapters.push(section);
  const b=el('button','topicButton',null,toc);
  b.type='button';groupDot({g:i},b);b.append(topic);el('span','qty',String(members.length),b);
  b.onclick=()=>scrollToEntry(section);
  tocLinks.push(b);
  el('option','',topic+' ('+members.length+')',mobileTOC).value=i;
  const heading=el('h2','groupHeading',null,section);
  groupDot({g:i},heading);heading.append(topic);
  el('span','qty',countLabel(members.length,'paper'),heading);
  for(const n of members){
   const article=el('article','digestItem',null,section);
   article.dataset.paper=n.id;
   articles.set(n.id,article);
   const head=el('div','digestMeta',null,article);
   el('span','itemNumber',String(++index).padStart(2,'0'),head);
   el('span','',name(n),head);el('span','sourceType','Importance '+n.importance+'/5',head);
   const b=el('button','openInMap','View on map →',head);
   b.type='button';b.setAttribute('aria-label','Show '+visName(n)+' on the map');
   b.onclick=()=>{
    show(false);fromReading=true;select({k:n.id},true);
    $('.shut').focus({preventScroll:true});
   };
   el('h3','itemHeading',n.title,article);
   summaryFor(article,n);
  }
 }
 mobileTOC.onchange=()=>scrollToEntry(chapters[mobileTOC.selectedIndex]);
 digest.addEventListener('scroll',updateTopic,{passive:true});
 function show(want){
  if(want===digestMode)return;
  closeMenu();hideHover();
  if(!want)pos=digest.scrollTop;
  digestMode=want;
  digest.hidden=!want;
  $('.workspace').hidden=want;
  $('.footer').hidden=want;
  toggle.textContent=want?'Back to map':'Summaries';
  if(want){
   digest.scrollTop=pos;
   if(chosen?.k&&!fromReading)scrollToEntry(articles.get(chosen.k));
   fromReading=false;
   updateTopic();
  }else{size();draw()}
 }
 openDigestItem=n=>{
  const a=articles.get(n.id);
  scrollToEntry(a);
  a.querySelector('.openInMap').focus({preventScroll:true});
 };
 toggle.onclick=()=>show(!digestMode);
 if(location.hash==='#summaries')requestAnimationFrame(()=>show(true));
}
