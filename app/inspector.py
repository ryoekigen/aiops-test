import platform
import socket
import subprocess
from datetime import UTC, datetime
from typing import Any

import psutil

from app.config import Settings


def _failed_systemd_units() -> list[str]:
    if platform.system() != "Linux":
        return []

    try:
        result = subprocess.run(
            [
                "systemctl",
                "--failed",
                "--no-legend",
                "--plain",
                "--no-pager",
            ],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return []

    return [
        line.split()[0]
        for line in result.stdout.splitlines()
        if line.strip()
    ]


def _network_check(host: str, port: int) -> dict[str, Any]:
    try:
        with socket.create_connection((host, port), timeout=5):
            return {"reachable": True, "target": f"{host}:{port}"}
    except OSError as exc:
        return {
            "reachable": False,
            "target": f"{host}:{port}",
            "error": str(exc),
        }


def collect_inspection(settings: Settings) -> dict[str, Any]:
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage(settings.inspection_disk_path)
    boot_time = datetime.fromtimestamp(psutil.boot_time(), tz=UTC)

    if hasattr(psutil, "getloadavg"):
        load_1m, load_5m, load_15m = psutil.getloadavg()
        load_average = {
            "1m": round(load_1m, 2),
            "5m": round(load_5m, 2),
            "15m": round(load_15m, 2),
        }
    else:
        load_average = None

    checks: dict[str, Any] = {
        "platform": platform.platform(),
        "cpu": {
            "percent": psutil.cpu_percent(interval=0.2),
            "logical_cores": psutil.cpu_count(),
            "load_average": load_average,
        },
        "memory": {
            "percent": memory.percent,
            "total_gb": round(memory.total / 1024**3, 2),
            "available_gb": round(memory.available / 1024**3, 2),
        },
        "disk": {
            "path": settings.inspection_disk_path,
            "percent": disk.percent,
            "total_gb": round(disk.total / 1024**3, 2),
            "free_gb": round(disk.free / 1024**3, 2),
        },
        "uptime": {
            "boot_time": boot_time.isoformat(),
            "seconds": int(datetime.now(UTC).timestamp() - psutil.boot_time()),
        },
        "failed_systemd_units": _failed_systemd_units(),
        "network": _network_check(
            settings.inspection_network_host,
            settings.inspection_network_port,
        ),
    }

    warning = (
        checks["cpu"]["percent"] >= 90
        or checks["memory"]["percent"] >= 90
        or checks["disk"]["percent"] >= 90
        or bool(checks["failed_systemd_units"])
        or not checks["network"]["reachable"]
    )

    return {
        "status": "warning" if warning else "healthy",
        "hostname": socket.gethostname(),
        "collected_at": datetime.now(UTC).isoformat(),
        "checks": checks,
    }
