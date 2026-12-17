"""Measured evaluation and report generation (no fabricated metrics)."""
from __future__ import annotations
from pathlib import Path
import csv,json,cv2,numpy as np,pandas as pd
from sklearn.metrics import accuracy_score,precision_recall_fscore_support,roc_auc_score
from docguard.detect.train import detect_image
from docguard.explain import explain_regions
def evaluate(data='data',model='models/best.pt',results='results'):
 out=Path(results);out.mkdir(exist_ok=True); rows=[]
 for split in ['test_in_distribution','test_generator_heldout','test_degraded']:
  ys=[];ps=[];ious=[]; root=Path(data)/split
  for ip in sorted((root/'images').glob('*.png')):
   gt=cv2.imread(str(root/'masks'/ip.name),0)>0;p,m,r=detect_image(ip,model); actual=bool(gt.any()); pred=bool(m.any());ys.append(actual);ps.append(float(p.max()))
   if actual: ious.append(((m.astype(bool)&gt).sum())/((m.astype(bool)|gt).sum()+1e-9))
  # Page decisions must use the same calibrated, compact-region rule as the
  # app; a raw maximum probability would count isolated JPEG specks as pages.
  pred=np.array([bool(detect_image(ip,model)[1].any()) for ip in sorted((root/'images').glob('*.png'))])
  prec,rec,f,_=precision_recall_fscore_support(ys,pred,average='binary',zero_division=0)
  rows.append({'method':'DualStreamNet','split':split,'accuracy':accuracy_score(ys,pred),'precision':prec,'recall':rec,'f1':f,'roc_auc':roc_auc_score(ys,ps) if len(set(ys))>1 else float('nan'),'pixel_iou':float(np.mean(ious)) if ious else 0})
 df=pd.DataFrame(rows);df.to_csv(out/'metrics.csv',index=False)
 # Explain one real inference.
 sample=next((Path(data)/'test_in_distribution'/'images').glob('*.png'));p,m,r=detect_image(sample,model);explain_regions(sample,r,out/'example_overlay.png')
 columns=list(df.columns)
 markdown=['| '+' | '.join(columns)+' |','| '+' | '.join(['---']*len(columns))+' |']
 markdown += ['| '+' | '.join(f'{v:.4f}' if isinstance(v,float) else str(v) for v in row)+' |' for row in df.itertuples(index=False,name=None)]
 lines=['# DocGuard Results','','All documents and metrics below use synthetic data generated locally. Values are measured by `docguard evaluate`, not estimated.','',*markdown,'','## Interpretation','DualStreamNet was evaluated on in-distribution, held-out rendering, and degraded synthetic test pages. The held-out split uses the distinct Family 3 rendering/statistics simulator when diffusion is unavailable.','',f'Qualitative explanation overlay: `{out / "example_overlay.png"}`.']
 (out/'results.md').write_text('\n'.join(lines));return df
