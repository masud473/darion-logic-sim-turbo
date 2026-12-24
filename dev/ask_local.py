#!/usr/bin/env python3
"""Send a task to the local OpenAI-compatible model (Strata/llama-swap) and print or save its answer.

    python dev/ask_local.py TASK_FILE [-o OUT_FILE] [--ctx FILE ...] [--max-tokens N]

Exit code 2 = no local model reachable (caller should do the work itself).
Env: LOCAL_LLM_URL (default http://127.0.0.1:8080), LOCAL_LLM_MODEL (default: first loaded model).
"""
import argparse, json, os, sys, urllib.request

URL = os.environ.get("LOCAL_LLM_URL", "http://127.0.0.1:8080").rstrip("/")


def _get(path, timeout=3):
    return json.load(urllib.request.urlopen(URL + path, timeout=timeout))


def pick_model():
    if os.environ.get("LOCAL_LLM_MODEL"):
        return os.environ["LOCAL_LLM_MODEL"]
    data = _get("/v1/models")["data"]
    loaded = [m["id"] for m in data if (m.get("status") or {}).get("value") == "loaded"]
    return (loaded or [m["id"] for m in data])[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task")
    ap.add_argument("-o", "--out")
    ap.add_argument("--ctx", nargs="*", default=[], help="files appended as context")
    ap.add_argument("--max-tokens", type=int, default=8000)
    a = ap.parse_args()
    try:
        model = pick_model()
    except Exception as e:
        print(f"NO_LOCAL_MODEL: {e}", file=sys.stderr)
        sys.exit(2)
    prompt = open(a.task).read()
    for f in a.ctx:
        prompt += f"\n\n===== FILE: {f} =====\n" + open(f).read()
    body = {"model": model, "temperature": 0.2, "max_tokens": a.max_tokens,
            "messages": [{"role": "system", "content": "You are a careful worker. Do exactly the task; never invent APIs, files or numbers. Output only what is asked."},
                         {"role": "user", "content": prompt}]}
    req = urllib.request.Request(URL + "/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=1800))
    ch = r["choices"][0]
    out = ch["message"].get("content") or ""
    if a.out:
        open(a.out, "w").write(out)
    else:
        print(out)
    print(f"[{model}] finish={ch.get('finish_reason')} usage={r.get('usage')}", file=sys.stderr)


if __name__ == "__main__":
    main()
