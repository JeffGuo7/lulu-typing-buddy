# -*- coding: utf-8 -*-
"""批量生图 / 改图：并发调用 bl 并直接下载到本地。

用法:
    python scripts/gen_batch.py <jobs.json>

jobs.json 里每一项是 {"kind":"generate"|"edit", "prompt":str, "out":路径,
"ref": 图片路径(edit 时必需), "n": int}
"""

import json
import os
import subprocess
import sys
import concurrent.futures as cf
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BL = r"C:\nvm4w\nodejs\bl.cmd"


def run_job(job):
    out_name = os.path.basename(os.path.splitext(job["out"])[0])
    out_dir = os.path.dirname(os.path.join(ROOT, job["out"]))
    os.makedirs(out_dir, exist_ok=True)
    model = job.get("model", "qwen-image-3.0-pro")
    n = str(job.get("n", 1))
    prompt = " ".join(job["prompt"].split()).replace('"', "")

    if job["kind"] == "edit":
        parts = ["bl", "image", "edit", "--image", json.dumps(os.path.join(ROOT, job["ref"]))]
    else:
        parts = ["bl", "image", "generate"]
        if job.get("ref"):
            parts += ["--ref-image", json.dumps(os.path.join(ROOT, job["ref"]))]
    parts += ["--prompt", json.dumps(prompt), "--model", model, "--n", n,
              "--watermark", "false", "--output", "json"]
    if job["kind"] == "generate":
        parts += ["--size", job.get("size", "1:1")]

    cmd = " ".join(parts)
    proc = subprocess.run(cmd, shell=True, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", cwd=ROOT)
    try:
        data = json.loads(proc.stdout)
        urls = data.get("urls") or []
    except Exception:
        return {"out": job["out"], "ok": False, "err": (proc.stdout or proc.stderr)[:300]}

    saved = []
    for i, url in enumerate(urls):
        target = os.path.join(out_dir, f"{out_name}_{i + 1:02d}.png")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "curl/8"})
            with urllib.request.urlopen(req, timeout=120) as resp, open(target, "wb") as f:
                f.write(resp.read())
            saved.append(target)
        except Exception as exc:
            return {"out": job["out"], "ok": False, "err": f"download: {exc}"}
    return {"out": job["out"], "ok": True, "files": saved}


def main():
    jobs_path = sys.argv[1]
    with open(jobs_path, encoding="utf-8") as f:
        jobs = json.load(f)
    results = []
    with cf.ThreadPoolExecutor(max_workers=6) as pool:
        for res in pool.map(run_job, jobs):
            results.append(res)
            print(("OK  " if res.get("ok") else "ERR ") + res["out"],
                  res.get("err", ""), flush=True)
    ok = sum(1 for r in results if r.get("ok"))
    print(f"\n{ok}/{len(results)} done")


if __name__ == "__main__":
    main()
