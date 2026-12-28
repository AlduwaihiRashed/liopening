// Learn owns its board and position. Only the opening data is shared with Practice.
function createLearn(sets,lines,{$,esc,fmt,keyOf}){
  const tabs=$('#tabs'),library=$('#library'),lesson=$('#lesson'),search=$('#search');
  let opening=sets[0][0],line,ply,game,history,branches;
  const board=createBoard($('#learn-board'),{
    canMove:s=>!lesson.hidden&&game.get(s)?.color===game.turn(),
    targets:s=>game.moves({square:s,verbose:true}).map(m=>m.to),
    onMove:play
  });

  // Index by position, including whose repertoire it is. Different move orders
  // can reach the same explanation or give the player a choice of lines.
  const positions=new Map();
  for(const l of lines){
    l.keys.forEach((key,i)=>{
      const id=l.side+key;
      if(!positions.has(id))positions.set(id,{paths:[],comments:new Map()});
      const pos=positions.get(id);
      pos.paths.push({line:l,ply:i});
      if(l.comments[i]&&!pos.comments.has(l.moves[i]))pos.comments.set(l.moves[i],l.comments[i]);
    });
  }
  const position=()=>positions.get(line.side+keyOf(game));

  const warnings=new Map();
  for(const [,,{warnings:items,side}] of sets){
    for(const w of items){
      const c=new Chess();
      try{
        for(const san of w.after)c.move(san);
        const before=keyOf(c),move=c.move(w.moves[0]);
        warnings.set(side+before+':'+move.san,w);
      }catch{ /* An illegal warning cannot match a move on the board. */ }
    }
  }

  function list(){
    const groups=new Map(),query=search.value.trim().toLowerCase();
    let count=0;
    for(const l of lines){
      if(l.set!==opening)continue;
      if(query&&![l.name,fmt(l.moves),l.moves.join(' ')].some(s=>s.toLowerCase().includes(query)))continue;
      const group=l.name.split(/ - |: /,2);
      const title=group.length===2?group[0]:'Main lines';
      if(!groups.has(title))groups.set(title,[]);
      groups.get(title).push(l);count++;
    }
    $('#count').textContent=count===1?'1 line':count+' lines';
    $('#results').innerHTML=[...groups].map(([title,group])=>
      `<h3>${esc(title)}</h3>`+group.map(l=>
        `<button data-line="${l.n}"><span>${esc(l.name)}</span><small>${esc(fmt(l.moves.slice(0,6)))}</small></button>`
      ).join('')
    ).join('')||'<p>No lines found. Try another name or move.</p>';
  }
  tabs.innerHTML=sets.map(([key,title])=>`<button data-key="${esc(key)}">${esc(title)}</button>`).join('');
  tabs.onclick=e=>{
    if(!e.target.dataset.key)return;
    opening=e.target.dataset.key;search.value='';show();
  };
  function show(){
    pause();
    lesson.hidden=true;library.hidden=tabs.hidden=false;
    for(const b of tabs.children)b.setAttribute('aria-pressed',b.dataset.key===opening);
    list();scrollTo(0,0);
  }
  function hide(){
    pause();
    lesson.hidden=library.hidden=tabs.hidden=true;
  }
  search.oninput=list;
  search.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing)$('#results button')?.click()};
  $('#results').onclick=e=>{
    const b=e.target.closest('button');if(!b)return;
    library.hidden=tabs.hidden=true;lesson.hidden=false;
    jump(lines[b.dataset.line],0);
    scrollTo(0,0);
  };
  $('#all-lines').onclick=show;

  function jump(target,index){
    line=target;ply=index;
    game=new Chess();history=line.moves.slice(0,ply).map(san=>game.move(san));
    render(true);
  }
  // During free analysis ply stays at the position we left in the lesson.
  const analyzing=()=>history.length>ply;
  function back(){
    if(!history.length)return;
    if(!analyzing())ply--;
    game.undo();history.pop();render();
  }
  function next(){
    if(analyzing()||!line.moves[ply])return;
    history.push(game.move(line.moves[ply]));ply++;render();
  }
  function choices(){
    const moves=new Map();
    for(const path of position().paths){
      const san=path.line.moves[path.ply];
      if(!san||san===line.moves[ply])continue;
      const previous=moves.get(san);
      if(!previous||previous.line.set!==line.set&&path.line.set===line.set)moves.set(san,path);
    }
    return [...moves.values()];
  }
  function play(from,to){
    if(lesson.hidden)return false;
    pause();
    const expected=analyzing()?null:line.moves[ply];
    const promotion=(expected?.match(/=([QRBN])/)?.[1]||'q').toLowerCase();
    let move;
    try{move=new Chess(game.fen()).move({from,to,promotion})}catch{return false}
    if(move.san===expected)next();
    else{
      const branch=branches.find(b=>b.line.moves[b.ply]===move.san);
      if(branch)jump(branch.line,branch.ply+1);
      else{
        history.push(game.move(move.san));
        render();
      }
    }
    return true;
  }

  function notation(moves,current){
    return moves.map((san,i)=>
      (i%2?'':`<span>${i/2+1}. `)+
      `<button data-ply="${i}"${i===current?' aria-current="step"':''}>${esc(san)}</button>`+
      (i%2||i===moves.length-1?'</span>':'')
    ).join('');
  }
  function feedback(last){
    const before=keyOf(new Chess(last.before));
    const warning=warnings.get(line.side+before+':'+last.san);
    board.mark(last.to,'no');
    $('#move').textContent='Free analysis · '+last.san+(warning?.mark||'');
    $('#why').textContent=warning
      ? warning.comments.filter(Boolean).join(' ')||'No explanation yet'
      : 'Not in this lesson. Enable the engine to get feedback.';
    $('#engine-help').hidden=!!warning;
  }
  function transposition(){
    // A common prefix alone isn't a transposition.
    const match=position()?.paths.find(p=>p.line!==line&&
      (p.ply!==history.length||history.some((m,i)=>m.san!==p.line.moves[i])));
    $('#also').hidden=!match;
    $('#also').textContent=match?'Also in '+match.line.name:'';
  }
  function render(jump=false){
    const last=history.at(-1),free=analyzing(),san=line.moves[ply];
    board.set(game,line.side,last,jump);
    $('#lesson-name').textContent=line.name;
    $('#explanation').classList.toggle('analysis',free);
    $('#engine-help').hidden=true;
    $('#engine-help').open=false;
    $('#back').disabled=!history.length;
    playButton.disabled=$('#forward').disabled=!san;
    playButton.hidden=free;
    $('#lesson-keys').hidden=$('#forward').hidden=free;
    $('#return').hidden=!free;
    if(free)$('#sequence').textContent=fmt(history.map(m=>m.san));
    else $('#sequence').innerHTML=notation(line.moves,ply);
    transposition();
    if(free)feedback(last);
    else if(san){
      const move=new Chess(game.fen()).move(san);
      board.arrows([{from:move.from,to:move.to,kind:'lesson'}]);
      $('#move').textContent=(game.turn()==='w'?'White':'Black')+' · '+(Math.floor(ply/2)+1)+(ply%2?'... ':'. ')+san;
      $('#why').textContent=position().comments.get(san)||'No explanation yet';
    }else{
      $('#move').textContent='Line complete';
      $('#why').textContent=line.note||'Go back to review a move or choose another line.';
    }
    branches=free?[]:choices();
    $('#branches').hidden=!branches.length;
    $('#options').innerHTML=branches.map(({line:l,ply:i},n)=>
      `<button data-branch="${n}"><strong>${esc(l.moves[i])}</strong>${esc(l.name)}</button>`
    ).join('');
  }
  $('#sequence').onclick=e=>{
    const b=e.target.closest('button');if(b)jump(line,Number(b.dataset.ply));
  };
  $('#options').onclick=e=>{
    const b=e.target.closest('button');if(!b)return;
    const branch=branches[b.dataset.branch];jump(branch.line,branch.ply);
    scrollTo(0,0);
  };
  $('#return').onclick=()=>jump(line,ply);
  $('#back').onclick=back;
  $('#forward').onclick=next;
  function switchBranch(direction){
    if(!branches.length)return;
    const paths=[...branches,{line,ply}].sort((a,b)=>a.line.n-b.line.n||a.ply-b.ply);
    const i=paths.findIndex(p=>p.line===line&&p.ply===ply);
    const branch=paths[(i+direction+paths.length)%paths.length];
    jump(branch.line,branch.ply);
  }
  const playButton=$('#play');
  let timer=null;
  function pause(){
    if(timer===null)return;
    clearTimeout(timer);timer=null;
    playButton.textContent='Play';
  }
  function schedule(){
    const san=line.moves[ply];
    if(!san||analyzing()||lesson.hidden)return pause();
    const words=position().comments.get(san)?.trim().split(/\s+/).length||0;
    // Allow time to see the arrow, plus about 200 words per minute to read.
    timer=setTimeout(()=>{next();schedule()},1400+300*words);
  }
  function toggle(){
    if(timer!==null)return pause();
    if(playButton.disabled||playButton.hidden)return;
    board.select(null);
    playButton.textContent='Pause';
    schedule();
  }
  playButton.onclick=toggle;
  function interrupt(e){
    if(e.target!==playButton||e.type==='wheel')pause();
  }
  document.addEventListener('pointerdown',interrupt,true);
  document.addEventListener('click',interrupt,true);
  document.addEventListener('wheel',interrupt,{passive:true});
  document.addEventListener('visibilitychange',()=>{if(document.hidden)pause()});
  document.addEventListener('keydown',e=>{
    if(lesson.hidden||e.target===search)return;
    if(e.key===' '&&!e.altKey&&!e.metaKey&&!e.ctrlKey&&!analyzing()){
      e.preventDefault();
      if(!e.repeat)toggle();
      return;
    }
    if(e.key!=='Enter'||e.target!==playButton)pause();
    if(e.altKey||e.metaKey||e.ctrlKey)return;
    const action={ArrowLeft:back,ArrowRight:next,Home:()=>jump(line,0),
      ArrowUp:()=>switchBranch(-1),ArrowDown:()=>switchBranch(1)}[e.key];
    if(action){e.preventDefault();action()}
  });
  return {show,hide};
}
