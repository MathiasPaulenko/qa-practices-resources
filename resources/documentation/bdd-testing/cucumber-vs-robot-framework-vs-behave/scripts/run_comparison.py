import argparse
import json
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parents[3]
BASE_URL = "http://127.0.0.1:8080"
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

TOOL_LABELS = {
    "cucumber": "Cucumber JVM 8.1.0 + REST Assured 7.0.1",
    "robot": "Robot Framework 7.5.1 + RequestsLibrary 0.9.7",
    "behave": "Behave 1.3.3 + requests 2.34.2",
}


def clean_output(stdout: str, stderr: str) -> str:
    text = stdout
    if stderr:
        text += "\n--- stderr ---\n" + stderr
    return ANSI_RE.sub("", text).replace("\r\n", "\n").strip() + "\n"


def decode_output(data: bytes | None) -> str:
    if not data:
        return ""
    for encoding in ("utf-8", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            pass
    return data.decode("utf-8", errors="replace")


def normalized_repo_root() -> str:
    if os.name == "nt":
        return r"D:\workspace\source\qa-practices-resources"
    return "/workspace/qa-practices-resources"


def path_text_variants() -> list[tuple[str, str]]:
    root_text = str(REPO_ROOT)
    replacement = normalized_repo_root()
    transforms = (
        lambda value: value,
        lambda value: value.replace("\\", "\\\\"),
        lambda value: value.replace("\\", "/"),
    )
    variants = []
    seen = set()
    for transform in transforms:
        pair = (transform(root_text), transform(replacement))
        if pair[0] not in seen:
            seen.add(pair[0])
            variants.append(pair)
    return variants


def normalize_log_output(text: str) -> str:
    for old, new in path_text_variants():
        text = text.replace(old, new)
    text = re.sub(r"([A-Za-z]:\\Users\\)[^\\]+", lambda match: match.group(1) + "user0", text)
    text = re.sub(r"[A-Za-z]:\\[^\r\n]*?\\Lib\\site-packages", lambda match: r"D:\workspace\python-env\Lib\site-packages", text, flags=re.IGNORECASE)
    text = re.sub(r"/home/[^/\s]+", "/home/user", text)
    return text


def normalize_report_bytes(data: bytes) -> bytes:
    for old, new in path_text_variants():
        data = data.replace(old.encode("utf-8"), new.encode("utf-8"))
    return re.sub(rb'hostname="[^"]*"', b'hostname="ci-runner-local"', data, count=1)


def run_command(command: list[str], cwd: Path, timeout: int = 180) -> dict:
    started = time.perf_counter()
    result = subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        timeout=timeout,
        check=False,
    )
    seconds = time.perf_counter() - started
    return {
        "exitCode": result.returncode,
        "seconds": round(seconds, 3),
        "output": clean_output(decode_output(result.stdout), decode_output(result.stderr)),
        "command": " ".join(command),
    }


def api_is_up() -> bool:
    try:
        with urllib.request.urlopen(f"{BASE_URL}/api/v1/health", timeout=1) as response:
            return response.status == 200
    except (urllib.error.URLError, TimeoutError):
        return False


def start_api(python_exe: str) -> subprocess.Popen:
    process = subprocess.Popen(
        [python_exe, str(ROOT / "api" / "app.py")],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    deadline = time.time() + 10
    while time.time() < deadline:
        if process.poll() is not None:
            output = process.stdout.read() if process.stdout else ""
            raise RuntimeError(f"API exited during startup:\n{output}")
        if api_is_up():
            return process
        time.sleep(0.2)
    process.kill()
    raise RuntimeError("API did not become healthy within 10 seconds")


def stop_api(process: subprocess.Popen) -> None:
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


def command_for(tool: str, python_exe: str, maven_cmd: str, artifact_root: Path, cwd: Path | None = None) -> tuple[list[str], Path]:
    if tool == "cucumber":
        return [maven_cmd, "-q", "-B", "test", "-Dtest=RunCucumberTest"], cwd or ROOT / "cucumber-jvm"
    if tool == "robot":
        robot_dir = cwd or ROOT / "robot-framework"
        return [
            python_exe,
            "-m",
            "robot",
            "--variable",
            f"BASE_URL:{BASE_URL}",
            "--outputdir",
            str(artifact_root / "robot"),
            "tests/login.robot",
        ], robot_dir
    if tool == "behave":
        behave_dir = cwd or ROOT / "behave"
        return [
            python_exe,
            "-m",
            "behave",
            "--format=plain",
            "--junit",
            "--junit-directory",
            str(artifact_root / "behave"),
            "features/login.feature",
        ], behave_dir
    raise ValueError(f"Unknown tool: {tool}")



def display_command(tool: str) -> str:
    commands = {
        "cucumber": "mvn -q -B test -Dtest=RunCucumberTest",
        "robot": "python -m robot --variable BASE_URL:http://127.0.0.1:8080 --outputdir <artifact-root>/robot tests/login.robot",
        "behave": "python -m behave --format=plain --junit --junit-directory <artifact-root>/behave features/login.feature",
    }
    return commands[tool]

def non_empty_lines(path: Path) -> int:
    return sum(1 for line in path.read_text(encoding="utf-8").splitlines() if line.strip())


def requirement_count(path: Path) -> int:
    return sum(
        1
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    )


def static_metrics() -> dict:
    pom = (ROOT / "cucumber-jvm" / "pom.xml").read_text(encoding="utf-8")
    cucumber_feature = ROOT / "cucumber-jvm" / "src/test/resources/features/login.feature"
    cucumber_steps = ROOT / "cucumber-jvm/src/test/java/steps/LoginSteps.java"
    cucumber_runner = ROOT / "cucumber-jvm/src/test/java/runners/RunCucumberTest.java"
    robot_spec = ROOT / "robot-framework/tests/login.robot"
    behave_feature = ROOT / "behave/features/login.feature"
    behave_steps = ROOT / "behave/features/steps/login_steps.py"
    return {
        "cucumber": {
            "specificationFiles": 1,
            "specificationLines": non_empty_lines(cucumber_feature),
            "glueFiles": 1,
            "glueLines": non_empty_lines(cucumber_steps),
            "runnerAndBuildFiles": 2,
            "runnerAndBuildLines": non_empty_lines(cucumber_runner) + non_empty_lines(ROOT / "cucumber-jvm/pom.xml"),
            "directDependencies": pom.count("<dependency>"),
        },
        "robot": {
            "specificationFiles": 1,
            "specificationLines": non_empty_lines(robot_spec),
            "glueFiles": 0,
            "glueLines": 0,
            "runnerAndBuildFiles": 1,
            "runnerAndBuildLines": non_empty_lines(ROOT / "robot-framework/requirements.txt"),
            "directDependencies": requirement_count(ROOT / "robot-framework/requirements.txt"),
        },
        "behave": {
            "specificationFiles": 1,
            "specificationLines": non_empty_lines(behave_feature),
            "glueFiles": 1,
            "glueLines": non_empty_lines(behave_steps),
            "runnerAndBuildFiles": 1,
            "runnerAndBuildLines": non_empty_lines(ROOT / "behave/requirements.txt"),
            "directDependencies": requirement_count(ROOT / "behave/requirements.txt"),
        },
    }


def reset_generated_reports() -> None:
    for path in [
        ROOT / "cucumber-jvm/target/cucumber-reports.html",
        ROOT / "cucumber-jvm/target/cucumber-junit.xml",
    ]:
        path.unlink(missing_ok=True)


def copy_reports(output_root: Path) -> list[dict]:
    reports_root = output_root / "reports"
    reports_root.mkdir(parents=True, exist_ok=True)
    sources = {
        "cucumber": [
            ROOT / "cucumber-jvm/target/cucumber-reports.html",
            ROOT / "cucumber-jvm/target/cucumber-junit.xml",
        ],
        "robot": [
            ROOT / "runs/artifacts/robot/output.xml",
            ROOT / "runs/artifacts/robot/log.html",
            ROOT / "runs/artifacts/robot/report.html",
        ],
        "behave": sorted((ROOT / "runs/artifacts/behave").glob("*.xml")),
    }
    entries = []
    for tool, paths in sources.items():
        target_dir = reports_root / tool
        target_dir.mkdir(parents=True, exist_ok=True)
        for old_file in target_dir.iterdir():
            if old_file.is_file():
                old_file.unlink()
        for source in paths:
            if source.exists():
                target = target_dir / source.name
                target.write_bytes(normalize_report_bytes(source.read_bytes()))
                entries.append(
                    {
                        "tool": tool,
                        "file": str(target.relative_to(output_root)).replace(os.sep, "/"),
                        "bytes": target.stat().st_size,
                    }
                )
    return entries


def probe_command(command: list[str]) -> str:
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=10, check=False)
        return (result.stdout or result.stderr).splitlines()[0].strip()
    except (OSError, IndexError, subprocess.TimeoutExpired):
        return "unknown"


def write_log(output_root: Path, name: str, output: str) -> None:
    logs = output_root / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    (logs / name).write_text(output, encoding="utf-8", newline="\n")


def copy_tool_for_sabotage(tool: str, destination: Path) -> Path:
    source = ROOT / {"cucumber": "cucumber-jvm", "robot": "robot-framework", "behave": "behave"}[tool]
    target = destination / source.name
    shutil.copytree(source, target, ignore=shutil.ignore_patterns("target", "__pycache__", ".venv"))
    return target


def capture_failures(output_root: Path, python_exe: str, maven_cmd: str) -> list[dict]:
    failure_entries = []
    work_root = ROOT / "runs"
    work_root.mkdir(exist_ok=True)

    def record(tool: str, case: str, command: list[str], cwd: Path, artifact_name: str) -> None:
        result = run_command(command, cwd)
        log_name = f"{tool}-{case}.txt"
        write_log(output_root, log_name, result["output"])
        failure_entries.append(
            {
                "tool": tool,
                "case": case,
                "log": f"logs/{log_name}",
                "exitCode": result["exitCode"],
                "expectedFailure": result["exitCode"] != 0,
            }
        )

    def replace_once(path: Path, old: str, new: str) -> None:
        text = path.read_text(encoding="utf-8")
        if old not in text:
            raise RuntimeError(f"Sabotage pattern not found in {path}: {old!r}")
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

    with tempfile.TemporaryDirectory(prefix="failure-capture-", dir=work_root) as temp_name:
        work = Path(temp_name)

        for tool in TOOL_LABELS:
            command, cwd = command_for(tool, python_exe, maven_cmd, work / f"{tool}-api-down-artifacts")
            record(tool, "api-down", command, cwd, "api-down-artifacts")

        api_process = start_api(python_exe)
        try:
            for case in ["undefined-step", "invalid-credentials", "missing-token"]:
                cucumber_copy = copy_tool_for_sabotage("cucumber", work / f"cucumber-{case}")
                feature = cucumber_copy / "src/test/resources/features/login.feature"
                steps = cucumber_copy / "src/test/java/steps/LoginSteps.java"
                if case == "undefined-step":
                    feature.write_text(
                        feature.read_text(encoding="utf-8").rstrip()
                        + "\n    And the dashboard exposes the user's last login time\n",
                        encoding="utf-8",
                    )
                elif case == "invalid-credentials":
                    replace_once(
                        feature,
                        'When "qa@qapractices.com" logs in through the API with "ValidPass!2026"',
                        'When "qa@qapractices.com" logs in through the API with "WrongPass!2026"',
                    )
                elif case == "missing-token":
                    replace_once(steps, '            .header("Authorization", "Bearer " + token)\n', "")
                command, cwd = command_for(
                    "cucumber",
                    python_exe,
                    maven_cmd,
                    work / f"cucumber-{case}-artifacts",
                    cucumber_copy,
                )
                record("cucumber", case, command, cwd, f"{case}-artifacts")

            for case in ["missing-library", "invalid-credentials", "missing-token"]:
                robot_copy = copy_tool_for_sabotage("robot", work / f"robot-{case}")
                robot_file = robot_copy / "tests/login.robot"
                if case == "missing-library":
                    replace_once(robot_file, "Library    RequestsLibrary\n", "")
                elif case == "invalid-credentials":
                    replace_once(
                        robot_file,
                        "    ${auth}=    POST On Session\n",
                        "    ${wrong_data}=    Create Dictionary    email=${EMAIL}    password=WrongPass!2026\n    ${auth}=    POST On Session\n",
                    )
                    replace_once(
                        robot_file,
                        "    ...    json=${data}\n    ...    headers=${headers}\n    ...    expected_status=200",
                        "    ...    json=${wrong_data}\n    ...    headers=${headers}\n    ...    expected_status=200",
                    )
                elif case == "missing-token":
                    replace_once(robot_file, "    ...    headers=${auth_headers}\n", "")
                command, cwd = command_for(
                    "robot",
                    python_exe,
                    maven_cmd,
                    work / f"robot-{case}-artifacts",
                    robot_copy,
                )
                record("robot", case, command, cwd, f"{case}-artifacts")

            for case in ["undefined-step", "invalid-credentials", "missing-token"]:
                behave_copy = copy_tool_for_sabotage("behave", work / f"behave-{case}")
                feature = behave_copy / "features/login.feature"
                steps = behave_copy / "features/steps/login_steps.py"
                if case == "undefined-step":
                    feature.write_text(
                        feature.read_text(encoding="utf-8").rstrip()
                        + "\n    And the dashboard exposes the user's last login time\n",
                        encoding="utf-8",
                    )
                elif case == "invalid-credentials":
                    replace_once(
                        feature,
                        'When "qa@qapractices.com" logs in through the API with "ValidPass!2026"',
                        'When "qa@qapractices.com" logs in through the API with "WrongPass!2026"',
                    )
                elif case == "missing-token":
                    replace_once(
                        steps,
                        'f"{BASE}/api/v1/dashboard",\n        headers={"Authorization": f"Bearer {context.token}"}',
                        'f"{BASE}/api/v1/dashboard"',
                    )
                command, cwd = command_for(
                    "behave",
                    python_exe,
                    maven_cmd,
                    work / f"behave-{case}-artifacts",
                    behave_copy,
                )
                record("behave", case, command, cwd, f"{case}-artifacts")
        finally:
            stop_api(api_process)

    return failure_entries

def measure_success(output_root: Path, python_exe: str, maven_cmd: str, runs: int) -> dict:
    measurements = {}
    artifact_root = ROOT / "runs/artifacts"
    artifact_root.mkdir(parents=True, exist_ok=True)

    for tool in TOOL_LABELS:
        tool_runs = []
        first_output = ""
        for _ in range(runs):
            if tool == "cucumber":
                reset_generated_reports()
            command, cwd = command_for(tool, python_exe, maven_cmd, artifact_root)
            result = run_command(command, cwd)
            if not first_output:
                first_output = result["output"]
            tool_runs.append({"seconds": result["seconds"], "exitCode": result["exitCode"]})
        write_log(output_root, f"{tool}-success.txt", first_output)
        durations = [item["seconds"] for item in tool_runs]
        measurements[tool] = {
            "label": TOOL_LABELS[tool],
            "command": display_command(tool),
            "runs": tool_runs,
            "medianSeconds": round(statistics.median(durations), 3),
            "minSeconds": min(durations),
            "maxSeconds": max(durations),
            "allPassed": all(item["exitCode"] == 0 for item in tool_runs),
            "successLog": f"logs/{tool}-success.txt",
        }
    return measurements


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--output-root", type=Path, default=ROOT / "runs/local")
    parser.add_argument("--experiment-date", default="local-run")
    parser.add_argument("--include-failures", action="store_true")
    args = parser.parse_args()

    python_exe = sys.executable
    maven_cmd = os.environ.get("MAVEN_CMD") or shutil.which("mvn.cmd" if os.name == "nt" else "mvn") or shutil.which("mvn") or "mvn"
    output_root = args.output_root.resolve()
    output_root.mkdir(parents=True, exist_ok=True)

    api_process = start_api(python_exe)
    try:
        measurements = measure_success(output_root, python_exe, maven_cmd, args.runs)
    finally:
        stop_api(api_process)

    artifacts = copy_reports(output_root)
    failures = []
    if args.include_failures:
        failures = capture_failures(output_root, python_exe, maven_cmd)

    metrics = static_metrics()
    for tool, values in metrics.items():
        measurements[tool].update(values)

    report = {
        "methodology": {
            "experimentDate": args.experiment_date,
            "runsPerTool": args.runs,
            "scenario": "create-or-reuse qa@qapractices.com, log in through POST /api/v1/auth/login, then read GET /api/v1/dashboard with the returned bearer token",
            "scope": "one API login scenario against the Flask service in api/app.py; dependency caches were warm before timing; medians are indicative local measurements, not universal benchmarks",
            "lineCounts": "non-empty lines in the committed files, including comments but excluding blank lines",
            "environment": {
                "os": platform.platform(),
                "python": platform.python_version(),
                "java": probe_command(["java", "-version"]),
                "maven": probe_command([maven_cmd, "-version"]),
            },
        },
        "tools": measurements,
        "artifacts": artifacts,
        "failureCases": failures,
    }

    matrix_path = output_root / "run-matrix.json"
    matrix_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")

    failed_tools = [tool for tool, values in measurements.items() if not values["allPassed"]]
    unexpected_failures = [item for item in failures if not item["expectedFailure"]]
    if failed_tools or unexpected_failures:
        print(f"Success runs failed for: {failed_tools}; unexpected failure results: {unexpected_failures}")
        return 1
    print(f"Comparison evidence written to {matrix_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
