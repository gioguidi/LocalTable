"""Recoverable per-user registration. No workbook or clipboard access."""
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import secrets
import shutil
import ssl
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import configure

LABEL = configure.IDENTIFIER
MARKER = ".localtable-install"
FINGERPRINT = ".localhost.sha256"
IDENTITY = {"localhost.pem", "localhost.key", "token", FINGERPRINT}
FALLBACK = "LocalTable.fallback.xlam"
RENEW_BEFORE = 30 * 24 * 60 * 60
INSTALL = "Quit Excel and run localtable install or Install Sidebar.command."
REPAIR = "Quit Excel and run localtable repair or Install Sidebar.command --repair."


class Problem(Exception):
    pass


def check_mac(home):
    """Check local prerequisites before opening a transaction or creating files."""
    if os.geteuid() == 0:
        raise Problem("Run setup in your own Mac account without sudo.")
    if sys.platform != "darwin" or platform.machine() != "arm64":
        raise Problem("Use an Apple silicon Mac and open Terminal without Rosetta.")
    major = platform.mac_ver()[0].split(".")[0]
    if not major.isdigit() or int(major) < 26:
        raise Problem("LocalTable requires macOS 26 or later. Check Apple menu → About This Mac.")
    if (sys.implementation.cache_tag != "cpython-313" or
            sys.version_info[:2] != (3, 13)):
        raise Problem("Install the standard arm64 Python 3.13 with brew install python@3.13.")
    # Excel can live outside these folders. Never launch it or block setup
    # based on an application path.
    if not any((folder / "Microsoft Excel.app").is_dir()
               for folder in (Path("/Applications"), home / "Applications")):
        print("Excel was not found in Applications. Check that desktop Excel for Mac is installed.",
              flush=True)


def reject_link(path):
    if path.is_symlink():
        raise Problem(f"Unexpected symbolic link at {path}. No link will be followed.")


def regular(path):
    reject_link(path)
    if not path.exists():
        return False
    if not path.is_file():
        raise Problem(f"Expected a regular file at {path}.")
    return True


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if regular(path) else None


def check_tree(root):
    reject_link(root)
    if not root.is_dir():
        raise Problem(f"Expected a directory at {root}.")
    for entry in root.rglob("*"):
        reject_link(entry)
        if not entry.is_dir() and not entry.is_file():
            raise Problem(f"Unexpected file type at {entry}.")


def write_atomic(path, data):
    reject_link(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".localtable-", delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def publish_missing(path, data):
    """Publish a complete file only if no entry appeared since inspection."""
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".localtable-") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
        try:
            os.link(stream.name, path, follow_symlinks=False)
        except FileExistsError:
            raise Problem("Registration changed during repair. Nothing was overwritten. "
                          "Run localtable doctor again.") from None


def installed_version(root):
    # A display hint only. Never print arbitrary text from the private manifest.
    manifest = root / "LocalTable.xml"
    if regular(manifest) and manifest.stat().st_size <= 1_000_000:
        match = re.search(rb"<Version>([0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6})\.0</Version>",
                          manifest.read_bytes())
        if match:
            return match[1].decode("ascii")
    return None


def certificate_hash(cert):
    if regular(cert):
        try:
            raw = ssl.PEM_cert_to_DER_cert(cert.read_text("ascii"))
            if raw:
                return hashlib.sha256(raw).hexdigest().upper()
        except ValueError:
            pass
    return None


def saved_hash(root):
    path = root / FINGERPRINT
    if regular(path):
        value = path.read_bytes().strip().upper()
        if re.fullmatch(rb"[0-9A-F]{64}", value):
            return value.decode("ascii")
    return None


class Mac:
    """System operations are isolated so tests never launch or trust anything."""
    def __init__(self, home):
        self.domain = f"gui/{os.getuid()}"
        self.service = self.domain + "/" + LABEL
        self.agent = home / "Library/LaunchAgents" / (LABEL + ".plist")
        self.keychain = home / "Library/Keychains/login.keychain-db"

    def loaded(self):
        result = subprocess.run(["/bin/launchctl", "print", self.service],
                                capture_output=True, text=True, timeout=5)
        if result.returncode:
            return False
        source = re.search(r"^\s*path = (.+)$", result.stdout, re.MULTILINE)
        if not source or Path(source.group(1).strip()).resolve() != self.agent.resolve():
            raise Problem("Another service is using the LocalTable login item name.")
        return True

    def busy(self):
        return subprocess.run(["/usr/sbin/lsof", "-nP", "-iTCP:43827", "-sTCP:LISTEN"],
                              capture_output=True, timeout=5).returncode == 0

    def stop(self):
        subprocess.run(["/bin/launchctl", "bootout", self.service], check=True)

    def start(self, agent):
        subprocess.run(["/bin/launchctl", "bootstrap", self.domain, agent], check=True)

    def validate_stage(self, stage):
        from integrity import verify_runtime
        try:
            receipt = verify_runtime(stage)
        except (OSError, ValueError) as error:
            raise Problem("Runtime differs from the packaged build or could not be verified. "
                          "Run brew reinstall gioguidi/tap/localtable or rebuild from verified source.") from error
        print(f"Verified LocalTable {receipt['version'].removesuffix('.0')} package.", flush=True)

    def validate(self, root):
        from integrity import verify_installed
        verify_installed(root, HERE.parent / "dist/pane/stage")
        subprocess.run(configure.python_command(root) + [root / "second_reader.py", "--self-test"],
                       check=True, timeout=30)

    def inspect(self, root, stage):
        from integrity import verify_installed
        try:
            verify_installed(root, stage)
        except (ValueError, OSError) as error:
            raise Problem("The installed files differ from this package. Check any local changes "
                          "and back them up before updating. " + INSTALL) from error
        for path in (root, root / "token", root / "localhost.key"):
            if path != root and not regular(path):
                raise Problem("The private LocalTable identity is incomplete. " + INSTALL)
            info = path.stat()
            if info.st_uid != os.getuid() or info.st_mode & 0o077:
                raise Problem("The LocalTable folder, token, and key must be private to your account. "
                              "Check access permissions before continuing.")
        if self.needs_certificate(root) or saved_hash(root) != certificate_hash(root / "localhost.pem"):
            raise Problem("The localhost certificate needs renewal or has a damaged key. " + INSTALL)
        if not self.certificate_trusted(root / "localhost.pem"):
            raise Problem("Localhost trust needs attention. Unlock your login keychain. " + INSTALL)

    def migrate_reader(self, previous, root, offline):
        from setup_third_reader import asset_folder, prepare_upgrade
        from third_integrity import LEGACY_VERSION, state
        try:
            # Registration never fetches optional assets. A current installation
            # copies the verified reader. Legacy migrations require local inputs.
            assets = asset_folder(offline)
            if assets is None and state(previous / "third-vendor")[0] == LEGACY_VERSION:
                raise Problem("Run localtable third-reader --sources, obtain the listed files, and "
                              "rerun setup with --offline DIR. No downloads were started.")
            prepare_upgrade(previous, root, offline=assets or previous / "third-vendor")
        except SystemExit as error:
            raise Problem(f"Optional reader migration failed. {error}") from error
        except (OSError, subprocess.SubprocessError) as error:
            raise Problem("Could not prepare the optional reader. Check local assets or use --offline DIR.") from error

    def create(self, root):
        subprocess.run([HERE / "new_certificate.sh", root], check=True)

    def needs_certificate(self, root):
        cert = root / "localhost.pem"
        key = root / "localhost.key"
        if not regular(cert) or not regular(key):
            return True
        fingerprint = certificate_hash(cert)
        if not fingerprint or saved_hash(root) not in (None, fingerprint):
            return True
        try:
            ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER).load_cert_chain(
                cert, key, password="")
        except (OSError, ValueError):
            return True
        return bool(subprocess.run(["/usr/bin/openssl", "x509", "-in", cert,
                                    "-noout", "-checkend", str(RENEW_BEFORE)],
                                   capture_output=True, timeout=5).returncode)

    def validate_identity(self, root):
        if self.needs_certificate(root):
            raise Problem("The new LocalTable certificate or key is invalid. Rerun installation.")
        return certificate_hash(root / "localhost.pem")

    def certificate_trusted(self, cert):
        check = ["/usr/bin/security", "verify-cert", "-L", "-p", "ssl", "-n", "localhost", "-c", cert]
        return subprocess.run(check, capture_output=True, timeout=10).returncode == 0

    def trust(self, cert):
        if self.certificate_trusted(cert):
            return
        print("Approve LocalTable on localhost in your login keychain if prompted.", flush=True)
        try:
            subprocess.run(["/usr/bin/security", "add-trusted-cert", "-r", "trustRoot", "-p",
                            "ssl", "-s", "localhost", "-k", self.keychain, cert], check=True)
        except subprocess.CalledProcessError as error:
            raise Problem("macOS did not approve the local certificate. Unlock your login keychain, "
                          "rerun setup, and approve only LocalTable on localhost.") from error
        for _ in range(20):
            if self.certificate_trusted(cert):
                return
            time.sleep(.5)
        raise Problem("LocalTable could not verify localhost trust in the login keychain.")

    def untrust(self, cert):
        # Match the exact certificate. Other accounts or installations can use the same CN.
        fingerprint = saved_hash(cert.parent) or certificate_hash(cert)
        if not fingerprint:
            print("Could not identify the old LocalTable certificate. No keychain entry was deleted. "
                  "Check for a leftover ‘LocalTable on localhost’ certificate in Keychain Access.",
                  file=sys.stderr)
            return
        result = subprocess.run(["/usr/bin/security", "find-certificate", "-a", "-Z", "-c",
                                 "LocalTable on localhost", self.keychain], capture_output=True)
        if result.returncode == 44:  # errSecItemNotFound
            return
        if result.returncode:
            raise Problem("Could not inspect the login keychain. Unlock it and try again.")
        hashes = re.findall(rb"(?im)^\s*(?:SHA-256 hash:\s*)?([0-9a-f]{64})\s*$", result.stdout)
        if fingerprint.encode() in (value.upper() for value in hashes):
            subprocess.run(["/usr/bin/security", "delete-certificate", "-t", "-Z",
                            fingerprint, self.keychain], check=True)

    def ready(self, root):
        # Keep the rollback copy until the new login helper actually answers.
        try:
            subprocess.run(configure.python_command(root) + [HERE / "check_install.py", root, "--ready"],
                           check=True, timeout=20)
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
            raise Problem("The new LocalTable helper did not pass its startup check. Rerun installation.") from None

    def verify(self, root):
        subprocess.run(configure.python_command(root) + [HERE / "check_install.py", root, "--sample"],
                       check=True, timeout=230)


class Registration:
    def __init__(self, home, source, mac, *, offline=None):
        self.home = home
        self.source = source
        self.mac = mac
        self.offline = offline
        self.stage = source / "dist/pane/stage"
        support = home / "Library/Application Support"
        self.root = support / "LocalTable"
        self.agent = home / "Library/LaunchAgents" / (LABEL + ".plist")
        self.wef = home / "Library/Containers/com.microsoft.Excel/Data/Documents/wef/LocalTable.xml"
        self.descriptors = (self.agent, self.wef)
        # The same filesystem enables atomic directory renames. The lock follows
        # the directory inode and is released by macOS even after a hard stop.
        self.work = support / ".LocalTable-setup"
        self.new = self.work / "next"
        self.old = self.work / "previous"
        self.journal = self.work / "pending.json"
        self.recycle = self.work / "discard"

    def check_paths(self):
        for path in (self.root, self.work, *self.descriptors):
            for part in reversed((path, *path.parents)):
                if part != self.home and self.home in part.parents:
                    reject_link(part)

    @contextmanager
    def locked(self, *, recover=True):
        self.check_paths()
        self.work.mkdir(mode=0o700, parents=True, exist_ok=True)
        owner = False
        fd = os.open(self.work, os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise Problem("Another LocalTable setup is running. Wait for it to finish.")
            if not os.path.samestat(os.fstat(fd), self.work.stat()):
                raise Problem("LocalTable setup just finished in another process. Try again.")
            info = os.fstat(fd)
            if info.st_uid != os.getuid() or info.st_mode & 0o077:
                raise Problem("The LocalTable setup directory is not private.")
            owner = True
            if regular(self.journal):
                if not recover:
                    raise Problem("LocalTable setup was interrupted. Rerun the installer to finish recovery.")
                print("Recovering interrupted LocalTable setup…", flush=True)
                self.recover()
            if recover:
                self.cleanup()
            yield
        finally:
            if owner and not self.journal.exists():
                try:
                    self.work.rmdir()
                except OSError:
                    pass
            os.close(fd)

    def cleanup(self):
        # Never clean up an unrecognized path or a backup still needed for recovery.
        if self.journal.exists():
            return
        # Move committed debris aside first. A hard stop during recursive
        # deletion must not leave an unmarked "previous" directory.
        reject_link(self.recycle)
        reject_link(self.work / ".deleting")

        def discard():
            # Homebrew and old staged runtimes can contain read-only folders.
            for folder, _, _ in os.walk(self.recycle):
                Path(folder).chmod(0o700)
            shutil.rmtree(self.recycle)

        if self.recycle.exists():
            if not regular(self.work / ".deleting"):
                raise Problem("Unrecognized files in the setup directory.")
            discard()
        for folder in (self.new, self.old):
            reject_link(folder)
            if folder.exists():
                if not regular(folder / MARKER):
                    if folder == self.new and not any(folder.iterdir()):
                        folder.rmdir()
                        continue
                    raise Problem(f"Unrecognized setup directory at {folder}.")
                (self.work / ".deleting").touch(mode=0o600)
                folder.rename(self.recycle)
                discard()
        (self.work / ".deleting").unlink(missing_ok=True)

    def previous(self):
        exists = self.root.exists()
        if exists:
            check_tree(self.root)
            if not regular(self.root / MARKER):
                raise Problem("The existing support directory does not belong to LocalTable.")
        for dest in self.descriptors:
            if regular(dest) and digest(dest) != digest(self.root / dest.name):
                raise Problem(f"Unrecognized registration at {dest}. No files were replaced.")
        return exists

    def preflight(self, *, diagnostic=False):
        """Also usable without a setup lock. No writes, service changes or recovery."""
        self.check_paths()
        if regular(self.journal):
            raise Problem("A LocalTable setup is pending. Let it finish or rerun the installer to recover.")
        if not self.stage.is_dir():
            raise Problem("Missing staged runtime. Run ./Pane/stage.sh from verified source "
                          "or brew reinstall gioguidi/tap/localtable.")
        check_tree(self.stage)
        if (not (self.stage / "bin/LocalTableOCR").is_file()
                or not os.access(self.stage / "bin/LocalTableOCR", os.X_OK)
                or not (self.stage / "server.py").is_file()
                or not (self.stage / "public/office/index.js").is_file()):
            raise Problem("Missing runtime files. Run ./Pane/stage.sh or reinstall the Homebrew formula.")
        private = IDENTITY | {MARKER, FALLBACK, "third-vendor", self.agent.name, self.wef.name}
        if any((self.stage / name).exists() for name in private):
            raise Problem("The build contains a private identity or an unexpected optional reader.")
        self.mac.validate_stage(self.stage)
        exists = self.previous()
        if exists:
            version = installed_version(self.root)
            print(f"Existing sidebar {version}." if version else "Found an existing sidebar.", flush=True)
        else:
            print("New setup for your Mac account. Your workbooks and clipboard stay untouched.", flush=True)
        loaded = self.mac.loaded()
        if loaded and not (exists and (regular(self.agent) or diagnostic)):
            raise Problem("An unrecognized LocalTable login helper is already loaded.")
        if not loaded and self.mac.busy():
            raise Problem("Another process is using port 43827. Close the conflicting app and rerun setup.")
        vendor = self.root / "third-vendor"
        if exists and vendor.exists():
            from third_integrity import LEGACY_VERSION, state, verify_payload
            try:
                version, enabled = state(vendor)
                if version == LEGACY_VERSION:
                    if diagnostic:
                        raise Problem("The optional reader needs an upgrade. Run localtable third-reader "
                                      "--sources and follow the offline upgrade instructions.")
                    print("The optional reader needs an upgrade. Supply local files with --offline DIR.",
                          flush=True)
                else:
                    verify_payload(vendor)
                    status = "enabled" if enabled else "disabled"
                    print(f"Verified the optional reader ({status}). No reader download needed.", flush=True)
            except (OSError, ValueError) as error:
                raise Problem("Could not verify the optional reader. Restore the verified third-vendor "
                              "folder before installing.") from error
        return exists, loaded

    def diagnose(self, *, repair=False, probe=True):
        """Check the live installation. Repair only missing registrations and a stopped helper."""
        exists, loaded = self.preflight(diagnostic=True)
        if not exists:
            raise Problem("LocalTable is not registered for this account. " + INSTALL)
        # Validate the full package, key pair and trust before considering a
        # launch. The two saved descriptors must also match fresh trusted output.
        self.mac.inspect(self.root, self.stage)
        try:
            expected = configure.descriptors(self.root)
        except (OSError, ValueError) as error:
            raise Problem("Could not verify the LocalTable identity. " + INSTALL) from error
        missing = []
        for path, label in ((self.wef, "Excel registration"), (self.agent, "login item")):
            source = self.root / path.name
            if not regular(source) or source.read_bytes() != expected[path.name]:
                raise Problem(f"The saved {label} does not match the package and local identity. "
                              "Back up and inspect changes before reinstalling.")
            if not regular(path):
                missing.append((path, label))
            elif path == self.wef:
                # The published add-in XML contains the same private URL as the
                # copy under Application Support. Never chmod an existing file.
                info = path.stat(follow_symlinks=False)
                if info.st_uid != os.getuid() or info.st_mode & 0o077:
                    raise Problem("The Excel registration must be private to your account. "
                                  "Check its permissions before using the sidebar.")
        print("Installed files, identity, and certificate verified.", flush=True)
        issues = [f"Missing {label}." for _, label in missing]
        if not loaded:
            issues.append("The login helper is stopped.")
        if issues and not repair:
            raise Problem(" ".join(issues) + " " + REPAIR)
        # Each restoration stands alone. Never undo a concurrent edit or
        # remove a verified restored file if a later step fails.
        for path, label in missing:
            self.check_paths()
            path.parent.mkdir(parents=True, exist_ok=True)
            self.check_paths()
            publish_missing(path, expected[path.name])
            print(f"Restored the missing {label}.", flush=True)
        if not loaded:
            self.check_paths()
            if (self.mac.loaded() or self.mac.busy() or
                    any(not regular(path) or path.read_bytes() != expected[path.name]
                        for path in self.descriptors)):
                raise Problem("The helper or registration changed. Run localtable doctor again.")
            if missing:
                self.mac.inspect(self.root, self.stage)
            self.mac.start(self.agent)
            print("Started the LocalTable login helper.", flush=True)
        if probe:
            self.mac.ready(self.root)
            if issues:
                print("Repair verified. Reopen Excel and choose Home → LocalTable.")
            else:
                print("The sidebar and helper passed. No repair needed. Run localtable check to test OCR.")

    def prepare(self, exists):
        # Start from a clean release. Overlaying a new distribution on an old
        # one can retain obsolete scripts, native libraries, or Python modules.
        self.new.mkdir(mode=0o700)
        (self.new / MARKER).touch(mode=0o600)
        shutil.copytree(self.stage, self.new, dirs_exist_ok=True)
        self.new.chmod(0o700)
        self.mac.validate(self.new)
        if exists:
            if regular(self.root / FALLBACK):
                shutil.copy2(self.root / FALLBACK, self.new / FALLBACK)
            if (self.root / "third-vendor").exists():
                self.mac.migrate_reader(self.root, self.new, self.offline)
        fresh = not exists or self.mac.needs_certificate(self.root)
        if fresh:
            if exists:
                print("Preparing a replacement localhost certificate…", flush=True)
            self.mac.create(self.new)
        else:
            for name in ("localhost.pem", "localhost.key"):
                write_atomic(self.new / name, (self.root / name).read_bytes())
        fingerprint = self.mac.validate_identity(self.new)
        write_atomic(self.new / FINGERPRINT, (fingerprint + "\n").encode("ascii"))
        old_token = self.root / "token"
        if exists and regular(old_token) and re.fullmatch(rb"[a-f0-9]{64}", old_token.read_bytes().strip()):
            write_atomic(self.new / "token", old_token.read_bytes())
        elif not regular(self.new / "token"):
            write_atomic(self.new / "token", (secrets.token_hex(32) + "\n").encode())
        for name in IDENTITY:
            (self.new / name).chmod(0o600)
        configure.configure(self.new, destination=self.root)
        return fresh

    def recover(self):
        state = json.loads(self.journal.read_bytes())
        if state.get("committed"):
            self.retire_certificate()
        else:
            self.rollback()

    def retire_certificate(self):
        # The new login service is already healthy. A failed or interrupted
        # keychain cleanup must never roll back to a possibly untrusted helper.
        reject_link(self.old)
        if not regular(self.old / MARKER):
            raise Problem("Missing prior certificate backup. Recovery stopped.")
        try:
            self.mac.untrust(self.old / "localhost.pem")
        except (OSError, Problem, subprocess.SubprocessError) as exc:
            raise Problem("The updated helper is running. Unlock the login keychain and rerun setup "
                          "to finish removing the prior certificate.") from exc
        self.journal.unlink()

    def rollback(self):
        # This is restartable at every step. The two original descriptors are
        # still in the previous support tree, even if just one copy was published.
        self.check_paths()
        state = json.loads(self.journal.read_bytes())
        for folder in (self.root, self.new, self.old):
            reject_link(folder)
            if folder.exists():
                check_tree(folder)
                if not regular(folder / MARKER):
                    raise Problem("Unrecognized support directory during rollback.")
        candidate = self.new if self.new.exists() else self.root
        previous = self.old if self.old.exists() else self.root
        for dest in self.descriptors:
            before, after = state["files"][dest.name]
            if (digest(dest) not in (None, before, after) or
                    digest(candidate / dest.name) != after or
                    (before and digest(previous / dest.name) != before)):
                raise Problem(f"Registration changed during setup at {dest}. Recovery stopped.")
        swapped = self.old.exists() or not self.new.exists()
        if swapped and self.mac.loaded():
            self.mac.stop()
        if candidate == self.root:
            self.root.rename(self.new)
        if self.old.exists():
            self.old.rename(self.root)
        for dest in self.descriptors:
            before = state["files"][dest.name][0]
            if before != digest(dest):
                if before is None:
                    dest.unlink(missing_ok=True)
                else:
                    write_atomic(dest, (self.root / dest.name).read_bytes())
        if state["loaded"] and not self.mac.loaded():
            self.mac.start(self.agent)
        if state["fresh"]:
            self.mac.untrust(self.new / "localhost.pem")
        self.journal.unlink()

    def register(self):
        exists, loaded = self.preflight()
        print("[2/4] Preparing the local readers and localhost certificate…", flush=True)
        for dest in self.descriptors:
            dest.parent.mkdir(parents=True, exist_ok=True)
        fresh = self.prepare(exists)
        self.check_paths()
        if self.previous() != exists or self.mac.loaded() != loaded:
            raise Problem("The registration changed during preparation. Rerun installation.")
        files = {d.name: [digest(d), digest(self.new / d.name)] for d in self.descriptors}
        write_atomic(self.journal, json.dumps(dict(files=files, loaded=loaded, fresh=fresh)).encode())
        print("[3/4] Registering the sidebar and testing the login helper…", flush=True)
        self.mac.trust(self.new / "localhost.pem")
        if loaded:
            self.mac.stop()
        if exists:
            self.root.rename(self.old)
        self.new.rename(self.root)
        for dest in self.descriptors:
            reject_link(dest)
            if digest(dest) != files[dest.name][0]:
                raise Problem(f"The registration at {dest} changed during installation.")
            write_atomic(dest, (self.root / dest.name).read_bytes())
        self.mac.start(self.agent)
        self.mac.ready(self.root)
        # Retirement is separate from rollback. Never remove the prior trust
        # while we could still need to restore its login service.
        if fresh and exists:
            write_atomic(self.journal, b'{"committed":true}')
            self.retire_certificate()
        else:
            self.journal.unlink()

    def install(self):
        try:
            self.register()
        except BaseException:
            if regular(self.journal) and not json.loads(self.journal.read_bytes()).get("committed"):
                print("Registration interrupted. Restoring the prior setup…", flush=True)
                self.rollback()
            raise
        finally:
            self.cleanup()
        vba = (self.home / "Library/Group Containers/UBF8T346G9.Office/User Content.localized"
               / "Startup.localized/Excel/LocalTable.xlam")
        bundled = self.source / "dist/LocalTable.xlam"
        if bundled.is_file() and not vba.is_symlink() and vba.is_file() and digest(bundled) == digest(vba):
            fallback = self.root / FALLBACK
            if not fallback.exists():
                vba.rename(fallback)
        print("[4/4] Sidebar registered. Testing a sample picture. This can take longer the first time…",
              flush=True)
        try:
            self.mac.verify(self.root)
        except (KeyboardInterrupt, OSError, subprocess.SubprocessError):
            raise Problem("Registration completed. Run localtable check or rerun the installer to finish verification.")
        print("LocalTable is ready. Reopen Excel and choose Home → LocalTable.")
        print("If the button is missing, select Home → Add-ins → LocalTable once.")
        print("Try it in a blank sheet. Select C3, then Try a sample table → Insert table.")

    def remove(self):
        if not self.previous():
            print("No LocalTable sidebar installation found.")
            return
        trash = self.home / ".Trash"
        reject_link(trash)
        trash.mkdir(mode=0o700, exist_ok=True)
        loaded = self.mac.loaded()
        if loaded and not regular(self.agent):
            raise Problem("Cannot identify the running login helper. Check the LocalTable login item.")
        archive = Path(tempfile.mkdtemp(prefix="LocalTable-", dir=trash))
        try:
            if loaded:
                self.mac.stop()
            try:
                # Check that both destinations can actually be moved before
                # changing trust. Excel container access can be denied here.
                for dest in self.descriptors:
                    if regular(dest):
                        if digest(dest) != digest(self.root / dest.name):
                            raise Problem(f"Unexpected registration changed at {dest}.")
                        dest.rename(archive / dest.name)
                self.mac.untrust(self.root / "localhost.pem")
            except Exception:
                for dest in self.descriptors:
                    backup = archive / dest.name
                    if regular(backup) and not regular(dest):
                        backup.rename(dest)
                if (loaded and digest(self.agent) == digest(self.root / self.agent.name)
                        and not self.mac.loaded()):
                    self.mac.start(self.agent)
                raise
            # The support tree moves last. Even after an abrupt stop, a retry
            # can identify every remaining file and repeat the keychain lookup.
            self.root.rename(archive / "support")
        except BaseException:
            if not any(archive.iterdir()):
                archive.rmdir()
            raise
        print("Removed LocalTable’s sidebar. Restart Excel to refresh the ribbon.")


@contextmanager
def setup_lock(home):
    """Serialize optional reader changes with registration, without recovering an old install."""
    with Registration(home, HERE.parent, Mac(home)).locked(recover=False):
        yield


def main():
    os.umask(0o077)
    offline = None
    options = {"--check": "Preflight", "--doctor": "Diagnostics", "--repair": "Repair"}
    option = sys.argv[2] if len(sys.argv) == 3 and sys.argv[1] == "install" else None
    if (sys.argv[1:3] == ["install", "--offline"] and len(sys.argv) == 4
            and sys.argv[3] and not sys.argv[3].startswith("--")):
        offline = Path(sys.argv[3])
        if not offline.is_dir():
            raise Problem("Expected an offline reader assets directory.")
    elif option not in options and sys.argv[1:] not in (["install"], ["remove"]):
        raise Problem("Expected install [--offline DIR | --check | --doctor | --repair] or remove.")
    registration = Registration(Path.home(), HERE.parent, Mac(Path.home()), offline=offline)
    if sys.argv[1] == "install":
        print((options[option] + " • " if option else "[1/4] ") + "Checking this Mac, package, and registration…",
              flush=True)
        check_mac(registration.home)
        if option == "--doctor":
            registration.diagnose()
            return
        if option == "--repair":
            with registration.locked(recover=False):
                registration.diagnose(repair=True)
            return
        if option == "--check":
            registration.preflight()
            print("Preflight passed. No changes made. Quit Excel and rerun this command without --check.")
            return
    with registration.locked():
        if sys.argv[1] == "install":
            registration.install()
        else:
            registration.remove()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("LocalTable setup was interrupted. Rerun the same command to resume.")
    except Problem as error:
        sys.exit(str(error))
    except PermissionError:
        sys.exit("macOS denied file access. Run setup from your own account, allow access to Excel’s "
                 "folder if prompted, and rerun setup. On a managed Mac, ask your administrator.")
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f"LocalTable setup failed ({type(error).__name__}). Check file access and rerun the same command.")
