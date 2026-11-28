# PRISM SCENE competition package

경진대회 현장에서는 압축을 풀고 `demo/start-competition-demo.bat`를 더블클릭합니다. 준비 결과 서버와 Chrome 전체화면 시작 화면이 함께 열립니다. 시작 화면의 `에셋 생성 시작`에서 물체 사진 업로드·마스크·메시 결과를 보고, 완료 화면의 `3D 공간에 배치 · 씬 그래프 갱신` 버튼으로 창고 현장에 가져올 수 있습니다. 이후 자산 대장·관계 그래프·이격 판정·추가·삭제를 실제 UI에서 조작할 수 있습니다.

이 패키지는 AI 추론을 무대에서 기다리지 않도록 준비된 Gaussian splat, 그래프, SAM3 마스크, TRELLIS GLB를 사용합니다. 배치와 이동·이격 계산은 기존 브라우저 로직이 실시간으로 실행됩니다. 다른 Windows 노트북에는 Python 3.12와 Node.js LTS가 필요합니다. 인터넷 없이 실행하려면 프로젝트의 `frontend/node_modules`와 `demo_assets/public`을 함께 복사해야 합니다.

배포용 폴더는 `demo/package-competition.ps1`로 만들 수 있습니다. 기본 앱 소스·원본 캐시는 포함하지 않고, 실행에 필요한 프론트·준비 자산·데모 서버·런처만 묶습니다.
