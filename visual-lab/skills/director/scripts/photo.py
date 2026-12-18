"""Offline still-photo montage. Local images and text only."""
import argparse, json, os, shutil, subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageOps, ImageFont, ImageDraw, ImageFilter

def caption(size, text, fontfile):
    w,h=size
    overlay=Image.new("RGBA",size)
    if not text:
        return overlay
    d=ImageDraw.Draw(overlay)
    for sz in range(int(min(size)*.067),int(min(size)*.033),-1):
        f=ImageFont.truetype(fontfile,sz)
        lines=[]
        for word in text.split():
            if lines and d.textlength(lines[-1]+" "+word,font=f)<w*.80:
                lines[-1]+=" "+word
            else:
                lines.append(word)
        if len(lines)<=3 and all(d.textlength(x,font=f)<=w*.80 for x in lines):
            break
    else:
        raise ValueError("Shorten the caption to fit three lines")
    y=int(h*.83)-len(lines)*sz*1.25
    d.rounded_rectangle((w*.06,y-sz*.45,w*.94,h*.83+sz*.4),sz*.45,fill=(10,16,24,214))
    for line in lines:
        d.text((w*.5,y),line,font=f,anchor="mt",fill="white")
        y+=sz*1.25
    return overlay

def main():
    p=argparse.ArgumentParser()
    p.add_argument("plan",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--font")
    p.add_argument("--wide",action="store_true")
    p.add_argument("--preview",action="store_true")
    a=p.parse_args()
    if a.output.exists() or a.output.suffix.lower()!=".mp4":
        p.error("Choose a new .mp4 filename")
    for tool in ("ffmpeg","ffprobe"):
        if not shutil.which(tool):
            p.error("Missing "+tool)
    fonts=["/System/Library/Fonts/Supplemental/Arial Bold.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf","C:/Windows/Fonts/arialbd.ttf"]
    font=a.font or next((x for x in fonts if Path(x).is_file()),"DejaVuSans.ttf")
    shots=json.loads(a.plan.read_text(encoding="utf-8"))
    if not isinstance(shots,list) or not shots:
        p.error("Empty shot list")
    if a.preview:
        shots=shots[:1]
    size=(540,960) if a.preview else (1080,1920)
    if a.wide:
        size=size[::-1]
    w,h=size
    fps=24 if a.preview else 30
    frames=0
    with tempfile.TemporaryDirectory(dir=a.output.parent) as tmp:
        dest=Path(tmp)/"movie.mp4"
        cmd=["ffmpeg","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{w}x{h}","-r",str(fps),"-i","pipe:0","-an","-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(dest)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            try:
                for shot in shots:
                    sec=float(shot["seconds"])
                    if not 0<sec<=120:
                        p.error("Shot duration must be in (0,120]")
                    n=max(1,round(fps*(min(sec,5) if a.preview else sec)))
                    x,y=shot.get("focus",[.5,.5])
                    if not (0<=x<=1 and 0<=y<=1):
                        p.error("Invalid focus")
                    with Image.open(a.plan.parent/shot["image"]) as src:
                        im=ImageOps.exif_transpose(src).convert("RGB")
                    back=ImageOps.fit(im,(w//4,h//4)).filter(ImageFilter.GaussianBlur(12)).resize(size)
                    back=Image.blend(back,Image.new("RGB",size,(8,14,24)),.45)
                    layer=caption(size,shot.get("text","").strip(),font)
                    ratio=min(w/im.width,h/im.height)
                    if im.width>2*w or im.height>2*h:
                        im.thumbnail((2*w,2*h))
                        ratio=min(w/im.width,h/im.height)
                    for i in range(n):
                        t=i/max(1,n-1)
                        scale=ratio*(1+.085*t*t*(3-2*t))
                        dx=(w-im.width*scale)*x
                        dy=(h-im.height*scale)*y
                        frame=back.copy()
                        rect=(max(0,round(dx)),max(0,round(dy)),min(w,round(dx+im.width*scale)),min(h,round(dy+im.height*scale)))
                        l,u,r,b=rect
                        cut=im.transform((r-l,b-u),Image.Transform.AFFINE,(1/scale,0,(l-dx)/scale,0,1/scale,(u-dy)/scale),Image.Resampling.BILINEAR)
                        frame.paste(cut,(l,u))
                        frame.paste(layer,mask=layer)
                        proc.stdin.write(frame.tobytes())
                        frames+=1
            finally:
                proc.stdin.close()
            if proc.wait():
                raise RuntimeError("FFmpeg failed")
        info=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(dest)]))["streams"][0]
        if (info["width"],info["height"],int(info["nb_frames"]))!=(w,h,frames):
            raise RuntimeError("Unexpected video output")
        os.link(dest,a.output)
        print(w,h,fps,frames,info["codec_name"])
if __name__=="__main__":
    main()
