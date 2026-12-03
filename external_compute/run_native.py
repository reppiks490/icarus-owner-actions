"""Run only the reviewed PR485 Windows contracts on a standard hosted CI runner.

The manifest is public and fixed to a known source revision. No arbitrary
commands, credentials, live services, provider calls, or model inference.
"""
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

from external_compute.router import NATIVE_HEAD, plan

ROOT = Path(__file__).resolve().parent
SOURCE = "reppiks490/Icarus"
TESTS = (
    "tests_engine/test_windows_background.py::test_real_background_child_has_no_console_window",
    "tests_engine/test_bridge_background.py::BridgeBackgroundTests::test_real_windows_tunnel_children_have_no_console",
    "tests_engine/test_provider_corpus.py::test_windows_regular_file_and_final_reparse_point",
)
SPARSE = (
    "/README.md", "/pyproject.toml", "/icarus_*/**/*.py",
    "/icarus_engine/provider-corpus.json", "/tests_engine/conftest.py",
    "/tests_engine/test_windows_background.py",
    "/tests_engine/test_bridge_background.py",
    "/tests_engine/test_provider_corpus.py",
)

def run(args, cwd, env, timeout=120):
    subprocess.run(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                   check=True, timeout=timeout)

def main():
    task = json.loads((ROOT / "pr485-request.json").read_text(encoding="utf-8"))
    if (os.environ.get("GITHUB_ACTIONS") != "true"
        or os.environ.get("GITHUB_REPOSITORY") != "reppiks490/icarus-owner-actions"
        or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"
        or os.environ.get("RUNNER_OS") != "Windows"
        or sys.platform != "win32"):
        raise SystemExit("standard hosted Windows execution required")
    # Policy observed and reviewed by the coordinator for these two public repos.
    provider = {"visibility":"public","standard_runner":True,"policy_verified":True,
                "max_cost_cents":0,"approved_profiles":["windows-native-contracts"],
                "repo":SOURCE,"head":NATIVE_HEAD}
    if plan(task, provider, {})["route"] != "github-hosted":
        raise SystemExit("request denied")
    env = {k:v for k,v in os.environ.items() if k.upper() in {
        "PATH","PATHEXT","SYSTEMROOT","WINDIR","COMSPEC","TEMP","TMP",
        "USERPROFILE","HOME","LOCALAPPDATA","APPDATA","PROGRAMFILES",
        "PROGRAMFILES(X86)","SYSTEMDRIVE","PROCESSOR_ARCHITECTURE"}}
    env.update(GIT_TERMINAL_PROMPT="0",GCM_INTERACTIVE="never",GIT_LFS_SKIP_SMUDGE="1",
               PYTHONDONTWRITEBYTECODE="1",PYTHONUTF8="1",PIP_NO_INPUT="1",
               PIP_DISABLE_PIP_VERSION_CHECK="1")
    with tempfile.TemporaryDirectory(prefix="icarus-hosted-native-") as td:
        work = Path(td)
        candidate = work / "source"
        git = ["git","-c","credential.interactive=never","-c","pack.threads=2"]
        run(git + ["clone","--depth=1","--single-branch","--branch",
                   "codex/icarus-cloud-readiness-20261026","--filter=blob:none",
                   "--no-checkout","--no-tags",
                   "https://github.com/reppiks490/Icarus.git",str(candidate)],work,env)
        head = subprocess.check_output(git+["rev-parse","HEAD"],cwd=candidate,env=env,
                                       timeout=10,text=True).strip()
        if head != NATIVE_HEAD:
            raise SystemExit("reviewed PR branch head changed")
        run(git+["sparse-checkout","set","--no-cone",*SPARSE],candidate,env)
        run(git+["checkout","--detach",NATIVE_HEAD],candidate,env)
        actual = subprocess.check_output(git+["rev-parse","HEAD"],cwd=candidate,env=env,
                                         timeout=10,text=True).strip()
        if actual != NATIVE_HEAD:
            raise SystemExit("checkout identity mismatch")
        venv=work/"venv"
        run([sys.executable,"-m","venv",str(venv)],work,env,90)
        py=venv/"Scripts"/"python.exe"
        run([str(py),"-m","pip","install","--no-cache-dir","--timeout","15","--retries","1",
             "pytest==8.3.5","tzdata==2025.2","openpyxl==3.1.5","python-dotenv==1.1.0"],work,env,150)
        run([str(py),"-m","pip","freeze"],work,env,20)
        report=work/"native-contracts.xml"
        run([str(py),"-B","-m","pytest","-o","addopts=","-q","-p","no:cacheprovider",
             "--junitxml",str(report),*TESTS],candidate,env,90)
        cases=ET.parse(report).getroot().findall(".//testcase")
        expected={s.rsplit("::",1)[-1] for s in TESTS}
        if len(cases)!=3 or {c.attrib.get("name") for c in cases}!=expected or any(
            c.find(tag) is not None for c in cases for tag in ("failure","error","skipped")):
            raise SystemExit("native contract receipt missing, skipped, or failed")
        print(json.dumps({"request_id":task["id"],"source_repo":SOURCE,"source_head":actual,
            "router_head":os.environ["GITHUB_SHA"],"run_id":int(os.environ["GITHUB_RUN_ID"]),
            "runner_os":platform.system(),"profile":"windows-native-contracts","passed":3,
            "skipped":0,"owner_pc_verified":False,"production_authorized":False,
            "execution_authorized":False}),flush=True)

if __name__=="__main__":
    main()
