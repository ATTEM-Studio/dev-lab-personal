'use strict';
const KEY = 'devlab.personal.v1';
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s).replace(/[&<>"']/g, x => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
let db, state = {path:'automation',goal:'automation',level:'beginner',minutes:20, done:{}};
try { const saved=JSON.parse(localStorage.getItem(KEY)); if(saved && saved.done) state={...state,...saved}; } catch {}
let openWeek;
function save(){try{localStorage.setItem(KEY,JSON.stringify(state));return true;}catch{$('#status').textContent='이 브라우저에서는 진도를 저장할 수 없어요.';return false;}}
function draw(){
 if(!Object.hasOwn(db.tracks,state.path)) state.path='automation';
 const t=db.tracks[state.path], done=Array.isArray(state.done[state.path])?state.done[state.path]:[];
 $('#paths').innerHTML=Object.entries(db.tracks).map(([id,v])=>'<button type="button" data-track="'+id+'" aria-pressed="'+(id===state.path)+'">'+esc(v.title)+'</button>').join('');
 const next=t.weeks.findIndex((_,i)=>!done.includes(i)); const at=openWeek ?? (next<0?0:next);
 const starter={automation:'python personal/labs/starter.py automation', fullstack:'python personal/labs/starter.py fullstack', ax:'python personal/labs/starter.py ax'};
 $('#lesson').innerHTML='<div class="card"><h3>'+esc(t.title)+'</h3><p>'+esc(t.capstone)+'</p><small>자체 점검 '+done.length+'/'+t.weeks.length+'주 · 1주차에는 로컬 스타터 코드 제공 · 나머지는 설계·실습 안내</small></div>'+t.weeks.map(([topic,concept,lab,bug,gate],i)=>'<details class="'+(i===at?'current':'')+'" '+(i===at?'open':'')+'><summary>'+String(i+1).padStart(2,'0')+'주 · '+esc(topic)+(done.includes(i)?' ✓':'')+'</summary><p><b>개념</b> '+esc(concept)+'</p><p><b>실습</b> '+esc(lab)+'</p><p><b>실패 진단</b> '+esc(bug)+'</p><p><b>통과 증거</b> '+esc(gate)+'</p>'+(i===0?'<p>Codex 또는 터미널에서 <code>'+starter[state.path]+'</code></p>':'')+'<button type="button" data-week="'+i+'" '+(done.includes(i)?'':'class="primary"')+'>'+(done.includes(i)?'자체 점검 취소':'통과 증거 확인했어요')+'</button></details>').join('');
}
$('#intake').addEventListener('submit',e=>{
 e.preventDefault(); if(!db)return;
 const f=new FormData(e.currentTarget);
 state.goal=f.get('goal'); state.level=f.get('level');state.minutes=Number(f.get('minutes'));
 state.path=state.goal==='ax'&&state.level==='beginner'?'automation':state.goal;openWeek=undefined;
 if(save()) $('#status').textContent=(state.path!==state.goal?'목표는 AX로 저장했어요. 먼저 자동화 1주차의 CSV 기초를 해보세요. ':db.tracks[state.path].title+'부터 시작해요. ')+(state.minutes===20?'오늘은 핵심 개념과 첫 실행까지만.':state.minutes===45?'오늘은 첫 실행과 실패 입력 확인까지.':'오늘은 실패 재현과 통과 증거 정리까지.');
 draw();
});
$('#paths').addEventListener('click',e=>{const t=e.target.closest('[data-track]');if(!t||!Object.hasOwn(db.tracks,t.dataset.track))return;state.path=t.dataset.track;openWeek=undefined;save();draw();});
$('#lesson').addEventListener('click',e=>{const b=e.target.closest('[data-week]');if(!b)return;
 const i=Number(b.dataset.week), a=state.done[state.path]||[], adding=!a.includes(i);
 state.done[state.path]=adding?[...a,i]:a.filter(x=>x!==i);
 const next=db.tracks[state.path].weeks.findIndex((_,j)=>!state.done[state.path].includes(j));
 openWeek=adding&&next>=0?next:i;save();draw();
 $('#lesson details[open] summary')?.focus();
});
fetch('/personal/courses.json').then(r=>{if(!r.ok)throw Error();return r.json();}).then(data=>{
 db=data;const fields=$('#intake').elements;
 for(const [field,value] of Object.entries({goal:state.goal,level:state.level,minutes:state.minutes})) fields.namedItem(field).value=value;
 $('#tools').innerHTML=db.tools.map(([name,how,task,week])=>'<details><summary>'+esc(name)+'</summary><p><b>사용법</b> '+esc(how)+'</p><p><b>해볼 일</b> '+esc(task)+'</p><small>'+esc(week)+'</small></details>').join('');
 draw();
}).catch(()=>{$('#status').textContent='과정 정보를 불러오지 못했어요. 새로고침해 주세요.';});
