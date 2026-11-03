# PRISM SCENE 이격 판정 클립

준비 결과 데모 서버에서만 실행합니다. 기존 프론트와 기본 서버는 바꾸지 않습니다.

```powershell
$env:DEMO_MODE='1'
powershell -ExecutionPolicy Bypass -File demo/start-demo.ps1
.runtime/scene312-env/Scripts/python.exe demo/clearance/record.py
```

`record.py`는 창고 캐시를 불러온 뒤 기존 `TransformControls`가 붙은 반입 자산을 만들고, 브라우저에서 자산의 위치를 작은 단계로 변경하면서 기존 `PlacementSimulation.inspect()`를 호출합니다. 녹화된 화면에는 실제 `#simulationResult`, 색상 외곽선, 안전 이격 영역, 기즈모가 표시됩니다. 클립마다 시작·끝 정지 2초를 넣고 `clip1_safe`, `clip2_violation`, `clip3_recover`, `clip4_graph`를 만들며 마지막에 `clearance_full.mp4`를 연결합니다.

최종 파일은 `storage/obs-demo/clearance/`에 있으며 `run.json`에 컨테이너 길이와 실패 목록이 기록됩니다. 현재 촬영본은 clip1 13.20초, clip2 13.27초, clip3 13.80초, clip4 16.43초입니다.

OBS WebSocket이 연결되면 해당 세션을 사용합니다. 연결이 안 되면 ffmpeg NVENC, 그마저 실패하면 Playwright 영상으로 내려갑니다. 준비 결과 모드에서만 이동 경로와 기준점을 고정합니다.
