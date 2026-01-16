# 🖥️ System Resource Monitor

실시간 시스템 리소스 모니터링 및 분석 도구

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-green.svg)

## 📋 목차

- [개요](#개요)
- [주요 기능](#주요-기능)
- [스크린샷](#스크린샷)
- [시스템 요구사항](#시스템-요구사항)
- [설치 방법](#설치-방법)
- [사용법](#사용법)
- [환경 변수 설정](#환경-변수-설정)
- [API 문서](#api-문서)
- [문제 해결](#문제-해결)
- [기여하기](#기여하기)
- [라이선스](#라이선스)

## 개요

System Resource Monitor는 실시간으로 시스템 리소스를 모니터링하고 분석하는 웹 기반 대시보드입니다. WebSocket을 통한 실시간 데이터 스트리밍으로 CPU, GPU, 메모리, 디스크, 네트워크 상태를 직관적으로 확인할 수 있습니다.

### 기술 스택

- **Backend**: Python 3.8+, FastAPI, WebSocket, psutil
- **Frontend**: Vanilla JavaScript (ES6+), Chart.js, CSS3
- **Monitoring**: psutil, GPUtil, WMI (Windows)
- **Reporting**: matplotlib, pdfkit

## 주요 기능

### 🔄 실시간 모니터링
- **CPU**: 전체 사용률, 코어별 사용률, 온도, 주파수
- **GPU**: 사용률, 메모리, 온도 (NVIDIA GPU 지원)
- **메모리**: RAM 및 Swap 사용량
- **디스크**: 파티션별 사용량, 읽기/쓰기 속도
- **네트워크**: 업로드/다운로드 속도, 인터페이스 정보

### 📊 데이터 시각화
- 실시간 게이지 및 차트
- 히스토리 트렌드 그래프 (60초)
- 애니메이션 효과가 적용된 다크 테마 UI

### 📝 녹화 및 리포트
- 시스템 메트릭 녹화 기능
- PDF/HTML 리포트 자동 생성
- 통계 분석 (최소, 최대, 평균, 표준편차)
- 시계열 차트 포함
- 과거 리포트 다운로드

### 🌐 웹 기반 대시보드
- 브라우저에서 바로 접속
- 반응형 디자인 (모바일/데스크톱)
- WebSocket 자동 재연결

## 스크린샷

```
[대시보드 스크린샷 위치]
```

## 시스템 요구사항

### 최소 요구사항
- Python 3.8 이상
- 512MB RAM
- 100MB 디스크 공간
- 현대적인 웹 브라우저 (Chrome, Firefox, Safari, Edge)

### 권장 사양
- Python 3.11+
- 1GB+ RAM
- SSD 스토리지
- NVIDIA GPU (GPU 모니터링 사용 시)

### 운영체제
- ✅ Windows 10/11
- ✅ Linux (Ubuntu, Debian, CentOS, etc.)
- ✅ macOS 10.14+

## 설치 방법

### 1. 레포지토리 클론

```bash
git clone https://github.com/alrex6643-lang/solideo-edu.git
cd solideo-edu/system-monitor
```

### 2. 가상 환경 생성 (권장)

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/macOS
python3 -m venv venv
source venv/bin/activate
```

### 3. 의존성 설치

```bash
cd backend
pip install -r requirements.txt
```

**Windows에서 추가 패키지 필요:**
```bash
pip install wmi pywin32
```

**Linux에서 GPU 모니터링:**
```bash
# NVIDIA 드라이버 및 CUDA 설치 필요
pip install GPUtil
```

### 4. 환경 변수 설정 (선택사항)

```bash
# .env 파일 생성
cp .env.example .env

# .env 파일 편집
nano .env
```

## 사용법

### 서버 실행

```bash
cd backend
python main.py
```

또는 uvicorn 직접 실행:

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 대시보드 접속

브라우저에서 다음 주소로 접속:

```
http://localhost:8000
```

### 녹화 및 리포트 생성

1. **Start Recording** 버튼 클릭
2. 모니터링 진행 (타이머 확인)
3. **Stop & Generate PDF** 버튼 클릭
4. 생성된 리포트를 **Generated Reports** 섹션에서 다운로드

### API 사용

```bash
# 녹화 시작
curl -X POST http://localhost:8000/api/start-recording

# 녹화 중지 및 리포트 생성
curl -X POST http://localhost:8000/api/stop-recording

# 녹화 상태 확인
curl http://localhost:8000/api/recording-status

# 리포트 목록 조회
curl http://localhost:8000/api/reports

# WebSocket 연결 (JavaScript)
const ws = new WebSocket('ws://localhost:8000/ws');
ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    console.log(data);
};
```

## 환경 변수 설정

`.env` 파일에서 다음 변수를 설정할 수 있습니다:

```env
# 서버 설정
SERVER_HOST=0.0.0.0
SERVER_PORT=8000

# 모니터링 설정
UPDATE_INTERVAL=1.0
MAX_RECORDING_DURATION=3600
MAX_RECORDING_POINTS=10000

# CORS 설정
ALLOWED_ORIGINS=http://localhost:8000,http://127.0.0.1:8000

# 로깅
LOG_LEVEL=INFO
```

## API 문서

서버 실행 후 다음 주소에서 자동 생성된 API 문서 확인:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### 주요 엔드포인트

| Method | Endpoint | 설명 |
|--------|----------|------|
| GET | `/` | 메인 대시보드 |
| WS | `/ws` | 실시간 데이터 스트림 |
| POST | `/api/start-recording` | 녹화 시작 |
| POST | `/api/stop-recording` | 녹화 중지 및 리포트 생성 |
| GET | `/api/recording-status` | 녹화 상태 조회 |
| GET | `/api/reports` | 리포트 목록 |
| GET | `/api/download/{filename}` | 리포트 다운로드 |

## 문제 해결

### GPU 정보가 표시되지 않음

**원인**: GPUtil 설치 안됨 또는 NVIDIA 드라이버 미설치

**해결**:
```bash
# NVIDIA GPU 드라이버 설치 확인
nvidia-smi

# GPUtil 설치
pip install GPUtil
```

### CPU 온도가 표시되지 않음

**원인**:
- Windows: OpenHardwareMonitor 또는 WMI 센서 미지원
- Linux: lm-sensors 미설치

**해결**:
```bash
# Linux
sudo apt-get install lm-sensors
sudo sensors-detect
```

### Windows에서 설치 오류

**오류**: `error: Microsoft Visual C++ 14.0 is required`

**해결**:
1. [Microsoft C++ Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/) 설치
2. 또는 미리 컴파일된 wheel 파일 사용

### 포트 이미 사용 중

**오류**: `Address already in use`

**해결**:
```bash
# 포트 변경
uvicorn main:app --port 8001

# 또는 기존 프로세스 종료
# Windows
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# Linux/macOS
lsof -i :8000
kill -9 <PID>
```

### WebSocket 연결 실패

**원인**: 방화벽, 프록시, HTTPS 문제

**해결**:
1. 방화벽에서 포트 8000 허용
2. 프록시 설정 확인
3. HTTPS 환경에서는 WSS 사용

## 보안 주의사항

### ⚠️ 프로덕션 배포 시 주의

이 프로젝트는 **교육 목적**으로 제작되었습니다. 프로덕션 환경에 배포하기 전 다음 사항을 반드시 확인하세요:

1. **인증 추가**: WebSocket 및 API 엔드포인트에 인증 메커니즘 구현
2. **CORS 제한**: `.env`에서 `ALLOWED_ORIGINS`를 특정 도메인으로 제한
3. **HTTPS 사용**: 프로덕션에서는 반드시 HTTPS/WSS 사용
4. **방화벽 설정**: 필요한 포트만 개방
5. **Rate Limiting**: API 요청 제한 설정
6. **로그 관리**: 민감 정보 로깅 방지

## 개발

### 개발 환경 설정

```bash
# 개발 모드로 실행 (자동 리로드)
uvicorn main:app --reload --log-level debug

# 코드 포맷팅
pip install black
black backend/

# 린팅
pip install flake8
flake8 backend/
```

### 프로젝트 구조

```
system-monitor/
├── backend/
│   ├── main.py              # FastAPI 서버 및 API
│   ├── monitor.py           # 시스템 모니터링 로직
│   ├── pdf_generator.py     # 리포트 생성
│   └── requirements.txt     # Python 의존성
├── frontend/
│   ├── index.html          # 메인 대시보드
│   ├── css/
│   │   └── styles.css      # 스타일시트
│   └── js/
│       └── app.js          # 프론트엔드 로직
└── reports/                # 생성된 리포트 저장
```

## 기여하기

기여를 환영합니다! 다음 절차를 따라주세요:

1. 이 레포지토리를 Fork
2. Feature 브랜치 생성 (`git checkout -b feature/AmazingFeature`)
3. 변경사항 커밋 (`git commit -m 'Add some AmazingFeature'`)
4. 브랜치에 Push (`git push origin feature/AmazingFeature`)
5. Pull Request 생성

### 기여 가이드라인

- 코드 스타일: PEP 8 준수
- 커밋 메시지: 명확하고 간결하게
- 테스트: 새 기능에는 테스트 추가
- 문서: 변경사항은 문서에 반영

## 라이선스

이 프로젝트는 MIT 라이선스 하에 배포됩니다. 자세한 내용은 [LICENSE.md](LICENSE.md) 파일을 참조하세요.

## 감사의 말

- [FastAPI](https://fastapi.tiangolo.com/) - 현대적인 Python 웹 프레임워크
- [psutil](https://github.com/giampaolo/psutil) - 시스템 모니터링 라이브러리
- [Chart.js](https://www.chartjs.org/) - 데이터 시각화 라이브러리
- [GPUtil](https://github.com/anderskm/gputil) - GPU 모니터링

## 연락처

프로젝트 링크: [https://github.com/alrex6643-lang/solideo-edu](https://github.com/alrex6643-lang/solideo-edu)

---

**Made with ❤️ for learning and education**
