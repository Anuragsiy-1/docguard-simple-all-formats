"""Offline synthetic document generator and pixel-accurate tamper engine."""
from __future__ import annotations
import csv, random
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from docguard.utils import ensure, seed_everything

FONTS=["DejaVuSans.ttf","DejaVuSerif.ttf"]
def _font(n=18):
    for f in FONTS:
        try:return ImageFont.truetype(f,n)
        except OSError:pass
    return ImageFont.load_default()

def generate_page(size:int=512, tampered:bool=False, family:int=2, seed:int|None=None):
    rng=random.Random(seed); im=Image.new("RGB",(size,size),(252,250,244)); d=ImageDraw.Draw(im)
    d.rectangle((20,20,size-20,size-20),outline=(30,50,90),width=2); d.text((42,42),"NORTHSTAR SERVICES",font=_font(23),fill=(20,40,80))
    d.text((42,78),f"INVOICE  INV-{rng.randint(10000,99999)}",font=_font(14),fill=(30,30,30)); d.text((42,102),"Bill to: Alex Morgan",font=_font(14),fill=(30,30,30))
    # Layout scales down safely for the 256px quick configuration.
    y=int(size*.30); vals=[rng.randint(20,180) for _ in range(3)]; total=sum(vals)
    d.line((42,y-10,size-42,y-10),fill=(80,80,80));
    for i,v in enumerate(vals): d.text((52,y+i*34),f"Service item {i+1}",font=_font(14),fill=(20,20,20)); d.text((size-150,y+i*34),f"$ {v:.2f}",font=_font(14),fill=(20,20,20))
    d.line((42,y+103,size-42,y+103),fill=(80,80,80)); d.text((size-210,y+118),f"TOTAL: $ {total:.2f}",font=_font(18),fill=(10,10,10))
    d.text((42,size-68),"Generated synthetic document — not a real record",font=_font(10),fill=(100,100,100))
    arr=np.array(im); mask=np.zeros((size,size),np.uint8); meta={"total":total,"amounts":vals,"family":family,"tampered":tampered}
    if tampered:
        # Numeric field exactly covered by known rectangle: ground truth includes changed pixels.
        x1,y1,x2,y2=size-220,y+110,size-42,y+142
        before=arr[y1:y2,x1:x2].copy()
        if family==1:
            src=arr[y:y+32,x1:x2].copy(); arr[y1:y2,x1:x2]=cv2.resize(src,(x2-x1,y2-y1))
        else:
            arr=cv2.inpaint(arr, np.pad(np.ones((y2-y1,x2-x1),np.uint8)*255,((y1,size-y2),(x1,size-x2))), 3, cv2.INPAINT_TELEA)
            pi=Image.fromarray(arr); pd=ImageDraw.Draw(pi); altered=total+rng.randint(35,250)
            pd.text((x1+2,y1+3),f"TOTAL: $ {altered:.2f}",font=_font(18 if family==2 else 16),fill=(10,10,10)); arr=np.array(pi)
            if family==3: arr=cv2.GaussianBlur(arr,(3,3),.5)
        mask[y1:y2,x1:x2]=255; meta["altered_total"]=total+1
    noise=np.random.default_rng(seed).normal(0,1.3,arr.shape).astype(np.int16); arr=np.clip(arr.astype(np.int16)+noise,0,255).astype(np.uint8)
    return arr,mask,meta

def make_dataset(root:str|Path="data", size:int=256, train_count:int=60, val_count:int=16, test_count:int=16, seed:int=2026):
    root=Path(root); seed_everything(seed); rows=[]
    splits={"train":train_count,"val":val_count,"test_in_distribution":test_count,"test_generator_heldout":test_count,"test_degraded":test_count}
    for split,n in splits.items():
        for i in range(n):
            tampered=i%2==1; fam=3 if split=="test_generator_heldout" else (1 if i%4==1 else 2)
            img,mask,meta=generate_page(size,tampered,fam,seed+i+hash(split)%10000)
            if split=="test_degraded":
                enc=cv2.imencode('.jpg',img,[cv2.IMWRITE_JPEG_QUALITY,45])[1]; img=cv2.imdecode(enc,cv2.IMREAD_COLOR); img=cv2.GaussianBlur(img,(3,3),0)
            ip=ensure(root/split/"images")/f"{i:04d}.png"; mp=ensure(root/split/"masks")/f"{i:04d}.png"
            cv2.imwrite(str(ip),cv2.cvtColor(img,cv2.COLOR_RGB2BGR)); cv2.imwrite(str(mp),mask); rows.append([split,str(ip),str(mp),int(tampered),fam])
    with (root/"manifest.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["split","image","mask","tampered","family"]);w.writerows(rows)
    return root/"manifest.csv"
