#!/usr/bin/env python3
"""Build and check a package or recheck an unchanged source tarball."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from _common import r_environment, r_executable, run_logged


def parse_status(log_text):
    """Only a final check status proves completion; absent status is not success."""
    matches = re.findall(r"^Status:\s*([^\r\n]*)", log_text, flags=re.MULTILINE)
    if not matches:
        return None
    status = matches[-1].strip()
    if status == "OK":
        return {"ERROR": 0, "WARNING": 0, "NOTE": 0}
    counts = {key: 0 for key in ("ERROR", "WARNING", "NOTE")}
    pairs = re.findall(r"(\d+)\s+(ERROR|WARNING|NOTE)s?\b", status)
    if not pairs:
        return None
    for amount, severity in pairs:
        counts[severity] = int(amount)
    return counts


def parse_note_sections(log_text):
    """R may insert elapsed time before a finding, e.g. '... [16s] NOTE'."""
    return re.findall(r"^\* checking (.*?) \.\.\. (?:\[[^\]\r\n]+\]\s+)?NOTE\s*$",
                      log_text, flags=re.MULTILINE)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("package", nargs="?", type=Path, help="Source package directory to build")
    source.add_argument("--tarball", type=Path, help="Recheck an existing trusted source archive without rebuilding")
    parser.add_argument("--sha256", help="Require this SHA-256 before running R on --tarball")
    parser.add_argument("--output", required=True, type=Path, help="Artifact parent outside package")
    parser.add_argument("--r", help="R executable, discovered from PATH/Rscript by default")
    parser.add_argument("--rscript", default="Rscript", help="Fallback discovery executable")
    parser.add_argument("--locale", help="Explicit LC_ALL for child processes; use an available locale")
    parser.add_argument("--development", action="store_true", help="Skip PDF manual; NEVER final acceptance")
    args = parser.parse_args(argv)
    package = args.package.expanduser().resolve() if args.package else None
    archive = args.tarball.expanduser().resolve() if args.tarball else None
    if archive and (not archive.is_file() or not archive.name.endswith(".tar.gz")):
        parser.error("--tarball requires an existing source .tar.gz file.")
    if args.sha256 is not None and (not archive or not re.fullmatch(r"[a-fA-F0-9]{64}", args.sha256)):
        parser.error("--sha256 requires --tarball and a 64-digit hexadecimal hash.")
    output = args.output.expanduser().resolve()
    if package and not (package / "DESCRIPTION").is_file():
        parser.error(f"Not a package root: {package}")
    if package and (output == package or package in output.parents):
        parser.error("Artifact output must be outside the package source directory.")
    try:
        binary = r_executable(args.r, args.rscript)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))
    output.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=output))
    env = r_environment(args.locale)
    summary = {
        "package_source": str(package) if package else None,
        "original_tarball": str(archive) if archive else None,
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "artifact_directory": str(run), "mode": "development" if args.development else "full-as-cran",
        "final_acceptance": False, "outcome": "incomplete", "commands": [],
        "locale_environment": {key: env.get(key) for key in ("LANG", "LC_ALL", "LANGUAGE")},
        "check_environment": {key: value for key, value in env.items() if key.startswith("_R_CHECK_")},
    }
    try:
        if archive:
            copy = run / archive.name
            shutil.copyfile(archive, copy)
            actual = hashlib.sha256(copy.read_bytes()).hexdigest()
            summary.update(tarball=str(copy), sha256=actual, expected_sha256=args.sha256)
            if args.sha256 and actual != args.sha256.lower():
                summary["outcome"] = "tarball-hash-mismatch"
                return 2
        version = subprocess.run([binary, "--version"], capture_output=True, text=True,
                                 encoding="utf-8", errors="replace",
                                 check=True, env=env)
        version_lines = (version.stdout + version.stderr).splitlines()
        if not version_lines:
            raise ValueError("R --version produced no version information.")
        summary["r_version"] = next((line for line in version_lines if line.startswith("R version")
                                     or line.startswith("R Under development")), version_lines[0])
        summary["platform"] = sys.platform
        if package:
            build = [binary, "CMD", "build"]
            if args.development:
                build.append("--no-manual")
            build.append(str(package))
            summary["commands"].append(build)
            summary["build_exit_code"] = run_logged(build, run / "build.log", run, env)
            if summary["build_exit_code"] != 0:
                summary["outcome"] = "build-failed"
                return 1
        tarballs = list(run.glob("*.tar.gz"))
        if len(tarballs) != 1:
            summary["outcome"] = "missing-or-ambiguous-tarball"
            return 2
        tarball = tarballs[0]
        summary["tarball"] = str(tarball)
        summary["sha256"] = hashlib.sha256(tarball.read_bytes()).hexdigest()
        command = [binary, "CMD", "check", "--as-cran"]
        if args.development:
            command.append("--no-manual")
        command.append(str(tarball))
        summary["commands"].append(command)
        summary["check_exit_code"] = run_logged(command, run / "check.log", run, env)
        if hashlib.sha256(tarball.read_bytes()).hexdigest() != summary["sha256"]:
            summary["outcome"] = "tarball-changed-during-check"
            return 2
        logs = list(run.glob("*.Rcheck/00check.log"))
        if len(logs) != 1:
            summary["outcome"] = "missing-or-ambiguous-check-log"
            return 2
        summary["check_log"] = str(logs[0])
        log_text = logs[0].read_text(encoding="utf-8", errors="replace")
        counts = parse_status(log_text)
        summary["counts"] = counts
        summary["note_sections"] = parse_note_sections(log_text)
        if counts is None:
            summary["outcome"] = "incomplete-check"
            return 2
        if summary["check_exit_code"] != 0 or any(counts.values()):
            summary["outcome"] = "findings-require-review"
            return 1
        if not args.development and summary["check_environment"]:
            summary["outcome"] = "custom-check-environment-requires-review"
            return 1
        summary["outcome"] = "development-pass" if args.development else "technical-pass"
        summary["final_acceptance"] = not args.development
        return 0
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        summary["outcome"] = "execution-failed"
        summary["error"] = str(exc)
        return 2
    finally:
        summary["finished_utc"] = datetime.now(timezone.utc).isoformat()
        (run / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    sys.exit(main())
