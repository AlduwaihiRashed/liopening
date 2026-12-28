// The caller owns the chess position and decides which pieces can move.
function createBoard(element,{canMove,targets,onMove}){
  const ns='http://www.w3.org/2000/svg';
  element.classList.add('board');
  element.innerHTML='<div class="squares"></div><div class="pieces" aria-hidden="true"></div>'+
    '<svg class="arrows" aria-hidden="true" viewBox="0 0 8 8"></svg>';
  const [squares,pieces,layer]=element.children;
  const names={p:'pawn',n:'knight',b:'bishop',r:'rook',q:'queen',k:'king'};
  let side,els=[],sel=null,drag=null;

  function point(s){
    const x=s.charCodeAt(0)-97,y=8-s[1];
    return side==='b'?[7-x,7-y]:[x,y];
  }
  function place(el,s){
    const [x,y]=point(s);
    el.style.transform=`translate(${x*100}%,${y*100}%)`;
  }
  function grid(){
    squares.innerHTML=Array.from({length:64},(_,i)=>{
      const x=i%8,y=i>>3,file=side==='b'?7-x:x,rank=side==='b'?y+1:8-y,s='abcdefgh'[file]+rank;
      return `<button data-s="${s}" class="${(file+rank)%2?'d':''}">${x===0?`<i class="r">${rank}</i>`:''}${y===7?`<i class="f">${s[0]}</i>`:''}</button>`;
    }).join('');
  }
  function mark(s,kind){
    const [x,y]=point(s);
    squares.children[y*8+x].classList.add(kind);
  }
  function unmark(...kinds){
    for(const button of squares.children)button.classList.remove(...kinds);
  }
  function arrows(moves){
    layer.replaceChildren();
    for(const {from,to,kind} of moves){
      const [x,y]=point(from),[u,v]=point(to),length=Math.hypot(u-x,v-y);
      const path=document.createElementNS(ns,'path');
      path.setAttribute('class',kind||'move');
      path.setAttribute('transform',`translate(${x+.5} ${y+.5}) rotate(${Math.atan2(v-y,u-x)*180/Math.PI})`);
      path.setAttribute('d',`M.24 -.07 H${length-.38} V-.2 L${length} 0 l-.38 .2 V.07 H.24 Z`);
      layer.append(path);
    }
  }
  function set(game,orientation,last,jump=false){
    if(drag){drag.el.classList.remove('drag');drag=null}
    sel=null;
    if(side!==orientation){side=orientation;grid();jump=true}
    if(jump){pieces.replaceChildren();els=[]}
    // Keep unchanged pieces in place, then reuse remaining pieces for animations.
    const pool=els,changed=[];
    els=[];
    for(const button of squares.children){
      const s=button.dataset.s,p=game.get(s);
      button.setAttribute('aria-label',s+(p?` ${p.color==='w'?'white':'black'} ${names[p.type]}`:''));
      if(!p)continue;
      const k=p.color+p.type,i=pool.findIndex(e=>e.s===s&&e.k===k);
      if(i<0)changed.push({s,k});
      else els.push(...pool.splice(i,1));
    }
    for(const {s,k} of changed){
      const i=pool.findIndex(e=>e.k===k);
      let el;
      if(i>=0)el=pool.splice(i,1)[0].el;
      else{
        el=document.createElementNS(ns,'svg');
        el.setAttribute('viewBox','0 0 40 40');
        el.innerHTML=`<use href="#${k}"/>`;
        pieces.append(el);
      }
      els.push({s,k,el});
    }
    pool.forEach(e=>e.el.remove());
    els.forEach(e=>place(e.el,e.s));
    arrows([]);
    unmark('last','sel','dot','hint','no','yes');
    if(last){mark(last.from,'last');mark(last.to,'last')}
  }

  function select(s){
    sel=s;unmark('sel','dot');
    if(!s)return;
    mark(s,'sel');
    for(const to of targets(s))mark(to,'dot');
  }
  function tap(s){
    if(canMove(s))return select(sel===s?null:s);
    if(sel){const from=sel;select(null);onMove(from,s)}
  }
  function at(e){
    const r=element.getBoundingClientRect();
    const x=Math.floor((e.clientX-r.left)/r.width*8),y=Math.floor((e.clientY-r.top)/r.height*8);
    return x<0||y<0||x>7||y>7?null:squares.children[y*8+x].dataset.s;
  }
  element.addEventListener('pointerdown',e=>{
    if(e.button||drag)return;
    const s=at(e);if(!s)return;
    if(!canMove(s))return tap(s);
    const was=sel===s;
    select(s);
    drag={s,was,x:e.clientX,y:e.clientY,moved:false,el:els.find(p=>p.s===s).el,id:e.pointerId};
    element.setPointerCapture(e.pointerId);
  });
  element.addEventListener('pointermove',e=>{
    if(drag?.id!==e.pointerId)return;
    if(Math.hypot(e.clientX-drag.x,e.clientY-drag.y)>6)drag.moved=true;
    if(!drag.moved)return;
    const r=element.getBoundingClientRect(),w=r.width/8;
    drag.el.classList.add('drag');
    drag.el.style.transform=`translate(${e.clientX-r.left-w/2}px,${e.clientY-r.top-w/2}px)`;
  });
  function drop(e){
    if(drag?.id!==e.pointerId)return;
    const d=drag;drag=null;
    d.el.classList.remove('drag');
    if(!d.moved){if(d.was)select(null);return}
    const s=e.type==='pointerup'?at(e):null;
    select(null);
    if(!(s&&s!==d.s&&onMove(d.s,s)))place(d.el,d.s);
  }
  element.addEventListener('pointerup',drop);
  element.addEventListener('pointercancel',drop);
  squares.addEventListener('click',e=>{
    const b=e.target.closest('button');
    if(e.detail===0&&b)tap(b.dataset.s);
  });
  return {set,mark,unmark,select,arrows,names};
}
