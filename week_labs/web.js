// 웹 제작 24주 로컬 코드 실험. node week_labs/web.js 1
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const crypto = require('node:crypto');

function w01() {
  const escape = s => String(s).replaceAll('&','&amp;').replaceAll('<','&lt;');
  const page = name => `<main><h1>${escape(name)}</h1><a href="/contact">문의</a></main>`;
  assert.match(page('지혁'), /<h1>지혁<\/h1>/);
  assert.ok(!page('<script>').includes('<script>'));
}
function w02() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(),'devlab-'));
  try { const file = path.join(dir,'index.html');fs.writeFileSync(file,'<!doctype html><title>첫 버전</title>');
    assert.match(fs.readFileSync(file,'utf8'),/첫 버전/);
  } finally {fs.rmSync(dir,{recursive:true,force:true});}
}
function w03() {
  const sha = text => crypto.createHash('sha256').update(text).digest('hex');
  assert.notEqual(sha('v1'),sha('v2'));
  assert.equal(sha('v1'),sha('v1'));
}
function w04() {
  const html = '<main><h1>내 작업</h1><section><h2>프로젝트</h2></section></main>';
  assert.ok(html.indexOf('<h1>') < html.indexOf('<h2>'));
  assert.ok(!html.includes('<div onclick='));
}
function w05() {
  const css = '.grid{display:grid;grid-template-columns:1fr 1fr}@media(max-width:600px){.grid{grid-template-columns:1fr}}';
  assert.match(css, /max-width:600px/);
  assert.match(css, /grid-template-columns:1fr\}/);
}
function w06() {
  const state={clicks:0}; const onClick=()=>{state.clicks+=1};
  onClick();onClick();assert.equal(state.clicks,2);
  assert.equal(typeof onClick,'function');
}
function w07() {
  const card = ({title,summary}) => ({tag:'article',heading:title,body:summary});
  const cards=[card({title:'A',summary:'설명'}),card({title:'B',summary:'다른 설명'})];
  assert.deepEqual(cards.map(c=>c.heading),['A','B']);
}
function w08() {
  const items=[{id:1,active:true},{id:2,active:false}];
  const visible=items.filter(x=>x.active);
  assert.deepEqual(visible.map(x=>x.id),[1]);
  assert.equal(items.length,2); // 필터는 원본 목록을 지우지 않는다.
}
function w09() {
  const slug='내 작업'; const route='/projects/'+encodeURIComponent(slug);
  assert.equal(decodeURIComponent(route.split('/').at(-1)),slug);
  assert.notEqual(route,'/projects/'+slug);
}
function w10() {
  const handler=(method,url)=>method==='GET'&&url==='/health'?[200,{ok:true}]:[404,{error:'not found'}];
  assert.deepEqual(handler('GET','/health'),[200,{ok:true}]);
  assert.equal(handler('POST','/health')[0],404);
}
function w11() {
  const projects=[{id:1,title:'A'},{id:2,title:'B'}];
  const queries=[{projectId:2,body:'문의'}];
  const linked=queries.map(q=>({...q,title:projects.find(p=>p.id===q.projectId)?.title}));
  assert.equal(linked[0].title,'B');assert.equal(projects.length,2);
}
function w12() {
  const validate=x=>typeof x.email==='string'&&/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(x.email)&&x.message?.length>5;
  assert.ok(validate({email:'a@b.com',message:'안녕하세요. 문의합니다.'}));
  assert.ok(!validate({email:'nope',message:'짧음'}));
}
function w13() {
  const edit=(role,item)=>role==='owner'?{...item,title:'수정'}:null;
  assert.equal(edit('owner',{title:'이전'}).title,'수정');
  assert.equal(edit('visitor',{title:'이전'}),null);
}
function w14() {
  const allow=(name,type)=>/\.(png|jpe?g)$/i.test(name)&&['image/png','image/jpeg'].includes(type);
  assert.ok(allow('photo.JPG','image/jpeg'));
  assert.ok(!allow('script.html','text/html'));
}
function w15() {
  const save=(old,version,next)=>old.version!==version?{error:'conflict'}:{version:version+1,value:next};
  assert.equal(save({version:2},1,'덮어쓰기').error,'conflict');
  assert.equal(save({version:2},2,'수정').version,3);
}
function w16() {
  const button={tag:'button',label:'문의하기',focusable:true};
  assert.equal(button.tag,'button');assert.ok(button.label&&button.focusable);
  assert.ok(!({tag:'div',label:''}).label); // 무의미한 클릭 영역을 찾는다.
}
function w17() {
  const sum=(a,b)=>a+b;
  for(const [a,b,expected] of [[1,2,3],[0,0,0],[-1,1,0]]) assert.equal(sum(a,b),expected);
}
function w18() {
  const checks={lint:true,test:false,build:true};
  assert.equal(Object.values(checks).every(Boolean),false); // 테스트 실패 시 배포 중지
}
function w19() {
  const config={origin:'https://example.invalid',secure:true};
  assert.equal(new URL(config.origin).protocol,'https:');
  assert.ok(config.secure);
}
function w20() {
  const requests=[{ms:20,ok:true},{ms:900,ok:false}];
  const errors=requests.filter(r=>!r.ok).length;
  assert.equal(errors,1);assert.ok(Math.max(...requests.map(r=>r.ms))>500);
}
function w21() {
  const scope={audience:'첫 방문자',action:'문의',proof:'휴대폰 360px 화면'};
  assert.ok(Object.values(scope).every(Boolean));
}
function w22() {
  const project={title:'브랜드 사이트',works:[{id:1,title:'첫 작업'}],contact:'/contact'};
  assert.equal(project.works.length,1);assert.equal(project.contact,'/contact');
}
function w23() {
  const feedback=[{task:'문의 위치 찾기',success:true},{task:'첫 작업 보기',success:false}];
  assert.deepEqual(feedback.filter(f=>!f.success).map(f=>f.task),['첫 작업 보기']);
}
function w24() {
  const handoff={start:'node week_labs/web.js 24',backup:'site-v1',rollback:'site-v0'};
  assert.ok(Object.values(handoff).every(Boolean));
  assert.notEqual(handoff.backup,handoff.rollback);
}

const week=Number(process.argv[2]);
if(!Number.isInteger(week)||week<1||week>24) throw Error('사용법: node week_labs/web.js 주차번호(1~24)');
const labs=[w01,w02,w03,w04,w05,w06,w07,w08,w09,w10,w11,w12,w13,w14,w15,w16,w17,w18,w19,w20,w21,w22,w23,w24];
labs[week-1]();
console.log(`웹 제작 WEEK ${String(week).padStart(2,'0')}: 정상·실패 경계 확인 통과`);
