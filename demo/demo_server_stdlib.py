"""Dependency-free prepared demo API for the competition ZIP.

This is used only when the full local FastAPI environment is absent. It serves
the same prepared assets and response shapes, so the laptop demo still works
without the inference runtime.
"""
import json, mimetypes, os, re, time, uuid
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse

if os.environ.get('DEMO_MODE') != '1': raise SystemExit('Set DEMO_MODE=1')
ROOT=Path(__file__).resolve().parents[1]; ASSETS=ROOT/'demo_assets'
PREPARED={'demo_prepared_box':('반입 상자','적재물'),'demo_prepared_case':('파란 공구 케이스','공구'),'demo_prepared_bin':('소형 적재함','적재물'),'demo_prepared_safety':('안전 장비 박스','기타')}
jobs={k:{'started':time.monotonic()-9} for k in PREPARED}; scene_jobs={}; upload_index=0
def fixture(name): return json.loads((ASSETS/'responses'/f'{name}.json').read_text(encoding='utf-8'))
def send_json(h,value,status=200):
    data=json.dumps(value,ensure_ascii=False).encode('utf-8');h.send_response(status);h.send_header('Content-Type','application/json; charset=utf-8');h.send_header('Content-Length',str(len(data)));h.send_header('Access-Control-Allow-Origin','*');h.end_headers();h.wfile.write(data)
def job_record(jid):
    rec=fixture('job');rec['job_id']=jid;started=jobs.get(jid,{}).get('started')
    elapsed=time.monotonic()-started if started else 0
    if elapsed<8: rec.update(status='running',result=None,stage=['image_preprocess_running','asset_metadata_running','object_mesh_running','material_package_running'][min(3,int(elapsed/2))])
    return rec
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_OPTIONS(self): self.send_response(204);self.send_header('Access-Control-Allow-Origin','*');self.send_header('Access-Control-Allow-Methods','GET,POST,OPTIONS');self.send_header('Access-Control-Allow-Headers','*');self.end_headers()
    def do_GET(self):
        path=urlparse(self.path).path
        if path=='/scene-api/health':return send_json(self,{'status':'ok','demo_mode':True,'cache_count':len(list((ASSETS/'public/scene-cache').glob('*/scene.json')))})
        if path=='/scene-api/scenes':
            out=[]
            for p in (ASSETS/'public/scene-cache').glob('*/scene.json'):
                out.append({**json.loads(p.read_text(encoding='utf-8')),'url':f'/scene-cache/{p.parent.name}/scene.json'})
            return send_json(self,sorted(out,key=lambda x:x.get('sort_order',100)))
        if path.startswith('/scene-api/jobs/'):
            jid=path.rsplit('/',1)[-1];item=scene_jobs.get(jid)
            if not item:return send_json(self,{'error':'Unknown scene job'},404)
            elapsed=time.monotonic()-item['started'];stage=min(4,int(elapsed/1.6));labels=['현장 3D 복원','실측 스케일 정렬','자산 인식','자산 등록','관계 분석'];return send_json(self,{'status':'ready' if elapsed>=8 else 'running','stage':stage,'message':labels[stage],'url':f"/scene-cache/{item['scene_id']}/scene.json"})
        if path.startswith('/api/jobs/'):
            jid=path.split('/')[3]
            if path.endswith('/result'):
                rec=job_record(jid)
                if rec['status']!='completed':return send_json(self,{'error':'Prepared result not ready'},409)
                value=fixture('result');value.update(job_id=jid,job=rec);return send_json(self,value)
            if path.endswith('/exports'): value=fixture('exports');value['job_id']=jid;return send_json(self,value)
            return send_json(self,job_record(jid))
        if path=='/scene-api/generated-assets':
            src=fixture('import');out=[]
            for jid,(name,cat) in PREPARED.items():
                spec={**src['specification'],'kind':name,'demo_variant':True};out.append({'job_id':jid,'name':name,'category':cat,'specification':spec})
            return send_json(self,out)
        if path=='/scene-api/policies':return send_json(self,fixture('policies'))
        if path.startswith('/demo-api/provenance'):return send_json(self,json.loads((ASSETS/'provenance.json').read_text(encoding='utf-8')))
        return self.static(path)
    def static(self,path):
        roots=[('/scene-cache/',ASSETS/'public/scene-cache'),('/storage/',ASSETS/'public/storage'),('/scene-api/asset-files/',ASSETS/'public/scene-api/asset-files'),('/competition/',ROOT/'frontend/public/competition'),('/assets/',ROOT/'frontend/public')]
        for prefix,root in roots:
            if path.startswith(prefix):
                target=(root/path[len(prefix):]).resolve()
                if target.is_file() and target.is_relative_to(root.resolve()):
                    data=target.read_bytes();self.send_response(200);self.send_header('Content-Type',mimetypes.guess_type(str(target))[0] or 'application/octet-stream');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data);return
        self.send_response(404);self.end_headers()
    def do_POST(self):
        global upload_index
        path=urlparse(self.path).path;body=self.rfile.read(int(self.headers.get('Content-Length','0')))
        if path=='/scene-api/build':
            text=body.decode('latin1','ignore').lower();choices=['sunroom','ceramics','hall','twin-logistics'];selected=next((x for x in choices if x in text),choices[upload_index%len(choices)]);upload_index+=1;jid='demo-scene-'+uuid.uuid4().hex[:10];scene_jobs[jid]={'started':time.monotonic(),'scene_id':selected};return send_json(self,{'id':jid})
        if path=='/api/upload':jid='demo_'+uuid.uuid4().hex[:10];jobs[jid]={};return send_json(self,{'job_id':jid,'type':'image_to_3d','input_file':'/storage/uploads/job_000006/input_image.jpg','filename':'box-three-quarter.jpg'})
        if path=='/api/jobs':
            data=json.loads(body or b'{}');jid=data['job_id'];jobs.setdefault(jid,{})['started']=time.monotonic();return send_json(self,job_record(jid))
        if '/segmentation-' in path or path.endswith('/segmentation-prompt'):
            jid=path.split('/')[3];time.sleep(4);v=fixture('seg');v['job_id']=jid;return send_json(self,v)
        if path.startswith('/scene-api/generated-assets/'):
            jid=path.rsplit('/',1)[-1];src=fixture('import');src['source_job']=jid
            if jid in PREPARED:src['name'],src['category']=PREPARED[jid]
            return send_json(self,src)
        self.send_response(404);self.end_headers()
if __name__=='__main__': ThreadingHTTPServer(('127.0.0.1',int(os.environ.get('DEMO_PORT','8020'))),Handler).serve_forever()
