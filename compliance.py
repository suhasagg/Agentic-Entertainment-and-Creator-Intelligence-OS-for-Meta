"""Local compliance control plane, not legal advice or platform certification.
All inputs come from a trusted rights operator; no private contracts belong in Git.
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import os
import re
import sqlite3
import subprocess
from contextlib import contextmanager
from pathlib import Path

PLATFORMS={"youtube","facebook","instagram","studio"}
BASE={
 "copyright":"https://www.copyright.gov/512/",
 "jurisdiction":"https://ipindia.gov.in/acts/copyright-act-1957/section-14-5",
 "likeness_voice":"https://www.copyright.gov/ai/",
 "music":"https://support.google.com/youtube/answer/2797466",
 "trademark":"https://www.meta.com/help/policies/3234337743488413/",
 "originality":"https://support.google.com/youtube/answer/1311392",
 "safety":"https://support.google.com/youtube/answer/6162278",
 "provenance":"https://spec.c2pa.org/post/contentcredentials/",
 "sponsorship":"https://support.google.com/youtube/answer/154235",
 "disclosure":"https://support.google.com/youtube/answer/14328491",
 "claims":"https://www.copyright.gov/512/",
}
EXTRA={
 "youtube":{"partner_eligibility":"https://support.google.com/youtube/answer/72851","reused_inauthentic":"https://support.google.com/youtube/answer/1311392","ad_friendly":"https://support.google.com/youtube/answer/6162278","invalid_traffic":"https://support.google.com/youtube/answer/10285842"},
 "facebook":{"partner_monetization":"https://business-auth.facebook.com/business/learn/lessons/understand-monetization-eligibility-status","content_monetization":"https://business.facebook.com/business/goals/monetize-content","meta_ip":"https://www.meta.com/help/policies/3234337743488413/","meta_ai_label":"https://about.fb.com/news/2024/04/metas-approach-to-labeling-ai-generated-content-and-manipulated-media/","invalid_traffic":"https://business-auth.facebook.com/business/learn/lessons/monetization-eligibility"},
 "studio":{"acquisition_contract":"https://www.copyright.gov/ai/","territorial_distribution":"https://ipindia.gov.in/acts/copyright-act-1957/section-14-5"},
}
EXTRA["instagram"]=dict(EXTRA["facebook"])
RUNWAY={"runway_terms":"https://runway.com/terms-of-use","runway_usage":"https://runway.com/safety/usage-policy","runway_commercial":"https://help.runwayml.com/hc/en-us/articles/18927776141715-Usage-rights"}
# Conservative internal controls, not a machine-readable copy of any external policy.
KINDS={"video":{"reproduce","adapt","distribute","commercial"},"image":{"reproduce","adapt","distribute","commercial"},"script":{"reproduce","adapt","distribute","commercial"},"character":{"adapt","distribute","commercial"},"likeness":{"digital_replica","distribute","commercial"},"voice":{"voice_replica","distribute","commercial"},"music_composition":{"sync","distribute","commercial"},"sound_recording":{"master_use","distribute","commercial"},"trademark":{"brand_use","distribute","commercial"}}
def require(ok,msg):
    if not ok: raise ValueError(msg)
def ident(x):
    require(isinstance(x,str) and re.fullmatch(r"[A-Za-z0-9_.-]{1,100}",x),"Invalid ID");return x
def sha(x):
    require(isinstance(x,str) and re.fullmatch(r"[a-f0-9]{64}",x),"SHA-256 required");return x
def date(x):return dt.date.fromisoformat(x)
def today():return dt.datetime.now(dt.timezone.utc).date()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def filehash(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def countries(xs):
    if xs==["WORLDWIDE"]:return {"WORLDWIDE"}
    require(isinstance(xs,list) and 1<=len(xs)<=250 and all(isinstance(x,str) and re.fullmatch(r"[A-Z]{2}",x) for x in xs),"Country codes required")
    require(len(set(xs))==len(xs),"Duplicate country");return set(xs)
def notes(x):
    require(isinstance(x,str) and 20<=len(x.strip())<=2000,"Review notes required")
def source_rules(platform,providers):
    require(platform in PLATFORMS,"Unknown platform")
    require(isinstance(providers,list) and len(providers)<=10 and all(isinstance(x,str) and re.fullmatch(r"[A-Za-z0-9_.-]{1,50}",x) for x in providers),"Provider list required")
    rules={**BASE,**EXTRA[platform]}
    if "runway" in providers:rules.update(RUNWAY)
    if any(p!="runway" for p in providers):rules["other_provider_terms"]="operator-supplied contract evidence"
    return rules
def fingerprint(path):
    # Simple average hashes, local authorized reference screening; not Content ID.
    p=Path(path).resolve(strict=True)
    require(p.suffix.lower() in {".mp4",".mov",".mkv",".webm"} and p.stat().st_size<=2*1024**3,"Bounded local video required")
    data=subprocess.run(["ffprobe","-v","error","-protocol_whitelist","file","-show_entries","format=duration","-of","json",str(p)],capture_output=True,check=True,timeout=30)
    duration=float(json.loads(data.stdout)["format"]["duration"])
    require(math.isfinite(duration) and 0<duration<=7200,"Unsupported duration")
    frames=[]
    for f in (.1,.3,.5,.7,.9):
        raw=subprocess.run(["ffmpeg","-nostdin","-v","error","-protocol_whitelist","file","-ss",str(duration*f),"-i",str(p),"-frames:v","1","-vf","scale=8:8,format=gray","-f","rawvideo","-"],capture_output=True,check=True,timeout=30).stdout
        require(len(raw)==64,"Frame unavailable")
        avg=sum(raw)/64
        frames.append(f"{sum((x>=avg)<<i for i,x in enumerate(raw)):016x}")
    return {"sha256":filehash(p),"frames":frames}
def distance(a,b):return (int(a,16)^int(b,16)).bit_count()

class Compliance:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.tx() as c:c.execute("CREATE TABLE IF NOT EXISTS compliance(kind TEXT,id TEXT,body TEXT NOT NULL,PRIMARY KEY(kind,id))")
        self.path.chmod(0o600)
    @contextmanager
    def tx(self):
        c=sqlite3.connect(self.path,timeout=15)
        try:c.execute("BEGIN IMMEDIATE");yield c;c.commit()
        except BaseException:c.rollback();raise
        finally:c.close()
    def put(self,c,k,i,d):
        c.execute("INSERT INTO compliance VALUES(?,?,?)",(k,ident(i),json.dumps(d,sort_keys=True,allow_nan=False)));return d
    def get(self,c,k,i):
        r=c.execute("SELECT body FROM compliance WHERE kind=? AND id=?",(k,ident(i))).fetchone()
        require(r is not None,"Missing "+k+": "+i);return json.loads(r[0])
    def all(self,c,k):
        return [json.loads(x[0]) for x in c.execute("SELECT body FROM compliance WHERE kind=? ORDER BY id",(k,))]
    def snapshot(self,d):
        import time
        d=dict(d,issued_ns=time.time_ns())
        ident(d["id"]);ident(d["reviewer"])
        required=source_rules(d["platform"],d["providers"])
        require(d.get("operator_verified_current_sources") is True,"Review actual current source policies")
        start,end=date(d["reviewed"]),date(d["expires"])
        require(start<=today()<=end and (end-start).days<=90,"Current review, maximum 90-day expiry required")
        require(set(d["sources"])==set(required),"All applicable policy sources required")
        for k,s in d["sources"].items():
            sha(s["evidence_hash"]);notes(s["summary"])
            require(isinstance(s["version"],str) and 1<=len(s["version"])<=100,"Record actual version or retrieval date")
            if required[k].startswith("https://"):require(s["url"]==required[k],"Unexpected official source for "+k)
            else:require(isinstance(s["url"],str) and s["url"].startswith("https://"),"Provider terms URL required")
        with self.tx() as c:return self.put(c,"snapshot",d["id"],dict(d,snapshot_hash=digest(d)))
    def grant(self,d):
        for k in ("id","creator","reviewer","holder"):ident(d[k])
        require(d["reviewer"]!=d["creator"] and d.get("signed_or_original_evidence_reviewed") is True,"Independent rights review required")
        sha(d["asset_hash"]);sha(d["evidence_hash"]);notes(d["notes"])
        require(d["kind"] in KINDS and set(d["rights"])>=KINDS[d["kind"]],"Required rights absent")
        require(isinstance(d["platforms"],list) and d["platforms"] and set(d["platforms"])<=PLATFORMS,"Invalid platform scope")
        countries(d["territories"]);require(date(d["start"])<=date(d["end"]),"Invalid grant term")
        require(d.get("no_deceptive_endorsement") is True,"No deceptive endorsements")
        with self.tx() as c:return self.put(c,"grant",d["id"],d)
    def revoke(self,d):
        notes(d["reason"]);sha(d["evidence_hash"])
        with self.tx() as c:
            self.get(c,"grant",d["id"])
            return self.put(c,"revocation",d["id"],d)
    def reference(self,d,path):
        ident(d["id"]);require(d.get("authorized_reference") is True,"Permission for reference screening required")
        f=fingerprint(path)
        with self.tx() as c:return self.put(c,"reference",d["id"],{"id":d["id"],**f})
    def screen(self,d,path):
        ident(d["id"]);require(d.get("authorized_screening") is True,"Screening permission required")
        f=fingerprint(path)
        with self.tx() as c:
            hits=[]
            for r in self.all(c,"reference"):
                exact=r["sha256"]==f["sha256"]
                near=sum(distance(a,b)<=8 for a,b in zip(r["frames"],f["frames"]))>=3
                if exact or near:hits.append({"reference":r["id"],"type":"exact" if exact else "sampled_visual_candidate"})
            return self.put(c,"screen",d["id"],{"id":d["id"],"video_hash":f["sha256"],"matches":hits,"method":"local exact hash and five average-frame hashes; not copyright determination"})
    def traffic(self,d):
        ident(d["id"]);sha(d["evidence_hash"])
        require(d.get("authorized_aggregate_report") is True,"Authorized report required")
        rows=d["days"];require(isinstance(rows,list) and 7<=len(rows)<=90,"7–90 consecutive days required")
        for i,r in enumerate(rows):
            require(all(type(r[k]) is int and 0<=r[k]<=10**12 for k in ("views","ad_impressions","ad_clicks")),"Invalid traffic counts")
            require(r["ad_clicks"]<=r["ad_impressions"],"Clicks exceed impressions")
            if i:require((date(r["day"])-date(rows[i-1]["day"])).days==1,"Consecutive dates required")
        require(date(rows[-1]["day"])<=today(),"Future traffic")
        vals=sorted(r["views"] for r in rows[:-1]);median=vals[len(vals)//2];last=rows[-1]
        flags=[]
        if last["views"]>=1000 and last["views"]>10*max(1,median):flags.append("view_spike")
        if last["ad_impressions"]>=1000 and last["ad_clicks"]/last["ad_impressions"]>.2:flags.append("unusual_click_ratio")
        with self.tx() as c:return self.put(c,"traffic",d["id"],{"id":d["id"],"creator":ident(d["creator"]),"channel":ident(d["channel"]),"end":last["day"],"flags":flags,"evidence_hash":d["evidence_hash"],"method":"heuristic anomaly triage, not fraud determination"})
    def provenance(self,d,path):
        ident(d["id"]);sha(d["manifest_hash"]);sha(d["verification_report_hash"])
        require(d.get("operator_reviewed_verifier_report") is True,"Review verifier output and trust chain independently")
        require(d["status"] in {"trusted_external_verification","missing_credentials","failed_verification"},"Invalid provenance status")
        with self.tx() as c:return self.put(c,"provenance",d["id"],dict(d,video_hash=filehash(path)))
    def claim(self,d):
        for k in ("id","reviewer"):ident(d[k])
        sha(d["target_hash"]);sha(d["notice_hash"])
        require(d["kind"] in {"copyright","trademark","likeness","voice","music","revenue","invalid_traffic"},"Invalid claim type")
        notes(d["notes"])
        with self.tx() as c:return self.put(c,"claim",d["id"],dict(d,status="open_hold"))
    def claim_event(self,d):
        ident(d["id"]);ident(d["reviewer"]);sha(d["evidence_hash"]);notes(d["notes"])
        with self.tx() as c:
            claim=self.get(c,"claim",d["claim"])
            events=[e for e in self.all(c,"claim_event") if e["claim"]==claim["id"]]
            prev=max(events,key=lambda e:e["sequence"])["state"] if events else "open_hold"
            allowed={"open_hold":{"notified","legal_review"},"notified":{"disabled_external","legal_review"},"disabled_external":{"counter_notice","legal_review"},"counter_notice":{"legal_review"},"legal_review":{"resolved_closed","disabled_external"},"resolved_closed":set()}
            require(d["state"] in allowed[prev],"Invalid claim transition")
            if d["state"]=="resolved_closed":
                require(d.get("legal_resolution_verified") is True and d.get("external_status_verified") is True,"Legal/operator resolution and external status required")
            return self.put(c,"claim_event",d["id"],dict(d,sequence=len(events)+1))
    def _holds(self,c,hashes):
        events=self.all(c,"claim_event")
        for cl in self.all(c,"claim"):
            if cl["target_hash"] not in hashes:continue
            matched=[e for e in events if e["claim"]==cl["id"]]
            if not matched or max(matched,key=lambda e:e["sequence"])["state"]!="resolved_closed":
                raise ValueError("Unresolved claim: "+cl["id"])
    def _validate(self,c,m):
        s=self.get(c,"snapshot",m["snapshot"])
        require(s["platform"]==m["platform"] and set(s["providers"])==set(m["providers"]),"Policy scope mismatch")
        require(date(s["reviewed"])<=today()<=date(s["expires"]),"Policy review expired")
        # Any newer reviewed snapshot for the same platform/provider set invalidates old release decisions.
        require(not any(x["platform"]==s["platform"] and set(x["providers"])==set(s["providers"]) and x["id"]!=s["id"] and (x["reviewed"]>s["reviewed"] or x["reviewed"]==s["reviewed"] and x.get("issued_ns",0)>s.get("issued_ns",0)) for x in self.all(c,"snapshot")),"Newer policy snapshot requires review")
        require(set(m["checks"])==set(source_rules(m["platform"],m["providers"])),"All policy checks required")
        for k,v in m["checks"].items():
            require(v["decision"]=="pass","Policy hold: "+k);sha(v["evidence_hash"]);notes(v["notes"])
        territories=countries(m["territories"])
        if m["platform"]!="studio":require(territories=={"WORLDWIDE"},"Public social distribution requires worldwide rights; no geofencing")
        require(today()<=date(m["end"]) and date(m["start"])<=today(),"Release outside window")
        hashes={m["video_hash"]};kinds=set()
        require(isinstance(m["grants"],list) and 1<=len(m["grants"])<=500 and len(set(m["grants"]))==len(m["grants"]),"Complete unique asset grants required")
        for id in m["grants"]:
            g=self.get(c,"grant",id)
            require(not any(x["id"]==id for x in self.all(c,"revocation")),"Grant revoked: "+id)
            require(g["creator"]==m["creator"] and m["platform"] in g["platforms"] and (set(g["territories"])=={"WORLDWIDE"} or territories<=set(g["territories"])),"Grant scope mismatch")
            require(date(g["start"])<=date(m["start"]) and date(g["end"])>=date(m["end"]),"Grant term mismatch")
            hashes.add(g["asset_hash"]);kinds.add(g["kind"])
        require(any(g["asset_hash"]==m["video_hash"] and g["kind"]=="video" for g in (self.get(c,"grant",i) for i in m["grants"])),"Final video grant missing")
        require("video" in kinds,"Final video rights required")
        for k,flag in (("likeness","real_likeness"),("voice","replicated_voice"),("trademark","brand_use"),("music_composition","music"),("sound_recording","music")):
            if m[flag]:require(k in kinds,"Missing "+k+" rights")
        require(m.get("all_assets_declared") is True and m.get("no_deceptive_endorsement") is True,"Complete rights and endorsement review required")
        for flag in ("real_likeness","replicated_voice","brand_use","music","synthetic","paid_promotion","made_for_kids"):
            require(type(m[flag]) is bool,"Explicit "+flag+" declaration required")
        if m["synthetic"]:require(m.get("native_ai_disclosure_ready") is True,"Native AI disclosure required")
        if m["paid_promotion"]:require(m.get("native_sponsorship_disclosure_ready") is True,"Native sponsorship disclosure required")
        p=self.get(c,"provenance",m["provenance"])
        require(p["video_hash"]==m["video_hash"] and p["status"]!="failed_verification","Provenance hold")
        sc=self.get(c,"screen",m["screen"])
        require(sc["video_hash"]==m["video_hash"],"Screening scope mismatch")
        if sc["matches"]:require(m.get("matches_reviewed_and_cleared") is True,"Review matching reference candidates")
        if m["platform"]!="studio":
            t=self.get(c,"traffic",m["traffic"])
            require(t["creator"]==m["creator"] and t["channel"]==m["channel"] and (today()-date(t["end"])).days<=30,"Recent channel traffic review required")
            if t["flags"]:require(m.get("traffic_anomalies_reviewed") is True,"Traffic anomaly review required")
        self._holds(c,hashes)
    def review(self,d,path):
        for k in ("id","creator","reviewer","channel"):ident(d[k])
        require(d["creator"]!=d["reviewer"],"Independent release reviewer required")
        sha(d["release_hash"]);sha(d["inventory_evidence_hash"])
        require(d.get("human_approved") is True,"Human approval required")
        m=dict(d,video_hash=filehash(path))
        with self.tx() as c:
            self._validate(c,m)
            return self.put(c,"release",d["id"],dict(m,review_hash=digest(m)))
    def gate(self,release,path,manifest_hash,platform,channel,creator,synthetic=None,made_for_kids=None,territories=None,window=None):
        with self.tx() as c:
            m=self.get(c,"release",release)
            require(m["video_hash"]==filehash(path) and m["release_hash"]==manifest_hash,"Exact media or release manifest changed")
            require((m["platform"],m["channel"],m["creator"])==(platform,channel,creator),"Release scope mismatch")
            if synthetic is not None:require(m["synthetic"]==synthetic,"AI disclosure mismatch")
            if made_for_kids is not None:require(m["made_for_kids"]==made_for_kids,"Audience declaration mismatch")
            if territories is not None:require(set(m["territories"])==set(territories),"Territorial review mismatch")
            if window is not None:require([m["start"],m["end"]]==list(window),"Distribution window mismatch")
            self._validate(c,m)
            return {"status":"operator_gate_pass_not_platform_approval","review_hash":m["review_hash"],"paid_promotion":m["paid_promotion"],"synthetic":m["synthetic"],"made_for_kids":m["made_for_kids"]}
    def graph(self):
        with self.tx() as c:
            nodes=[];edges=[]
            for kind in ("snapshot","grant","revocation","reference","screen","traffic","provenance","claim","claim_event","release"):
                for row in self.all(c,kind):
                    n=kind+":"+row["id"];nodes.append({"id":n,"kind":kind})
                    refs=[]
                    if kind=="release":refs=[("snapshot",row["snapshot"]),("screen",row["screen"]),("provenance",row["provenance"])]+[("grant",i) for i in row["grants"]]
                    if kind=="revocation":refs=[("grant",row["id"])]
                    if kind=="claim_event":refs=[("claim",row["claim"])]
                    if kind=="screen":refs=[("reference",r["reference"]) for r in row["matches"]]
                    edges.extend({"from":n,"to":k+":"+i} for k,i in refs)
            return {"nodes":nodes,"edges":edges}

def require_commercial_gate(release,path,manifest_hash,platform,channel,creator,synthetic=None,made_for_kids=None,territories=None,window=None):
    db=os.getenv("CINEVERSE_COMPLIANCE_DB","")
    require(bool(db),"Configure CINEVERSE_COMPLIANCE_DB and obtain current compliance approval before commercial release")
    return Compliance(db).gate(release,path,manifest_hash,platform,channel,creator,synthetic,made_for_kids,territories,window)

def main():
    import time
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",required=True)
    p.add_argument("action",choices=["rules","snapshot","grant","revoke","reference","screen","traffic","provenance","claim","claim-event","review","gate","graph"])
    p.add_argument("--input");p.add_argument("--video");a=p.parse_args();c=Compliance(a.db)
    if a.action=="graph":result=c.graph()
    else:
        d=json.loads(Path(a.input).read_text())
        if a.action=="rules":result=source_rules(d["platform"],d["providers"])
        elif a.action=="snapshot":result=c.snapshot(dict(d,issued_ns=time.time_ns()))
        elif a.action=="gate":result=c.gate(d["id"],a.video,d["release_hash"],d["platform"],d["channel"],d["creator"],d.get("synthetic"),d.get("made_for_kids"))
        else:
            fn=getattr(c,a.action.replace("-","_"));result=fn(d,a.video) if a.action in {"reference","screen","provenance","review"} else fn(d)
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
