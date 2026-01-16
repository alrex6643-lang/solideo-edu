"""
시스템 리소스 모니터링 서버
FastAPI + WebSocket 실시간 데이터 스트리밍
"""

import os
import asyncio
from datetime import datetime
from typing import List, Dict, Any
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware

from monitor import get_stats
from pdf_generator import generate_pdf_report

app = FastAPI(title="System Resource Monitor", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"
REPORTS_DIR = BASE_DIR.parent / "reports"
REPORTS_DIR.mkdir(exist_ok=True)

app.mount("/css", StaticFiles(directory=FRONTEND_DIR / "css"), name="css")
app.mount("/js", StaticFiles(directory=FRONTEND_DIR / "js"), name="js")
app.mount("/reports", StaticFiles(directory=REPORTS_DIR), name="reports")

class RecordingState:
    is_recording: bool = False
    recorded_data: List[Dict[str, Any]] = []
    start_time: datetime = None

recording_state = RecordingState()
connected_clients: List[WebSocket] = []

@app.get("/", response_class=HTMLResponse)
async def get_index():
    index_path = FRONTEND_DIR / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return HTMLResponse("<h1>Frontend not found</h1>")

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    connected_clients.append(websocket)
    try:
        while True:
            stats = get_stats()
            if recording_state.is_recording:
                recording_state.recorded_data.append(stats)
                stats['recording'] = {
                    'active': True,
                    'duration': len(recording_state.recorded_data),
                    'start_time': recording_state.start_time.isoformat() if recording_state.start_time else None
                }
            else:
                stats['recording'] = {'active': False}
            await websocket.send_json(stats)
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        connected_clients.remove(websocket)
    except Exception as e:
        print(f"WebSocket error: {e}")
        if websocket in connected_clients:
            connected_clients.remove(websocket)

@app.post("/api/start-recording")
async def start_recording():
    if recording_state.is_recording:
        raise HTTPException(status_code=400, detail="Already recording")
    recording_state.is_recording = True
    recording_state.recorded_data = []
    recording_state.start_time = datetime.now()
    return {"status": "recording_started", "start_time": recording_state.start_time.isoformat()}

@app.post("/api/stop-recording")
async def stop_recording():
    if not recording_state.is_recording:
        raise HTTPException(status_code=400, detail="Not recording")
    recording_state.is_recording = False
    if not recording_state.recorded_data:
        raise HTTPException(status_code=400, detail="No data recorded")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"system_report_{timestamp}.pdf"
    output_path = REPORTS_DIR / filename
    try:
        result_path = generate_pdf_report(recording_state.recorded_data, str(output_path))
        result_filename = Path(result_path).name
        return {
            "status": "report_generated",
            "filename": result_filename,
            "download_url": f"/api/download/{result_filename}",
            "data_points": len(recording_state.recorded_data)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Report generation failed: {str(e)}")

@app.get("/api/recording-status")
async def get_recording_status():
    return {
        "is_recording": recording_state.is_recording,
        "data_points": len(recording_state.recorded_data),
        "start_time": recording_state.start_time.isoformat() if recording_state.start_time else None
    }

@app.get("/api/download/{filename}")
async def download_report(filename: str):
    file_path = REPORTS_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(path=file_path, filename=filename, media_type="application/octet-stream")

@app.get("/api/reports")
async def list_reports():
    reports = []
    for f in REPORTS_DIR.iterdir():
        if f.suffix in ['.pdf', '.html']:
            reports.append({
                "filename": f.name,
                "size_kb": f.stat().st_size / 1024,
                "created": datetime.fromtimestamp(f.stat().st_ctime).isoformat()
            })
    return sorted(reports, key=lambda x: x['created'], reverse=True)

if __name__ == "__main__":
    import uvicorn
    print("=" * 50)
    print("System Resource Monitor Server")
    print("Starting server at http://localhost:8000")
    print("=" * 50)
    uvicorn.run(app, host="0.0.0.0", port=8000)
