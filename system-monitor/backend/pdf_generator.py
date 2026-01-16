"""
PDF 리포트 생성 모듈
수집된 시스템 리소스 데이터를 PDF 리포트로 변환
"""

import os
import io
import base64
from datetime import datetime
from typing import List, Dict, Any
from statistics import mean, stdev

import matplotlib
matplotlib.use('Agg')  # 비GUI 백엔드 사용
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from jinja2 import Template

# 컬러 패턴
COLORS = {
    'blue': '#3498db',
    'yellow': '#f1c40f',
    'red': '#e74c3c',
    'green': '#2ecc71',
    'dark_bg': '#1a1a2e',
    'card_bg': '#16213e'
}


def create_time_series_chart(timestamps: List[str], data_series: Dict[str, List[float]], 
                             title: str, ylabel: str, colors: List[str] = None) -> str:
    """시계열 그래프 생성 후 base64 인코딩된 이미지 반환"""
    
    fig, ax = plt.subplots(figsize=(10, 4), facecolor='white')
    
    # 타임스탬프 변환
    times = [datetime.fromisoformat(ts) for ts in timestamps]
    
    color_list = colors or [COLORS['blue'], COLORS['green'], COLORS['yellow'], COLORS['red']]
    
    for i, (label, values) in enumerate(data_series.items()):
        color = color_list[i % len(color_list)]
        ax.plot(times, values, label=label, color=color, linewidth=2)
    
    ax.set_xlabel('Time', fontsize=10)
    ax.set_ylabel(ylabel, fontsize=10)
    ax.set_title(title, fontsize=12, fontweight='bold')
    ax.legend(loc='upper right')
    ax.grid(True, alpha=0.3)
    
    # X축 포맷
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.xticks(rotation=45)
    
    plt.tight_layout()
    
    # 이미지를 base64로 변환
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
    buffer.seek(0)
    image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
    plt.close(fig)
    
    return image_base64


def calculate_statistics(values: List[float]) -> Dict[str, float]:
    """통계 계산 (최소, 최대, 평균, 표준편차)"""
    if not values:
        return {"min": 0, "max": 0, "avg": 0, "std": 0}
    
    return {
        "min": round(min(values), 2),
        "max": round(max(values), 2),
        "avg": round(mean(values), 2),
        "std": round(stdev(values), 2) if len(values) > 1 else 0
    }


def generate_pdf_report(recorded_data: List[Dict[str, Any]], output_path: str) -> str:
    """PDF 리포트 생성"""
    
    if not recorded_data:
        raise ValueError("No data to generate report")
    
    # 데이터 추출
    timestamps = [d['timestamp'] for d in recorded_data]
    
    # CPU 데이터
    cpu_usage = [d['cpu']['usage_percent'] for d in recorded_data]
    cpu_temps = [d['cpu']['temperature'] for d in recorded_data if d['cpu']['temperature'] is not None]
    
    # GPU 데이터
    gpu_usage = [d['gpu']['usage_percent'] for d in recorded_data]
    gpu_temps = [d['gpu']['temperature'] for d in recorded_data if d['gpu']['temperature'] is not None]
    
    # 메모리 데이터
    memory_percent = [d['memory']['percent'] for d in recorded_data]
    
    # 네트워크 데이터
    upload_speed = [d['network']['upload_speed_mbps'] for d in recorded_data]
    download_speed = [d['network']['download_speed_mbps'] for d in recorded_data]
    
    # 디스크 I/O
    disk_read = [d['disk']['read_speed_mbps'] for d in recorded_data]
    disk_write = [d['disk']['write_speed_mbps'] for d in recorded_data]
    
    # 그래프 생성
    cpu_chart = create_time_series_chart(
        timestamps, 
        {"CPU Usage (%)": cpu_usage},
        "CPU Usage Over Time",
        "Usage (%)",
        [COLORS['blue']]
    )
    
    memory_chart = create_time_series_chart(
        timestamps,
        {"Memory Usage (%)": memory_percent},
        "Memory Usage Over Time",
        "Usage (%)",
        [COLORS['green']]
    )
    
    network_chart = create_time_series_chart(
        timestamps,
        {"Upload (MB/s)": upload_speed, "Download (MB/s)": download_speed},
        "Network Activity Over Time",
        "Speed (MB/s)",
        [COLORS['yellow'], COLORS['blue']]
    )
    
    disk_chart = create_time_series_chart(
        timestamps,
        {"Read (MB/s)": disk_read, "Write (MB/s)": disk_write},
        "Disk I/O Over Time",
        "Speed (MB/s)",
        [COLORS['green'], COLORS['red']]
    )
    
    # 통계 계산
    stats = {
        "cpu_usage": calculate_statistics(cpu_usage),
        "cpu_temp": calculate_statistics(cpu_temps) if cpu_temps else None,
        "gpu_usage": calculate_statistics(gpu_usage),
        "gpu_temp": calculate_statistics(gpu_temps) if gpu_temps else None,
        "memory": calculate_statistics(memory_percent),
        "network_upload": calculate_statistics(upload_speed),
        "network_download": calculate_statistics(download_speed),
        "disk_read": calculate_statistics(disk_read),
        "disk_write": calculate_statistics(disk_write)
    }
    
    # 시스템 정보
    system_info = recorded_data[0].get('system', {})
    
    # 시작/종료 시간
    start_time = datetime.fromisoformat(timestamps[0])
    end_time = datetime.fromisoformat(timestamps[-1])
    duration = end_time - start_time
    
    # HTML 템플릿
    html_template = Template('''
<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <title>System Resource Monitor Report</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: #f5f5f5;
            color: #333;
            padding: 20px;
            line-height: 1.6;
        }
        .container {
            max-width: 900px;
            margin: 0 auto;
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        .header {
            text-align: center;
            margin-bottom: 30px;
            padding-bottom: 20px;
            border-bottom: 3px solid {{ colors.blue }};
        }
        .header h1 {
            color: {{ colors.blue }};
            font-size: 28px;
            margin-bottom: 10px;
        }
        .header .subtitle {
            color: #666;
            font-size: 14px;
        }
        .section {
            margin-bottom: 30px;
        }
        .section-title {
            font-size: 20px;
            color: {{ colors.blue }};
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 2px solid #eee;
        }
        .info-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 15px;
            margin-bottom: 20px;
        }
        .info-item {
            background: #f8f9fa;
            padding: 12px;
            border-radius: 8px;
            border-left: 4px solid {{ colors.blue }};
        }
        .info-item .label {
            font-size: 12px;
            color: #666;
            text-transform: uppercase;
        }
        .info-item .value {
            font-size: 16px;
            font-weight: bold;
            color: #333;
        }
        .stats-table {
            width: 100%;
            border-collapse: collapse;
            margin-bottom: 20px;
        }
        .stats-table th, .stats-table td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #eee;
        }
        .stats-table th {
            background: {{ colors.blue }};
            color: white;
            font-weight: 600;
        }
        .stats-table tr:hover {
            background: #f5f5f5;
        }
        .chart-container {
            margin: 20px 0;
            text-align: center;
        }
        .chart-container img {
            max-width: 100%;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        .chart-title {
            font-size: 16px;
            color: #333;
            margin-bottom: 10px;
            font-weight: 600;
        }
        .badge {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 600;
        }
        .badge-blue { background: {{ colors.blue }}; color: white; }
        .badge-green { background: {{ colors.green }}; color: white; }
        .badge-yellow { background: {{ colors.yellow }}; color: #333; }
        .badge-red { background: {{ colors.red }}; color: white; }
        .footer {
            text-align: center;
            margin-top: 30px;
            padding-top: 20px;
            border-top: 1px solid #eee;
            color: #666;
            font-size: 12px;
        }
        @media print {
            body { background: white; }
            .container { box-shadow: none; }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🖥️ System Resource Monitor Report</h1>
            <p class="subtitle">Generated on {{ generation_time }}</p>
        </div>
        
        <div class="section">
            <h2 class="section-title">📋 Recording Information</h2>
            <div class="info-grid">
                <div class="info-item">
                    <div class="label">Start Time</div>
                    <div class="value">{{ start_time }}</div>
                </div>
                <div class="info-item">
                    <div class="label">End Time</div>
                    <div class="value">{{ end_time }}</div>
                </div>
                <div class="info-item">
                    <div class="label">Duration</div>
                    <div class="value">{{ duration }}</div>
                </div>
                <div class="info-item">
                    <div class="label">Data Points</div>
                    <div class="value">{{ data_points }}</div>
                </div>
            </div>
        </div>
        
        <div class="section">
            <h2 class="section-title">💻 System Information</h2>
            <div class="info-grid">
                <div class="info-item">
                    <div class="label">Operating System</div>
                    <div class="value">{{ system_info.os }} {{ system_info.os_version[:30] }}...</div>
                </div>
                <div class="info-item">
                    <div class="label">Hostname</div>
                    <div class="value">{{ system_info.hostname }}</div>
                </div>
                <div class="info-item">
                    <div class="label">Processor</div>
                    <div class="value">{{ system_info.processor[:40] }}...</div>
                </div>
                <div class="info-item">
                    <div class="label">Architecture</div>
                    <div class="value">{{ system_info.architecture }}</div>
                </div>
            </div>
        </div>
        
        <div class="section">
            <h2 class="section-title">📊 Statistics Summary</h2>
            <table class="stats-table">
                <thead>
                    <tr>
                        <th>Resource</th>
                        <th>Min</th>
                        <th>Max</th>
                        <th>Average</th>
                        <th>Std Dev</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td><span class="badge badge-blue">CPU Usage (%)</span></td>
                        <td>{{ stats.cpu_usage.min }}</td>
                        <td>{{ stats.cpu_usage.max }}</td>
                        <td>{{ stats.cpu_usage.avg }}</td>
                        <td>{{ stats.cpu_usage.std }}</td>
                    </tr>
                    {% if stats.cpu_temp %}
                    <tr>
                        <td><span class="badge badge-red">CPU Temp (°C)</span></td>
                        <td>{{ stats.cpu_temp.min }}</td>
                        <td>{{ stats.cpu_temp.max }}</td>
                        <td>{{ stats.cpu_temp.avg }}</td>
                        <td>{{ stats.cpu_temp.std }}</td>
                    </tr>
                    {% endif %}
                    <tr>
                        <td><span class="badge badge-yellow">GPU Usage (%)</span></td>
                        <td>{{ stats.gpu_usage.min }}</td>
                        <td>{{ stats.gpu_usage.max }}</td>
                        <td>{{ stats.gpu_usage.avg }}</td>
                        <td>{{ stats.gpu_usage.std }}</td>
                    </tr>
                    {% if stats.gpu_temp %}
                    <tr>
                        <td><span class="badge badge-red">GPU Temp (°C)</span></td>
                        <td>{{ stats.gpu_temp.min }}</td>
                        <td>{{ stats.gpu_temp.max }}</td>
                        <td>{{ stats.gpu_temp.avg }}</td>
                        <td>{{ stats.gpu_temp.std }}</td>
                    </tr>
                    {% endif %}
                    <tr>
                        <td><span class="badge badge-green">Memory (%)</span></td>
                        <td>{{ stats.memory.min }}</td>
                        <td>{{ stats.memory.max }}</td>
                        <td>{{ stats.memory.avg }}</td>
                        <td>{{ stats.memory.std }}</td>
                    </tr>
                    <tr>
                        <td><span class="badge badge-yellow">Upload (MB/s)</span></td>
                        <td>{{ stats.network_upload.min }}</td>
                        <td>{{ stats.network_upload.max }}</td>
                        <td>{{ stats.network_upload.avg }}</td>
                        <td>{{ stats.network_upload.std }}</td>
                    </tr>
                    <tr>
                        <td><span class="badge badge-blue">Download (MB/s)</span></td>
                        <td>{{ stats.network_download.min }}</td>
                        <td>{{ stats.network_download.max }}</td>
                        <td>{{ stats.network_download.avg }}</td>
                        <td>{{ stats.network_download.std }}</td>
                    </tr>
                    <tr>
                        <td><span class="badge badge-green">Disk Read (MB/s)</span></td>
                        <td>{{ stats.disk_read.min }}</td>
                        <td>{{ stats.disk_read.max }}</td>
                        <td>{{ stats.disk_read.avg }}</td>
                        <td>{{ stats.disk_read.std }}</td>
                    </tr>
                    <tr>
                        <td><span class="badge badge-red">Disk Write (MB/s)</span></td>
                        <td>{{ stats.disk_write.min }}</td>
                        <td>{{ stats.disk_write.max }}</td>
                        <td>{{ stats.disk_write.avg }}</td>
                        <td>{{ stats.disk_write.std }}</td>
                    </tr>
                </tbody>
            </table>
        </div>
        
        <div class="section">
            <h2 class="section-title">📈 Performance Charts</h2>
            
            <div class="chart-container">
                <div class="chart-title">CPU Usage Over Time</div>
                <img src="data:image/png;base64,{{ cpu_chart }}" alt="CPU Usage Chart">
            </div>
            
            <div class="chart-container">
                <div class="chart-title">Memory Usage Over Time</div>
                <img src="data:image/png;base64,{{ memory_chart }}" alt="Memory Usage Chart">
            </div>
            
            <div class="chart-container">
                <div class="chart-title">Network Activity Over Time</div>
                <img src="data:image/png;base64,{{ network_chart }}" alt="Network Chart">
            </div>
            
            <div class="chart-container">
                <div class="chart-title">Disk I/O Over Time</div>
                <img src="data:image/png;base64,{{ disk_chart }}" alt="Disk I/O Chart">
            </div>
        </div>
        
        <div class="footer">
            <p>Generated by System Resource Monitor | {{ generation_time }}</p>
        </div>
    </div>
</body>
</html>
    ''')
    
    # HTML 렌더링
    html_content = html_template.render(
        colors=COLORS,
        generation_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        start_time=start_time.strftime('%Y-%m-%d %H:%M:%S'),
        end_time=end_time.strftime('%Y-%m-%d %H:%M:%S'),
        duration=str(duration).split('.')[0],
        data_points=len(recorded_data),
        system_info=system_info,
        stats=stats,
        cpu_chart=cpu_chart,
        memory_chart=memory_chart,
        network_chart=network_chart,
        disk_chart=disk_chart
    )
    
    # HTML 파일 저장 (PDF 변환용)
    html_path = output_path.replace('.pdf', '.html')
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    # PDF 변환 시도
    try:
        import pdfkit
        pdfkit.from_file(html_path, output_path)
        return output_path
    except Exception as e:
        print(f"PDF conversion failed: {e}")
        print("HTML report saved instead.")
        return html_path
