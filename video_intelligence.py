"""Private, operator-controlled video intelligence and evidence-driven creative review.
No identity recognition, private viewer inference, automatic publication or model updates.
"""
import argparse
import collections
import datetime as dt
import hashlib
import html
import json
import math
import os
import re
import sqlite3
import statistics
import subprocess
from contextlib import contextmanager
from pathlib import Path

PLATFORMS={"youtube","instagram","facebook","studio","private"}
TAGS={"dialogue","action","comedy","music","intro","climax","ending","trailer","product","sport","branch","other"}
POS={"love","great","excellent","amazing","enjoyed","fun","beautiful","liked"}
NEG={"boring","bad","slow","confusing","dislike","poor","awful","hate"}

def require(ok,msg):
    if not ok: raise ValueError(msg)
def ident(x):
    require(isinstance(x,str) and re.fullmatch(r"[A-Za-z0-9_.-]{1,128}",x),"Invalid identifier")
    return x
def finite(x,lo=0,hi=1e15):
    require(type(x) in (int,float) and math.isfinite(x) and lo<=x<=hi,"Invalid numeric value")
    return x
def count(x):
    require(type(x) is int and 0<=x<=10**12,"Invalid count")
    return x
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def filehash(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()
def terms(x): return set(re.findall(r"\w+",x.lower()))
def run(args,timeout=90):
    return subprocess.run(args,check=True,capture_output=True,timeout=timeout)
def probe(path):
    p=Path(path).resolve(strict=True)
    require(p.is_file() and p.suffix.lower() in {".mp4",".mov",".webm",".mkv"},"Local video required")
    require(p.stat().st_size<=2*1024**3,"Video exceeds 2 GiB pilot bound")
    data=json.loads(run(["ffprobe","-v","error","-protocol_whitelist","file","-show_streams","-show_format","-of","json",str(p)]).stdout)
    v=next((s for s in data["streams"] if s.get("codec_type")=="video"),None)
    require(v is not None,"Video stream required")
    duration=finite(float(data["format"]["duration"]),0.1,7200)
    require(1<=v["width"]<=7680 and 1<=v["height"]<=4320,"Unsupported resolution")
    return {"duration":duration,"width":v["width"],"height":v["height"],"codec":v["codec_name"],"audio":any(s.get("codec_type")=="audio" for s in data["streams"]),"video_hash":filehash(p)}
def analyze_media(path,info):
    """Bounded sampled frame luma, hard-cut proxy and audio level; not semantic perception."""
    p=str(Path(path).resolve(strict=True))
    step=max(1,math.ceil(info["duration"]/120))
    raw=run(["ffmpeg","-nostdin","-v","error","-protocol_whitelist","file","-threads","1","-i",p,"-an","-vf",f"fps=1/{step},scale=64:36,format=gray","-frames:v","120","-f","rawvideo","-pix_fmt","gray","-"],120).stdout
    n=64*36
    require(len(raw)>=n and len(raw)%n==0,"Invalid sampled frames")
    frames=[raw[i:i+n] for i in range(0,len(raw),n)]
    lumas=[sum(f)/n for f in frames]
    cuts=[]
    for i,(a,b) in enumerate(zip(frames,frames[1:]),1):
        if sum(abs(x-y) for x,y in zip(a,b))/n>45: cuts.append(i*step)
    audio=None
    if info["audio"]:
        log=run(["ffmpeg","-nostdin","-v","info","-protocol_whitelist","file","-i",p,"-t","120","-vn","-af","volumedetect","-f","null","-"],120).stderr.decode(errors="replace")
        def level(name):
            m=re.search(name+r":\s*(-?\d+(?:\.\d+)?) dB",log)
            return float(m.group(1)) if m else None
        audio={"mean_db":level("mean_volume"),"peak_db":level("max_volume"),"sample_seconds":min(info["duration"],120)}
    return {"method":"sampled_luma_difference_not_semantic","frame_count":len(frames),"sample_seconds":step,"dark_fraction":sum(x<35 for x in lumas)/len(lumas),"bright_fraction":sum(x>220 for x in lumas)/len(lumas),"hard_cut_candidates":cuts,"audio":audio}

class Intelligence:
    def __init__(self,path):
        self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.tx() as c:
            c.execute("CREATE TABLE IF NOT EXISTS intelligence(kind TEXT,id TEXT,body TEXT NOT NULL,PRIMARY KEY(kind,id))")
        self.path.chmod(0o600)
    @contextmanager
    def tx(self):
        c=sqlite3.connect(self.path,timeout=10)
        try:
            c.execute("BEGIN IMMEDIATE"); yield c; c.commit()
        except BaseException:
            c.rollback(); raise
        finally:c.close()
    def put(self,c,k,i,d):
        c.execute("INSERT INTO intelligence VALUES(?,?,?)",(k,ident(i),json.dumps(d,allow_nan=False,sort_keys=True)))
        return d
    def get(self,c,k,i):
        r=c.execute("SELECT body FROM intelligence WHERE kind=? AND id=?",(k,ident(i))).fetchone()
        require(r is not None,"Unknown "+k); return json.loads(r[0])
    def all(self,c,k):
        return [json.loads(x[0]) for x in c.execute("SELECT body FROM intelligence WHERE kind=? ORDER BY id",(k,))]
    def register(self,d,video):
        for k in ("id","creator","project","performer"): ident(d[k])
        require(type(d["revision"]) is int and d["revision"]>0,"Revision required")
        require(d.get("rights_reviewed") is True and d.get("performer_authorized") is True,"Operator must verify analysis rights and performer consent")
        require(d.get("consent_scope")=="aggregate_creative_analytics","Explicit analytics scope required")
        require(isinstance(d["genre"],str) and 0<len(d["genre"])<=80,"Genre required")
        require(isinstance(d.get("franchise",""),str) and len(d.get("franchise",""))<=100,"Invalid franchise")
        info=probe(video); quality=analyze_media(video,info)
        scenes=d["scenes"]
        require(isinstance(scenes,list) and 1<=len(scenes)<=200,"Scene manifest required")
        end=0; ids=set()
        for s in scenes:
            ident(s["id"]); require(s["id"] not in ids,"Duplicate scene"); ids.add(s["id"])
            a,b=finite(s["start"],0,info["duration"]),finite(s["end"],0,info["duration"]+0.5)
            require(abs(a-end)<=0.25 and b>a,"Ordered contiguous scenes required")
            require(s["tag"] in TAGS,"Invalid scene tag")
            require(isinstance(s.get("description",""),str) and len(s.get("description",""))<=500,"Invalid description")
            end=b
        require(abs(end-info["duration"])<=0.5,"Scene manifest must cover video")
        clean={k:d[k] for k in ("id","creator","project","performer","revision","genre","consent_scope","scenes")}
        clean["franchise"]=d.get("franchise","")
        with self.tx() as c:return self.put(c,"video",d["id"],dict(clean,media=info,quality=quality))
    def import_metrics(self,d):
        for k in ("id","video","remote","channel"):ident(d[k])
        require(d["platform"] in PLATFORMS and d.get("authorized_aggregate_report") is True,"Authorized aggregate report required")
        start,end=dt.date.fromisoformat(d["start"]),dt.date.fromisoformat(d["end"])
        require(start<=end<=dt.date.today(),"Invalid report period")
        for k in ("views","likes","shares","comments","completions","impressions"): 
            if k in d: count(d[k])
        views=count(d["views"]); require(d.get("completions",0)<=views,"Completions exceed views")
        finite(d["watch_seconds"])
        if "revenue_minor" in d:
            count(d["revenue_minor"]); require(re.fullmatch(r"[A-Z]{3}",d["currency"]),"Currency required")
        require(re.fullmatch(r"[a-f0-9]{64}",d["evidence_hash"]),"Evidence SHA-256 required")
        points=d.get("retention",[])
        require(isinstance(points,list) and len(points)<=500,"Invalid retention samples")
        last=-1
        for p in points:
            t=finite(p["second"],0,7200); finite(p["ratio"],0,10)
            require(t>last,"Increasing retention timestamps required");last=t
        with self.tx() as c:
            v=self.get(c,"video",d["video"])
            require(last<=v["media"]["duration"]+0.5,"Retention outside video")
            for old in self.all(c,"metrics"):
                if (old["platform"],old["channel"],old["remote"])==(d["platform"],d["channel"],d["remote"]):
                    require(old["video"]==d["video"],"Remote video already bound to another revision")
                    require(d["end"]<old["start"] or d["start"]>old["end"],"Overlapping report period")
            allowed=("id","video","remote","channel","platform","start","end","views","likes","shares","comments","completions","impressions","watch_seconds","revenue_minor","currency","evidence_hash","retention")
            return self.put(c,"metrics",d["id"],{k:d[k] for k in allowed if k in d})
    def feedback(self,d):
        ident(d["id"]);ident(d["video"])
        require(d.get("authorized_anonymized_feedback") is True,"Only consented or authorized anonymized feedback")
        rows=d["comments"]; require(isinstance(rows,list) and len(rows)<=1000,"Bounded comments required")
        scores=collections.Counter()
        for x in rows:
            require(isinstance(x,str) and len(x)<=2000,"Invalid comment")
            t=terms(x); n=len(t&POS)-len(t&NEG)
            scores["positive" if n>0 else "negative" if n<0 else "neutral_or_unknown"]+=1
        with self.tx() as c:
            self.get(c,"video",d["video"])
            return self.put(c,"feedback",d["id"],{"id":d["id"],"video":d["video"],"counts":dict(scores),"method":"English lexical proxy; no raw comments retained"})
    def annotations(self,d):
        ident(d["id"]);ident(d["video"])
        require(d.get("operator_reviewed") is True,"Reviewed annotations required")
        require(isinstance(d["items"],list) and len(d["items"])<=500,"Bounded annotations required")
        kinds={"visual_artifact","continuity","audio","subtitle","dubbing","brand_safety","copyright","digital_actor_consistency","dialogue","product_placement","sport","trailer"}
        with self.tx() as c:
            v=self.get(c,"video",d["video"]); ids={s["id"] for s in v["scenes"]}
            for a in d["items"]:
                require(a["scene"] in ids and a["kind"] in kinds,"Unknown scene or annotation kind")
                require(a["severity"] in {"info","warning","hold"},"Invalid severity")
                require(isinstance(a["note"],str) and 1<=len(a["note"])<=500,"Invalid note")
                require(a["source"] in {"human","reviewed_model"},"Explicit evidence source required")
            return self.put(c,"annotation",d["id"],{"id":d["id"],"video":d["video"],"items":d["items"]})
    def report(self,video,metric):
        with self.tx() as c:
            v=self.get(c,"video",video); m=self.get(c,"metrics",metric)
            require(m["video"]==video,"Revision mismatch")
            feedback=[r for r in self.all(c,"feedback") if r["video"]==video]
            annotations=[a for r in self.all(c,"annotation") if r["video"]==video for a in r["items"]]
        views=m["views"]; points=m.get("retention",[])
        def nearest(t):
            if not points:return None
            p=min(points,key=lambda a:abs(a["second"]-t))
            return p["ratio"] if abs(p["second"]-t)<=max(2,v["media"]["duration"]*0.02) else None
        scene_rows=[]; recommendations=[]
        for s in v["scenes"]:
            a,b=nearest(s["start"]),nearest(s["end"])
            drop=a-b if a is not None and b is not None else None
            scene_rows.append(dict(s,entry_ratio=a,exit_ratio=b,drop=drop))
            if drop is not None and drop>=0.12 and views>=100:
                recommendations.append({"scene":s["id"],"action":"Test a tighter edit or alternative hook; drop-off is association, not causation","evidence":metric})
        q=v["quality"]
        if q["dark_fraction"]>0.3:recommendations.append({"action":"Review exposure of sampled dark frames; darkness may be intentional","evidence":"local_sample"})
        if not v["media"]["audio"]:recommendations.append({"action":"Review missing audio or intentional silent format","evidence":"ffprobe"})
        for a in annotations:
            if a["severity"] in {"warning","hold"}: recommendations.append({"scene":a["scene"],"action":"Human review required: "+a["kind"],"evidence":"reviewed_annotation","severity":a["severity"]})
        totals=collections.Counter()
        for f in feedback:totals.update(f["counts"])
        return {"video":video,"revision":v["revision"],"performer":v["performer"],"platform":m["platform"],"metric":metric,"views":views,"average_watch_seconds":m["watch_seconds"]/views if views else None,"engagement_actions_per_view":sum(m.get(k,0) for k in ("likes","shares","comments"))/views if views else None,"completion_rate":m["completions"]/views if views and "completions" in m else None,"revenue_minor":m.get("revenue_minor"),"currency":m.get("currency"),"revenue_per_thousand_views_minor":m["revenue_minor"]*1000/views if views and "revenue_minor" in m else None,"scenes":scene_rows,"quality":q,"sentiment":dict(totals),"annotations":annotations,"recommendations":recommendations,"release_hold":any(a["severity"]=="hold" for a in annotations),"causal_claim":False}
    def experiment(self,d):
        ident(d["id"]);require(d.get("preregistered_randomized_disjoint_assignment") is True,"Operator-verified randomized, disjoint experiment required")
        require(d.get("primary_metric")=="completion_rate","Only binary completion experiment supported")
        require(re.fullmatch(r"[a-f0-9]{64}",d["assignment_evidence_hash"]),"Assignment evidence required")
        with self.tx() as c:
            a,b=[self.get(c,"metrics",d[k]) for k in ("control","variant")]
            va,vb=[self.get(c,"video",m["video"]) for m in (a,b)]
            require(va["id"]!=vb["id"] and va["project"]==vb["project"] and va["creator"]==vb["creator"] and va["performer"]==vb["performer"],"Comparable project variants required")
            require(all(a[k]==b[k] for k in ("platform","channel","start","end")),"Comparable report scope required")
            n1,n2=a["views"],b["views"]; x1,x2=a["completions"],b["completions"]
            require(min(x1,n1-x1,x2,n2-x2)>=10,"Insufficient successes or failures for normal approximation")
            p1,p2=x1/n1,x2/n2
            delta=p2-p1; se=math.sqrt(p1*(1-p1)/n1+p2*(1-p2)/n2)
            lo,hi=delta-1.96*se,delta+1.96*se
            outcome="variant_positive" if lo>0 else "control_positive" if hi<0 else "inconclusive"
            return self.put(c,"experiment",d["id"],{"id":d["id"],"control":a["id"],"variant":b["id"],"difference":delta,"approx_95_ci":[lo,hi],"outcome":outcome,"method":"unadjusted two-proportion normal interval; assignment operator-attested; no automatic rollout"})
    def forecast(self,creator,platform):
        ident(creator);require(platform in PLATFORMS,"Invalid platform")
        with self.tx() as c:
            ids={v["id"] for v in self.all(c,"video") if v["creator"]==creator}
            data=[m for m in self.all(c,"metrics") if m["video"] in ids and m["platform"]==platform and m["views"]>=100 and "completions" in m]
        groups=collections.defaultdict(list)
        for m in data:groups[m["video"]].append(m)
        rates=[sum(m["completions"] for m in g)/sum(m["views"] for m in g) for g in groups.values()]
        if len(rates)<5:return {"status":"insufficient_history","distinct_videos":len(rates)}
        return {"status":"descriptive_baseline","distinct_videos":len(rates),"median_completion":statistics.median(rates),"observed_range":[min(rates),max(rates)],"not_calibrated_virality_prediction":True}
    def graph(self,creator,query):
        ident(creator); tokens=terms(query); require(0<len(tokens)<=100,"Query required")
        with self.tx() as c:
            videos=[v for v in self.all(c,"video") if v["creator"]==creator]
            metrics=self.all(c,"metrics")
        hits=[]
        for v in videos:
            for s in v["scenes"]:
                score=len(tokens & terms(" ".join([v["genre"],v["franchise"],v["performer"],s["tag"],s.get("description","")])))
                if score:hits.append((score,v,s))
        hits.sort(key=lambda x:(-x[0],x[1]["id"],x[2]["id"]))
        return {"method":"lexical graph retrieval","evidence":[{"video":v["id"],"scene":s["id"],"performer":v["performer"],"franchise":v["franchise"],"genre":v["genre"],"tag":s["tag"],"metrics":[m["id"] for m in metrics if m["video"]==v["id"]]} for _,v,s in hits[:30]]}
    def refine(self,d):
        ident(d["id"]); ident(d["reviewer"])
        require(d.get("approved_for_draft_only") is True,"Explicit draft approval required")
        report=self.report(d["video"],d["metric"])
        require(not report["release_hold"],"Resolve safety or rights holds before refinement")
        require(isinstance(d["direction"],str) and 1<=len(d["direction"])<=1000,"Creator direction required")
        with self.tx() as c:
            return self.put(c,"refinement",d["id"],{"id":d["id"],"video":d["video"],"revision":report["revision"],"metric":d["metric"],"reviewer":d["reviewer"],"direction":d["direction"],"recommendations":report["recommendations"],"source_report_hash":digest(report),"status":"draft_brief_not_rendered_not_published"})
    def dashboard(self,creator):
        ident(creator)
        with self.tx() as c:
            videos=[v for v in self.all(c,"video") if v["creator"]==creator]
            ms=self.all(c,"metrics")
        rows=[]
        for v in videos:
            for m in ms:
                if m["video"]==v["id"]:
                    r=self.report(v["id"],m["id"])
                    rows.append({k:r[k] for k in ("video","revision","performer","platform","views","average_watch_seconds","completion_rate","currency","revenue_minor","release_hold")})
        return rows
    def dashboard_html(self,creator):
        rows=self.dashboard(creator)
        keys=["video","revision","performer","platform","views","average_watch_seconds","completion_rate","currency","revenue_minor","release_hold"]
        return "<!doctype html><meta charset=utf-8><title>Private video intelligence</title><style>body{font:16px system-ui;margin:2rem}td,th{padding:.6rem;border-bottom:1px solid #ddd;text-align:left}</style><h1>Video intelligence</h1><p>One row per report period; platform definitions may differ.</p><table><tr>"+"".join("<th>"+k+"</th>" for k in keys)+"</tr>"+"".join("<tr>"+"".join("<td>"+html.escape(str(r[k]))+"</td>" for k in keys)+"</tr>" for r in rows)+"</table>"

def youtube_reports(client_secrets,remote,start,end,confirm):
    """Authorized raw reports; operator maps response to import schema after review."""
    require(confirm is True,"Confirm authorized channel access")
    ident(remote);require(dt.date.fromisoformat(start)<=dt.date.fromisoformat(end)<=dt.date.today(),"Invalid dates")
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    creds=InstalledAppFlow.from_client_secrets_file(client_secrets,["https://www.googleapis.com/auth/yt-analytics.readonly"]).run_local_server(port=0)
    api=build("youtubeAnalytics","v2",credentials=creds,cache_discovery=False)
    base=dict(ids="channel==MINE",startDate=start,endDate=end,filters="video=="+remote)
    summary=api.reports().query(**base,metrics="views,estimatedMinutesWatched,likes,shares,comments").execute()
    retention=api.reports().query(**base,metrics="audienceWatchRatio",dimensions="elapsedVideoTimeRatio",sort="elapsedVideoTimeRatio").execute()
    return {"source":"youtube_analytics_api","summary":summary,"retention":retention,"remote":remote,"start":start,"end":end,"mapping_required":True}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",required=True)
    p.add_argument("action",choices=["register","import-metrics","feedback","annotations","report","experiment","forecast","graph","refine","dashboard","dashboard-html","youtube-reports"])
    for k in ("input","video","metric","creator","platform","query","client-secrets","remote","start","end"):p.add_argument("--"+k)
    a=p.parse_args();i=Intelligence(a.db)
    if a.action=="youtube-reports":r=youtube_reports(a.client_secrets,a.remote,a.start,a.end,input("Type FETCH to confirm: ")=="FETCH")
    elif a.action=="report":r=i.report(a.video,a.metric)
    elif a.action=="forecast":r=i.forecast(a.creator,a.platform)
    elif a.action=="graph":r=i.graph(a.creator,a.query or "")
    elif a.action in {"dashboard","dashboard-html"}:r=getattr(i,a.action.replace("-","_"))(a.creator)
    else:
        d=json.loads(Path(a.input).read_text())
        fn=getattr(i,a.action.replace("-","_"))
        r=fn(d,a.video) if a.action=="register" else fn(d)
    print(r if isinstance(r,str) else json.dumps(r,indent=2,allow_nan=False))
if __name__=="__main__":main()
