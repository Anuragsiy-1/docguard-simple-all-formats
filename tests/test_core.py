from pathlib import Path
import json
import numpy as np,cv2,torch,fitz
from docguard.seal import keygen,seal_file,seal_pdf,verify_file
from docguard.registry import (ServiceRegistry, create_package, read_package, compare_visual_reference,
    document_id_from_file, embed_docx_document_id, stamp_image_document_id)
from docguard.verification_report import build_verification_pdf
from docguard.detect.train import _meaningful_regions
from docguard.web_evidence import make_query
from docguard.data import generate_page
from docguard.detect.model import DualStreamNet
from docguard.explain import numeric_check
def pdf(p):
 d=fitz.open();d.new_page().insert_text((72,72),'DocGuard test');d.save(p);d.close()
def test_seal_verify(tmp_path):
 k,c=keygen(tmp_path/'keys');p=tmp_path/'a.pdf';pdf(p);s=seal_pdf(p,k,c);assert verify_file(s)['status']=='VALID'
def test_byte_flip_invalid(tmp_path):
 k,c=keygen(tmp_path/'keys');p=tmp_path/'a.pdf';pdf(p);s=seal_pdf(p,k,c);b=bytearray(s.read_bytes());b[-20]^=1;s.write_bytes(b);assert verify_file(s)['status']=='INVALID'
def test_wrong_issuer_certificate_is_rejected(tmp_path):
 k,c=keygen(tmp_path/'issuer_a');_,other_cert=keygen(tmp_path/'issuer_b');p=tmp_path/'a.pdf';pdf(p);s=seal_pdf(p,k,c);assert verify_file(s,known_cert=other_cert)['status']=='INVALID'
def test_absent(tmp_path):
 p=tmp_path/'a.pdf';pdf(p);assert verify_file(p)['status']=='ABSENT'
def test_generic_file_seal(tmp_path):
 k,c=keygen(tmp_path/'keys');p=tmp_path/'image.png';p.write_bytes(b'example image bytes');seal_file(p,k,c);assert verify_file(p)['status']=='VALID'
def test_one_file_package_uses_private_registry(tmp_path):
 k,c=keygen(tmp_path/'keys');p=tmp_path/'document.png';image=np.full((80,80,3),240,np.uint8);cv2.putText(image,'OK',(14,45),cv2.FONT_HERSHEY_SIMPLEX,.7,(0,0,0),2);cv2.imwrite(str(p),image)
 manifest_path=seal_file(p,k,c);manifest=json.loads(manifest_path.read_text());reference=p.read_bytes();registry=ServiceRegistry(tmp_path/'service'/'registry.sqlite');registry.register(manifest,'document.png',reference)
 package=create_package(p.read_bytes(),'document.png',manifest['doc_id']);ticket,name,payload=read_package(package);received=tmp_path/name;received.write_bytes(payload);Path(str(received)+'.seal.json').write_text(json.dumps(registry.get(ticket['doc_id'])['manifest']))
 assert verify_file(received)['status']=='VALID'; assert compare_visual_reference(reference,payload)['matches_reference']
def test_owner_registry_metadata_and_audit(tmp_path):
 registry=ServiceRegistry(tmp_path/'service'/'registry.sqlite');manifest={'doc_id':'owner-test','sha256':'abc'}
 registry.register(manifest,'example.pdf',b'');registry.log_event('SEALED','owner-test','example.pdf','ISSUED','test')
 assert registry.statistics()['documents']==1 and registry.statistics()['audit_events']==1
 assert registry.list_documents()[0]['original_name']=='example.pdf' and registry.list_events()[0]['outcome']=='ISSUED'
def test_user_profile_and_owned_document_list(tmp_path):
 registry=ServiceRegistry(tmp_path/'service'/'registry.sqlite');manifest={'doc_id':'profile-test','sha256':'abc'}
 registry.register(manifest,'original-report.pdf',b'',owner_id='person@example.com',owner_name='Person')
 registry.save_profile('person@example.com','Person','Document researcher',b'image','image/png')
 assert registry.get_profile('person@example.com')['display_name']=='Person'
 assert registry.list_documents_for_owner('person@example.com')[0]['original_name']=='original-report.pdf'
 assert not registry.list_documents_for_owner('other@example.com')
def test_normal_image_carries_docguard_id(tmp_path):
 import uuid
 original=tmp_path/'photo.png';cv2.imwrite(str(original),np.full((240,240,3),255,np.uint8));doc_id=str(uuid.uuid4());sealed=stamp_image_document_id(original,doc_id)
 assert document_id_from_file(sealed)==doc_id
def test_docx_carries_docguard_property(tmp_path):
 import uuid,zipfile
 source=tmp_path/'letter.docx'
 with zipfile.ZipFile(source,'w') as z:
  z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"></Types>');z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"></Relationships>');z.writestr('word/document.xml','<document/>')
 doc_id=str(uuid.uuid4());sealed=embed_docx_document_id(source,doc_id)
 assert document_id_from_file(sealed)==doc_id
def test_verification_certificate_is_pdf():
 report=build_verification_pdf({'status':'VALID','reason':'Test result','doc_id':'abc','seconds':.1,'decision':'ACCEPT','visual':{'available':True,'similarity':1.0,'regions':[]},'detector_regions':[]},'example.pdf')
 assert report.startswith(b'%PDF') and len(report)>1000
def test_detector_ignores_whole_page_and_tiny_specks():
 probability=np.zeros((100,100),np.float32);probability[:]=.9
 mask,regions=_meaningful_regions(probability,.5);assert not mask.any() and not regions
 probability[:]=0;probability[2:8,2:8]=.9
 mask,regions=_meaningful_regions(probability,.5);assert not mask.any() and not regions
def test_public_lookup_query_is_short():
 assert make_query('important public certificate text ' * 20).startswith('important')
 assert len(make_query('important public certificate text ' * 20)) <= 180
def test_mask():
 _,m,_=generate_page(256,True,2,3);assert m.any() and m.shape==(256,256)
def test_model_backward():
 n=DualStreamNet();x=torch.randn(2,3,128,128);o=n(x);assert o.shape==(2,1,128,128);o.mean().backward()
def test_numeric():assert not numeric_check('A $ 10.00 B $ 20.00 TOTAL: $ 99.00')['passed']
