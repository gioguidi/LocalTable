"""Recoverable per-user registration. No workbook or clipboard access."""
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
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
PYTHON = ["/usr/bin/python3", "-I", "-B"]
IDENTITY = {"localhost.pem", "localhost.key", "token"}
REMOVE = "Run localtable remove or Remove Sidebar.command, then reinstall."


class Problem(Exception):
    pass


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


class Mac:
    """System operations are isolated so tests never launch or trust anything."""
    def __init__(self, home):
        self.domain = f"gui/{os.getuid()}"
        self.service = self.domain + "/" + LABEL
        self.agent = home / "Library/LaunchAgents" / (LABEL + ".plist")
        self.keychain = home / "Library/Keychains/login.keychain-db"

    def loaded(self):
        result = subprocess.run(["/bin/launchctl", "print", self.service],
                                capture_output=True, text=True)
        if result.returncode:
            return False
        source = re.search(r"^\s*path = (.+)$", result.stdout, re.MULTILINE)
        if not source or Path(source.group(1).strip()).resolve() != self.agent.resolve():
            raise Problem("Another service is using the LocalTable login item name.")
        return True

    def busy(self):
        return subprocess.run(["/usr/sbin/lsof", "-nP", "-iTCP:43827", "-sTCP:LISTEN"],
                              capture_output=True).returncode == 0

    def stop(self):
        subprocess.run(["/bin/launchctl", "bootout", self.service], check=True)

    def start(self, agent):
        subprocess.run(["/bin/launchctl", "bootstrap", self.domain, agent], check=True)

    def validate(self, root):
        subprocess.run(PYTHON + [root / "second_reader.py", "--self-test"], check=True)

    def create(self, root):
        subprocess.run([HERE / "new_certificate.sh", root], check=True)

    def validate_identity(self, root):
        try:
            ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER).load_cert_chain(
                root / "localhost.pem", root / "localhost.key", password="")
        except (OSError, ValueError):
            raise Problem("The LocalTable certificate and private key do not match. " + REMOVE)
        if subprocess.run(["/usr/bin/openssl", "x509", "-in", root / "localhost.pem",
                           "-noout", "-checkend", "0"], capture_output=True).returncode:
            raise Problem("The LocalTable certificate has expired. " + REMOVE)

    def trust(self, cert):
        check = ["/usr/bin/security", "verify-cert", "-L", "-p", "ssl", "-n", "localhost", "-c", cert]
        if not subprocess.run(check, capture_output=True).returncode:
            return
        print("Approve LocalTable on localhost in your login keychain if prompted.", flush=True)
        subprocess.run(["/usr/bin/security", "add-trusted-cert", "-r", "trustRoot", "-p",
                        "ssl", "-s", "localhost", "-k", self.keychain, cert], check=True)
        for _ in range(20):
            if not subprocess.run(check, capture_output=True).returncode:
                return
            time.sleep(.5)
        raise Problem("LocalTable could not verify localhost trust in the login keychain.")

    def untrust(self, cert):
        # Match the exact certificate. Other accounts or installations can use the same CN.
        try:
            raw = ssl.PEM_cert_to_DER_cert(cert.read_text("ascii"))
            fingerprint = hashlib.sha256(raw).hexdigest().upper()
        except (ValueError, UnicodeError):
            raise Problem("LocalTable's certificate is damaged. Its keychain entry could not be identified.")
        result = subprocess.run(["/usr/bin/security", "find-certificate", "-a", "-Z", "-c",
                                 "LocalTable on localhost", self.keychain], capture_output=True)
        if result.returncode == 44:  # errSecItemNotFound
            return
        if result.returncode:
            raise Problem("Could not inspect the login keychain. Unlock it and try again.")
        if fingerprint.encode() in result.stdout.upper():
            subprocess.run(["/usr/bin/security", "delete-certificate", "-t", "-Z",
                            fingerprint, self.keychain], check=True)

    def verify(self, root):
        subprocess.run(PYTHON + [HERE / "check_install.py", root], check=True)


class Registration:
    def __init__(self, home, source, mac):
        self.home = home
        self.source = source
        self.mac = mac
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
    def locked(self):
        self.check_paths()
        self.work.mkdir(mode=0o700, parents=True, exist_ok=True)
        owner = False
        fd = os.open(self.work, os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise Problem("Another LocalTable installation or removal is running. Wait for it to finish.")
            if not os.path.samestat(os.fstat(fd), self.work.stat()):
                raise Problem("LocalTable setup just finished in another process. Try again.")
            info = os.fstat(fd)
            if info.st_uid != os.getuid() or info.st_mode & 0o077:
                raise Problem("The LocalTable setup directory is not private.")
            owner = True
            if regular(self.journal):
                print("Restoring the prior registration after interrupted setup…", flush=True)
                self.rollback()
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
        if self.recycle.exists():
            if not regular(self.work / ".deleting"):
                raise Problem("Unrecognized files in the setup directory.")
            shutil.rmtree(self.recycle)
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
                shutil.rmtree(self.recycle)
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

    def prepare(self, exists):
        if not self.stage.is_dir():
            raise Problem("Missing staged runtime. Run ./Pane/stage.sh before installing.")
        check_tree(self.stage)
        if (not (self.stage / "bin/LocalTableOCR").is_file()
                or not os.access(self.stage / "bin/LocalTableOCR", os.X_OK)
                or not (self.stage / "public/office/index.js").is_file()):
            raise Problem("Missing runtime files. Run ./Pane/stage.sh or reinstall the Homebrew formula.")
        if any((self.stage / name).exists() for name in IDENTITY | {MARKER, "third-vendor"}):
            raise Problem("The build contains a private identity or an unexpected optional reader.")
        self.new.mkdir(mode=0o700)
        (self.new / MARKER).touch(mode=0o600)
        if exists:
            shutil.copytree(self.root, self.new, dirs_exist_ok=True)
        shutil.copytree(self.stage, self.new, dirs_exist_ok=True)
        self.new.chmod(0o700)
        self.mac.validate(self.new)
        cert, key, token = (self.new / name for name in ("localhost.pem", "localhost.key", "token"))
        # A 1.4.0 installation may have stopped between generating the key,
        # certificate and token. Repair only a never-registered identity.
        initialized = any(regular(self.new / p.name) for p in self.descriptors)
        valid_token = regular(token) and re.fullmatch(rb"[a-f0-9]{64}", token.read_bytes().strip())
        fresh = not regular(cert)
        if not fresh and not initialized and not valid_token:
            try:
                ssl.PEM_cert_to_DER_cert(cert.read_text("ascii"))
            except ValueError:
                # Legacy setup wrote certificate bytes before it generated the
                # token. A truncated, never-registered PEM cannot be trusted.
                cert.unlink()
                fresh = True
        if fresh:
            if initialized or valid_token:
                raise Problem("The saved LocalTable certificate is missing. " + REMOVE)
            key.unlink(missing_ok=True)
            self.mac.create(self.new)
        if not regular(key):
            raise Problem("Missing LocalTable private key. " + REMOVE)
        self.mac.validate_identity(self.new)
        if not regular(token) or not re.fullmatch(rb"[a-f0-9]{64}", token.read_bytes().strip()):
            if initialized:
                raise Problem("Missing or invalid LocalTable identity. " + REMOVE)
            write_atomic(token, (secrets.token_hex(32) + "\n").encode())
        token.chmod(0o600)
        key.chmod(0o600)
        configure.configure(self.new, destination=self.root)
        return fresh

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
        exists = self.previous()
        loaded = self.mac.loaded()
        if loaded and not (exists and regular(self.agent)):
            raise Problem("An unrecognized LocalTable login helper is already loaded.")
        if not loaded and self.mac.busy():
            raise Problem("Another process is using the LocalTable port (43827).")
        for dest in self.descriptors:
            dest.parent.mkdir(parents=True, exist_ok=True)
        fresh = self.prepare(exists)
        self.check_paths()
        self.previous()
        files = {d.name: [digest(d), digest(self.new / d.name)] for d in self.descriptors}
        write_atomic(self.journal, json.dumps(dict(files=files, loaded=loaded, fresh=fresh)).encode())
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
        self.journal.unlink()  # Commit before the potentially long Vision check.

    def install(self):
        try:
            self.register()
        except BaseException:
            if regular(self.journal):
                print("Registration interrupted. Restoring the prior setup…", flush=True)
                self.rollback()
            raise
        finally:
            self.cleanup()
        vba = (self.home / "Library/Group Containers/UBF8T346G9.Office/User Content.localized"
               / "Startup.localized/Excel/LocalTable.xlam")
        bundled = self.source / "dist/LocalTable.xlam"
        if bundled.is_file() and not vba.is_symlink() and vba.is_file() and digest(bundled) == digest(vba):
            fallback = self.root / "LocalTable.fallback.xlam"
            if not fallback.exists():
                vba.rename(fallback)
        print("Sidebar registered. Checking the helper with a sample…", flush=True)
        try:
            self.mac.verify(self.root)
        except (KeyboardInterrupt, subprocess.CalledProcessError):
            raise Problem("Registration completed. Run localtable check or rerun the installer to finish verification.")
        print("LocalTable is ready. Reopen Excel and choose Home → LocalTable.")

    def remove(self):
        if not self.previous():
            print("No LocalTable sidebar installation found.")
            return
        trash = self.home / ".Trash"
        reject_link(trash)
        trash.mkdir(mode=0o700, exist_ok=True)
        archive = Path(tempfile.mkdtemp(prefix="LocalTable-", dir=trash))
        cert = self.root / "localhost.pem"
        if regular(cert):
            self.mac.untrust(cert)
        if self.mac.loaded():
            self.mac.stop()
        for dest in self.descriptors:
            if regular(dest):
                if digest(dest) != digest(self.root / dest.name):
                    raise Problem(f"Unexpected registration changed at {dest}.")
                dest.rename(archive / dest.name)
        self.root.rename(archive / "support")
        print("Removed LocalTable’s sidebar. Restart Excel to refresh the ribbon.")


def main():
    os.umask(0o077)
    registration = Registration(Path.home(), HERE.parent, Mac(Path.home()))
    if sys.argv[1:] not in (["install"], ["remove"]):
        raise Problem("Expected install or remove.")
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
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"LocalTable setup failed ({type(error).__name__}). Check file access and rerun the same command.")
