"""System health metrics (CPU, memory, uptime, DB latency)."""

from __future__ import annotations

import os
import platform
import time
from typing import Any, Dict

import psutil

_PROCESS_START = time.monotonic()


def collect_system_metrics() -> Dict[str, Any]:
    """Return current process and host resource telemetry."""
    proc = psutil.Process(os.getpid())
    mem_info = proc.memory_info()
    vm = psutil.virtual_memory()
    return {
        "uptime_seconds": int(time.monotonic() - _PROCESS_START),
        "process_cpu_percent": round(proc.cpu_percent(interval=None), 2),
        "system_cpu_percent": round(psutil.cpu_percent(interval=None), 2),
        "process_rss_mb": round(mem_info.rss / (1024 * 1024), 2),
        "system_memory_used_pct": round(vm.percent, 2),
        "system_memory_total_mb": round(vm.total / (1024 * 1024), 2),
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "threads": proc.num_threads(),
    }
