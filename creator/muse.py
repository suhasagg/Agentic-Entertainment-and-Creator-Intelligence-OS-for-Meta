"""Meta Model API adapters. Explicit opt-in, fixed official host, no automatic paid POST retries."""
import os, json, base64, io, subprocess, tempfile
from pathlib import Path
from dataclasses import dataclass
import httpx
from PIL import Image,ImageOps
BASE="https://api.meta.ai/v1"
WONDER="muse-wonder-1.0"
SPARK="muse-spark-1.3"
EMBER="muse-ember-1.0"
IMAGE="muse-image-1.0"
TRANSCRIBE="muse-voice-transcribe-1.0"
SAM="sam-3.1"
MODELS={WONDER,SPARK,EMBER}
class MuseError(RuntimeError): pass
@dataclass(frozen=True)
class Route:
    base: str
    model: str
    key: str
    effort: str|None

def api_key():
    return os.getenv("MODEL_API_KEY") or os.getenv("META_MODEL_API_KEY") or ""

def route(role="director"):
    if os.getenv("LLM_PROVIDER","generic")!="muse": return None
    key=api_key()
    if not key:return None
    # Architecture and evaluation use stronger reasoning; repeatable craft roles use Ember.
    if role in ("director","remix"):
        model=os.getenv("MUSE_DIRECTOR_MODEL") or WONDER; effort="high"
    elif role.endswith("_evaluator") or role in {"personal_story","screenwriter","episode_writer","nostalgia_story","world_builder","branching_story","continuity","ensemble_writer"}:
        model=os.getenv("MUSE_CREATIVE_MODEL") or SPARK; effort="medium"
    else:
        model=os.getenv("MUSE_WORKER_MODEL") or EMBER; effort="low"
    if model not in MODELS: raise MuseError("Unsupported hosted Muse reasoning model")
    return Route(BASE,model,key,effort)

def configured():
    if os.getenv("MUSE_MEDIA_LIVE")!="1" or not api_key():
        raise MuseError("Enable MUSE_MEDIA_LIVE and configure Model API key")

def request(path,**kwargs):
    configured()
    # Bound response bytes even for base64 image/mask payloads.
    with httpx.Client(timeout=httpx.Timeout(120,connect=10),follow_redirects=False) as c:
        with c.stream("POST",BASE+path,headers={"Authorization":"Bearer "+api_key()},**kwargs) as r:
            if r.is_error: raise MuseError("Meta Model API HTTP "+str(r.status_code))
            chunks=[];total=0
            for chunk in r.iter_bytes():
                total+=len(chunk)
                if total>32*1024*1024: raise MuseError("Provider response too large")
                chunks.append(chunk)
            return json.loads(b"".join(chunks))

def generate_image(prompt,vertical=False):
    from .store import ROOT,uid
    data=request("/images/generations",json={"model":IMAGE,"prompt":prompt[:1500],"n":1,
        "size":"720x1280" if vertical else "1280x720","response_format":"b64_json","output_format":"png",
        "tool_enablement":{"enable_image_search":False,"enable_web_search":False,"enable_shell":False}})
    encoded=data["data"][0]["b64_json"]
    if len(encoded)>28*1024*1024: raise MuseError("Image payload too large")
    raw=base64.b64decode(encoded,validate=True)
    folder=ROOT/"generated";folder.mkdir(exist_ok=True)
    dest=folder/(uid()+".png")
    try:
        with Image.open(io.BytesIO(raw)) as im:
            if im.width*im.height>20_000_000: raise MuseError("Image pixel limit")
            ImageOps.exif_transpose(im).convert("RGB").save(dest,"PNG")
        return dest.name
    except BaseException:
        dest.unlink(missing_ok=True);raise

def segment_image(path:Path,concept:str):
    raw=path.read_bytes()
    if len(raw)>10*1024*1024:raise MuseError("Input exceeds limit")
    with Image.open(io.BytesIO(raw)) as im:
        if im.width*im.height>20_000_000:raise MuseError("Input exceeds pixel limit")
        out=io.BytesIO();im.convert("RGB").save(out,"PNG")
    if out.tell()>10*1024*1024:raise MuseError("Encoded image exceeds limit")
    data=request("/responses",json={"model":SAM,"stream":False,"input":[{"type":"message","role":"user","content":[
        {"type":"input_text","text":concept},{"type":"input_image","image_url":"data:image/png;base64,"+base64.b64encode(out.getvalue()).decode()}]}]})
    # Preserve the provider envelope rather than guessing a mask parser.
    return {"model":SAM,"response":data}

def transcribe_video(path:Path):
    from .store import uid
    with tempfile.TemporaryDirectory() as td:
        wav=Path(td)/"audio.wav"
        subprocess.run(["ffmpeg","-nostdin","-loglevel","error","-y","-i",str(path),"-map","0:a:0","-t","64","-ac","1","-ar","24000","-c:a","pcm_s16le",str(wav)],check=True,timeout=60)
        config={"mode":"DIARIZATION","model":TRANSCRIBE,"audioEncoding":"WAV"}
        with wav.open("rb") as audio:
            result=request("/asr/transcribe",params={"sessionId":uid()},files={"request":(None,json.dumps(config),"application/json"),"audio":("audio.wav",audio,"audio/wav")})
    turns=[]
    for t in result.get("turns",[])[:200]:
        start,end=int(t["startMs"]),int(t["endMs"])
        if 0<=start<end<=64000:
            turns.append({"startMs":start,"endMs":end,"transcript":str(t["transcript"])[:500],"speaker":str(t.get("speaker",""))[:30]})
    return {"model":TRANSCRIBE,"transcript":str(result.get("transcript",""))[:20000],"turns":turns}

def srt(turns):
    def fmt(ms):
        h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"
    return "\n\n".join(f"{i}\n{fmt(t['startMs'])} --> {fmt(t['endMs'])}\n"+t["transcript"].replace("\r"," ").replace("\n"," ") for i,t in enumerate(turns,1))+"\n"
