"""Small dual RGB/frequency U-Net-like segmentation model."""
from __future__ import annotations
import torch
from torch import nn
import torch.nn.functional as F
class Block(nn.Module):
 def __init__(self,a,b): super().__init__(); self.x=nn.Sequential(nn.Conv2d(a,b,3,1,1),nn.BatchNorm2d(b),nn.ReLU(),nn.Conv2d(b,b,3,1,1),nn.BatchNorm2d(b),nn.ReLU())
 def forward(self,x): return self.x(x)
class DualStreamNet(nn.Module):
 def __init__(self, base:int=16, frequency:bool=True):
  super().__init__(); self.frequency=frequency; self.a1=Block(3,base);self.a2=Block(base,base*2); self.pool=nn.MaxPool2d(2); self.b=Block(base*2,base*4)
  self.freq=nn.Sequential(nn.Conv2d(1,base,3,2,1),nn.ReLU(),nn.Conv2d(base,base*2,3,2,1),nn.ReLU()) if frequency else None
  self.up=nn.ConvTranspose2d(base*4+(base*2 if frequency else 0),base*2,2,2);self.dec=Block(base*4,base*2);self.out=nn.Conv2d(base*2,1,1)
 def forward(self,x):
  s=self.a1(x); a=self.a2(self.pool(s)); b=self.b(self.pool(a));
  if self.frequency:
   f=self.freq(x.mean(1,keepdim=True)); f=F.interpolate(f,b.shape[-2:],mode='bilinear',align_corners=False); b=torch.cat([b,f],1)
  u=self.up(b); u=F.interpolate(u,a.shape[-2:],mode='bilinear',align_corners=False); return F.interpolate(self.out(self.dec(torch.cat([u,a],1))),x.shape[-2:],mode='bilinear',align_corners=False)
