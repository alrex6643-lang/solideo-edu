"""
시스템 리소스 모니터링 서버
FastAPI + WebSocket 실시간 데이터 스트리밍
"""

import os
import asyncio
import logging
from datetime import datetime
from typing import List, Dict, Any
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from monitor import get_stats
from pdf_generator import generate_pdf_report

# Load environment variables
load_dotenv()

# Configure logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(title="System Resource Monitor", version="1.0.0")

# CORS configuration from environment
ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:8000,http://127.0.0.1:8000"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

logger.info(f"CORS allowed origins: {ALLOWED_ORIGINS}")

BASE_DIR = Path(__file__).parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"
REPORTS_DIR = BASE_DIR.parent / "reports"
REPORTS_DIR.mkdir(exist_ok=True)

app.mount("/css", StaticFiles(directory=FRONTEND_DIR / "css"), name="css")
app.mount("/js", StaticFiles(directory=FRONTEND_DIR / "js"), name="js")
app.mount("/reports", StaticFiles(directory=REPORTS_DIR), name="reports")

# Configuration
UPDATE_INTERVAL = float(os.getenv("UPDATE_INTERVAL", "1.0"))
MAX_RECORDING_DURATION = int(os.getenv("MAX_RECORDING_DURATION", "3600"))
MAX_RECORDING_POINTS = int(os.getenv("MAX_RECORDING_POINTS", "10000"))

class RecordingState:
    is_recording: bool = False
    recorded_data: List[Dict[str, Any]] = []
    start_time: datetime = None

    def can_add_data(self) -> bool:
        """Check if more data can be added to recording"""
        if len(self.recorded_data) >= MAX_RECORDING_POINTS:
            logger.warning(f"Recording limit reached: {MAX_RECORDING_POINTS} points")
            return False

        if self.start_time:
            duration = (datetime.now() - self.start_time).total_seconds()
            if duration >= MAX_RECORDING_DURATION:
                logger.warning(f"Recording duration limit reached: {MAX_RECORDING_DURATION}s")
                return False

        return True

recording_state = RecordingState()
connected_clients: List[WebSocket] = []

logger.info(f"Server configuration: UPDATE_INTERVAL={UPDATE_INTERVAL}, "
            f"MAX_RECORDING_DURATION={MAX_RECORDING_DURATION}, "
            f"MAX_RECORDING_POINTS={MAX_RECORDING_POINTS}")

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
    client_id = id(websocket)
    logger.info(f"WebSocket client connected: {client_id}")

    try:
        while True:
            stats = get_stats()
            if recording_state.is_recording:
                if recording_state.can_add_data():
                    recording_state.recorded_data.append(stats)
                else:
                    # Automatically stop recording if limit reached
                    logger.warning("Recording limit reached, stopping automatically")
                    recording_state.is_recording = False

                stats['recording'] = {
                    'active': recording_state.is_recording,
                    'duration': len(recording_state.recorded_data),
                    'start_time': recording_state.start_time.isoformat() if recording_state.start_time else None,
                    'max_points': MAX_RECORDING_POINTS
                }
            else:
                stats['recording'] = {'active': False}

            await websocket.send_json(stats)
            await asyncio.sleep(UPDATE_INTERVAL)
    except WebSocketDisconnect:
        connected_clients.remove(websocket)
        logger.info(f"WebSocket client disconnected: {client_id}")
    except Exception as e:
        logger.error(f"WebSocket error for client {client_id}: {e}", exc_info=True)
        if websocket in connected_clients:
            connected_clients.remove(websocket)

@app.post("/api/start-recording")
async def start_recording():
    if recording_state.is_recording:
        logger.warning("Attempt to start recording while already recording")
        raise HTTPException(status_code=400, detail="Already recording")

    recording_state.is_recording = True
    recording_state.recorded_data = []
    recording_state.start_time = datetime.now()

    logger.info(f"Recording started at {recording_state.start_time.isoformat()}")

    return {
        "status": "recording_started",
        "start_time": recording_state.start_time.isoformat(),
        "max_duration": MAX_RECORDING_DURATION,
        "max_points": MAX_RECORDING_POINTS
    }

@app.post("/api/stop-recording")
async def stop_recording():
    if not recording_state.is_recording:
        logger.warning("Attempt to stop recording when not recording")
        raise HTTPException(status_code=400, detail="Not recording")

    recording_state.is_recording = False

    if not recording_state.recorded_data:
        logger.error("No data recorded")
        raise HTTPException(status_code=400, detail="No data recorded")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"system_report_{timestamp}.pdf"
    output_path = REPORTS_DIR / filename

    logger.info(f"Stopping recording. Data points: {len(recording_state.recorded_data)}")

    try:
        result_path = generate_pdf_report(recording_state.recorded_data, str(output_path))
        result_filename = Path(result_path).name

        logger.info(f"Report generated successfully: {result_filename}")

        return {
            "status": "report_generated",
            "filename": result_filename,
            "download_url": f"/api/download/{result_filename}",
            "data_points": len(recording_state.recorded_data)
        }
    except Exception as e:
        logger.error(f"Report generation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Report generation failed")

@app.get("/api/recording-status")
async def get_recording_status():
    return {
        "is_recording": recording_state.is_recording,
        "data_points": len(recording_state.recorded_data),
        "start_time": recording_state.start_time.isoformat() if recording_state.start_time else None
    }

@app.get("/api/download/{filename}")
async def download_report(filename: str):
    # Validate filename to prevent path traversal
    if ".." in filename or "/" in filename or "\\" in filename:
        logger.warning(f"Path traversal attempt detected: {filename}")
        raise HTTPException(status_code=400, detail="Invalid filename")

    file_path = REPORTS_DIR / filename

    # Ensure the resolved path is within REPORTS_DIR
    try:
        if not file_path.resolve().is_relative_to(REPORTS_DIR.resolve()):
            logger.warning(f"Path traversal attempt detected: {filename}")
            raise HTTPException(status_code=400, detail="Invalid filename")
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid filename")

    if not file_path.exists():
        logger.warning(f"File not found: {filename}")
        raise HTTPException(status_code=404, detail="File not found")

    logger.info(f"Serving report: {filename}")
    return FileResponse(path=file_path, filename=filename, media_type="application/octet-stream")

@app.get("/api/reports")
async def list_reports():
    reports = []
    try:
        for f in REPORTS_DIR.iterdir():
            if f.suffix in ['.pdf', '.html']:
                reports.append({
                    "filename": f.name,
                    "size_kb": f.stat().st_size / 1024,
                    "created": datetime.fromtimestamp(f.stat().st_ctime).isoformat()
                })
        logger.debug(f"Listed {len(reports)} reports")
        return sorted(reports, key=lambda x: x['created'], reverse=True)
    except Exception as e:
        logger.error(f"Failed to list reports: {e}", exc_info=True)
        return []

if __name__ == "__main__":
    import uvicorn

    host = os.getenv("SERVER_HOST", "0.0.0.0")
    port = int(os.getenv("SERVER_PORT", "8000"))

    print("=" * 50)
    print("System Resource Monitor Server")
    print(f"Starting server at http://{host}:{port}")
    print("=" * 50)

    logger.info(f"Starting server on {host}:{port}")

    uvicorn.run(app, host=host, port=port)
