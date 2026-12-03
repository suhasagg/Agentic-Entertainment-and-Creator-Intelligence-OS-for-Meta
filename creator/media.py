"""Real opt-in Replicate adapter for configured pinned model versions.
No external generation until owner confirms spend; no automatic POST retry.
"""
import os,json,re,time,subprocess
from urllib.parse import urlsplit
import httpx
from .store import ROOT,uid
KINDS={"image":("image/",".png"),"video":("video/",".mp4"),"voice":("audio/",".mp3"),"music":("audio/",".mp3")}
MAX_BYTES=80*1024*1024
class MediaError(RuntimeError): pass

def configured(kind):
    if kind not in KINDS or os.getenv("MEDIA_LIVE")!="1": raise MediaError("Media generation disabled")
    token=os.getenv("REPLICATE_API_TOKEN")
    version=os.getenv("REPLICATE_"+kind.upper()+"_VERSION","")
    if not token or not re.fullmatch(r"[0-9a-f]{64}",version): raise MediaError("Pinned model version and token required")
    return token,version

def generate(kind,prompt,record,existing=None):
    token,version=configured(kind)
    opts=json.loads(os.getenv("REPLICATE_"+kind.upper()+"_INPUT_JSON","{}"))
    if not isinstance(opts,dict): raise MediaError("Invalid configured model inputs")
    field=os.getenv("REPLICATE_"+kind.upper()+"_PROMPT_FIELD","text" if kind=="voice" else "prompt")
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",field): raise MediaError("Invalid prompt field")
    # Only operator-defined defaults, never user-supplied arbitrary model inputs or asset URLs.
    opts[field]=prompt[:1500]
    with httpx.Client(timeout=httpx.Timeout(40,connect=10),follow_redirects=False) as client:
        headers={"Authorization":"Bearer "+token}
        if existing: pid=existing
        else:
            r=client.post("https://api.replicate.com/v1/predictions",headers=headers,json={"version":version,"input":opts})
            r.raise_for_status();pid=r.json()["id"];record(pid)
        if not re.fullmatch(r"[A-Za-z0-9_-]{5,100}",pid): raise MediaError("Invalid provider ID")
        for _ in range(60):
            r=client.get("https://api.replicate.com/v1/predictions/"+pid,headers=headers);r.raise_for_status();item=r.json()
            if item["status"]=="succeeded": break
            if item["status"] in ("failed","canceled"): raise MediaError("Provider job "+item["status"])
            time.sleep(5)
        else: raise MediaError("Provider still processing; reconcile by prediction ID")
        output=item["output"]
        if isinstance(output,list): output=output[0] if output else None
        if not isinstance(output,str): raise MediaError("Model must return a single media URL or list of URLs")
        u=urlsplit(output)
        if u.scheme!="https" or not u.hostname or not (u.hostname=="replicate.delivery" or u.hostname.endswith(".replicate.delivery")) or u.username or u.password or u.port not in (None,443):
            raise MediaError("Untrusted provider output host")
        folder=ROOT/"generated";folder.mkdir(exist_ok=True)
        raw=folder/(uid()+".download");dest=folder/(uid()+KINDS[kind][1])
        try:
            with client.stream("GET",output) as r:
                r.raise_for_status()
                if not r.headers.get("content-type","").startswith(KINDS[kind][0]) and r.headers.get("content-type","").split(";")[0]!="application/octet-stream": raise MediaError("Unexpected content type")
                size=0
                with raw.open("wb") as out:
                    for chunk in r.iter_bytes():
                        size+=len(chunk)
                        if size>MAX_BYTES: raise MediaError("Media exceeds size limit")
                        out.write(chunk)
            if kind=="image":
                from PIL import Image,ImageOps
                with Image.open(raw) as im:
                    if im.width*im.height>20_000_000: raise MediaError("Image exceeds pixel limit")
                    ImageOps.exif_transpose(im).convert("RGB").save(dest,"PNG")
            else:
                # Normalize provider output to browser-compatible file, enforce duration cap.
                codec=["-map","0:v:0","-an","-c:v","libx264","-pix_fmt","yuv420p","-vf","scale=1280:1280:force_original_aspect_ratio=decrease:force_divisible_by=2","-threads","2"] if kind=="video" else ["-map","0:a:0","-vn","-c:a","libmp3lame"]
                subprocess.run(["ffmpeg","-nostdin","-loglevel","error","-y","-protocol_whitelist","file,pipe","-format_whitelist","mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,mp3,wav,ogg,flac,aac","-i",str(raw),"-t","30",*codec,str(dest)],check=True,timeout=90)
            return dest.name
        except BaseException:
            dest.unlink(missing_ok=True);raise
        finally: raw.unlink(missing_ok=True)
