"""Explainable regional evidence checks with OCR fallback."""
from __future__ import annotations
import re
from pathlib import Path
import cv2, numpy as np
def numeric_check(text:str)->dict:
 nums=[float(x) for x in re.findall(r'\$\s*(\d+(?:\.\d{1,2})?)',text)]; totals=re.findall(r'TOTAL\s*:\s*\$\s*(\d+(?:\.\d{1,2})?)',text,re.I)
 if totals and len(nums)>1: return {'passed':abs(sum(nums[:-1])-float(totals[-1]))<.02,'reason':'line items do not sum to stated total' if abs(sum(nums[:-1])-float(totals[-1]))>=.02 else 'amounts are consistent'}
 return {'passed':True,'reason':'no complete amount set recognised'}
def explain_regions(image,regions,output=None):
 im=cv2.imread(str(image));gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY); reports=[]
 try:
  import pytesseract; text=pytesseract.image_to_string(im); ocr_warning=None
 except Exception: text='';ocr_warning='Tesseract unavailable; numeric OCR check skipped.'
 check=numeric_check(text); overlay=im.copy()
 for i,r in enumerate(regions,1):
  x,y,w,h=r['bbox'];roi=gray[max(0,y):y+h,max(0,x):x+w];around=gray[max(0,y-h):min(gray.shape[0],y+2*h),max(0,x-w):min(gray.shape[1],x+2*w)]
  mismatch=abs(float(roi.std())-float(around.std()))/(float(around.std())+1e-6)
  reason=f'Region {i}: detector confidence {r["confidence"]:.0%}; font/rendering mismatch score {mismatch:.0%}' + (f' and {check["reason"]}.' if not check['passed'] else '.')
  reports.append({**r,'font_mismatch_score':mismatch,'numeric_check':check,'reason':reason});cv2.rectangle(overlay,(x,y),(x+w,y+h),(0,0,255),2)
 if output: cv2.imwrite(str(output),overlay)
 return {'regions':reports,'ocr_warning':ocr_warning,'overlay':str(output) if output else None}

def probability_overlay(image, probability, regions, output=None):
 """Draw an interpretable probability heatmap and only accepted review boxes."""
 original=cv2.imread(str(image)); heat=(np.clip(probability,0,1)*255).astype(np.uint8)
 colored=cv2.applyColorMap(heat,cv2.COLORMAP_TURBO); overlay=cv2.addWeighted(original,.62,colored,.38,0)
 for index,region in enumerate(regions,1):
  x,y,w,h=region['bbox'];cv2.rectangle(overlay,(x,y),(x+w,y+h),(0,0,255),2)
  cv2.putText(overlay,f'R{index} {region["confidence"]:.0%}',(x,max(18,y-5)),cv2.FONT_HERSHEY_SIMPLEX,.5,(0,0,180),2,cv2.LINE_AA)
 if output: cv2.imwrite(str(output),overlay)
 return overlay
