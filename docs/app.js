"use strict";
const $ = id => document.getElementById(id);
const repo="https://github.com/fulei1232/field-rua/blob/main/logs/";
const {live,summary,blind,labels}=window.FIELD;
const hero=Array.from(document.querySelectorAll(".hero video"));
let auto=!matchMedia("(prefers-reduced-motion: reduce)").matches;
function playIntro(){
  hero.forEach(v=>{if(auto)v.play().catch(()=>{});else v.pause()});
  $("pause").textContent=auto?"Ⅱ  Pause":"▶  Play";
}
$("pause").onclick=()=>{auto=!auto;playIntro()};
playIntro();
document.querySelectorAll("[data-demo]").forEach((a,i)=>{
  a.querySelector("span").dataset.short=["Pot lift","Handover","Square nut"][i];
  a.onclick=()=>{ $("suite").value='core'; fill(a.dataset.demo); };
});
const video=$("show");
let index=-1, notes=[];
function selectTask(){
  const t=$("task").value, row=live[t];
  $("label").textContent=row.name+"  /  "+row.steps+" steps";
  $("badge").textContent=row.hold?"PASS":"FAIL";
  $("badge").className=row.hold?"":"miss";
  $("instruction").textContent=row.goal;
  $("trace").href=repo+t+"/trace.json";
  video.poster="films/"+t+".jpg";
  video.src="films/"+t+".mp4";
  notes=row.notes;
  $("steps").replaceChildren();
  index=-1;
  notes.forEach(([start,desc])=>{
    const b=document.createElement("button");
    const time=document.createElement("b");
    time.textContent=(start/20).toFixed(2)+"s";
    b.append(time,document.createTextNode(desc));
    b.onclick=()=>{video.currentTime=start/20; video.play().catch(()=>{})};
    $("steps").append(b);
  });
  tick();
}
function tick(){
  let now=video.currentTime||0;
  let i=notes.findLastIndex(x=>x[0]<=now*20+.05);
  $("clock").textContent=now.toFixed(1)+" s / "+(live[$("task").value].steps/20).toFixed(1)+" s";
  if(i===index || i<0)return;
  const entries=$("steps").children;
  if(index>=0 && entries[index]) entries[index].className="";
  index=i; const b=entries[i];
  b.className="on";
  $("steps").scrollTop=b.offsetTop-entries[0].offsetTop-45;
}
video.addEventListener("timeupdate",tick);
function fill(t){
  const opts=Object.entries(live).filter(([k,v])=>v.suite===$("suite").value);
  $("task").replaceChildren(...opts.map(([k,v])=>new Option(v.name+(v.hold?"":" · failed"),k)));
  $("task").value=t||opts[0][0];selectTask();
}
$("suite").onchange=()=>fill();
$("task").onchange=selectTask;
fill("TwoArmHandover");
function populate(mode){
  const keys=['tape','clean','stale','sparse','repair','oracle'];
  const entries=Object.entries(summary.per_task).filter(([t])=>!mode||(mode===2)===t.startsWith("TwoArm"));
  const rows=entries.map(([t,v])=>[labels[t],...keys.map(k=>v[k])]);
  rows.push(["Mean",...keys.map(k=>(entries.reduce((s,[t,x])=>s+x[k],0)/entries.length).toFixed(1))]);
  $("bench").replaceChildren();
  rows.forEach(r=>{const tr=$("bench").insertRow(); r.forEach(v=>{tr.insertCell().textContent=v})});
  document.querySelectorAll("[data-table]").forEach(b=>b.className=Number(b.dataset.table)===mode?"active":"");
}
document.querySelectorAll("[data-table]").forEach(b=>b.onclick=()=>populate(Number(b.dataset.table)));
populate(0);
const score=k=>(100*summary.by_condition[k].estimate).toFixed(1)+"%";
$("finding").innerHTML="On nine fixed tasks, success with the displaced rig rose from <strong>"+score("stale")+"</strong> with stale calibration to <strong>"+score("repair")+"</strong> after RGB-D alignment. Supplying exact calibration yielded "+score("oracle")+". These runs used frozen programs written by GPT-6.3 Astra. We also tested live operators separately.";
const curve=k=>(summary.curve[k].held/225*100).toFixed(1)+"%";
$("precision").textContent="With exact calibration, "+curve("oracle")+" of the 225 paired trials passed. Adding a horizontal offset of 3 mm yielded "+curve("xy3")+". At 30 mm the same programs achieved "+curve("xy30")+".";
Object.keys(labels).forEach(t=>{
  const pair=blind.filter(r=>r.task===t);
  if(pair.length!==2)return;
  const tr=$("pairs").insertRow();
  tr.insertCell().textContent=labels[t];
  const p=["stale","repair"].map(c=>pair.find(r=>r.condition===c));
  p.forEach(r=>{let a=document.createElement("a");a.href=repo+r.id+"/trace.json";a.textContent=+r.hold?"Pass ↗":"Fail ↗";if(!+r.hold)a.className="miss";tr.insertCell().append(a)});
  p.forEach(r=>tr.insertCell().textContent=r.steps);
});
$("pairsnote").textContent="Only nine pairs. Scores describe these episodes, with shared context across three tasks per operator. The 18 matching program executions are counted separately from the 6,700 runs on the main panel.";
$("challenge").replaceChildren(...Object.entries(labels).map(([key,name])=>new Option(name,key)));
$("challenge").value="TwoArmHandover";
function compare(){
  const row=blind.find(r=>r.task===$("challenge").value && r.condition===$("condition").value);
  const frozen=window.FIELD.matched.find(r=>r.id===row.id);
  $("comparison").src="pairs/"+row.id+".mp4";
  $("pairlog").href=repo+row.id+"/trace.json";
  for(const [id,title,r] of [["leftTag","Live agent",row],["rightTag","Frozen code",frozen]]){
    const state=+r.hold?"Pass":"Fail";
    $(id).textContent=title+" · "+state+" · "+(+r.steps/20).toFixed(1)+" s";
    $(id).className=+r.hold?"":"miss";
  }
}
$("challenge").onchange=compare;
$("condition").onchange=compare;
compare();
