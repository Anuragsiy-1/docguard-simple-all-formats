"""Command line entry point: python -m docguard.cli --help."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from docguard.utils import load_config,seed_everything
from docguard.seal import keygen,seal_file,seal_pdf,verify_file
from docguard.data import make_dataset
from docguard.detect import train_model,detect_image
from docguard.explain import explain_regions
from docguard.eval import evaluate
from docguard.policy import decide
def main():
 p=argparse.ArgumentParser(prog='docguard');sub=p.add_subparsers(dest='cmd',required=True)
 for x in ['keygen','make-data','train','evaluate','all']: q=sub.add_parser(x);q.add_argument('--quick',action='store_true')
 q=sub.add_parser('seal');q.add_argument('file');q.add_argument('--keys',default='keys')
 q=sub.add_parser('verify');q.add_argument('file')
 q=sub.add_parser('detect');q.add_argument('file');q.add_argument('--model',default='models/best.pt')
 q=sub.add_parser('pipeline');q.add_argument('file');q.add_argument('--risk',choices=['low','high'],default='low');q.add_argument('--model',default='models/best.pt')
 a=p.parse_args();cfg=load_config(quick=getattr(a,'quick',False));seed_everything(cfg['seed'])
 if a.cmd=='keygen': print(*keygen())
 elif a.cmd=='make-data':print(make_dataset(cfg['data_dir'],cfg['image_size'],cfg['train_count'],cfg['val_count'],cfg['test_count'],cfg['seed']))
 elif a.cmd=='seal':
  file=Path(a.file); key=Path(a.keys)/'issuer_private.pem'; cert=Path(a.keys)/'issuer_cert.pem'
  print(seal_pdf(file,key,cert) if file.suffix.lower()=='.pdf' else seal_file(file,key,cert))
 elif a.cmd=='verify':print(json.dumps(verify_file(a.file),indent=2))
 elif a.cmd=='train': print(train_model(cfg['data_dir'],'models/best.pt',cfg['image_size'],cfg['epochs'],cfg['batch_size'],cfg['learning_rate']))
 elif a.cmd=='detect':
  prob,mask,regions=detect_image(a.file,a.model);print(json.dumps(explain_regions(a.file,regions,'results/detection_overlay.png'),indent=2))
 elif a.cmd=='evaluate':print(evaluate(cfg['data_dir'],'models/best.pt',cfg['results_dir']).to_string(index=False))
 elif a.cmd=='all':
  make_dataset(cfg['data_dir'],cfg['image_size'],cfg['train_count'],cfg['val_count'],cfg['test_count'],cfg['seed']);train_model(cfg['data_dir'],'models/best.pt',cfg['image_size'],cfg['epochs'],cfg['batch_size'],cfg['learning_rate']);print(evaluate(cfg['data_dir'],'models/best.pt',cfg['results_dir']).to_string(index=False))
 elif a.cmd=='pipeline':
  s=verify_file(a.file);flag=False
  if s['status'] not in ('VALID','INVALID'):
   _,m,r=detect_image(a.file,a.model);flag=bool(r);s['evidence']=explain_regions(a.file,r,'results/pipeline_overlay.png')
  s['decision']=decide(s['status'],flag,a.risk);print(json.dumps(s,indent=2))
if __name__=='__main__':main()
