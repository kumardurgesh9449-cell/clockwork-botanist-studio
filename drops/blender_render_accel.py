"""Hybrid CPU + GPU render accelerator helper for Blender 5.3.1 & ffmpeg.

Hardware notes on Intel Core i3-1215U + Intel(R) UHD Graphics (8 GB RAM):
- EEVEE (BLENDER_EEVEE) runs on the Intel UHD GPU via Vulkan while CPU handles
  all 8 threads of depsgraph/modifier evaluation, Python scripting, and I/O.
- Cycles (CYCLES) cannot combine CPU + Intel UHD integrated graphics because
  Blender's oneAPI/CUDA/OPTIX/HIP backends do not expose UHD iGPUs. When run
  on a machine with a supported discrete GPU, this module automatically enables
  hybrid GPU + CPU Cycles rendering (all GPU devices + CPU simultaneously).
  On CPU-only Cycles systems it configures 8-thread adaptive sampling.
- ffmpeg supports Intel Quick Sync Video (`h264_qsv`) with automatic fallback
  to `libx264` CPU encoding.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import os
import subprocess
import sys

BLENDER_EXE = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
FFMPEG_EXE = r"C:\Users\kumar\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
PYTHON_EXE = r"C:\Program Files\PyManager\python.exe"


def configure_blender_render(
    scene,
    *,
    mode: str = "auto",
    width: int = 1280,
    height: int = 720,
    eevee_samples: int = 32,
    cycles_samples: int = 48,
    shadow_pool_size: str = "1024",
    shadow_resolution_scale: float = 0.5,
) -> dict:
    """Configure Blender 5.3.1 for hybrid GPU+CPU where supported, else tuned fallback.

    Returns a summary dict describing the active engine, backend, and devices.
    """
    import bpy

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.threads_mode = "AUTO"
    scene.render.image_settings.file_format = "PNG"

    gpu_backend = getattr(bpy.context.preferences.system, "gpu_backend", "UNKNOWN")
    info = {
        "mode": mode,
        "gpu_backend": gpu_backend,
        "cpu_threads": os.cpu_count() or 1,
        "engine": None,
        "cycles_backend": "NONE",
        "enabled_devices": [],
        "hybrid_cycles": False,
    }

    if mode in ("auto", "eevee"):
        scene.render.engine = "BLENDER_EEVEE"
        eevee = scene.eevee
        if hasattr(eevee, "taa_render_samples"):
            eevee.taa_render_samples = eevee_samples
        if hasattr(eevee, "shadow_pool_size"):
            eevee.shadow_pool_size = shadow_pool_size
        if hasattr(eevee, "shadow_resolution_scale"):
            eevee.shadow_resolution_scale = shadow_resolution_scale
        if hasattr(eevee, "shadow_ray_count"):
            eevee.shadow_ray_count = 1
        info["engine"] = "BLENDER_EEVEE"
        info["enabled_devices"] = [f"GPU:{gpu_backend} (raster/shading)", f"CPU:{info['cpu_threads']} threads (scene/depsgraph)"]
        return info

    # Cycles mode: probe GPU backends and enable GPU + CPU together if available
    scene.render.engine = "CYCLES"
    cycles = scene.cycles
    cycles.samples = cycles_samples
    if hasattr(cycles, "use_adaptive_sampling"):
        cycles.use_adaptive_sampling = True
    if hasattr(cycles, "adaptive_threshold"):
        cycles.adaptive_threshold = 0.03

    # Only enable denoising if Blender build includes a denoiser
    denoiser_items = [i.identifier for i in cycles.bl_rna.properties["denoiser"].enum_items]
    if hasattr(cycles, "use_denoising"):
        cycles.use_denoising = bool(denoiser_items)

    prefs = bpy.context.preferences.addons["cycles"].preferences
    chosen_backend = "NONE"
    gpu_found = False
    for backend in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            devices = prefs.get_devices_for_type(backend)
        except Exception:
            devices = []
        if devices:
            chosen_backend = backend
            gpu_found = any(d.type != "CPU" for d in devices)
            if gpu_found:
                prefs.compute_device_type = backend
                for d in prefs.devices:
                    d.use = True  # Enable BOTH GPU(s) and CPU for hybrid Cycles rendering
                cycles.device = "GPU"
                info["enabled_devices"] = [f"{d.type}:{d.name}" for d in prefs.devices if d.use]
                info["hybrid_cycles"] = any(d.type == "CPU" and d.use for d in prefs.devices) and any(d.type != "CPU" and d.use for d in prefs.devices)
                break

    if not gpu_found:
        prefs.compute_device_type = "NONE"
        cycles.device = "CPU"
        info["enabled_devices"] = [f"CPU:{info['cpu_threads']} threads (adaptive sampling)"]

    info["engine"] = "CYCLES"
    info["cycles_backend"] = chosen_backend
    return info


def pick_ffmpeg_h264_encoder(ffmpeg_exe: str = FFMPEG_EXE) -> list[str]:
    """Return Intel QSV GPU encoder args if functional on this PC, else libx264 CPU."""
    test_cmd = [
        ffmpeg_exe, "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", "color=c=black:s=256x144:d=0.2:r=24",
        "-c:v", "h264_qsv", "-global_quality", "23",
        "-f", "null", "-",
    ]
    res = subprocess.run(test_cmd, capture_output=True)
    if res.returncode == 0:
        return ["-c:v", "h264_qsv", "-global_quality", "23"]
    return ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23"]


def run_hybrid_pipeline(
    blender_script: str,
    audio_script: str,
    frames_pattern: str,
    wav_path: str,
    out_mp4: str,
    *,
    fps: int = 24,
) -> dict:
    """Run GPU Blender rendering and CPU stereo audio synthesis concurrently, then mux via ffmpeg."""
    def run_blender():
        subprocess.run([BLENDER_EXE, "--background", "--python", blender_script], check=True)

    def run_audio():
        subprocess.run([PYTHON_EXE, audio_script], check=True)

    with ThreadPoolExecutor(max_workers=2) as pool:
        f_b = pool.submit(run_blender)
        f_a = pool.submit(run_audio)
        f_b.result()
        f_a.result()

    venc = pick_ffmpeg_h264_encoder()
    cmd = [
        FFMPEG_EXE, "-y",
        "-framerate", str(fps), "-i", frames_pattern,
        "-i", wav_path,
        *venc,
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        out_mp4,
    ]
    subprocess.run(cmd, check=True)
    return {"video_encoder": venc[1], "out_mp4": out_mp4}


if __name__ == "__main__" and "--self-test" in sys.argv:
    # Executed inside Blender via: blender --background --python drops/blender_render_accel.py -- --self-test
    import bpy
    import json

    scene = bpy.context.scene
    eevee_cfg = configure_blender_render(scene, mode="eevee")
    cycles_cfg = configure_blender_render(scene, mode="cycles")
    enc = pick_ffmpeg_h264_encoder()
    print("SELF_TEST_JSON:", json.dumps({"eevee": eevee_cfg, "cycles": cycles_cfg, "ffmpeg_encoder": enc}, indent=2))
