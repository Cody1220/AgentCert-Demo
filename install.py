import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
REV = "963ad624def0558ea413fefbabd94991a4459857"
SHA = "89e07005f9478ff84298acd8caa322517928b99dad3d50042c306246ac4b0584"
RUNTIME = ROOT / ".runtime"
SOURCE = RUNTIME / "gateway"


def install():
    os.chdir(ROOT)
    RUNTIME.mkdir(exist_ok=True)
    if not SOURCE.exists():
        with tempfile.TemporaryDirectory(dir=RUNTIME) as tmp:
            archive = Path(tmp) / "source.zip"
            print("Downloading OpenClaw.NET...", flush=True)
            subprocess.run(["curl.exe", "-fLSs", "--retry", "3", "--connect-timeout", "20",
                            "-o", str(archive), f"https://codeload.github.com/clawdotnet/openclaw.net/zip/{REV}"], check=True)
            if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA:
                raise ValueError("OpenClaw.NET archive checksum mismatch")
            with zipfile.ZipFile(archive) as z:
                folder = Path(tmp) / f"openclaw.net-{REV}"
                z.extractall(tmp)
            agent = folder / "src/OpenClaw.Agent/AgentRuntime.cs"
            original = agent.read_bytes()
            assert original.count(b"int maxIterations = 10,") == 1
            agent.write_bytes(original.replace(b"int maxIterations = 10,", b"int maxIterations = 60,"))
            channels = folder / "src/OpenClaw.Channels/OpenClaw.Channels.csproj"
            channels.write_text(channels.read_text("utf-8").replace("</Project>",
                '<ItemGroup><PackageReference Include="System.Security.Cryptography.Pkcs" Version="10.0.16" /></ItemGroup></Project>'), "utf-8")
            folder.rename(SOURCE)
    subprocess.run(["dotnet", "build", "src/OpenClaw.Gateway/OpenClaw.Gateway.csproj",
                    "-c", "Release", "-p:OpenClawSkipDashboardBuild=true", "-p:PublishAot=false",
                    "--nologo", "-v", "minimal"], cwd=SOURCE, check=True)
    subprocess.run([sys.executable, "-m", "course_demo.server", "--provision-employees"], check=True)


if __name__ == "__main__":
    install()
