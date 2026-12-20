"""Local model adapter. Limit advertised tools and retain evidence, never credentials."""
import json
import threading
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from contextlib import contextmanager
from urllib.request import Request,urlopen
from course_demo.native.business import TOOLS


@contextmanager
def relay(key,trace,level,phase=None):
    token = secrets.token_hex(24)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass

        def do_POST(self):
            if self.headers.get("Authorization") != "Bearer "+token:
                self.send_error(403)
                return
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            allowed = {"biz_"+n for n in TOOLS if level==3 or n=="verify_source"} | {"read_file"}
            if phase is not None:
                if phase["stage"]=="intake":
                    allowed = {"read_file"}
                phase["requests"] += 1
                if phase["requests"] > 15:
                    self.send_error(429,"Stage model request budget exceeded")
                    return
            names = [t["function"]["name"] for t in data.get("tools",[])]
            data["tools"] = [t for t in data.get("tools",[]) if t["function"]["name"] in allowed]
            data["thinking"] = {"type":"disabled"}
            if data.get("stream"):
                data["stream_options"] = {"include_usage":True}
            msgs = data["messages"]
            system = str([m for m in msgs if m["role"]=="system"])
            trace.append(dict(tools=[n for n in names if n in allowed],skill_index="job-sop" in system,
                              identity="AC-LEVEL-"+str(level) in system,
                              results=[str(m.get("content"))[:240] for m in msgs if m["role"]=="tool"],
                              calls=[c["function"] for m in msgs for c in m.get("tool_calls") or []]))
            if not any(n.startswith("biz_") for n in names):
                trace[-1]["available"] = names
                self.send_error(503)
                return
            req = Request("https://api.deepseek.com/chat/completions",json.dumps(data).encode(),
                          {"Authorization":"Bearer "+key,"Content-Type":"application/json"})
            try:
                with urlopen(req,timeout=100) as res:
                    body = res.read()
                    for line in body.splitlines():
                        if line.startswith(b"data: {"):
                            usage = json.loads(line[6:]).get("usage")
                            if usage:
                                trace[-1]["usage"] = usage["total_tokens"]
                    self.send_response(200)
                    self.send_header("Content-Type",res.headers["Content-Type"])
                    self.send_header("Content-Length",str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
            except OSError as exc:
                self.send_error(502,"Model service request failed")

    with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
        thread = threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            yield "http://127.0.0.1:"+str(server.server_port)+"/v1", token
        finally:
            server.shutdown()
            thread.join()
