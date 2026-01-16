// System Resource Monitor - Frontend Application
class SystemMonitor {
    constructor() {
        this.ws = null;
        this.isRecording = false;
        this.recordingStartTime = null;
        this.timerInterval = null;
        this.cpuMemChart = null;
        this.networkChart = null;
        this.chartData = {
            labels: [],
            cpu: [],
            memory: [],
            upload: [],
            download: []
        };
        this.maxDataPoints = 60;
        this.init();
    }

    init() {
        this.initCharts();
        this.connectWebSocket();
        this.bindEvents();
        this.loadReports();
    }

    connectWebSocket() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws`;

        this.ws = new WebSocket(wsUrl);

        this.ws.onopen = () => {
            console.log('WebSocket connected');
            this.showNotification('Connected to server', 'success');
        };

        this.ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            this.updateDashboard(data);
        };

        this.ws.onclose = () => {
            console.log('WebSocket disconnected, reconnecting...');
            setTimeout(() => this.connectWebSocket(), 3000);
        };

        this.ws.onerror = (error) => {
            console.error('WebSocket error:', error);
        };
    }

    initCharts() {
        const chartOptions = {
            responsive: true,
            maintainAspectRatio: false,
            animation: { duration: 300 },
            scales: {
                x: {
                    grid: { color: 'rgba(255,255,255,0.1)' },
                    ticks: { color: '#a0a0b0', maxTicksLimit: 10 }
                },
                y: {
                    beginAtZero: true,
                    max: 100,
                    grid: { color: 'rgba(255,255,255,0.1)' },
                    ticks: { color: '#a0a0b0' }
                }
            },
            plugins: {
                legend: {
                    labels: { color: '#ffffff' }
                }
            }
        };

        // CPU & Memory Chart
        const cpuMemCtx = document.getElementById('cpuMemChart').getContext('2d');
        this.cpuMemChart = new Chart(cpuMemCtx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    {
                        label: 'CPU %',
                        data: [],
                        borderColor: '#3498db',
                        backgroundColor: 'rgba(52, 152, 219, 0.1)',
                        fill: true,
                        tension: 0.4
                    },
                    {
                        label: 'Memory %',
                        data: [],
                        borderColor: '#2ecc71',
                        backgroundColor: 'rgba(46, 204, 113, 0.1)',
                        fill: true,
                        tension: 0.4
                    }
                ]
            },
            options: chartOptions
        });

        // Network Chart
        const networkCtx = document.getElementById('networkChart').getContext('2d');
        this.networkChart = new Chart(networkCtx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    {
                        label: 'Upload MB/s',
                        data: [],
                        borderColor: '#f1c40f',
                        backgroundColor: 'rgba(241, 196, 15, 0.1)',
                        fill: true,
                        tension: 0.4
                    },
                    {
                        label: 'Download MB/s',
                        data: [],
                        borderColor: '#3498db',
                        backgroundColor: 'rgba(52, 152, 219, 0.1)',
                        fill: true,
                        tension: 0.4
                    }
                ]
            },
            options: {
                ...chartOptions,
                scales: {
                    ...chartOptions.scales,
                    y: { ...chartOptions.scales.y, max: undefined }
                }
            }
        });
    }

    bindEvents() {
        document.getElementById('startBtn').addEventListener('click', () => this.startRecording());
        document.getElementById('stopBtn').addEventListener('click', () => this.stopRecording());
    }

    updateDashboard(data) {
        // Update gauges
        this.updateGauge('cpu', data.cpu.usage_percent);
        this.updateGauge('gpu', data.gpu.usage_percent);

        // Update CPU info
        document.getElementById('cpuTemp').textContent =
            `Temp: ${data.cpu.temperature ? data.cpu.temperature.toFixed(1) + '°C' : '--'}`;
        document.getElementById('cpuCores').textContent =
            `Cores: ${data.cpu.core_count} / ${data.cpu.thread_count}`;

        // Update GPU info
        document.getElementById('gpuTemp').textContent =
            `Temp: ${data.gpu.temperature ? data.gpu.temperature.toFixed(1) + '°C' : '--'}`;
        document.getElementById('gpuName').textContent =
            data.gpu.name ? data.gpu.name.substring(0, 20) : 'N/A';

        // Update Memory
        this.updateProgress('memory', data.memory.percent);
        document.getElementById('memoryUsed').textContent =
            `Used: ${data.memory.used_gb.toFixed(1)} GB`;
        document.getElementById('memoryTotal').textContent =
            `Total: ${data.memory.total_gb.toFixed(1)} GB`;

        // Update Disk
        const diskPercent = data.disk.partitions.length > 0 ? data.disk.partitions[0].percent : 0;
        this.updateProgress('disk', diskPercent);
        document.getElementById('diskIO').textContent =
            `R: ${data.disk.read_speed_mbps.toFixed(1)} MB/s | W: ${data.disk.write_speed_mbps.toFixed(1)} MB/s`;

        // Update Network
        document.getElementById('uploadSpeed').textContent =
            `${data.network.upload_speed_mbps.toFixed(2)} MB/s`;
        document.getElementById('downloadSpeed').textContent =
            `${data.network.download_speed_mbps.toFixed(2)} MB/s`;

        // Update System Info
        if (data.system) {
            document.getElementById('osInfo').textContent = data.system.os;
            document.getElementById('hostname').textContent = data.system.hostname;
            document.getElementById('processor').textContent =
                data.system.processor.substring(0, 40) + '...';
            document.getElementById('uptime').textContent =
                `${data.system.uptime_hours.toFixed(1)} hours`;
        }

        // Update Charts
        this.updateCharts(data);

        // Update recording status
        if (data.recording && data.recording.active) {
            document.body.classList.add('recording');
        } else {
            document.body.classList.remove('recording');
        }
    }

    updateGauge(type, percent) {
        const gauge = document.getElementById(`${type}Gauge`);
        const value = document.getElementById(`${type}Value`);

        // SVG arc calculation (126 is the arc length)
        const offset = 126 - (126 * percent / 100);
        gauge.style.strokeDashoffset = offset;
        value.textContent = `${percent.toFixed(1)}%`;

        // Color based on value
        if (percent > 80) {
            gauge.classList.remove('blue', 'yellow', 'green');
            gauge.classList.add('red');
        }
    }

    updateProgress(type, percent) {
        const bar = document.getElementById(`${type}Bar`);
        const value = document.getElementById(`${type}Value`);
        bar.style.width = `${percent}%`;
        value.textContent = `${percent.toFixed(1)}%`;
    }

    updateCharts(data) {
        const now = new Date().toLocaleTimeString();

        // Add new data
        this.chartData.labels.push(now);
        this.chartData.cpu.push(data.cpu.usage_percent);
        this.chartData.memory.push(data.memory.percent);
        this.chartData.upload.push(data.network.upload_speed_mbps);
        this.chartData.download.push(data.network.download_speed_mbps);

        // Limit data points
        if (this.chartData.labels.length > this.maxDataPoints) {
            this.chartData.labels.shift();
            this.chartData.cpu.shift();
            this.chartData.memory.shift();
            this.chartData.upload.shift();
            this.chartData.download.shift();
        }

        // Update CPU/Memory chart
        this.cpuMemChart.data.labels = this.chartData.labels;
        this.cpuMemChart.data.datasets[0].data = this.chartData.cpu;
        this.cpuMemChart.data.datasets[1].data = this.chartData.memory;
        this.cpuMemChart.update('none');

        // Update Network chart
        this.networkChart.data.labels = this.chartData.labels;
        this.networkChart.data.datasets[0].data = this.chartData.upload;
        this.networkChart.data.datasets[1].data = this.chartData.download;
        this.networkChart.update('none');
    }

    async startRecording() {
        try {
            const response = await fetch('/api/start-recording', { method: 'POST' });
            const data = await response.json();

            if (response.ok) {
                this.isRecording = true;
                this.recordingStartTime = Date.now();
                document.getElementById('startBtn').disabled = true;
                document.getElementById('stopBtn').disabled = false;
                document.body.classList.add('recording');

                this.timerInterval = setInterval(() => this.updateTimer(), 1000);
                this.showNotification('Recording started', 'success');
            } else {
                this.showNotification(data.detail || 'Failed to start recording', 'error');
            }
        } catch (error) {
            this.showNotification('Connection error', 'error');
        }
    }

    async stopRecording() {
        try {
            const response = await fetch('/api/stop-recording', { method: 'POST' });
            const data = await response.json();

            if (response.ok) {
                this.isRecording = false;
                clearInterval(this.timerInterval);
                document.getElementById('startBtn').disabled = false;
                document.getElementById('stopBtn').disabled = true;
                document.getElementById('timer').textContent = '00:00';
                document.body.classList.remove('recording');

                this.showNotification(`Report generated: ${data.filename}`, 'success');
                this.loadReports();
            } else {
                this.showNotification(data.detail || 'Failed to stop recording', 'error');
            }
        } catch (error) {
            this.showNotification('Connection error', 'error');
        }
    }

    updateTimer() {
        const elapsed = Math.floor((Date.now() - this.recordingStartTime) / 1000);
        const minutes = Math.floor(elapsed / 60).toString().padStart(2, '0');
        const seconds = (elapsed % 60).toString().padStart(2, '0');
        document.getElementById('timer').textContent = `${minutes}:${seconds}`;
    }

    async loadReports() {
        try {
            const response = await fetch('/api/reports');
            const reports = await response.json();

            const container = document.getElementById('reportsList');

            if (reports.length === 0) {
                container.innerHTML = '<p class="no-reports">No reports generated yet</p>';
                return;
            }

            container.innerHTML = reports.map(report => `
                <div class="report-item">
                    <a href="/api/download/${report.filename}" target="_blank">
                        📄 ${report.filename}
                    </a>
                    <span>${report.size_kb.toFixed(1)} KB</span>
                </div>
            `).join('');
        } catch (error) {
            console.error('Failed to load reports:', error);
        }
    }

    showNotification(message, type = 'success') {
        const notification = document.getElementById('notification');
        notification.textContent = message;
        notification.className = `notification ${type === 'error' ? 'error' : ''} show`;

        setTimeout(() => {
            notification.classList.remove('show');
        }, 3000);
    }
}

// Initialize on load
document.addEventListener('DOMContentLoaded', () => {
    new SystemMonitor();
});
