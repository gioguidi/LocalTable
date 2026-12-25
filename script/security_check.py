"""Read-only GitHub review for the maintainer. Never imported by the sidebar."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
REPO = "repos/gioguidi/LocalTable"
VERSION = r"[0-9]+(?:\.[0-9]+){1,3}"


def pins(root):
    """Extract versions from the sources used to build, without running them."""
    packages = set()
    for src in ("Pane/ocr_vendor/prepare.py", "Pane/setup_third_reader.py"):
        wheels = re.findall(r'([\w.]+)-(' + VERSION + r')-cp\d+-[^"/]+\.whl"', (root / src).read_text())
        packages.update(("pip", name.lower(), version) for name, version in wheels)
    for src in ("Excel/build/requirements.txt", "Excel/build/uv.txt"):
        for line in (root / src).read_text().splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            pin = re.match(r"([\w.-]+)==(" + VERSION + r")\s+--hash=sha256:", line)
            if not pin:
                raise ValueError(f"Review unrecognized pin in {src}")
            packages.add(("pip", pin[1].lower(), pin[2]))
    office = (root / "Pane/office/prepare.sh").read_text()
    versions = re.findall(r"^version=(" + VERSION + r")$", office, re.M)
    if len(versions) != 1:
        raise ValueError("Expected a single Office.js pin")
    packages.add(("npm", "@microsoft/office-js", versions[0]))
    for tool in re.findall(r"pip install pymupdf==(" + VERSION + r")", (root / "Tests/PublicFilings/README.md").read_text()):
        packages.add(("pip", "pymupdf", tool))
    expected = {"pillow", "tesserocr", "numpy", "onnxruntime", "uv", "pyopenvba", "pymupdf", "@microsoft/office-js"}
    if {name for _, name, _ in packages} != expected or len(packages) != len(expected):
        raise ValueError("Dependency inventory changed. Review the build and test pins.")
    actions = {}
    for path in (root / ".github/workflows").glob("*.y*ml"):
        for line in path.read_text().splitlines():
            if not re.search(r"\buses:", line):
                continue
            pin = re.fullmatch(r"\s*(?:- )?uses: ([\w.-]+/[\w.-]+)@([a-f0-9]{40}) # v(" + VERSION + r")", line)
            if not pin:
                raise ValueError(f"Review unrecognized action in {path.name}")
            key = ("actions", pin[1], pin[3])
            if actions.setdefault(key, pin[2]) != pin[2]:
                raise ValueError("Conflicting action pins")
    if not actions:
        raise ValueError("Missing workflow pins")
    return sorted(packages.union(actions)), actions


def get(path, **params):
    args = ["gh", "api", "--hostname", "github.com", "--method", "GET", "--paginate", "--slurp", path]
    for key, value in params.items():
        args += ["--raw-field", f"{key}={value}"]
    # Never log the response body. Secret scanning responses can include credentials.
    response = subprocess.run(args, capture_output=True, timeout=30)
    if response.returncode:
        if (path == REPO + "/code-quality/setup" and b"HTTP 404" in response.stderr
                and b"Code quality is not available for this repository" in response.stdout):
            return None
        raise ValueError(f"Could not read {path}. Check GitHub CLI access and connectivity.")
    pages = json.loads(response.stdout)
    if not isinstance(pages, list) or not pages:
        raise ValueError(f"Missing response for {path}")
    if len(pages) == 1 and isinstance(pages[0], dict):
        return pages[0]
    if any(not isinstance(page, list) for page in pages):
        raise ValueError(f"Unexpected response for {path}")
    return [item for page in pages for item in page]


def items(path, **params):
    data = get(path, **params)
    if not isinstance(data, list):
        raise ValueError(f"Expected a list from {path}")
    return data


REVIEWED_PIL_SUBSET = {
    "prepare.py": "b16993dce832d7f1ae24276704df8d159b2c910f22e82fc4ac1afa3d912cead4",
    "check.py": "de2a4e38e50ea5578c53b91fc15ba6e35348d117d1e0d5c9a474f4bb1e0461f7",
}


def excluded_pillow_module(root, pin, advisory):
    """The pinned wheel is a source archive. Only its explicit subset ships."""
    if pin != ("pip", "pillow", "13.0.0") or advisory.get("severity") != "medium":
        return False
    if advisory.get("ghsa_id") == "GHSA-fmhg-jj2c-g77v":
        # The duplicate must remain withdrawn upstream.
        if not advisory.get("withdrawn_at"):
            return False
    elif (advisory.get("ghsa_id") != "GHSA-rr9w-vmjp-9cg9"
          or advisory.get("cve_id") != "CVE-2026-137940"):
        return False
    # Fail closed if the reviewed extraction or its distribution check changes.
    vendor = root / "Pane/ocr_vendor"
    return all(hashlib.sha256((vendor / name).read_bytes()).hexdigest() == digest
               for name, digest in REVIEWED_PIL_SUBSET.items())


def audit(root, reviewed):
    blocked = False
    for alert in items(REPO + "/code-scanning/alerts", state="open"):
        key = f"{alert['number']}@{alert['most_recent_instance']['commit_sha']}"
        print(f"Open code alert {key} ({alert['rule']['id']})", "reviewed for this run" if key in reviewed else "needs review")
        blocked |= key not in reviewed
    for alert in items(REPO + "/secret-scanning/alerts", state="open"):
        print(f"Open secret alert #{alert['number']}. Review privately on GitHub.")
        blocked = True
    quality = get(REPO + "/code-quality/setup")
    if quality is None:
        print("GitHub Code Quality unavailable for this repository. No quality verdict.")
    else:
        for finding in items(REPO + "/code-quality/findings", state="open"):
            print(f"Open code quality finding #{finding['number']}")
            blocked = True
    packages, actions = pins(root)
    for ecosystem, name, version in packages:
        target = f"{name}@{version}"
        if ecosystem == "actions":
            tag = get(f"repos/{name}/commits/v{version}")
            if tag["sha"] != actions[ecosystem, name, version]:
                raise ValueError(f"Action does not match its version tag for {target}")
        affected = items("advisories", type="reviewed", ecosystem=ecosystem, affects=target)
        print(ecosystem, target, len(affected), "reviewed advisories")
        for advisory in affected:
            if excluded_pillow_module(root, (ecosystem, name, version), advisory):
                print(advisory["ghsa_id"], advisory["severity"], "ImageMath excluded from the runtime")
                continue
            print(advisory["ghsa_id"], advisory["severity"])
            blocked = True
    return blocked


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reviewed-code", action="append", default=[], metavar="NUMBER@COMMIT",
                        help="Acknowledge one reviewed code alert at its exact scanned commit for this invocation")
    try:
        if audit(ROOT, parser.parse_args().reviewed_code):
            sys.exit("Review the reported findings before signing.")
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        sys.exit(f"Security check incomplete. {error}")
