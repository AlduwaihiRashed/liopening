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
    lesson.hidden=true;library.hidden=tabs.hidden=false;
    for(const b of tabs.children)b.setAttribute('aria-pressed',b.dataset.key===opening);
    list();scrollTo(0,0);
  }
  function hide(){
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
  function back(){
    if(!ply)return;
    game.undo();history.pop();ply--;render();
  }
  function next(){
    if(!line.moves[ply])return;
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
    const promotion=(line.moves[ply]?.match(/=([QRBN])/)?.[1]||'q').toLowerCase();
    let move;
    try{move=new Chess(game.fen()).move({from,to,promotion})}catch{return false}
    if(move.san===line.moves[ply])next();
    else{
      const branch=branches.find(b=>b.line.moves[b.ply]===move.san);
      if(!branch)return false;
      jump(branch.line,branch.ply+1);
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
  function render(jump=false){
    board.set(game,line.side,history.at(-1),jump);
    const san=line.moves[ply];
    $('#lesson-name').textContent=line.name;
    $('#sequence').innerHTML=notation(line.moves,ply);
    $('#back').disabled=!ply;
    $('#forward').disabled=!san;
    if(san){
      const move=new Chess(game.fen()).move(san);
      board.arrows([{from:move.from,to:move.to,kind:'lesson'}]);
      $('#move').textContent=(game.turn()==='w'?'White':'Black')+' · '+(Math.floor(ply/2)+1)+(ply%2?'... ':'. ')+san;
      $('#why').textContent=position().comments.get(san)||'No explanation yet';
    }else{
      $('#move').textContent='Line complete';
      $('#why').textContent=line.note||'Go back to review a move or choose another line.';
    }
    branches=choices();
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
  };
  $('#back').onclick=back;
  $('#forward').onclick=next;
  function switchBranch(direction){
    if(!branches.length)return;
    const paths=[...branches,{line,ply}].sort((a,b)=>a.line.n-b.line.n||a.ply-b.ply);
    const i=paths.findIndex(p=>p.line===line&&p.ply===ply);
    const branch=paths[(i+direction+paths.length)%paths.length];
    jump(branch.line,branch.ply);
  }
  document.addEventListener('keydown',e=>{
    if(lesson.hidden||e.target===search||e.altKey||e.metaKey||e.ctrlKey)return;
    const action={ArrowLeft:back,ArrowRight:next,Home:()=>jump(line,0),
      ArrowUp:()=>switchBranch(-1),ArrowDown:()=>switchBranch(1)}[e.key];
    if(action){e.preventDefault();action()}
  });
  return {show,hide};
}
