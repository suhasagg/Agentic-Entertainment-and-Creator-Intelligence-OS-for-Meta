"use strict";
const $=id=>document.getElementById(id);
const modes=[["personalized_cinema","01","Personalized AI Cinema"],["film_studio","02","Autonomous Film Studio"],["social_cinema","03","Social AI Cinema"],["reels_universe","04","Agentic Reels Universe"],["nostalgia","05","Nostalgia Cinema"]];
let mode=modes[0][0],current=null,videoURL=null;
function node(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n}
function button(label,fn){const b=node("button",label);b.type="button";b.onclick=()=>work(fn,b);return b}
async function api(path,method="GET",data){const h={Authorization:"Bearer "+$("token").value};let body;if(data instanceof FormData)body=data;else if(data!==undefined){h["Content-Type"]="application/json";body=JSON.stringify(data)}const r=await fetch("/api"+path,{method,headers:h,body});if(!r.ok){const t=await r.json().catch(()=>({detail:r.statusText}));throw Error(typeof t.detail==="string"?t.detail:JSON.stringify(t.detail))}return r}
async function json(path,method,data){return (await api(path,method,data)).json()}
async function work(fn,b){if(b)b.disabled=true;try{$("status").textContent="Working…";await fn();$("status").textContent="Ready"}catch(e){$("status").textContent=e.message}finally{if(b)b.disabled=false}}
function selectMode(m){mode=m;for(const b of $("experiences").children)b.classList.toggle("active",b.dataset.mode===m)}
for(const [m,i,label] of modes){const b=node("button",undefined,"card");b.dataset.mode=m;b.append(node("span",i),node("strong",label));b.onclick=()=>selectMode(m);$("experiences").append(b)}selectMode(mode);
async function brief(){const f=new FormData($("brief"));let ids=[];if($("asset").files.length){const data=new FormData();data.append("file",$("asset").files[0]);ids=[(await json("/assets","POST",data)).id]}const list=k=>String(f.get(k)||"").split(",").map(x=>x.trim()).filter(Boolean);const rights=f.get("rights")==="on";return {experience:mode,title:f.get("title"),premise:f.get("premise"),genre:f.get("genre"),era:f.get("era"),characters:list("characters"),preferences:list("preferences"),continuity:f.get("continuity"),scenes:Number(f.get("scenes")),rights_attested:rights,likeness_consent_attested:rights,original_or_licensed:rights,asset_ids:ids}}
async function refresh(){const data=await json("/projects");$("projects").replaceChildren();for(const p of data){const b=button(p.brief.title+" • r"+p.revision,()=>show(p));b.className="project";$("projects").append(b)}}
async function loadCurrent(){await show(await json("/projects/"+current.id))}
async function show(p){current=p;const d=$("detail");d.replaceChildren();if(videoURL){URL.revokeObjectURL(videoURL);videoURL=null}const plan=p.result.plan;
d.append(node("h2",p.brief.title),node("p","Revision "+p.revision+" • "+p.result.provider+" • "+(p.approved?"approved":"not approved")),node("p",plan.logline),node("h3","World bible"),node("p",plan.world_bible));
for(const s of plan.scenes){const el=node("article",undefined,"scene");el.append(node("strong",s.title+" · "+s.seconds+"s"),node("p",s.action),node("small",s.camera+" / "+s.audio));d.append(el)}
d.append(node("h3","Agent execution trace"),node("pre",p.result.trace.join(" → ")));for(const role of p.result.craft||[]){const card=node("article",undefined,"scene");card.append(node("strong",role.role+" · "+(role.provider||"legacy")),node("p",role.summary||role.instruction));for(const x of role.suggestions||[])card.append(node("small",x));d.append(card)}for(const a of p.result.assessments||[]){d.append(node("p",a.role+" · "+(a.score===null?"not evaluated":a.score+"/100")+" · "+a.recommendation))}
const a=node("div",undefined,"actions");a.append(button("Render preview",async()=>{await json("/projects/"+p.id+"/render","POST");await loadCurrent()}));
if(p.render_ready){a.append(button("Load private video",async()=>{const res=await api("/projects/"+p.id+"/video");if(videoURL)URL.revokeObjectURL(videoURL);videoURL=URL.createObjectURL(await res.blob());$("video").src=videoURL}));a.append(button("Approve revision",async()=>{await json("/projects/"+p.id+"/review","POST");if(!confirm("I reviewed this rendered revision and confirm rights, consent and distribution."))return;await json("/projects/"+p.id+"/approve","POST",{revision:p.revision,confirm_rights:true,confirm_distribution:true});await loadCurrent()}))}
if(p.approved)for(const platform of ["facebook","instagram"])a.append(button("Publish "+platform,async()=>{if(!confirm("Publish this approved video to the configured "+platform+" account?"))return;const r=await json("/projects/"+p.id+"/publish","POST",{platform,revision:p.revision,confirm:true});alert(JSON.stringify(r))}));
d.append(a);const v=node("video");v.id="video";v.controls=true;d.append(v);$("socialPanel").hidden=false;await social();configureJobs(p);setupMuse(p)}
async function social(){const s=await json("/projects/"+current.id+"/social");$("poll").replaceChildren(node("h3","Vote on alternate endings"));current.result.plan.alternatives.forEach((v,i)=>$("poll").append(button(v+" ("+(s.votes.find(x=>x.option===i)?.count||0)+")",async()=>{await json("/projects/"+current.id+"/vote","POST",{option:i});await social()})));$("comments").replaceChildren(...s.comments.map(c=>node("p",c.user+": "+c.text)))}
$("refresh").onclick=()=>work(refresh,$("refresh"));$("brief").onsubmit=e=>{e.preventDefault();work(async()=>{await show(await json("/projects","POST",await brief()));await refresh()},e.submitter)};
$("revise").onclick=()=>work(async()=>{if(!current)throw Error("Select a project");if(!$("brief").reportValidity())return;await show(await json("/projects/"+current.id+"/revise","POST",await brief()));await refresh()},$("revise"));
$("invite").onclick=()=>work(()=>json("/projects/"+current.id+"/invite","POST",{user:$("inviteUser").value}),$("invite"));
$("comment").onclick=()=>work(async()=>{await json("/projects/"+current.id+"/comments","POST",{text:$("commentText").value});$("commentText").value="";await social()},$("comment"));
for(const [id,playing] of [["play",true],["pause",false]])$(id).onclick=()=>work(async()=>{const v=$("video");await json("/projects/"+current.id+"/playback","POST",{position:v.currentTime,playing});if(playing)await v.play();else v.pause()},$(id));
$("sync").onclick=()=>work(async()=>{const s=await json("/projects/"+current.id+"/social");if(!s.playback)return;const v=$("video");v.currentTime=s.playback.position+(s.playback.playing?Math.max(0,s.server_time-s.playback.ts):0);if(s.playback.playing)await v.play();else v.pause();await social()},$("sync"));
$("metrics").onclick=()=>work(async()=>{await json("/projects/"+current.id+"/metrics","POST",{views:+$("views").value,likes:+$("likes").value,shares:+$("shares").value,watch_seconds:+$("watch").value});$("insights").textContent=JSON.stringify(await json("/projects/"+current.id+"/intelligence"),null,2)},$("metrics"));

function configureJobs(p){$("jobsPanel").hidden=false;$("jobActions").replaceChildren();$("jobList").replaceChildren();$("memoryData").textContent="";
 for(const kind of ["image","muse_image","video","voice","music","render","assemble"]){
  $("jobActions").append(button(kind==="assemble"?"Queue generated-media edit":"Queue "+kind,async()=>{
    if(!confirm("Queue "+kind+" for this revision? Media providers may charge. Only original or licensed content."))return;
    await json("/projects/"+p.id+"/jobs","POST",{kind,scene:Math.max(0,Number($("jobScene").value)-1),revision:p.revision,confirm:true});await refreshJobs(p)
  }))
 }
 $("jobActions").append(button("Refresh jobs",()=>refreshJobs(p)));$("jobActions").append(button("Reload project",loadCurrent));
}
async function refreshJobs(p){
 const rows=await json("/projects/"+p.id+"/jobs");$("jobList").replaceChildren();
 for(const j of rows){const el=node("article",undefined,"scene");el.append(node("strong",j.kind+" · "+j.state+" · r"+j.revision),node("p",j.error||j.external||j.id));
 if(j.artifact_ready&&j.revision===p.revision)el.append(button("Download private artifact",async()=>{
  const r=await api("/projects/"+p.id+"/jobs/"+j.id+"/artifact"),url=URL.createObjectURL(await r.blob());
  const a=node("a");a.href=url;a.download=j.kind+"-"+j.id+({image:".png",muse_image:".png",video:".mp4",voice:".mp3",music:".mp3"}[j.kind]||"");a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)
 }));$("jobList").append(el)}
}
$("memory").onclick=()=>work(async()=>{$("memoryData").textContent=JSON.stringify(await json("/projects/"+current.id+"/memory"),null,2)},$("memory"));

async function downloadPrivate(path,name){const res=await api(path),url=URL.createObjectURL(await res.blob());const a=node("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
function setupMuse(p){
 const panel=$("museActions");panel.replaceChildren();
 panel.append(button("Muse capabilities",async()=>{$("museResult").textContent=JSON.stringify(await json("/muse/capabilities"),null,2)}));
 panel.append(button("Draft a remix / next episode",async()=>{const direction=prompt("Original creative direction for next episode");if(!direction||!confirm("Send creative text to configured model?"))return;$("museResult").textContent=JSON.stringify(await json("/projects/"+p.id+"/remix","POST",{revision:p.revision,confirm:true,direction}),null,2)}));
 if(p.render_ready)panel.append(button("Muse captions (audio)",async()=>{if(!confirm("Send current video audio to Meta for transcription; charges may apply?"))return;const result=await json("/projects/"+p.id+"/muse/transcribe","POST",{revision:p.revision,confirm:true});$("museResult").textContent=result.srt}));
 if(p.brief.asset_ids.length)panel.append(button("SAM 3.1 segment first asset",async()=>{const concept=prompt("Object to segment, e.g. bicycle");if(!concept||!confirm("Send the authorized image to Meta for segmentation; charges may apply?"))return;const result=await json("/projects/"+p.id+"/muse/segment","POST",{revision:p.revision,confirm:true,asset_id:p.brief.asset_ids[0],concept});$("museResult").textContent=JSON.stringify(result,null,2).slice(0,12000)}));
 if(p.approved){panel.append(button("Vibes handoff details",async()=>{$("museResult").textContent=JSON.stringify(await json("/projects/"+p.id+"/vibes"),null,2)}));panel.append(button("Download approved Vibes reference",()=>downloadPrivate("/projects/"+p.id+"/vibes/video","creator-vibes-reference.mp4")))}
}
