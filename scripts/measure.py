# -*- coding: utf-8 -*-
"""实测脚本：拉起噜噜、模拟打字、量 CPU / 内存 / 句柄。

用法:
    python scripts/measure.py
输出:
    终端表格 + docs/measure.json
"""

import io
import json
import os
import subprocess
import sys
import time

import psutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def spawn():
    env = dict(os.environ)
    env["PYTHONPATH"] = ROOT
    env["LULU_CONFIG_DIR"] = os.path.join(ROOT, "config")
    p = subprocess.Popen([sys.executable, "-m", "lulu_pet"], cwd=ROOT, env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(6)
    return p


def sample(proc, seconds=12.0):
    proc.cpu_percent(None)
    rss = []
    t0 = time.time()
    while time.time() - t0 < seconds:
        try:
            rss.append(proc.memory_info().rss)
        except psutil.NoSuchProcess:
            break
        time.sleep(0.2)
    cpu = proc.cpu_percent(None)
    try:
        handles = proc.num_handles() if hasattr(proc, "num_handles") else None
    except Exception:
        handles = None
    try:
        threads = proc.num_threads()
    except Exception:
        threads = None
    return {
        # psutil 的 cpu_percent 已经是「单核百分比」：100 = 占满一个核
        "cpu_pct_of_one_core": round(cpu, 2),
        "rss_mb": round(max(rss) / 1024 / 1024, 1) if rss else None,
        "rss_avg_mb": round(sum(rss) / len(rss) / 1024 / 1024, 1) if rss else None,
        "handles": handles,
        "threads": threads,
    }


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    proc = spawn()
    ps = psutil.Process(proc.pid)
    print(f"pid={proc.pid}  exe={ps.exe() if hasattr(ps,'exe') else ''}")
    print("=== 空闲 12 秒 ===")
    idle = sample(ps, 12)
    print(idle)
    print("=== 模拟打字 12 秒 ===")
    t0 = time.time()
    i = 0
    while time.time() - t0 < 12:
        # 通过 SendInput 模拟按键（只用于实测自己启动的噜噜）
        import ctypes
        ctypes.windll.user32.keybd_event(0x41, 0, 0, 0)
        ctypes.windll.user32.keybd_event(0x41, 0, 2, 0)
        i += 1
        time.sleep(0.05)
    typing = sample(ps, 12)
    typing["keys_sent_per_sec"] = round(i / 12, 1)
    print(typing)

    proc.terminate()
    try:
        proc.wait(timeout=5)
    except Exception:
        proc.kill()

    out = {"idle": idle, "typing": typing}
    p = os.path.join(ROOT, "docs", "measure.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("saved:", p)


if __name__ == "__main__":
    main()