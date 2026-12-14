
import os
import asyncio
import tempfile
import subprocess

from pathlib import Path

import httpx
from dotenv import load_dotenv


load_dotenv()


# ==========================================
# SonarQube Cloud Configuration
# ==========================================

SONARQUBE_URL = os.getenv(
    "SONARQUBE_URL",
    "https://sonarcloud.io"
).rstrip("/")

SONARQUBE_TOKEN = os.getenv("SONARQUBE_TOKEN")

SONARQUBE_ORGANIZATION = os.getenv(
    "SONARQUBE_ORGANIZATION"
)

SONARQUBE_PROJECT_KEY = os.getenv(
    "SONARQUBE_PROJECT_KEY"
)


# ==========================================
# SonarScanner Configuration
# ==========================================

SONAR_SCANNER_PATH = (
    Path.home()
    / "Desktop"
    / "sonar-scanner-8.4.0.16527-windows-x64"
    / "bin"
    / "sonar-scanner.bat"
)


LANGUAGE_EXTENSIONS = {
    "python": ".py",
    "javascript": ".js",
    "typescript": ".ts",
    "java": ".java",
    "c": ".c",
    "cpp": ".cpp",
    "csharp": ".cs",
    "go": ".go",
    "php": ".php",
    "ruby": ".rb",
    "rust": ".rs",
}


SEVERITY_MAPPING = {
    "BLOCKER": "critical",
    "CRITICAL": "critical",
    "MAJOR": "high",
    "MINOR": "medium",
    "INFO": "info",
}


# Serialize scans because all submissions use
# the same SonarQube Cloud project.
_scan_lock = asyncio.Lock()


# ==========================================
# Configuration Validation
# ==========================================

def validate_configuration() -> None:

    if not SONARQUBE_TOKEN:
        raise RuntimeError(
            "SONARQUBE_TOKEN is missing from the .env file."
        )

    if not SONARQUBE_ORGANIZATION:
        raise RuntimeError(
            "SONARQUBE_ORGANIZATION is missing from the .env file."
        )

    if not SONARQUBE_PROJECT_KEY:
        raise RuntimeError(
            "SONARQUBE_PROJECT_KEY is missing from the .env file."
        )


# ==========================================
# Authentication
# ==========================================

async def check_sonarqube_connection() -> dict:
    """
    Verify the connection and authentication
    with SonarQube Cloud.
    """

    validate_configuration()

    headers = {
        "Authorization": f"Bearer {SONARQUBE_TOKEN}"
    }

    async with httpx.AsyncClient(
        timeout=15.0,
        headers=headers
    ) as client:

        response = await client.get(
            f"{SONARQUBE_URL}/api/authentication/validate"
        )

        response.raise_for_status()

        authentication = response.json()

    if not authentication.get("valid"):
        raise RuntimeError(
            "SonarQube authentication failed."
        )

    return {
        "connected": True,
        "authenticated": True,
        "organization": SONARQUBE_ORGANIZATION,
        "project_key": SONARQUBE_PROJECT_KEY,
        "message": "Successfully connected to SonarQube Cloud."
    }


# ==========================================
# Main SonarQube Scan
# ==========================================

async def run_sonarqube_scan(
    code: str,
    language: str
) -> dict:
    """
    Run SonarScanner, wait for analysis completion,
    and retrieve the detected issues.
    """

    validate_configuration()

    if language not in LANGUAGE_EXTENSIONS:
        raise ValueError(
            f"Unsupported language: {language}"
        )

    if not SONAR_SCANNER_PATH.is_file():
        raise FileNotFoundError(
            f"SonarScanner not found: {SONAR_SCANNER_PATH}"
        )

    async with _scan_lock:

        # Step 1: Execute scanner
        scan_result = await asyncio.to_thread(
            _execute_sonarqube_scan,
            code,
            language
        )

        task_id = scan_result["task_id"]

        # Step 2: Wait for SonarQube Cloud processing
        async with httpx.AsyncClient(
            timeout=20.0,
            headers={
                "Authorization": f"Bearer {SONARQUBE_TOKEN}"
            }
        ) as client:

            await _wait_for_analysis(
                client,
                task_id
            )

            # Step 3: Retrieve issues
            findings = await _retrieve_issues(client)

        return {
            "success": True,
            "project_key": SONARQUBE_PROJECT_KEY,
            "task_id": task_id,
            "dashboard_url": scan_result["dashboard_url"],
            "analysis_status": "SUCCESS",
            "findings": findings,
            "findings_count": len(findings),
            "message": "SonarQube analysis completed successfully."
        }


# ==========================================
# Scanner Execution
# ==========================================

def _execute_sonarqube_scan(
    code: str,
    language: str
) -> dict:
    """
    Execute SonarScanner in a temporary project directory.
    """

    extension = LANGUAGE_EXTENSIONS[language]

    with tempfile.TemporaryDirectory(
        prefix="codereview_sonar_"
    ) as temporary_directory:

        project_directory = Path(temporary_directory)

        # Create temporary source file
        source_file = (
            project_directory / f"submitted_code{extension}"
        )

        source_file.write_text(
            code,
            encoding="utf-8"
        )

        # Create SonarQube configuration
        properties_file = (
            project_directory / "sonar-project.properties"
        )

        properties_file.write_text(
            "\n".join([
                f"sonar.projectKey={SONARQUBE_PROJECT_KEY}",
                f"sonar.organization={SONARQUBE_ORGANIZATION}",
                "sonar.projectName=CodeReview AI",
                "sonar.sourceEncoding=UTF-8",
                "sonar.python.version=3.13",
                "sonar.scm.disabled=true",
                ""
            ]),
            encoding="utf-8"
        )

        # Configure scanner environment
        environment = os.environ.copy()

        environment["SONAR_TOKEN"] = SONARQUBE_TOKEN
        environment.pop("SONAR_HOST_URL", None)

        # Create Windows command wrapper
        wrapper_file = project_directory / "run_scanner.cmd"

        wrapper_content = (
            "@echo off\n"
            f'call "{SONAR_SCANNER_PATH}" '
            f'-Dsonar.projectBaseDir="{project_directory}" '
            f'-Dsonar.host.url="{SONARQUBE_URL}"\n'
            "exit /b %ERRORLEVEL%\n"
        )

        wrapper_file.write_text(
            wrapper_content,
            encoding="utf-8"
        )

        # Execute scanner
        try:
            result = subprocess.run(
                [
                    "cmd.exe",
                    "/d",
                    "/c",
                    str(wrapper_file)
                ],
                cwd=project_directory,
                env=environment,
                capture_output=True,
                text=True,
                timeout=180,
                check=False
            )

        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(
                "SonarQube analysis exceeded the 180-second timeout."
            ) from exc

        if result.returncode != 0:

            error_output = (
                result.stderr[-3000:]
                if result.stderr
                else result.stdout[-3000:]
            )

            raise RuntimeError(
                "SonarScanner execution failed."
                f"\n{error_output}"
            )

        # Read scanner report
        report_file = (
            project_directory
            / ".scannerwork"
            / "report-task.txt"
        )

        if not report_file.exists():
            raise RuntimeError(
                "SonarScanner completed without generating report-task.txt."
            )

        report_properties = {}

        for line in report_file.read_text(
            encoding="utf-8"
        ).splitlines():

            if "=" in line:
                key, value = line.split("=", 1)
                report_properties[key] = value

        task_id = report_properties.get("ceTaskId")

        if not task_id:
            raise RuntimeError(
                "SonarQube did not return a Compute Engine task ID."
            )

        return {
            "success": True,
            "task_id": task_id,
            "dashboard_url": report_properties.get("dashboardUrl")
        }


# ==========================================
# Wait for SonarQube Analysis
# ==========================================

async def _wait_for_analysis(
    client: httpx.AsyncClient,
    task_id: str
) -> dict:
    """
    Poll SonarQube Cloud until the analysis finishes.
    """

    endpoint = f"{SONARQUBE_URL}/api/ce/task"

    max_attempts = 60
    polling_interval = 2

    for attempt in range(max_attempts):

        response = await client.get(
            endpoint,
            params={"id": task_id}
        )

        response.raise_for_status()

        task = response.json().get("task", {})

        status = task.get("status")

        if status == "SUCCESS":
            return task

        if status in ("FAILED", "CANCELED"):
            error_message = task.get(
                "errorMessage",
                "No additional error information."
            )

            raise RuntimeError(
                f"SonarQube analysis {status}: {error_message}"
            )

        await asyncio.sleep(polling_interval)

    raise TimeoutError(
        "SonarQube analysis did not finish within 120 seconds."
    )


# ==========================================
# Retrieve SonarQube Issues
# ==========================================

async def _retrieve_issues(
    client: httpx.AsyncClient
) -> list[dict]:
    """
    Retrieve unresolved issues from the latest project analysis.
    """

    endpoint = f"{SONARQUBE_URL}/api/issues/search"

    findings = []

    page = 1
    page_size = 500

    while True:

        response = await client.get(
            endpoint,
            params={
                "componentKeys": SONARQUBE_PROJECT_KEY,
                "resolved": "false",
                "p": page,
                "ps": page_size
            }
        )

        response.raise_for_status()

        result = response.json()

        issues = result.get("issues", [])

        for issue in issues:

            severity = SEVERITY_MAPPING.get(
                issue.get("severity", "INFO"),
                "info"
            )

            message = issue.get(
                "message",
                "SonarQube detected a code issue."
            )

            rule = issue.get(
                "rule",
                "Unknown rule"
            )

            findings.append({
                "severity": severity,
                "title": message,
                "description": (
                    f"Detected by SonarQube rule: {rule}. "
                    f"{message}"
                ),
                "line": issue.get("line"),
                "suggestion": (
                    "Review the reported rule and update the "
                    "source code to address this issue."
                ),
                "source": "sonarqube",
                "confidence": 1.0,
                "rule_id": rule
            })

        paging = result.get("paging", {})

        total = paging.get("total", len(issues))

        if page * page_size >= total or not issues:
            break

        page += 1

    return findings
