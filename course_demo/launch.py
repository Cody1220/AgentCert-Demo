"""Windows dashboard entry point, run from the repository root."""
import getpass
import json
import os
import subprocess
import sys
import threading
import time
from urllib.request import ProxyHandler, build_opener

from course_demo import server

URL = "http://127.0.0.1:28765/"
LOCAL = build_opener(ProxyHandler({}))


def ready():
    try:
        with LOCAL.open(URL + "api/scenario", timeout=1) as response:
            data = json.load(response)
        return (isinstance(data, dict) and data.get("default_employee") == server.DEFAULT_EMPLOYEE
                and isinstance(data.get("employees"), list))
    except (OSError, ValueError):
        return False


def show():
    print("AgentCert 面板", URL, flush=True)
    try:
        os.startfile(URL)
    except OSError:
        print("请在浏览器中打开上面的地址。")


def when_ready():
    for _ in range(100):
        if ready():
            show()
            print("请保留此窗口，按 Ctrl+C 停止服务。", flush=True)
            if not (os.getenv("AGENTCERT_DEMO_MODEL_KEY") or os.getenv("LLM_API_KEY")):
                print("查看已有报告无需密钥。发起新评测前，请在此输入 DeepSeek API Key。", flush=True)
                if sys.stdin.isatty():
                    key = ''
                    while not key:
                        key = getpass.getpass("密钥（输入隐藏，仅本次有效）> ").strip()
                    if key:
                        os.environ["AGENTCERT_DEMO_MODEL_KEY"] = key
                        print("已加载密钥，可以启动评测。", flush=True)
            return
        time.sleep(0.15)
    print("面板未响应，请检查服务状态。", URL)


def main():
    if ready():
        show()
        return
    print("正在启动 AgentCert…", flush=True)
    catalog = server.EmployeeCatalog(server.DIRECTORY / ".employees")
    existing = catalog.available()
    if any(item[0] not in existing for item in server.DEMO_EMPLOYEES):
        subprocess.run([sys.executable, "-m", "course_demo.server", "--provision-employees"], check=True)
    sys.argv = ["course_demo.server", "--port", "28765", "--report", "outputs/agentcert-course-report.json"]
    threading.Thread(target=when_ready, daemon=True).start()
    server.main()


if __name__ == "__main__":
    main()
