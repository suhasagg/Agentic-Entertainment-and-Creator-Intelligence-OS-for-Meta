"""Local storyboard preview, not photorealistic AI video. No shell invocation."""
import subprocess, tempfile, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
from .store import ROOT, uid

def font(size):
    try: return ImageFont.truetype("DejaVuSans.ttf",size)
    except OSError: return ImageFont.load_default()

def render(plan, experience, assets):
    vertical=experience=="reels_universe"
    w,h=(720,1280) if vertical else (1280,720)
    dest=ROOT/"renders"/(uid()+".mp4")
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        tmp=Path(tmp); clips=[]
        for i,scene in enumerate(plan["scenes"]):
            image=Image.new("RGB",(w,h),(14,23,43))
            if assets:
                with Image.open(assets[i%len(assets)]) as src:
                    image=ImageOps.fit(src.convert("RGB"),(w,h))
                overlay=Image.new("RGB",(w,h),(12,20,35))
                image=Image.blend(image,overlay,0.65)
            d=ImageDraw.Draw(image)
            d.rectangle((0,0,w,12),fill=(70,140,255))
            d.text((44,48),f"SCENE {i+1:02d} / {len(plan['scenes']):02d}",font=font(25),fill=(130,185,255))
            y=int(h*.22)
            for line in textwrap.wrap(scene["title"],width=22 if vertical else 36):
                d.text((44,y),line,font=font(42),fill="white");y+=55
            y+=24
            for line in textwrap.wrap(scene["action"],width=30 if vertical else 65)[:11]:
                d.text((44,y),line,font=font(27),fill=(225,230,241));y+=36
            d.text((44,h-70),"AI-assisted storyboard preview",font=font(22),fill="white")
            image.save(tmp/f"{i}.png")
            clip=tmp/f"{i}.mp4"
            subprocess.run(["ffmpeg","-nostdin","-loglevel","error","-y","-loop","1","-i",str(tmp/f"{i}.png"),"-t",str(scene["seconds"]),"-r","24","-c:v","libx264","-pix_fmt","yuv420p","-threads","2",str(clip)],check=True,timeout=90)
            clips.append(f"file '{i}.mp4'")
        (tmp/"concat.txt").write_text("\n".join(clips))
        try:
            subprocess.run(["ffmpeg","-nostdin","-loglevel","error","-y","-f","concat","-safe","1","-i",str(tmp/"concat.txt"),"-c","copy","-movflags","+faststart",str(dest)],check=True,timeout=60)
        except BaseException:
            dest.unlink(missing_ok=True);raise
    return dest.name
