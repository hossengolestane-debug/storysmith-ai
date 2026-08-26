"""Hardware profile and model-tier recommendations. Never auto-downloads models."""

from __future__ import annotations

import shutil
import subprocess
from typing import Any

import psutil

from storysmith.paths import home_dir


def _gpu_info() -> dict[str, Any]:
    try:
        out = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total",
                "--format=csv,noheader,nounits",
            ],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=3,
        )
        line = out.strip().splitlines()[0]
        name, mem = [p.strip() for p in line.split(",", 1)]
        return {"name": name, "vram_mb": int(float(mem)), "vendor": "nvidia"}
    except Exception:
        return {"name": None, "vram_mb": 0, "vendor": None}


def profile() -> dict[str, Any]:
    vm = psutil.virtual_memory()
    disk = shutil.disk_usage(str(home_dir()))
    gpu = _gpu_info()
    ram_gb = round(vm.total / (1024**3), 1)
    vram_gb = round((gpu["vram_mb"] or 0) / 1024, 1)
    if vram_gb >= 16 or ram_gb >= 64:
        tier = "advanced"
        note = "Advanced: large local models (13B–70B quantized) are feasible. Download only what you choose."
    elif vram_gb >= 6 or ram_gb >= 16:
        tier = "balanced"
        note = "Balanced: 7B–13B quantized models are a good fit. StorySmith will not download them for you."
    else:
        tier = "lightweight"
        note = "Lightweight: prefer small instruct models (1B–7B). StorySmith never auto-downloads large models."
    return {
        "cpu_cores": psutil.cpu_count(logical=True) or 1,
        "cpu_physical": psutil.cpu_count(logical=False) or 1,
        "ram_gb": ram_gb,
        "ram_available_gb": round(vm.available / (1024**3), 1),
        "disk_free_gb": round(disk.free / (1024**3), 1),
        "gpu_name": gpu["name"],
        "vram_gb": vram_gb,
        "recommended_tier": tier,
        "recommendation": note,
    }
