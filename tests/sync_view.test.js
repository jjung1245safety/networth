const { createSync } = require("../js/sync.js");
let n=0,bad=0;const ok=(t,c,x)=>{n++;if(!c)bad++;console.log((c?"PASS ":"FAIL ")+t+(x!==undefined?" | "+x:""));};
function mem(){ const m={}; return { getItem:k=>k in m?m[k]:null, setItem:(k,v)=>{m[k]=String(v)}, removeItem:k=>{delete m[k]} }; }
function b64(o){ return Buffer.from(JSON.stringify(o)).toString("base64"); }
function fakeGit(){
  const g={ file:null, sha:null, puts:0, gets:0, pushPerm:true };
  g.fetch=async (u,i)=>{
    const m=(i&&i.method)||"GET";
    const R=(st,b)=>({ok:st>=200&&st<300,status:st,headers:{get:()=>null},json:async()=>b});
    if(!u.includes("/contents/")) return R(200,{private:true,permissions:{push:g.pushPerm}});
    if(m==="GET"){ g.gets++; return g.file?R(200,{sha:g.sha,content:b64(g.file)}):R(404,{message:"Not Found"}); }
    if(m==="PUT"){ g.puts++; if(!g.pushPerm) return R(403,{message:"Resource not accessible"}); const b=JSON.parse(i.body);
      if(g.sha && b.sha!==g.sha) return R(409,{message:"sha"}); g.file=JSON.parse(Buffer.from(b.content,"base64").toString()); g.sha="s"+(g.puts); return R(200,{content:{sha:g.sha}}); }
  };
  g.remoteWrite=(data)=>{ g.file={app:"networth",schema:2,data}; g.sha="r"+Math.random(); };
  return g;
}
const mk=(g,st)=>createSync({fetch:g.fetch,storage:st,debounceMs:0,setTimeout:(f)=>{setImmediate(f);return 1},clearTimeout:()=>{}});
(async()=>{
  // 1) 주인 기기 정상 동작(회귀)
  const g=fakeGit(); const A=mk(g,mem());
  A.configure({owner:"o",repo:"r",token:"t"});
  A.saveLocal({v:1}); await new Promise(r=>setTimeout(r,20)); await A.pushNow();
  ok("주인 기기: 저장소에 기록", g.file && g.file.data.v===1, g.puts);
  // 2) 보기 전용 기기: 처음 연결 시 받아옴
  const stB=mem(); const B=mk(g,stB);
  B.seedLocal({v:0});
  B.configure({owner:"o",repo:"r",token:"ro",viewOnly:true});
  ok("보기 전용 표시", B.isViewOnly()===true && B.publicConfig().viewOnly===true);
  let r=await B.pull(); ok("첫 연결 시 저장소 내용 받음", r.action==="adopted" && B.loadLocal().v===1, r.action);
  // 3) 보기 전용 기기에서 수정 시도 → 기록·전송 없음
  const puts=g.puts; ok("수정 무시", B.saveLocal({v:999})===false && B.loadLocal().v===1);
  await B.pushNow(); ok("전송 시도 없음", g.puts===puts, g.puts-puts);
  // 4) 주인이 바꾸면 보기 전용 기기는 충돌 없이 받음
  A.saveLocal({v:2}); await A.pushNow();
  r=await B.pull(); ok("주인 변경 반영", r.action==="adopted" && B.loadLocal().v===2, r.action);
  r=await B.pull(); ok("변경 없으면 그대로", r.action==="none" && B.status().state==="synced", B.status().message);
  // 5) 연결 전 기기에서 이미 고친 데이터(dirty)가 있어도 보기 전용이면 저장소를 따름
  const stC=mem(); const C=mk(g,stC);
  C.saveLocal({v:"로컬수정"});  // 미설정 상태 수정 → dirty
  C.configure({owner:"o",repo:"r",token:"ro",viewOnly:true});
  const p0=g.puts; r=await C.pull();
  ok("로컬 수정이 있어도 충돌 없이 저장소 반영", r.action==="adopted" && C.loadLocal().v===2 && g.puts===p0, r.action);
  // 6) 읽기 전용 토큰 + 보기 전용: 연결 시험 통과
  g.pushPerm=false; const t=await C.testConnection(); ok("읽기 전용 토큰 연결 시험", t.ok, t.message);
  // 7) 읽기 전용 토큰인데 보기 전용을 안 켰을 때 안내
  const D=mk(g,mem()); D.configure({owner:"o",repo:"r",token:"ro"}); const t2=await D.testConnection();
  ok("보기 전용 안내 문구", !t2.ok && t2.message.includes("보기만"), t2.message);
  // 8) 보기 전용 해제하면 다시 정상 기록
  g.pushPerm=true; C.configure({owner:"o",repo:"r",token:"rw",viewOnly:false});
  ok("해제 후 기록 재개", C.saveLocal({v:3})===true && C.meta().dirty===true);
  console.log(n+"건 중 실패 "+bad); process.exit(bad?1:0);
})();
