"""
J.A.R.V.I.S. Skill — system_info.py
Phase 3: Example Skill
Returns Windows disk space, RAM, and CPU stats.
Drop this file into /skills — it registers automatically.
"""

import sys
import os
import shutil
import platform

# Ensure parent directory is on path so base_skill.py is always found
_parent = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _parent not in sys.path:
    sys.path.insert(0, _parent)

from base_skill import JarvisSkill


class SystemInfoSkill(JarvisSkill):

    @property
    def name(self) -> str:
        return "system_info"

    @property
    def description(self) -> str:
        return (
            "Returns Windows system stats: total/used/free disk space for all drives, "
            "total/available RAM in GB, CPU count, and Python version. "
            "Use this when the user asks about disk space, memory, system resources, or hardware info."
        )

    def execute(self, drive: str = None, **kwargs) -> dict:
        """
        Args:
            drive: Optional drive letter to check (e.g. 'C'). Defaults to all drives.
        Returns:
            dict with 'disks', 'ram', 'cpu', 'python' keys.
        """
        result = {
            "platform": platform.system(),
            "platform_version": platform.version()[:60],
            "python": platform.python_version(),
            "cpu_count": os.cpu_count(),
            "disks": {},
            "ram": {}
        }

        # ── Disk info ──────────────────────────────────────────────────────────
        drives_to_check = []
        if drive:
            drives_to_check = [f"{drive.upper()}:\\"]
        else:
            # Scan all available drive letters on Windows
            import string
            drives_to_check = [
                f"{d}:\\" for d in string.ascii_uppercase
                if os.path.exists(f"{d}:\\")
            ]

        for d in drives_to_check:
            try:
                total, used, free = shutil.disk_usage(d)
                result["disks"][d] = {
                    "total_gb": round(total / 1e9, 2),
                    "used_gb": round(used / 1e9, 2),
                    "free_gb": round(free / 1e9, 2),
                    "used_pct": round((used / total) * 100, 1)
                }
            except (PermissionError, FileNotFoundError):
                continue

        # ── RAM info ───────────────────────────────────────────────────────────
        try:
            import psutil
            vm = psutil.virtual_memory()
            result["ram"] = {
                "total_gb": round(vm.total / 1e9, 2),
                "available_gb": round(vm.available / 1e9, 2),
                "used_gb": round(vm.used / 1e9, 2),
                "used_pct": vm.percent,
            }
            result["cpu_pct"] = psutil.cpu_percent(interval=0.5)
        except ImportError:
            # psutil not installed — fallback (disk-only mode)
            result["ram"] = {"note": "Install psutil for RAM stats: pip install psutil"}

        return result
