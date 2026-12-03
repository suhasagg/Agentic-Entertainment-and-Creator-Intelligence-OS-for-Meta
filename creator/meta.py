"""Explicit live publishing. Never retry a mutation automatically."""
import os, re, time
import httpx

class MetaError(RuntimeError): pass

def config(platform):
    if os.getenv("META_LIVE_PUBLISH")!="1": raise MetaError("Live publishing disabled")
    prefix="META_PAGE" if platform=="facebook" else "META_IG"
    account,token=os.getenv(prefix+"_ID"),os.getenv(prefix+"_TOKEN")
    version=os.getenv("META_GRAPH_VERSION","v27.0")
    if not account or not account.isdigit() or not token or not re.fullmatch(r"v\d+\.\d+",version):
        raise MetaError("Configure account, token and Graph API version")
    return account,token,version

def publish(platform,video_url,caption,record):
    account,token,version=config(platform)
    base="https://graph.facebook.com/"+version
    auth={"Authorization":"Bearer "+token}
    def request(method,path,**kw):
        r=client.request(method,base+"/"+path,headers=auth,**kw)
        if r.is_error: raise MetaError("Graph API HTTP "+str(r.status_code))
        return r.json()
    with httpx.Client(timeout=40,follow_redirects=False) as client:
        if platform=="instagram":
            item=request("POST",account+"/media",data={"media_type":"REELS","video_url":video_url,"caption":caption})
            cid=str(item["id"]);record("container_created",cid)
            for _ in range(20):
                status=request("GET",cid,params={"fields":"status_code"}).get("status_code")
                if status=="FINISHED": break
                if status in ("ERROR","EXPIRED"): raise MetaError("Instagram container "+status)
                time.sleep(3)
            else: raise MetaError("Container processing not confirmed")
            record("finalizing",cid)
            item=request("POST",account+"/media_publish",data={"creation_id":cid})
            return str(item["id"])
        start=request("POST",account+"/video_reels",data={"upload_phase":"start"})
        vid=str(start["video_id"]);record("upload_started",vid)
        # Never follow an arbitrary upload URL or forward credentials to another host.
        from urllib.parse import urlsplit
        upload=start["upload_url"]; parsed=urlsplit(upload)
        if parsed.scheme!="https" or parsed.hostname!="rupload.facebook.com" or parsed.username or parsed.password or parsed.port not in (None,443):
            raise MetaError("Unexpected Meta upload host")
        r=client.post(upload,headers={"Authorization":"OAuth "+token,"file_url":video_url})
        if r.is_error: raise MetaError("Reels upload HTTP "+str(r.status_code))
        record("finalizing",vid)
        result=request("POST",account+"/video_reels",data={"upload_phase":"finish","video_id":vid,"video_state":"PUBLISHED","description":caption})
        if result.get("success") is not True: raise MetaError("Finish not confirmed")
        return vid

def insight(media_id,platform,fields):
    if not media_id.isdigit(): raise MetaError("Invalid media id")
    _,token,version=config(platform)
    with httpx.Client(timeout=20) as c:
        r=c.get(f"https://graph.facebook.com/{version}/{media_id}/insights",headers={"Authorization":"Bearer "+token},params={"metric":",".join(fields)})
        if r.is_error: raise MetaError("Insights unavailable for requested metrics")
        return r.json()
