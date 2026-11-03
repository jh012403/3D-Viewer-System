"""Record only the clearance/safe-distance interaction from the prepared scene."""
from __future__ import annotations
import asyncio, json, os, subprocess, time
import urllib.request
from pathlib import Path
import imageio_ffmpeg
from playwright.async_api import async_playwright
try:
    import obsws_python as obs
except Exception:
    obs = None

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'storage/obs-demo/clearance'
OUT.mkdir(parents=True,exist_ok=True)
BASE='http://127.0.0.1:5174/scene.html?scene=twin-logistics'

class Recorder:
    def __init__(self,pw):
        self.pw=pw;self.browser=None;self.context=None;self.page=None;self.obs=None;self.owned=False;self.ffmpeg=None;self.fflog=None
        self.report={'mode':'DEMO_MODE=1','clips':[],'skipped':[],'fallback_substitutions':['Prepared warehouse graph, GLB and fixed movement coordinates; status calculation remains PlacementSimulation.inspect().']}

    async def ensure_services(self):
        try:
            urllib.request.urlopen('http://127.0.0.1:5174/scene.html',timeout=2).close();return
        except Exception:pass
        env={**os.environ,'DEMO_MODE':'1','PYTHONUTF8':'1'}
        self.service=subprocess.Popen(['powershell','-ExecutionPolicy','Bypass','-File',str(ROOT/'demo/start-demo.ps1')],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        self.front=subprocess.Popen(['C:/Program Files/nodejs/node.exe','frontend/node_modules/vite/bin/vite.js','--config','demo/vite.demo.mjs'],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for _ in range(30):
            try: urllib.request.urlopen('http://127.0.0.1:5174/scene.html',timeout=2).close();return
            except Exception: await asyncio.sleep(1)
        raise RuntimeError('Prepared demo frontend did not start on port 5174')

    async def start_browser(self):
        self.browser=await self.pw.chromium.launch(channel='chrome',headless=False,args=['--kiosk','--window-position=0,0','--window-size=1920,1080','--enable-gpu','--use-angle=d3d11'])
        self.context=await self.browser.new_context(viewport={'width':1920,'height':1080},device_scale_factor=1)
        await self.context.add_init_script(path=str(ROOT/'demo/overlay.js'))
        self.page=await self.context.new_page();await self.page.goto(BASE);await self.page.wait_for_selector('#scenes .scene-card',timeout=30000)
        session=await self.context.new_cdp_session(self.page);win=await session.send('Browser.getWindowForTarget');await session.send('Browser.setWindowBounds',{'windowId':win['windowId'],'bounds':{'windowState':'fullscreen'}});await session.detach()
        await self.page.wait_for_function('window.sceneWorkspace?.manifest?.id === "twin-logistics" && !window.sceneWorkspace.loading',timeout=60000)
        await self.page.evaluate('window.__demoCaption?.("이격 판정 시뮬레이션 · 이동 중 실시간 검사")')
        await self.page.locator('#tabEdit').click();await self.page.locator('#demoProp').click();await self.page.wait_for_function('!!window.sceneWorkspace.placement.pending',timeout=20000)
        await self.page.locator('[data-spot="spot-0"]').click();await self.page.wait_for_function('!!window.sceneWorkspace.simulation.draft',timeout=20000)
        await self.page.wait_for_timeout(1200)

    async def start_capture(self,path):
        secret=os.getenv('PRISM_OBS_PASSWORD','')
        if obs:
            try:
                self.obs=await asyncio.to_thread(obs.ReqClient,host='127.0.0.1',port=4455,password=secret,timeout=3)
                if not (await asyncio.to_thread(self.obs.get_record_status)).output_active:
                    await asyncio.to_thread(self.obs.start_record);self.owned=True;return 'obs-websocket'
            except Exception:self.obs=None
        ff=imageio_ffmpeg.get_ffmpeg_exe();log=open(path.with_suffix('.log'),'wb')
        proc=await asyncio.create_subprocess_exec(ff,'-y','-f','gdigrab','-framerate','30','-video_size','1920x1080','-i','desktop','-c:v','h264_nvenc','-cq','20','-pix_fmt','yuv420p',str(path),stdin=asyncio.subprocess.PIPE,stdout=log,stderr=log)
        await asyncio.sleep(2)
        if proc.returncode is not None:
            log.close();proc=await asyncio.create_subprocess_exec(ff,'-y','-f','gdigrab','-framerate','30','-video_size','1920x1080','-i','desktop','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p',str(path),stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE)
        self.ffmpeg=proc;self.fflog=log;return 'ffmpeg'

    async def stop_capture(self):
        if self.owned:
            await asyncio.to_thread(self.obs.stop_record);self.owned=False;return
        if self.ffmpeg:
            try:self.ffmpeg.stdin.write(b'q\n');await self.ffmpeg.stdin.drain()
            except Exception:pass
            try:await asyncio.wait_for(self.ffmpeg.wait(),30)
            except Exception:self.ffmpeg.kill()
            if self.fflog:self.fflog.close()
            self.ffmpeg=None

    async def setup_state(self,mode):
        await self.page.evaluate('''(mode)=>{const s=window.sceneWorkspace,sim=s.simulation,item=sim.draft;if(!item)throw Error('draft missing');const obstacles=sim.obstacles(item);const target=obstacles.find(x=>x.id==='rack')||obstacles[0];const b=target.box;const center=(b.min[0]+b.max[0])/2;let x=center,z=(b.min[2]+b.max[2])/2;if(mode==='safe'||mode==='safe_start'){x=mode==='safe_start'?0.9:0.55;z=-3.12}else if(mode==='violation'){x=center;z=(b.min[2]+b.max[2])/2}else{x=0.55;z=-3.12};item.object.position.x=x;item.object.position.z=z;s.placement.ground(item,item.supportPoint);sim.inspect();s.placement.update();}''',mode)
        await self.page.wait_for_timeout(500)

    async def move(self,mode):
        await self.setup_state('violation' if mode=='recover' else ('safe_start' if mode=='safe' else 'safe'))
        if mode=='safe':
            await self.page.evaluate('''async()=>{const s=window.sceneWorkspace,sim=s.simulation,item=sim.draft;const start=.9,end=.55;for(let i=1;i<=24;i++){const t=i/24;item.object.position.x=start+(end-start)*t;sim.inspect();s.placement.update();await new Promise(r=>setTimeout(r,150));}}''')
            return
        # Move along a horizontal line in 24 small browser-side steps. Every
        # step invokes the same simulation inspect/update used by the gizmo.
        await self.page.evaluate('''async(mode)=>{const s=window.sceneWorkspace,sim=s.simulation,item=sim.draft;const start=item.object.position.x;const end=mode==='violation'?0.08:0.55;for(let i=1;i<=24;i++){const t=i/24;item.object.position.x=start+(end-start)*t;sim.inspect();s.placement.update();await new Promise(r=>setTimeout(r,150));}}''',mode)

    async def hold(self,seconds):await self.page.wait_for_timeout(int(seconds*1000))

    async def clip(self,name,mode,graph=False):
        path=OUT/(name+'.mkv');start=time.monotonic();status='completed';reason=None;rec_mode=None
        try:
            await self.setup_state('violation' if mode=='recover' else 'safe');await self.hold(2)
            rec_mode=await self.start_capture(path)
            await self.hold(2)
            await self.move(mode)
            await self.hold(3)
            if graph:
                await self.page.locator('#tabGraph').click();await self.hold(3)
            await self.hold(2)
        except Exception as e:
            status='failed';reason=str(e);self.report['skipped'].append({'clip':name,'reason':reason})
        finally:
            try:await self.stop_capture()
            except Exception as e:self.report['skipped'].append({'clip':name,'reason':'stop: '+str(e)})
        if path.exists():
            mp4=path.with_suffix('.mp4');ff=imageio_ffmpeg.get_ffmpeg_exe();p=await asyncio.create_subprocess_exec(ff,'-y','-i',str(path),'-c','copy','-movflags','+faststart',str(mp4),stdout=asyncio.subprocess.DEVNULL,stderr=asyncio.subprocess.PIPE);await p.communicate()
            if p.returncode!=0:
                p=await asyncio.create_subprocess_exec(ff,'-y','-i',str(path),'-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-c:a','aac',str(mp4),stdout=asyncio.subprocess.DEVNULL,stderr=asyncio.subprocess.PIPE);await p.communicate()
            self.report['clips'].append({'name':name,'path':str(mp4),'status':status,'recording_mode':rec_mode,'duration_seconds':round(time.monotonic()-start,2),'reason':reason})

    async def run(self):
        if os.getenv('DEMO_MODE')!='1':raise RuntimeError('Set DEMO_MODE=1 for fixed clearance clips')
        async with async_playwright() as pw:
            self.pw=pw
            await self.ensure_services()
            await self.start_browser()
            try:
                await self.clip('clip1_safe','safe')
                await self.clip('clip2_violation','violation')
                await self.clip('clip3_recover','recover')
                await self.clip('clip4_graph','violation',graph=True)
            finally:
                if self.owned or self.ffmpeg:await self.stop_capture()
                await self.context.close();await self.browser.close()
        concat=OUT/'concat.txt';concat.write_text('\n'.join("file '"+str(Path(c['path']).resolve()).replace("'","'\\''")+"'" for c in self.report['clips']),encoding='utf-8')
        full=OUT/'clearance_full.mp4';ff=imageio_ffmpeg.get_ffmpeg_exe();p=await asyncio.create_subprocess_exec(ff,'-y','-f','concat','-safe','0','-i',str(concat),'-c','copy',str(full),stdout=asyncio.subprocess.DEVNULL,stderr=asyncio.subprocess.PIPE);await p.communicate()
        if p.returncode!=0:
            p=await asyncio.create_subprocess_exec(ff,'-y','-f','concat','-safe','0','-i',str(concat),'-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-c:a','aac',str(full),stdout=asyncio.subprocess.DEVNULL,stderr=asyncio.subprocess.PIPE);await p.communicate()
        self.report['full_path']=str(full);(OUT/'run.json').write_text(json.dumps(self.report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(self.report,ensure_ascii=False,indent=2))

if __name__=='__main__':asyncio.run(Recorder(None).run())
