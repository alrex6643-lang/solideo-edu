"""
시스템 리소스 모니터링 모듈
CPU, GPU, 메모리, 디스크, 네트워크 등 시스템 리소스 수집
"""

import psutil
import platform
import time
import logging
from datetime import datetime
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

# GPU 관련 라이브러리 (선택적)
try:
    import GPUtil
    GPU_AVAILABLE = True
    logger.info("GPUtil available for GPU monitoring")
except ImportError:
    GPU_AVAILABLE = False
    logger.info("GPUtil not available, GPU monitoring disabled")

# Windows WMI (CPU 온도 등)
try:
    import wmi
    WMI_AVAILABLE = True
    logger.info("WMI available for Windows-specific monitoring")
except ImportError:
    WMI_AVAILABLE = False
    logger.debug("WMI not available (not on Windows or not installed)")


class SystemMonitor:
    """시스템 리소스 모니터링 클래스"""
    
    def __init__(self):
        self.last_net_io = psutil.net_io_counters()
        self.last_disk_io = psutil.disk_io_counters()
        self.last_check_time = time.time()

        # WMI 초기화 (Windows 전용)
        self.wmi_instance = None
        if WMI_AVAILABLE and platform.system() == 'Windows':
            try:
                self.wmi_instance = wmi.WMI(namespace="root\\OpenHardwareMonitor")
                logger.info("WMI connected to OpenHardwareMonitor namespace")
            except Exception as e:
                logger.debug(f"OpenHardwareMonitor WMI not available: {e}")
                try:
                    self.wmi_instance = wmi.WMI(namespace="root\\wmi")
                    logger.info("WMI connected to default namespace")
                except Exception as e:
                    logger.warning(f"WMI initialization failed: {e}")
                    self.wmi_instance = None
    
    def get_cpu_info(self) -> Dict[str, Any]:
        """CPU 정보 수집"""
        # 코어별 사용률을 먼저 가져오고, 평균을 계산하여 중복 호출 방지
        cpu_percent_per_core = psutil.cpu_percent(interval=0.1, percpu=True)
        cpu_percent = sum(cpu_percent_per_core) / len(cpu_percent_per_core) if cpu_percent_per_core else 0

        cpu_freq = psutil.cpu_freq()

        # CPU 온도 (가능한 경우)
        cpu_temp = self._get_cpu_temperature()

        return {
            "usage_percent": cpu_percent,
            "per_core_percent": cpu_percent_per_core,
            "frequency_mhz": cpu_freq.current if cpu_freq else 0,
            "frequency_max_mhz": cpu_freq.max if cpu_freq else 0,
            "core_count": psutil.cpu_count(logical=False),
            "thread_count": psutil.cpu_count(logical=True),
            "temperature": cpu_temp
        }
    
    def _get_cpu_temperature(self) -> Optional[float]:
        """CPU 온도 측정 (Windows)"""
        # WMI를 통한 온도 측정 시도
        try:
            if self.wmi_instance:
                sensors = self.wmi_instance.Sensor()
                for sensor in sensors:
                    if sensor.SensorType == 'Temperature' and 'CPU' in sensor.Name:
                        return float(sensor.Value)
        except AttributeError as e:
            logger.debug(f"WMI sensor not available: {e}")
        except Exception as e:
            logger.warning(f"Error reading WMI temperature: {e}")

        # psutil로 시도
        try:
            temps = psutil.sensors_temperatures()
            if temps:
                # CPU 또는 코어 온도 찾기
                for name, entries in temps.items():
                    for entry in entries:
                        if 'cpu' in entry.label.lower() or 'core' in entry.label.lower():
                            return entry.current
                # 첫 번째 온도 반환
                for name, entries in temps.items():
                    if entries:
                        return entries[0].current
        except AttributeError:
            logger.debug("Temperature sensors not available on this system")
        except Exception as e:
            logger.warning(f"Error reading psutil temperature: {e}")

        return None
    
    def get_gpu_info(self) -> Dict[str, Any]:
        """GPU 정보 수집"""
        default_gpu_info = {
            "available": False,
            "name": "N/A",
            "usage_percent": 0,
            "memory_used_mb": 0,
            "memory_total_mb": 0,
            "memory_percent": 0,
            "temperature": None
        }

        if not GPU_AVAILABLE:
            return default_gpu_info

        try:
            gpus = GPUtil.getGPUs()
            if gpus:
                gpu = gpus[0]  # 첫 번째 GPU
                return {
                    "available": True,
                    "name": gpu.name,
                    "usage_percent": gpu.load * 100,
                    "memory_used_mb": gpu.memoryUsed,
                    "memory_total_mb": gpu.memoryTotal,
                    "memory_percent": (gpu.memoryUsed / gpu.memoryTotal) * 100 if gpu.memoryTotal > 0 else 0,
                    "temperature": gpu.temperature
                }
        except Exception as e:
            logger.warning(f"Error reading GPU info: {e}")

        return default_gpu_info
    
    def get_memory_info(self) -> Dict[str, Any]:
        """메모리 정보 수집"""
        mem = psutil.virtual_memory()
        swap = psutil.swap_memory()
        
        return {
            "total_gb": mem.total / (1024 ** 3),
            "used_gb": mem.used / (1024 ** 3),
            "available_gb": mem.available / (1024 ** 3),
            "percent": mem.percent,
            "swap_total_gb": swap.total / (1024 ** 3),
            "swap_used_gb": swap.used / (1024 ** 3),
            "swap_percent": swap.percent
        }
    
    def get_disk_info(self) -> Dict[str, Any]:
        """디스크 정보 수집"""
        partitions = psutil.disk_partitions()
        disk_info = []

        for partition in partitions:
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                disk_info.append({
                    "device": partition.device,
                    "mountpoint": partition.mountpoint,
                    "total_gb": usage.total / (1024 ** 3),
                    "used_gb": usage.used / (1024 ** 3),
                    "free_gb": usage.free / (1024 ** 3),
                    "percent": usage.percent
                })
            except PermissionError:
                logger.debug(f"Permission denied for partition: {partition.mountpoint}")
            except Exception as e:
                logger.warning(f"Error reading partition {partition.mountpoint}: {e}")
        
        # 디스크 I/O
        current_time = time.time()
        current_disk_io = psutil.disk_io_counters()
        time_diff = current_time - self.last_check_time
        
        if time_diff > 0:
            read_speed = (current_disk_io.read_bytes - self.last_disk_io.read_bytes) / time_diff / (1024 ** 2)
            write_speed = (current_disk_io.write_bytes - self.last_disk_io.write_bytes) / time_diff / (1024 ** 2)
        else:
            read_speed = 0
            write_speed = 0
        
        self.last_disk_io = current_disk_io
        
        return {
            "partitions": disk_info,
            "read_speed_mbps": max(0, read_speed),
            "write_speed_mbps": max(0, write_speed)
        }
    
    def get_network_info(self) -> Dict[str, Any]:
        """네트워크 정보 수집"""
        current_time = time.time()
        current_net_io = psutil.net_io_counters()
        time_diff = current_time - self.last_check_time
        
        if time_diff > 0:
            upload_speed = (current_net_io.bytes_sent - self.last_net_io.bytes_sent) / time_diff / (1024 ** 2)
            download_speed = (current_net_io.bytes_recv - self.last_net_io.bytes_recv) / time_diff / (1024 ** 2)
        else:
            upload_speed = 0
            download_speed = 0
        
        self.last_net_io = current_net_io
        self.last_check_time = current_time
        
        # 네트워크 인터페이스 정보
        interfaces = []
        net_if_addrs = psutil.net_if_addrs()
        net_if_stats = psutil.net_if_stats()
        
        for name, addrs in net_if_addrs.items():
            if name in net_if_stats:
                stat = net_if_stats[name]
                if stat.isup:
                    for addr in addrs:
                        if addr.family.name == 'AF_INET':
                            interfaces.append({
                                "name": name,
                                "ip": addr.address,
                                "speed_mbps": stat.speed
                            })
                            break
        
        return {
            "upload_speed_mbps": max(0, upload_speed),
            "download_speed_mbps": max(0, download_speed),
            "total_sent_gb": current_net_io.bytes_sent / (1024 ** 3),
            "total_recv_gb": current_net_io.bytes_recv / (1024 ** 3),
            "interfaces": interfaces
        }
    
    def get_system_info(self) -> Dict[str, Any]:
        """시스템 기본 정보"""
        boot_time = datetime.fromtimestamp(psutil.boot_time())
        uptime = datetime.now() - boot_time
        
        return {
            "os": platform.system(),
            "os_version": platform.version(),
            "hostname": platform.node(),
            "processor": platform.processor(),
            "architecture": platform.machine(),
            "boot_time": boot_time.isoformat(),
            "uptime_hours": uptime.total_seconds() / 3600
        }
    
    def get_all_stats(self) -> Dict[str, Any]:
        """모든 시스템 정보 수집"""
        return {
            "timestamp": datetime.now().isoformat(),
            "cpu": self.get_cpu_info(),
            "gpu": self.get_gpu_info(),
            "memory": self.get_memory_info(),
            "disk": self.get_disk_info(),
            "network": self.get_network_info(),
            "system": self.get_system_info()
        }


# 싱글톤 인스턴스
monitor = SystemMonitor()


def get_stats() -> Dict[str, Any]:
    """시스템 상태 조회 함수"""
    return monitor.get_all_stats()
