"""Compose generated media and authorized stills into a reviewable, local MP4.
All media is normalized to fixed geometry, 24fps and stereo AAC; no provider calls.
"""
import subprocess,tempfile,textwrap
from pathlib import Path
from PIL import Image,ImageDraw,ImageOps
from .render import font
from .store import ROOT,uid

def ff(args,timeout=120):
    subprocess.run(["ffmpeg","-nostdin","-loglevel","error","-y",*args],check=True,timeout=timeout)

def still(path,scene,w,h,index):
    if path:
        with Image.open(path) as im:
            return ImageOps.fit(im.convert("RGB"),(w,h))
    im=Image.new("RGB",(w,h),(15,25,45));d=ImageDraw.Draw(im)
    d.text((40,55),f"SCENE {index+1} • AI-assisted",font=font(24),fill=(140,190,255))
    y=150
    for line in textwrap.wrap(scene["title"],22 if w<h else 40):
        d.text((40,y),line,font=font(40),fill="white");y+=52
    for line in textwrap.wrap(scene["action"],28 if w<h else 62)[:10]:
        d.text((40,y),line,font=font(25),fill="white");y+=35
    return im

def assemble(plan,experience,assets,generated):
    w,h=(720,1280) if experience=="reels_universe" else (1280,720)
    dest=ROOT/"renders"/(uid()+".mp4")
    try:
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            tmp=Path(tmp);clips=[]
            for i,scene in enumerate(plan["scenes"]):
                media=generated.get(i,{});duration=str(scene["seconds"])
                if "video" in media:
                    args=["-stream_loop","-1","-i",str(media["video"])]
                else:
                    image=tmp/f"{i}.png"
                    still(media.get("image") or (assets[i%len(assets)] if assets else None),scene,w,h,i).save(image)
                    args=["-loop","1","-i",str(image)]
                audio=[]
                for kind in ("voice","music"):
                    if kind in media:
                        args.extend(["-i",str(media[kind])]);audio.append(kind)
                if not audio:
                    args.extend(["-f","lavfi","-i","anullsrc=r=48000:cl=stereo"])
                    sound="[1:a]apad[a]"
                elif len(audio)==1:
                    sound="[1:a]aresample=48000,apad[a]"
                else:
                    sound="[1:a]aresample=48000,volume=1,apad[v];[2:a]aresample=48000,volume=0.22,apad[m];[v][m]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.9[a]"
                vf=f"[0:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=24,format=yuv420p[vout]"
                clip=tmp/f"{i}.mp4"
                ff([*args,"-filter_complex",vf+";"+sound,"-map","[vout]","-map","[a]","-t",duration,
                    "-c:v","libx264","-threads","2","-c:a","aac","-ar","48000","-ac","2",str(clip)])
                clips.append(f"file '{i}.mp4'")
            (tmp/"list.txt").write_text("\n".join(clips))
            ff(["-f","concat","-safe","1","-i",str(tmp/"list.txt"),"-c","copy","-movflags","+faststart",str(dest)])
        return dest.name
    except BaseException:
        dest.unlink(missing_ok=True);raise
