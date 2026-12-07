'use strict';
const $=s=>document.querySelector(s);
const escapeHtml=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const e=escapeHtml;
const paths={code:'<path d="m8 6-6 6 6 6m8-12 6 6-6 6m-3-15-3 18"/>',home:'<path d="m3 10 9-7 9 7v10H3zm6 10v-6h6v6"/>',book:'<path d="M3 4h6q3 0 3 3 0-3 3-3h6v15h-6q-3 0-3 2 0-2-3-2H3zm9 3v14"/>',chat:'<path d="M4 4h16v13H9l-5 4z"/><path d="M8 9h8m-8 4h5"/>',rank:'<path d="M3 20v-7h5v7m2 0V4h5v16m2 0v-10h4v10"/>',users:'<circle cx="9" cy="8" r="3"/><path d="M2 20v-2a7 7 0 0 1 14 0v2m1-14a3 3 0 0 1 0 6m2 2q3 1 3 5"/>',gear:'<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/>',xp:'<path d="m13 2-9 12h7l-1 8 10-13h-7z"/>',menu:'<path d="M3 6h18M3 12h18M3 18h18"/>',play:'<path d="m8 4 12 8-12 8z"/>',cube:'<path d="m12 2 9 5v10l-9 5-9-5V7zm-9 5 9 5 9-5m-9 5v10"/>',layers:'<path d="m12 3 10 5-10 5L2 8zm-9 10 9 5 9-5m-18 5 9 5 9-5"/>',check:'<path d="m4 12 5 5L20 6"/>',spark:'<path d="m13 3 2.2 6.8L22 12l-6.8 2.2L13 21l-2.2-6.8L4 12l6.8-2.2zM4 2v4M2 4h4"/>',chev:'<path d="m9 5 7 7-7 7"/>',close:'<path d="m5 5 14 14M19 5 5 19"/>',adjust:'<path d="M3 7h7m5 0h6M3 17h12m4 0h2"/><circle cx="12" cy="7" r="2"/><circle cx="17" cy="17" r="2"/>'};
const icon=name=>'<svg class="i" viewBox="0 0 24 24" aria-hidden="true">'+(paths[name]||paths.code)+'</svg>';
const botSvg=(label='DEV LAB 학습 로봇')=>'<svg class="devbot" viewBox="0 0 160 150" role="img" aria-label="'+e(label)+'"><path class="bot-antenna" d="M80 20V8"/><circle class="bot-dot" cx="80" cy="7" r="5"/><path class="bot-ear" d="M30 58H18v34h12m100-34h12v34h-12"/><rect class="bot-body" x="31" y="31" width="98" height="78" rx="18"/><rect class="bot-screen" x="47" y="48" width="66" height="43" rx="9"/><rect class="bot-eye" x="62" y="64" width="11" height="13" rx="3"/><rect class="bot-eye" x="87" y="64" width="11" height="13" rx="3"/><path class="bot-mouth" d="M68 84h24"/><path class="bot-leg" d="M55 110v25m50-25v25M44 136h21m30 0h21"/></svg>';
let state,weekTab=false,dialogs='login',saveChain=Promise.resolve(),toastTimer,feedback={},conversations={},pendingMentor=false;
const main=$('#content'),dlg=$('#dlg');
const names={week:'주차 수업',home:'학습 홈',curriculum:'커리큘럼',project:'최종 프로젝트',knowledge:'개발 지식 지도',mentor:'멘토 스튜디오',ranking:'랭킹',community:'커뮤니티',admin:'콘텐츠 관리',lesson:'실습실'};
function route(){let [key,num]=location.hash.slice(1).split('/');if(!names[key])key='home';const n=Number.parseInt(num,10)||0;return {key,day:Math.max(0,Math.min((key==='week'?state?.weeks.length:state?.lessons.length||1)-1,n))}}
function go(key){document.body.classList.remove('navopen');if(location.hash==='#'+key)render();else location.hash=key}
function toast(v){$('#toast').textContent=v;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('#toast').textContent='',2800)}
async function api(path,data){const r=await fetch('/api/'+path,data===undefined?{cache:'no-store'}:{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const v=await r.json();if(!r.ok||v.error)throw Error(v.error||'요청을 처리하지 못했어요.');return v}
async function fresh(){
 const next=await api('state');
 const pending=queuedDraft||savingDraft;
 const pendingEvidence=queuedEvidence||savingEvidence;
 const pendingCode=queuedCode||savingCode;
 const pendingWeek=queuedWeek||savingWeek;
 if(pendingWeek?.course===next.course)next.weekNotes[pendingWeek.week]={note:pendingWeek.note,done:pendingWeek.done};
 if(pendingCode?.course===next.course)next.codeDrafts[pendingCode.day]=pendingCode.code;
 if(pendingEvidence?.course===next.course)next.evidence[pendingEvidence.day]=pendingEvidence.body;
 if(pending?.course===next.course)next.draft=pending.draft;
 state=next;
}
function learningPath(){const start=state.course!=='cafe'?0:state.user.track==='웹 개발 경험자'?4:state.user.track==='AI 프로젝트 빌더'?8:0;return state.lessons.map((_,i)=>(start+i)%state.lessons.length)}
function nextDay(){const r=state.resumeDay;if(Number.isInteger(r)&&state.lessons[r]&&!state.progress[r]?.done)return r;return learningPath().find(i=>!state.progress[i]?.done)??0}
function number(i){return String(i+1).padStart(2,'0')}
function btnNav(key,ic){return '<button class="navbtn" data-go="'+key+'" '+(route().key===key||(route().key==='lesson'&&key==='curriculum')||(route().key==='week'&&key==='curriculum')||(route().key==='project'&&key==='curriculum')?'aria-current="page"':'')+'>'+icon(ic)+names[key]+'</button>'}
function head(tag,title,sub){return '<div class="pagehead"><div class="overline">'+tag+'</div><h1>'+e(title)+'</h1>'+(sub?'<p>'+e(sub)+'</p>':'')+'</div>'}
function completed(){return state.lessons.filter((_,i)=>state.progress[i]?.done).length}
function profileName(){return state.user.guest?'게스트 학습자':state.user.name}
function row(i){let l=state.lessons[i],done=state.progress[i]?.done;return '<button class="lessonrow" data-go="lesson/'+i+'"><span class="ico c'+i%3+'">'+icon(done?'check':['code','layers','cube'][i%3])+'</span><span><small>DAY '+number(i)+(done?' · 개념 확인':'')+'</small><b>'+e(l.title)+'</b></span><span class="trail">'+icon('chev')+'</span></button>'}
function render(){if(!state)return;let {key,day}=route(),u=state.user,n=profileName();
$('#rail').innerHTML='<button class="brand" data-go="home"><span class="mark">'+icon('code')+'</span>DEV LAB</button><div class="navgroup">WORKSPACE</div><nav>'+btnNav('home','home')+btnNav('curriculum','book')+btnNav('knowledge','layers')+btnNav('mentor','spark')+'</nav><div class="navgroup">COMMUNITY</div><nav>'+btnNav('ranking','rank')+btnNav('community','users')+(u.admin?btnNav('admin','adjust'):'')+'</nav><button class="profile" data-act="account"><span class="avatar">'+e(n.slice(0,1))+'</span><span><b>'+e(n)+'</b><small>'+e(u.track)+'</small></span>'+icon('gear')+'</button>';
$('#bar').innerHTML='<div class="barinner"><div class="bar-left"><button class="mobilemenu" data-act="menu" aria-label="메뉴 열기">'+icon('menu')+'</button><span class="crumb">워크스페이스 <i>/</i> <b>'+names[key]+'</b></span></div><button class="barchip" data-go="ranking">'+icon('xp')+e(u.xp)+' XP</button></div>';
$('#mobileNav').innerHTML='<button data-go="home" '+(key==='home'?'aria-current="page"':'')+'>'+icon('home')+'<span>홈</span></button><button data-go="curriculum" '+(key==='curriculum'||key==='project'||key==='lesson'||key==='week'?'aria-current="page"':'')+'>'+icon('book')+'<span>학습</span></button><button data-go="mentor" '+(key==='mentor'?'aria-current="page"':'')+'>'+icon('spark')+'<span>멘토</span></button><button data-go="community" '+(key==='community'?'aria-current="page"':'')+'>'+icon('users')+'<span>커뮤니티</span></button>';
let body;
if(key==='home')body=home();else if(key==='lesson')body=lesson(day);else if(key==='curriculum')body=curriculum();else if(key==='project')body=finalProject();else if(key==='week')body=weekLesson(day);else if(key==='knowledge')body=knowledge();else if(key==='mentor')body=mentor(day);else if(key==='ranking')body=ranking();else if(key==='community')body=community();else body=admin();
main.innerHTML='<div class="page">'+body+'</div>';document.title=names[key]+' · DEV LAB'}
const goals={
 web:['나만의 웹사이트 만들기','소개 페이지를 만들고 배포까지 연습해요.','code'],
 auto:['귀찮은 일 자동화하기','파일 정리 규칙에서 반복 업무 보고서까지 만들어요.','layers'],
 ops:['AI로 만든 서비스 관리하기','계정별 데이터 확인부터 백업 복구까지 연습해요.','gear'],
 cafe:['카페 업무 도구 만들기','주문과 매출을 기록하는 대시보드를 설계해요.','cube'],
 professional:['전문 개발자로 성장하기','웹·Java·Spring·SQL·Docker·AWS를 연결해요.','code'],
 ai:['AI 개발자로 성장하기','Python·데이터·RAG·에이전트·평가와 운영을 배워요.','spark']
};
function goalPicker(){
 return head('Learning workspace','무엇을 만들어보고 싶나요?','목표를 고르면 첫 실습이 바로 열려요. 나중에 다른 과정도 이어갈 수 있어요.')+'<div class="bot-welcome"><div class="bot-avatar">'+botSvg('목표 선택을 도와주는 DEV LAB 로봇')+'</div><div><strong>반가워요. 저는 DEV LAB 로봇이에요.</strong><p>지금 가장 만들고 싶은 것을 고르면 첫 실습부터 안내할게요.</p></div></div><div class="weeklist">'+Object.entries(goals).map(([key,[title,desc,ic]])=>'<button class="card goalcard" data-goal="'+key+'"><span class="ico">'+icon(ic)+'</span><h2>'+e(title)+'</h2><p>'+e(desc)+'</p></button>').join('')+'</div>'
}
const workbooks={
 web:{label:'내 소개 페이지',hint:'첫 줄에 이름, 다음 줄에 소개를 적어 보세요.',sample:'진혁의 작업실\n작은 가게의 마케팅을 돕습니다.'},
 auto:{label:'내 파일 정리 실험실',hint:'한 줄에 파일 이름 하나를 입력하세요. 확장자를 읽어 분류표를 만듭니다.',sample:'여행사진.JPG\n영수증.pdf\n회의메모.txt\n이름만있는파일'},
 ops:{label:'매장별 주문 조회 실험실',hint:'첫 줄은 조회할 매장, 다음 줄부터는 매장명 | 주문 내용입니다. 조회할 매장을 바꿔 결과를 비교하세요.',sample:'하단점\n하단점 | 소금빵 2개\n만덕점 | 커피 1잔'}
};
function workbook(){
 const spec=workbooks[state.course];if(!spec)return '';
 const draft=state.draft??spec.sample;
 return '<section class="card fields"><h2>'+e(spec.label)+'</h2><label>'+e(spec.hint)+'<textarea id="draft" rows="4" maxlength="3000">'+e(draft)+'</textarea></label><div class="output" id="live">'+previewDraft(draft)+'</div><div class="actions"><button class="smallbtn" data-act="export">결과물 다운로드</button><small id="draftstatus" role="status">과정별 작업 공간</small></div></section>'
}
function previewDraft(value){
 const [first='',...rest]=value.split('\n');
 if(state.course==='web')return '<h2>'+e(first)+'</h2><p>'+rest.map(e).join('<br>')+'</p>';
 if(state.course==='ops'){
 const rows=rest.map(v=>v.split('|')).filter(r=>r.length===2 && r[0].trim()===first.trim() && first.trim());
 return '<b>'+e(first)+' · 주문 '+rows.length+'건</b><ul>'+rows.map(r=>'<li>'+e(r[1])+'</li>').join('')+'</ul>'
 }
 const groups=new Map();
 for(const file of value.split('\n').map(v=>v.trim()).filter(Boolean)){
 const ext=file.match(/\.([^.]+)$/)?.[1].toLowerCase();
 const folder=['jpg','png','jpeg','webp'].includes(ext)?'사진':['txt','pdf','docx','xlsx','csv'].includes(ext)?'문서':'확인 필요';
 if(!groups.has(folder))groups.set(folder,[]);groups.get(folder).push(file)
 }
 return [...groups].map(([folder,files])=>'<strong>'+folder+'</strong><p>'+files.map(e).join(' · ')+'</p>').join('')||'파일 이름을 입력하세요.'
}
let draftTimer,queuedDraft,savingDraft,switchingGoal=false,evidenceTimer,queuedEvidence,savingEvidence;
function flushDraft(){
 clearTimeout(draftTimer);const data=queuedDraft;if(!data)return saveChain;queuedDraft=null;
 saveChain=saveChain.then(async()=>{
  savingDraft=data;
  try{
   await api('notebook',data);
   if(!queuedDraft&&$('#draftstatus'))$('#draftstatus').textContent='저장됨';
  }catch(err){
   if(!queuedDraft)queuedDraft=data;
   toast(err.message);
   if($('#draftstatus'))$('#draftstatus').textContent='저장 실패 · 다시 입력해 주세요.';
  }finally{savingDraft=null}
 });
 return saveChain
}
document.addEventListener('input',ev=>{
 if(ev.target.id!=='draft')return;
 state.draft=ev.target.value;$('#live').innerHTML=previewDraft(state.draft);
 queuedDraft={course:state.course,draft:state.draft};$('#draftstatus').textContent='저장 중…';clearTimeout(draftTimer);draftTimer=setTimeout(flushDraft,250)
});
document.addEventListener('focusout',ev=>{if(ev.target.id==='draft')flushDraft()});
function exportWork(){
 const draft=state.draft??workbooks[state.course]?.sample??'';
 let content,filename,type;
 if(state.course==='web'){
  const [title,...lines]=draft.split('\n');
  content='<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+e(title)+'</title><style>body{font:18px/1.6 system-ui,sans-serif;max-width:700px;margin:12vh auto;padding:24px;background:#f7f6ff;color:#241d39}h1{font-size:clamp(2rem,6vw,4rem)}a{color:#5135a2}</style><main><h1>'+e(title)+'</h1><p>'+lines.map(e).join('<br>')+'</p></main></html>';
  filename='my-website.html';type='text/html';
 }else if(state.course==='auto'){
  const names=draft.split('\n').map(x=>x.trim()).filter(Boolean);
  const escapeCsv=x=>'"'+String(x).replace(/^([=+@-])/,"'$1").replaceAll('"','""')+'"';
  content='파일 이름,분류 폴더\r\n'+names.map(x=>{
   const ext=x.match(/\.([^.]+)$/)?.[1].toLowerCase();
   const folder=['jpg','png','jpeg','webp'].includes(ext)?'사진':['txt','pdf','docx','xlsx','csv'].includes(ext)?'문서':'확인 필요';
   return [escapeCsv(x),escapeCsv(folder)].join(',');
  }).join('\r\n');
  filename='file-organizing-plan.csv';type='text/csv';
 }else{
  content='<!doctype html><html lang="ko"><meta charset="utf-8"><title>DEV LAB 프로젝트</title><main>'+$('#live').innerHTML+'</main></html>';
  filename='dev-lab-'+state.course+'.html';type='text/html';
 }
 const url=URL.createObjectURL(new Blob([content],{type:type+';charset=utf-8'}));
 const link=document.createElement('a');link.href=url;link.download=filename;link.click();
 setTimeout(()=>URL.revokeObjectURL(url),1000);
}

function home(){if(!state.chosen)return goalPicker();let i=nextDay(),l=state.lessons[i],count=completed(),total=state.lessons.length,pct=Math.round(count/total*100),path=learningPath(),start=Math.min(path.indexOf(i),Math.max(0,total-3)),p=state.finalProject;return head('Learning workspace','학습 대시보드','오늘의 실습과 나의 성장 기록을 한눈에 확인하세요.')+'<section class="hero"><div class="hero-copy"><div class="eyeline"><span class="dash"></span> TODAY’S LAB · DAY '+number(i)+'</div><h2>'+e(l.title)+'</h2><p>'+e(goals[state.course][0])+' · '+e(state.user.track)+'</p><button class="primary" data-go="lesson/'+i+'">'+icon('play')+(count===total?'실습 복습하기':state.progress[i]?'이어서 실습하기':'오늘의 실습 시작')+'</button></div><div class="art" aria-hidden="true"><div class="mesh"></div><div class="orbitdot"></div><div class="bot-hero">'+botSvg('오늘의 학습을 안내하는 DEV LAB 로봇')+'</div></div></section><div class="bot-welcome"><div class="bot-avatar">'+botSvg()+'</div><div><strong>'+ (count?'좋아요, '+count+'개 수업을 확인했어요.':'오늘 첫 실습을 같이 시작해요.')+'</strong><p>막히면 멘토에게 질문하고, 작은 결과부터 저장해 보세요.</p></div><button class="pale" data-go="mentor/'+i+'">힌트 보기</button></div><button class="project-home" data-go="project"><span><small>FINAL PROJECT · 24 WEEKS</small><b>'+e(p.title)+'</b><em>'+e(p.promise)+'</em></span><span class="trail">'+icon('chev')+'</span></button><div class="grid"><section class="card"><div class="cardhead"><h2>나의 학습 경로</h2><button class="linkbtn" data-go="curriculum">전체 보기</button></div>'+path.slice(start,start+3).map(j=>row(j)).join('')+'</section><div><section class="card"><div class="cardhead"><h2>학습 현황</h2><span class="mini">Lv. '+e(state.user.level)+'</span></div><div class="dashstat"><span class="ring" style="--pct:'+pct+'%"><b>'+pct+'%</b></span><div><div class="mini">개념 확인한 수업</div><div class="statnum">'+count+' <span class="muted">/ '+total+'개</span></div></div></div><div class="dots" aria-hidden="true">'+state.lessons.map((_,j)=>'<span class="dot '+(state.progress[j]?.done?'on':'')+'"></span>').join('')+'</div><div class="mini">14일 프로젝트 진도</div></section><button class="mentorcard" data-go="mentor/'+i+'"><span class="ico">'+icon('spark')+'</span><span><b>멘토에게 질문하기</b><small>현재 설정에 맞는 힌트를 받아보세요</small></span><span class="trail">'+icon('chev')+'</span></button></div></div>'}
const reviewLabels={draft:'관리자 검토 재요청 가능',submitted:'관리자 검토 대기',approved:'관리자 검토 승인',needs_revision:'관리자 보완 요청'};
function curriculum(){const p=state.finalProject;return head('Learning path','나의 커리큘럼',goals[state.course][1])+'<section class="project-callout"><div><div class="overline">FINAL PROJECT · 24 WEEKS</div><h2>'+e(p.title)+'</h2><p>'+e(p.promise)+'</p></div><button class="primary" data-go="project">완성 구조 보기</button></section><div class="actions"><button class="smallbtn" data-act="goals">학습 목표 변경</button><button class="smallbtn" data-act="track">'+icon('adjust')+e(state.user.track)+' · 변경</button></div><div class="tabs"><button data-act="days" class="'+(!weekTab?'sel':'')+'">초기 14일 실습</button><button data-act="weeks" class="'+(weekTab?'sel':'')+'">24주 로드맵</button></div>'+(weekTab?'<div class="weeklist">'+state.weeks.map((w,j)=>'<button class="card goalcard" data-go="week/'+j+'"><div class="overline">WEEK '+number(j)+(state.weekReviews?.[j]?' · '+e(reviewLabels[state.weekReviews[j].status]||''):(state.weekChecks?.[j]?' · 자체 점검 완료':state.weekNotes?.[j]?.done?' · 기록 완료':'' ))+'</div><h3>'+e(w.title)+'</h3><p class="muted">'+e(w.outcome)+'</p></button>').join('')+'</div>':'<div class="card">'+learningPath().map(i=>row(i)).join('')+'</div>')}
function finalProject(){const p=state.finalProject;if(!p)return head('Final project','준비 중','현재 과정의 최종 프로젝트를 불러오지 못했어요.');const phase=p.phases||[],milestones=p.milestones||[];return head('Final project · 24 weeks',p.title,p.promise)+'<div class="project-grid"><section class="card stack"><div class="overline">PRODUCT CONTRACT</div><h2>무엇을 만드는가</h2><p>'+e(p.userProblem)+'</p><div class="project-kv"><div><small>핵심 사용자 흐름</small><b>'+p.coreFlow.map(e).join(' → ')+'</b></div><div><small>사용자 역할</small><b>'+p.users.map(e).join(' · ')+'</b></div><div><small>기술 스택</small><b>'+p.stack.map(e).join(' · ')+'</b></div></div><h2>화면과 데이터</h2><p><b>화면</b> · '+p.screens.map(e).join(' · ')+'</p><p><b>도메인</b> · '+p.entities.map(e).join(' · ')+'</p><h2>최종 시연</h2><div class="chaptercallout"><p>'+e(p.finalGate.demo)+'</p></div></section><aside class="stack"><section class="card"><div class="overline">DELIVERY PLAN</div><h2>24주를 4단계로</h2><div class="phase-list">'+phase.map((v,j)=>'<div class="phase"><span class="phase-no">0'+(j+1)+'</span><div><b>'+e(v.name)+' · W'+v.weeks[0]+'–W'+v.weeks[v.weeks.length-1]+'</b><p>'+e(v.goal)+'</p><small>'+e(v.gate)+'</small></div></div>').join('')+'</div></section><section class="card"><h2>최종 통과 기준</h2><ul class="project-list">'+p.finalGate.acceptance.map(v=>'<li>'+e(v)+'</li>').join('')+'</ul><h2>제출물</h2><ul class="project-list">'+p.finalGate.artifacts.map(v=>'<li>'+e(v)+'</li>').join('')+'</ul></section></aside></div><section class="card project-milestones"><div class="cardhead"><div><div class="overline">SHIP EVERY WEEK</div><h2>주차별 제품 변경</h2></div><span class="mini">작은 변경 → 실행 증거 → 다음 위험</span></div><div class="milestone-grid">'+milestones.map(m=>'<article><span class="overline">WEEK '+String(m.week).padStart(2,'0')+'</span><h3>'+e(m.ship)+'</h3><p>'+e(m.gate)+'</p></article>').join('')+'</div></section>'}
function knowledge(){return head('Knowledge map','개발 지식 지도','막히는 개념을 찾아 예시를 읽고 직접 확인해 보세요.')+'<div class="stack">'+(state.knowledge||[]).map((v,j)=>'<details class="card knowledge"><summary><span class="overline">CONCEPT '+number(j)+'</span><h2>'+e(v.title)+'</h2><p class="muted">'+e(v.topics)+'</p></summary><p>'+e(v.concept)+'</p><pre>'+e(v.example)+'</pre><h3>직접 해보기</h3><p>'+e(v.exercise)+'</p><h3>스스로 확인하기</h3><p>'+e(v.check)+'</p></details>').join('')+'</div>'}
let codeTimer,queuedCode,savingCode;
function codeWorkshop(day){
 const lab=state.lessons[day].codeLab;
 if(!lab)return '';
 const code=state.codeDrafts?.[day]??lab.starter;
 return '<section class="card codework"><div class="overline">직접 코드 작성하기</div><h2>'+e(lab.prompt)+'</h2><p class="muted">input은 입력값입니다. solution 함수에서 결과를 return해 보세요. 실행하면 세 가지 입력에서 결과를 확인합니다.</p><details class="codehelp"><summary>코딩이 처음이라면 · 함수와 입력값 보기</summary><p>아래 코드는 입력된 수량에 3,000을 곱해 결과를 돌려줍니다. 코드 편집기에는 같은 이름의 solution 함수를 작성하세요. 입력은 문자열, 숫자, 목록 또는 객체일 수 있습니다.</p><pre>function solution(input) {\n  return input * 3000;\n}</pre><p>문자열 양끝 공백은 input.trim()으로 제거합니다. 목록은 input.filter(조건)으로 추리고 input.map(변환)으로 새 목록을 만듭니다. 막히면 먼저 입력 1개에서 원하는 결과를 직접 적고 공통 규칙을 찾으세요.</p></details><label>내 코드<textarea id="codeeditor" spellcheck="false" rows="8" maxlength="6000">'+e(code)+'</textarea></label><div class="actions"><button class="primary" data-act="runcode">실행하고 확인하기</button><button class="secondary" data-act="downloadcode">코드 다운로드</button><small id="codestatus" role="status">코드는 자동 저장됩니다.</small></div><div id="coderesult" aria-live="polite" class="coderesult">실행 결과가 여기에 표시됩니다.</div><details class="codehelp sectiongap"><summary>예시 풀이 확인하기</summary><pre>'+e(lab.solution)+'</pre><p>먼저 직접 풀고 예시와 내 코드를 비교해 보세요. 같은 결과를 내는 방법은 여러 가지입니다.</p></details></section>';
}
function flushCode(){
 clearTimeout(codeTimer);const data=queuedCode;if(!data)return saveChain;queuedCode=null;
 saveChain=saveChain.then(async()=>{
  savingCode=data;
  try{await api('code',data);if(!queuedCode&&$('#codestatus'))$('#codestatus').textContent='코드 저장됨';}
  catch(err){if(!queuedCode)queuedCode=data;toast(err.message);if($('#codestatus'))$('#codestatus').textContent='저장 실패 · 다시 입력해 주세요.';}
  finally{savingCode=null}
 });
 return saveChain;
}
document.addEventListener('input',ev=>{
 if(ev.target.id!=='codeeditor')return;
 let day=route().day;
 state.codeDrafts[day]=ev.target.value;
 queuedCode={course:state.course,day,code:ev.target.value};
 $('#codestatus').textContent='코드 저장 중…';
 clearTimeout(codeTimer);codeTimer=setTimeout(flushCode,300);
});
document.addEventListener('focusout',ev=>{if(ev.target.id==='codeeditor')flushCode()});
function downloadCode(){
 const editor=$('#codeeditor');if(!editor)return;
 flushCode();
 const url=URL.createObjectURL(new Blob([editor.value+'\n'],{type:'text/javascript;charset=utf-8'}));
 const link=document.createElement('a');link.href=url;link.download='dev-lab-'+state.course+'-day-'+number(route().day)+'.js';link.click();
 setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function runCode(){
 const lab=state.lessons[route().day].codeLab,editor=$('#codeeditor'),result=$('#coderesult');
 if(!lab||!editor||!result)return;
 flushCode();
 const code=editor.value,cases=lab.cases,nonce=crypto.randomUUID();
 const frame=document.createElement('iframe');
 frame.setAttribute('sandbox','allow-scripts');
 frame.setAttribute('aria-hidden','true');
 frame.style.display='none';
 const script=`window.addEventListener('message',event=>{
  const {nonce,code,cases}=event.data;
  try{
   const solution=new Function(code+'\\nreturn solution;')();
   if(typeof solution!=='function')throw Error('solution 함수를 작성해 주세요.');
   const outcomes=cases.map(test=>{
    const actual=solution(structuredClone(test.input));
    return {input:test.input,expected:test.expected,actual:JSON.parse(JSON.stringify(actual)),pass:JSON.stringify(actual)===JSON.stringify(test.expected)};
   });
   parent.postMessage({nonce,outcomes},'*');
  }catch(err){parent.postMessage({nonce,error:String(err.message).slice(0,240)},'*')}
 });`;
 frame.srcdoc='<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'unsafe-inline\' \'unsafe-eval\'; connect-src \'none\'; img-src \'none\'; form-action \'none\'"><script>'+script+'</scr'+'ipt>';
 document.body.append(frame);
 result.textContent='실행 중…';
 let timer;
 const cleanup=()=>{clearTimeout(timer);window.removeEventListener('message',receive);frame.remove()};
 const receive=event=>{
  if(event.source!==frame.contentWindow||event.data?.nonce!==nonce)return;
  cleanup();
  const data=event.data;
  if(data.error){result.textContent='코드를 확인해 주세요. '+data.error;return}
  result.innerHTML='<b>'+data.outcomes.filter(x=>x.pass).length+' / '+data.outcomes.length+'개 사례 통과</b>'+data.outcomes.map((x,i)=>'<div class="case '+(x.pass?'passed':'failed')+'"><b>입력 '+(i+1)+' · '+(x.pass?'통과':'다시 확인')+'</b><pre>입력 '+e(JSON.stringify(x.input))+'\n예상 '+e(JSON.stringify(x.expected))+'\n내 결과 '+e(JSON.stringify(x.actual))+'</pre></div>').join('');
 };
 window.addEventListener('message',receive);
 frame.addEventListener('load',()=>frame.contentWindow.postMessage({nonce,code,cases},'*'),{once:true});
 timer=setTimeout(()=>{cleanup();result.textContent='실행 시간이 길어 중지했습니다. 반복문과 종료 조건을 확인해 주세요.'},3000);
}

let queuedWeek,savingWeek,weekTimer;
function weekLesson(i){
 const w=state.weeks[i],lesson=w.lesson||{},record=state.weekNotes?.[i]||{},review=state.weekReviews?.[i];
 return head('Week '+number(i),w.title,w.outcome)+
 '<div class="labgrid"><div class="stack"><section class="card fields guide weekchapter"><div class="overline">주차 수업 · '+e(lesson.duration||'자율 학습')+'</div><h2>무엇을 배우나요?</h2><p>'+e(lesson.explanation||w.outcome)+'</p>'+(lesson.body?'<p>'+e(lesson.body)+'</p>':'')+'<h2>직접 만들 결과물</h2><div class="chaptercallout"><b>제출할 결과</b><p>'+e(lesson.deliverable||w.outcome)+'</p></div><h2>한 단계씩 따라 하기</h2><ol>'+(lesson.walkthrough||lesson.steps||[]).map(step=>'<li>'+e(step)+'</li>').join('')+'</ol>'+(lesson.example?'<h2>예제와 출발점</h2><pre class="weeksnippet">'+e(lesson.example)+'</pre>':'')+(lesson.deepDive?'<h2>작동 원리와 디버깅</h2><p>'+e(lesson.deepDive)+'</p>':'')+(lesson.lab?'<h2>이번 주 실행 코드</h2><p>아래 명령을 실습 파일이 들어 있는 폴더에서 실행하세요.</p><pre class="weeksnippet">'+e(lesson.lab.command)+'</pre><p class="muted">예상 출력: '+e(lesson.lab.expected)+'</p><details class="card"><summary>참고 코드 펼치기</summary><pre class="weeksnippet">'+e(lesson.lab.code)+'</pre></details><h2>고의로 실패시키기</h2><p>'+e(lesson.lab.experiment)+'</p><p class="muted">'+e(lesson.lab.scope)+'</p>':'')+'<h2>실패 사례를 먼저 시험하기</h2><p>'+e(lesson.pitfall||'정상 상황뿐 아니라 실패 입력을 시험하세요.')+'</p><h2>통과 기준</h2><div class="chaptercallout"><p>'+e(lesson.mastery||lesson.check||w.outcome)+'</p></div><p class="muted">실습 결과가 기준을 만족하는지 직접 확인하세요. 자체 점검은 본인의 실행 확인이며 자동 채점이나 역량 인증 결과가 아닙니다.</p><label>실행 명령·입력·결과·오류 해결 기록<textarea id="weeknote" rows="8" maxlength="6000" placeholder="예: 만든 파일 또는 화면 / 입력과 예상 결과 / 실제 결과 / 실패 사례 / 수정 후 다시 확인한 결과">'+e(record.note||'')+'</textarea></label><small id="weekstatus" role="status">작성 내용은 자동 저장됩니다.</small><div class="actions"><button class="secondary" data-go="curriculum">전체 커리큘럼</button></div></section></div><aside class="stack"><section class="card"><h2>학습 순서</h2><p>개념 이해 → 결과물 만들기 → 실패 입력 시험 → 기준 확인 → 기록</p>'+
 (lesson.dayReference?.length?'<p class="muted">이번 주와 연결된 14일 기초 실습</p>'+lesson.dayReference.map(j=>'<button class="lessonrow" data-go="lesson/'+j+'">Day '+number(j)+' · '+e(state.lessons[j].title)+'</button>').join(''):'')+
 '</section><section class="card"><h2>이 주차의 멘토</h2><p class="muted">현재 수업의 목표와 실패 사례를 함께 읽고 다음 실험을 제안합니다. AI 미연결 시 수업 힌트를 보여줍니다.</p><form id="weekMentorForm" class="fields"><label>막힌 부분을 적거나 바로 질문하기<textarea name="message" rows="3" maxlength="1500">어디서부터 시작해야 하나요?</textarea></label><div><button class="pale">이 수업으로 질문하기</button></div></form><div id="weekmentorresponse" class="feedback" role="status" hidden></div></section><section class="card"><h2>내가 직접 확인하기</h2><p id="selfcheckstatus" class="muted">'+(state.weekChecks?.[i]?'자체 점검 완료 · 기록을 고치면 다시 확인해요.':'관리자 없이 진행할 수 있어요. 실제로 실행한 결과를 확인하세요.')+'</p><form id="weekCheckForm" class="fields"><label class="checkline"><input type="checkbox" name="result" required> 결과물을 만들고 통과 기준과 비교했어요.</label><label class="checkline"><input type="checkbox" name="failure" required> 실패 입력을 직접 실행하고 결과를 기록했어요.</label><label class="checkline"><input type="checkbox" name="reproduced" required> 수정 후 다시 실행해 같은 결과를 확인했어요.</label><button class="primary" type="submit">자체 점검 완료</button><p class="mini">실행 입력·결과·실패 사례를 80자 이상 기록하세요. 체크는 본인이 확인한 사실이며 자동 채점이 아닙니다.</p></form></section><section class="card"><h2>선택: 관리자 피드백</h2><p id="reviewstatus" class="muted">'+(review?e(reviewLabels[review.status]):'아직 제출하지 않았어요.')+'</p>'+(review?.feedback?'<div class="feedback"><b>검토 의견</b><p>'+e(review.feedback)+'</p></div>':'')+(state.user.guest?'<p class="muted">관리자 피드백이 필요하면 계정을 만든 후 요청할 수 있어요. 자체 점검은 계정 없이 가능합니다.</p><button class="secondary" data-act="account">계정 만들기</button>':review?.status==='approved'||review?.status==='submitted'?'':'<button class="secondary" data-act="weeksubmit">검토 요청하기</button><p class="mini">관리자가 운영되는 공간에서만 답변을 받을 수 있어요. 학습 진행에는 필요하지 않습니다.</p>')+'</section><section class="card"><h2>직접 실행하는 실습 키트</h2><p>프로젝트 출발점·24주 코드·교재가 한 파일에 들어 있습니다. 압축을 풀고 README를 따라 하세요.</p><div class="actions"><a class="secondary" href="/kits/'+e(state.course)+'" download>프로젝트·24주 코드 한 번에 받기</a><a class="secondary" href="/books/'+e(state.course)+'" download>24주 전체 교재 받기</a><a class="secondary" href="/labs/'+e(state.course)+'" download>24주 실행 코드 받기</a></div></section><section class="card"><h2>다음 주</h2>'+(i<state.weeks.length-1?'<button class="pale" data-go="week/'+(i+1)+'">'+e(state.weeks[i+1].title)+'</button>':'<p>전체 과정의 마지막 주차입니다.</p>')+'</section></aside></div>';
}
function flushWeek(){
 clearTimeout(weekTimer);const data=queuedWeek;if(!data)return saveChain;queuedWeek=null;
 saveChain=saveChain.then(async()=>{
  savingWeek=data;
  try{await api('week',data);if(!queuedWeek&&$('#weekstatus'))$('#weekstatus').textContent='주차 기록 저장됨';}
  catch(err){if(!queuedWeek)queuedWeek=data;toast(err.message);if($('#weekstatus'))$('#weekstatus').textContent='저장 실패 · 다시 입력해 주세요.';}
  finally{savingWeek=null}
 });
 return saveChain;
}
document.addEventListener('input',ev=>{
 if(ev.target.id!=='weeknote')return;
 const week=route().day;
 state.weekNotes[week]={note:ev.target.value,done:state.weekNotes[week]?.done||false};
 if(state.weekChecks?.[week]){delete state.weekChecks[week];if($('#selfcheckstatus'))$('#selfcheckstatus').textContent='내용이 바뀌어 다시 확인이 필요해요.'}
 if(state.weekReviews?.[week] && state.weekReviews[week].status!=='draft'){
  state.weekReviews[week].status='draft';
  if($('#reviewstatus'))$('#reviewstatus').textContent='내용이 바뀌어 다시 검토가 필요해요.';
 }
 queuedWeek={course:state.course,week,note:ev.target.value,done:state.weekNotes[week].done};
 $('#weekstatus').textContent='저장 중…';clearTimeout(weekTimer);weekTimer=setTimeout(flushWeek,300)
});
document.addEventListener('focusout',ev=>{if(ev.target.id==='weeknote')flushWeek()});

function guidedLesson(day){
 const lesson=state.lessons[day],guide=lesson.guide;
 if(!guide)return '';
 return '<section class="card fields guide"><div class="overline">오늘 배울 내용</div><p>'+e(guide.explanation)+'</p><h2>직접 해보기</h2><p>'+e(guide.task)+'</p><h2>스스로 확인하기</h2><p>'+e(guide.criterion)+'</p><label>내가 해본 내용과 결과<textarea id="evidence" rows="4" maxlength="4000" placeholder="과제를 시도하고 관찰한 결과를 짧게 기록하세요.">'+e(state.evidence?.[day]||'')+'</textarea></label><small id="evidencestatus" role="status">작성 내용은 자동 저장됩니다.</small></section>'
}
function flushEvidence(){
 clearTimeout(evidenceTimer);const data=queuedEvidence;if(!data)return saveChain;queuedEvidence=null;
 saveChain=saveChain.then(async()=>{
  savingEvidence=data;
  try{await api('evidence',data);if(!queuedEvidence&&$('#evidencestatus'))$('#evidencestatus').textContent='저장됨';}
  catch(err){if(!queuedEvidence)queuedEvidence=data;toast(err.message);if($('#evidencestatus'))$('#evidencestatus').textContent='저장 실패 · 다시 입력해 주세요.';}
  finally{savingEvidence=null}
 });
 return saveChain;
}
document.addEventListener('input',ev=>{
 if(ev.target.id!=='evidence')return;
 const day=route().day;
 state.evidence[day]=ev.target.value;
 queuedEvidence={course:state.course,day,body:ev.target.value};
 $('#evidencestatus').textContent='저장 중…';
 clearTimeout(evidenceTimer);evidenceTimer=setTimeout(flushEvidence,300);
});
document.addEventListener('focusout',ev=>{if(ev.target.id==='evidence')flushEvidence()});
function diagram(day,setting){if(state.course!=='cafe')return '';
  if(day===0){
    const nodes=[['code','브라우저'],['layers','서버'],['cube','데이터베이스']];
    return '<div class="flowgraphic" aria-label="주문 처리 위치">'+nodes.map(([ic,title],j)=>'<span class="flownode '+(j<=setting?'lit':'')+'">'+icon(ic)+'<b>'+title+'</b></span>').join('')+'</div>';
  }
  if(day===1){
    let count=[1,2,5][setting];
    return '<div class="quantitygraphic" aria-label="판매 수량 '+count+'개">'+Array.from({length:5},(_,j)=>'<span class="'+(j<count?'lit':'')+'">'+icon('cube')+'</span>').join('')+'</div>';
  }
  if(day===3){
    return '<div class="cardgraphic cols'+(setting+1)+'" aria-label="'+(setting+1)+'열 카드 배치">'+['주문','매출','재고'].map(v=>'<span>'+icon('layers')+v+'</span>').join('')+'</div>';
  }
  return '';
}
function lesson(i){let l=state.lessons[i],p=state.progress[i]||{},idx=p.setting??0;return head('Interactive lab · Day '+number(i),l.title,'설정을 바꿔 결과를 관찰한 뒤 이해도 질문에 답해 보세요.')+'<div class="labgrid"><div class="stack">'+guidedLesson(i)+codeWorkshop(i)+workbook()+'<section class="card"><h2>'+e(l.lab.label)+'</h2><p>'+e(l.concept)+'</p><div class="picks">'+l.lab.values.map((v,j)=>'<button class="pick '+(idx===j?'sel':'')+'" aria-pressed="'+(idx===j)+'" data-setting="'+j+'">'+e(v)+'</button>').join('')+'</div>'+diagram(i,idx)+'<div class="output" aria-live="polite"><small>실행 결과</small>'+e(l.lab.outputs[idx])+'</div></section><section class="card"><div class="overline">Knowledge check</div><h2>'+e(l.question)+'</h2><div class="answers">'+l.options.map((v,j)=>'<button class="pick '+(p.choice===j?'sel':'')+'" aria-pressed="'+(p.choice===j)+'" data-choice="'+j+'">'+(j+1)+'. '+e(v)+'</button>').join('')+'</div>'+(feedback[i]||p.done?'<div class="feedback" role="status">'+e(feedback[i]||'개념 확인을 마쳤어요. 코딩 과제 결과도 확인해 보세요.')+'</div>':'')+'<div class="actions"><button class="primary" data-act="submit" '+(p.choice==null?'disabled':'')+'>답 확인하기</button>'+(p.done?'<button class="secondary" data-go="'+(i<state.lessons.length-1?'lesson/'+(i+1):'home')+'">'+(i<state.lessons.length-1?'다음 실습':'학습 홈')+'</button>':'')+'</div></section></div><aside class="stack"><section class="card mentor-card"><div class="mentor-character">'+botSvg('실습 힌트를 주는 DEV LAB 로봇')+'</div><div class="eyeline">'+icon('spark')+' LAB MENTOR</div><h2 class="sectiongap">실습 도우미</h2><p class="muted">'+e(state.user.track==='개발 기초'?l.hint:'설정별 결과가 달라지는 이유를 직접 설명해 보세요.')+'</p><button class="pale" data-go="mentor/'+i+'">이 실습 질문하기</button></section><span class="mini" id="saved" aria-live="polite">'+(state.progress[i]?'진도가 저장되었어요.':'선택한 내용은 자동으로 저장돼요.')+'</span></aside></div>'}
function mentor(i){let log=conversations[i]||[];return head('Mentor studio','멘토 스튜디오','학습 중인 실습과 설정을 함께 전달해요. AI 미연결 시 교안의 힌트를 제공해요.')+'<section class="card stack"><div class="mentor-intro"><div class="mentor-character">'+botSvg('멘토 스튜디오의 DEV LAB 로봇')+'</div><div><b>지금 막힌 지점을 말해 주세요.</b><p class="muted">현재 실습과 선택한 설정을 자동으로 함께 전달합니다.</p></div></div><label>질문할 실습<select data-select="mentor">'+state.lessons.map((l,j)=>'<option value="'+j+'" '+(j===i?'selected':'')+'>Day '+number(j)+' · '+e(l.title)+'</option>').join('')+'</label><div class="chatlog">'+(log.length?log.map(m=>'<div class="bubble '+(m.me?'me':'')+'"><strong>'+ (m.me?'나':e(m.label||'실습 멘토'))+'</strong><br>'+e(m.text)+'</div>').join(''):'<div class="bubble">'+e(state.lessons[i].hint)+'</div>')+'</div><form class="fields" id="askForm"><label>멘토에게 질문<textarea name="message" required maxlength="1500" placeholder="어떤 부분이 궁금한가요?"></textarea></label><div class="actions"><button class="primary" '+(pendingMentor?'disabled':'')+'>'+(pendingMentor?'답변 작성 중…':'질문 보내기')+'</button><button type="button" class="secondary" data-go="lesson/'+i+'">실습으로 돌아가기</button></div></form></section>'}
function chatPrompt(){const r=route();const base='나는 DEV LAB에서 개발을 배우는 학습자입니다. 당신은 시니어 개발자 멘토입니다. 정답을 대신 완성하지 말고, 원인→확인할 가설→다음 실험 순서로 한국어로 설명해 주세요. 현재 학습자의 수준에 맞춰 한 번에 한 단계만 안내해 주세요.\n\n';if(r.key==='week'){const w=state.weeks[r.day],l=w.lesson||{};return base+'과정: '+goals[state.course][0]+'\n주차: '+(r.day+1)+'주차 · '+w.title+'\n목표: '+(l.task||w.outcome)+'\n통과 기준: '+(l.mastery||l.check||'')+'\n실패 사례: '+(l.pitfall||'')+'\n학습자가 기록한 내용: '+(state.weekNotes?.[r.day]?.note||'(아직 없음)')+'\n\n이 주차의 다음 실험을 함께 시작해 주세요.'}const l=state.lessons[r.day]||state.lessons[0];return base+'과정: '+goals[state.course][0]+'\n차시: DAY '+number(r.day)+' · '+l.title+'\n개념: '+(l.concept||'')+'\n힌트: '+(l.hint||'')+'\n학습자가 작성한 결과: '+(state.evidence?.[r.day]||'(아직 없음)')+'\n\n이 실습에서 제가 직접 확인해야 할 다음 행동을 제안해 주세요.'}
async function openChatGPT(){const prompt=chatPrompt();let copied=false;try{if(navigator.clipboard?.writeText){await navigator.clipboard.writeText(prompt);copied=true}}catch{}const url='https://chatgpt.com/?q='+encodeURIComponent(prompt);const tab=window.open(url,'_blank','noopener,noreferrer');if(tab){toast(copied?'ChatGPT를 열었어요. 자동 입력이 안 되면 붙여넣어 주세요.':'ChatGPT를 열었어요. 아래 맥락을 붙여넣으면 바로 이어집니다.')}else{toast(copied?'팝업이 차단됐어요. 클립보드에 복사된 맥락을 ChatGPT에 붙여넣어 주세요.':'팝업이 차단됐어요. 다시 시도해 주세요.')}}
function ranking(){let a=levelFilter?state.ranking.filter(x=>Math.floor(x.xp/300)+1===state.user.level):state.ranking;return head('Growth board','성장 랭킹','실습을 완료하며 쌓은 경험치로 학습자들의 성장을 확인해요.')+'<div class="tabs"><button data-act="allranks" class="'+(!levelFilter?'sel':'')+'">전체 랭킹</button><button data-act="levelranks" class="'+(levelFilter?'sel':'')+'">같은 레벨</button></div><section class="card"><div class="cardhead"><h2>학습자 순위</h2><span class="barchip">'+icon('xp')+'내 경험치 '+e(state.user.xp)+'</span></div>'+(a.length?a.map((r,j)=>'<div class="rank"><span class="rankno">'+(j+1)+'</span><span class="avatar">'+e(r.name.slice(0,1))+'</span><b>'+e(r.name)+'</b><strong>'+e(r.xp)+' XP</strong></div>').join(''):'<p class="muted">이 순위에 표시할 학습자가 아직 없어요.</p>')+'</section>'}
function community(){return head('Community','학습 커뮤니티','실습에서 발견한 점과 막혔던 부분을 학습자들과 공유하세요.')+'<div class="stack"><section class="card"><form class="fields" id="postForm"><label>학습 노트 공유<textarea name="body" required maxlength="1000" placeholder="오늘 배운 내용을 남겨보세요.">'+e(draftPost)+'</textarea></label><div><button class="primary">게시하기</button></div></form></section>'+(state.posts.length?state.posts.map(p=>'<article class="card post"><div class="row"><span class="avatar">'+e(p.name.slice(0,1))+'</span><b>'+e(p.name)+'</b></div><p>'+e(p.body)+'</p></article>').join(''):'<div class="card muted">첫 학습 노트를 기다리고 있어요.</div>')+'</div>'}
function admin(){if(!state.user.admin)return head('Workspace','접근 권한이 필요해요','관리자 계정으로 로그인해 주세요.');let l=state.lessons[0],queue=state.reviewQueue||[];return head('Workspace admin','교육 콘텐츠 관리','실습 콘텐츠를 수정하고 제출된 주차 과제를 검토하세요.')+'<div class="stack"><form id="contentForm" class="card fields"><h2>초기 실습 콘텐츠</h2><label>실습 선택<select name="day" data-select="admin">'+state.lessons.map((l,i)=>'<option value="'+i+'">Day '+number(i)+' · '+e(l.title)+'</option>').join('')+'</select></label><label>제목<input name="title" required value="'+e(l.title)+'"></label><label>개념 설명<textarea name="concept" required>'+e(l.concept)+'</textarea></label><div><button class="primary">변경 사항 저장</button></div></form><section class="card stack"><h2>주차 과제 검토 · '+queue.length+'건</h2>'+(queue.length?queue.map(v=>'<article class="reviewitem"><div class="overline">'+e(goals[v.course]?.[0]||v.course)+' · WEEK '+number(v.week)+'</div><h3>'+e(v.name)+' · '+e(v.title)+'</h3><div class="chaptercallout"><b>통과 기준</b><p>'+e(v.mastery)+'</p></div><p class="reviewnote">'+e(v.note)+'</p><form class="fields reviewForm"><input type="hidden" name="user" value="'+v.user+'"><input type="hidden" name="course" value="'+e(v.course)+'"><input type="hidden" name="week" value="'+v.week+'"><label>구체적인 검토 의견<textarea name="feedback" required minlength="15" maxlength="2000" placeholder="통과한 근거 또는 다시 시험할 입력과 기대 결과를 적으세요."></textarea></label><div class="actions"><button class="primary" type="submit" value="approved">기준 통과 승인</button><button class="secondary" type="submit" value="needs_revision">보완 요청</button></div></form></article>').join(''):'<p class="muted">검토를 기다리는 과제가 없어요.</p>')+'</section></div>'}
const tracks=['개발 기초','웹 개발 경험자','AI 프로젝트 빌더'];
let draftPost='',levelFilter=false;
function openDialog(title,body){$('#dialogBody').innerHTML='<div class="between"><h2>'+e(title)+'</h2><button class="xbtn" data-act="close" aria-label="닫기">'+icon('close')+'</button></div>'+body;if(!dlg.open)dlg.showModal()}
function trackDialog(){openDialog('나의 학습 수준','<p class="muted">현재 경험에 맞춰 추천 실습 순서가 달라져요. 언제든 바꿀 수 있어요.</p><form class="fields" id="trackForm"><label>시작 수준<select name="track">'+tracks.map(t=>'<option '+(state.user.track===t?'selected':'')+'>'+t+'</option>').join('')+'</select></label><button class="primary">학습 경로 적용</button></form>')}
function account(mode='register'){if(!state.user.guest){openDialog('나의 계정','<p>'+e(state.user.name)+' · Lv. '+e(state.user.level)+' · '+e(state.user.xp)+' XP</p><div class="actions"><button class="pale" data-act="track">학습 수준 변경</button><button class="secondary" data-act="logout">로그아웃</button></div>');return}
dialogs=mode;openDialog(mode==='login'?'로그인':'학습 계정 만들기','<p class="muted">'+(mode==='login'?'기존 계정의 학습 기록을 이어가세요.':'지금까지 쌓은 진도를 계정에 그대로 보관해요.')+'</p><form id="authForm" class="fields"><label>사용자 이름<input name="name" required minlength="2" maxlength="24" autocomplete="username" placeholder="2자 이상"></label><label>비밀번호<input name="password" type="password" required minlength="8" maxlength="128" autocomplete="'+(mode==='login'?'current-password':'new-password')+'" placeholder="8자 이상"></label><span class="error" role="alert"></span><button class="primary">'+(mode==='login'?'로그인':'계정 만들기')+'</button></form><div class="actions sectiongap"><button class="linkbtn" data-act="'+(mode==='login'?'register':'login')+'">'+(mode==='login'?'새 계정 만들기':'기존 계정으로 로그인')+'</button><button class="linkbtn" data-act="track">학습 수준 변경</button></div>')}
function saveProgress(data){const day=route().day,course=state.course;flushDraft();flushEvidence();flushCode();const s=$('#saved');if(s)s.textContent='저장 중…';saveChain=saveChain.then(async()=>{const r=await api('progress',{day,course,...data});if(data.submit)feedback[day]=r.correct?'정답이에요! 개념 확인 기록을 저장했어요. 코드 과제도 실행해 보세요.':'한 번 더 생각해 보세요. '+state.lessons[day].hint;else if(data.choice!==undefined)delete feedback[day];await fresh();if(route().key==='lesson'&&route().day===day)render()}).catch(err=>{toast(err.message);if($('#saved'))$('#saved').textContent='저장에 실패했어요. 다시 선택해 주세요.'});return saveChain}
function resetMemory(){feedback={};conversations={};draftPost=''}
document.addEventListener('click',async ev=>{const b=ev.target.closest('button');if(!b){if(ev.target.id==='shade')document.body.classList.remove('navopen');return}
if(b.dataset.goal){
 if(switchingGoal)return;
 switchingGoal=true;
 try{
  await flushDraft();await flushEvidence();await flushCode();await flushWeek();
  if(queuedEvidence)throw Error('실습 기록을 저장한 후 목표를 변경해 주세요.');
  if(queuedDraft)throw Error('작업 내용 저장 후 목표를 변경해 주세요.');
  await api('goal',{course:b.dataset.goal});
  resetMemory();await fresh();dlg.close();go('lesson/'+nextDay());
 }catch(err){toast(err.message)}
 finally{switchingGoal=false}
 return
}
if(b.dataset.go!==undefined){go(b.dataset.go);return}
if(b.dataset.setting!==undefined){saveProgress({setting:Number(b.dataset.setting)});return}
if(b.dataset.choice!==undefined){saveProgress({choice:Number(b.dataset.choice)});return}
const a=b.dataset.act;if(!a)return;
try{switch(a){case 'weeksubmit':{const week=route().day,note=$('#weeknote')?.value||'';queuedWeek={course:state.course,week,note,done:true};await flushWeek();if(queuedWeek)throw Error('기록 저장에 실패했어요. 다시 시도해 주세요.');await api('week-submit',{course:state.course,week:route().day});await fresh();render();toast('선택 검토를 요청했어요. 관리자 운영 공간에서만 답변이 옵니다.');break}case 'runcode':runCode();break;case 'downloadcode':downloadCode();break;case 'goals':openDialog('학습 목표 선택',goalPicker());break;case 'export':exportWork();break;case 'allranks':case 'levelranks':levelFilter=a==='levelranks';render();break;case 'menu':document.body.classList.toggle('navopen');break;case 'account':account();break;case 'login':case 'register':account(a);break;case 'close':dlg.close();break;case 'track':trackDialog();break;case 'weeks':case 'days':weekTab=a==='weeks';render();break;case 'submit':saveProgress({submit:true});break;case 'logout':await flushDraft();await flushEvidence();await flushCode();await flushWeek();if(queuedEvidence)throw Error('실습 기록을 다시 저장한 후 시도해 주세요.');if(queuedDraft)throw Error('작업 내용을 다시 저장한 후 시도해 주세요.');await api('logout',{});resetMemory();await fresh();dlg.close();go('home');render();toast('로그아웃했어요.');break;case 'reload':await initialize();break}}catch(err){toast(err.message)}});
document.addEventListener('click',ev=>{if(ev.target.closest('[data-act="chatgpt"]'))openChatGPT()});
document.addEventListener('change',ev=>{let el=ev.target;if(el.dataset.select==='mentor')go('mentor/'+el.value);if(el.dataset.select==='admin'){const l=state.lessons[Number(el.value)],f=el.form;f.elements.title.value=l.title;f.elements.concept.value=l.concept}});
document.addEventListener('input',ev=>{if(ev.target.form?.id==='postForm')draftPost=ev.target.value});
document.addEventListener('submit',async ev=>{const f=ev.target;if(!f.matches('form'))return;ev.preventDefault();const d=Object.fromEntries(new FormData(f)),b=f.querySelector('button[type=submit],button.primary');if(b?.disabled)return;if(b)b.disabled=true;
try{if(f.id==='authForm'){await flushDraft();await flushEvidence();await flushCode();await flushWeek();if(queuedEvidence)throw Error('실습 기록을 다시 저장한 후 시도해 주세요.');if(queuedDraft)throw Error('작업 내용을 다시 저장한 후 시도해 주세요.');await api(dialogs,d);let retained=dialogs==='register'?draftPost:'';resetMemory();draftPost=retained;await fresh();dlg.close();render();if($('#postForm'))$('#postForm').elements.body.value=draftPost;toast('계정에 연결했어요.')}
else if(f.id==='trackForm'){await api('profile',d);await fresh();dlg.close();render();toast('추천 학습 경로를 변경했어요.')}
else if(f.id==='postForm'){if(state.user.guest){account();return}await api('post',d);draftPost='';await fresh();render();toast('학습 노트를 공유했어요.')}
else if(f.id==='contentForm'){await api('content',{...d,course:state.course,day:Number(d.day)});await fresh();render();const sel=$('[data-select="admin"]');sel.value=d.day;sel.dispatchEvent(new Event('change',{bubbles:true}));toast('콘텐츠를 저장했어요.')}
else if(f.id==='weekCheckForm'){const week=route().day,note=$('#weeknote')?.value||'';queuedWeek={course:state.course,week,note,done:false};await flushWeek();if(queuedWeek)throw Error('기록 저장에 실패했어요. 다시 시도해 주세요.');await api('week-check',{course:state.course,week,result:d.result==='on',failure:d.failure==='on',reproduced:d.reproduced==='on'});await fresh();render();toast('직접 확인한 실습으로 기록했어요.');}
else if(f.id==='weekMentorForm'){const week=route().day;const r=await api('week-mentor',{course:state.course,week,message:d.message.trim()||'어디서부터 시작해야 하나요?'});const out=$('#weekmentorresponse');if(out&&route().key==='week'&&route().day===week){out.hidden=false;out.textContent=(r.mode==='ai'?'AI 멘토 · ':'수업 힌트 · ')+r.reply}}
else if(f.matches('.reviewForm')){await api('week-review',{user:Number(d.user),course:d.course,week:Number(d.week),status:ev.submitter.value,feedback:d.feedback});await fresh();render();toast('검토 의견을 전달했어요.')}
else if(f.id==='askForm'){let day=route().day;if(!d.message.trim()||pendingMentor)return;pendingMentor=true;let thread=conversations[day]??=[];let msg={me:true,text:d.message};thread.push(msg);render();try{const r=await api('mentor',{day,course:state.course,message:d.message});thread.push({text:r.reply,label:r.mode==='ai'?'AI 시니어 멘토':r.mode==='fallback'?'실습 힌트 · AI 연결 지연':'실습 힌트'})}catch(err){thread.pop();throw err}finally{pendingMentor=false;if(route().key==='mentor'){render();const box=$('.chatlog');if(box)box.scrollTop=box.scrollHeight}}}
}catch(err){let msg=f.querySelector('[role=alert]');if(msg)msg.textContent=err.message;else toast(err.message)}finally{if(b)b.disabled=false}});
window.addEventListener('hashchange',()=>{document.body.classList.remove('navopen');render();syncChatGPTButton();window.scrollTo(0,0);main.focus({preventScroll:true})});
document.addEventListener('keydown',ev=>{if(ev.key==='Escape')document.body.classList.remove('navopen')});
function syncChatGPTButton(){let button=document.querySelector('#chatgptQuick');const active=['lesson','week','mentor'].includes(route().key);if(!button){button=document.createElement('button');button.id='chatgptQuick';button.className='chatgpt-quick';button.type='button';button.dataset.act='chatgpt';button.textContent='ChatGPT에서 이어가기';document.body.append(button)}button.hidden=!active}
async function initialize(){try{await fresh();render();syncChatGPTButton()}catch(err){main.innerHTML='<div class="page"><h1>학습 공간을 열지 못했어요</h1><p>'+e(err.message)+'</p><button class="primary" data-act="reload">다시 시도</button></div>'}}
initialize();
