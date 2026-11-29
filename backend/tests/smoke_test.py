"""End-to-end smoke test against a running backend. Uses only the Python standard library.

1. Start the server:  uvicorn app.main:app --host 0.0.0.0 --port 8000
2. Run (from the backend folder):  python tests/smoke_test.py  [base_url]
"""
import json
import sys
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

BASE_URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
BACKEND = Path(__file__).resolve().parent.parent
TASKS_FILE = BACKEND / "data" / "tasks.json"

failures = []


def check(name, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail and not ok else ""))
    if not ok:
        failures.append(name)


def request(method, path, body=None, headers=None):
    """Send a request. Returns (status_code, parsed_json)."""
    req = urllib.request.Request(BASE_URL + path, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=120) as res:
            return res.status, json.loads(res.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def upload(filename, content: bytes):
    boundary = uuid.uuid4().hex
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        "Content-Type: application/octet-stream\r\n\r\n"
    ).encode() + content + f"\r\n--{boundary}--\r\n".encode()
    return request("POST", "/upload", body, {"Content-Type": f"multipart/form-data; boundary={boundary}"})


def chat(message):
    status, data = request("POST", "/chat", json.dumps({"message": message}).encode(),
                           {"Content-Type": "application/json"})
    print(f"  Q: {message}\n  A: {data.get('answer')}\n  tools: {data.get('tools_used')}  sources: {data.get('sources')}")
    return status, data


# a) health
status, data = request("GET", "/health")
check("a) /health", status == 200 and data.get("status") == "ok", data)

# b) upload sample TXT
status, data = upload("hr_policy.txt", (BACKEND / "sample_docs" / "hr_policy.txt").read_bytes())
check("b) upload hr_policy.txt", status == 200 and data.get("chunks", 0) > 0, data)

# c) RAG question
status, data = chat("What is our company's annual leave policy?")
sources = [s["source"] for s in data.get("sources", [])]
check("c) RAG answer mentions 18 days", status == 200 and "18" in data.get("answer", ""), data.get("answer"))
check("c) sources include hr_policy.txt", "hr_policy.txt" in sources, sources)

# d) create_task with a relative date
tomorrow = (datetime.now(ZoneInfo("Asia/Kolkata")) + timedelta(days=1)).strftime("%Y-%m-%d")
status, data = chat("Create a task to review the annual leave policy tomorrow.")
check("d) tools_used includes create_task", "create_task" in data.get("tools_used", []), data.get("tools_used"))
tasks = json.loads(TASKS_FILE.read_text(encoding="utf-8")) if TASKS_FILE.exists() else []
check(f"d) tasks.json has a task due {tomorrow}", any(t.get("due_date") == tomorrow for t in tasks),
      [t.get("due_date") for t in tasks])

# e) current date/time
status, data = chat("What is the current date and time?")
check("e) tools_used includes get_current_datetime", "get_current_datetime" in data.get("tools_used", []),
      data.get("tools_used"))

# f) .docx is rejected
status, data = upload("notes.docx", b"not really a docx")
check("f) .docx upload rejected with 400", status == 400, (status, data))

print("\nSMOKE TEST PASSED" if not failures else f"\nSMOKE TEST FAILED: {failures}")
sys.exit(1 if failures else 0)
