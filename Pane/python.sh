# Sourced by build and installation scripts. Prefer the stable Homebrew opt
# path so a patch upgrade does not leave launchd pointing to a removed keg.
if [[ -n "${LOCALTABLE_PYTHON:-}" ]]; then
    PYTHON="$LOCALTABLE_PYTHON"
elif [[ -x /opt/homebrew/opt/python@3.13/bin/python3.13 ]]; then
    PYTHON=/opt/homebrew/opt/python@3.13/bin/python3.13
elif [[ -x /Library/Frameworks/Python.framework/Versions/3.13/bin/python3.13 ]]; then
    PYTHON=/Library/Frameworks/Python.framework/Versions/3.13/bin/python3.13
else
    PYTHON="$(command -v python3.13 || true)"
fi
if [[ "$PYTHON" != /* || ! -x "$PYTHON" ]] || ! "$PYTHON" -I -B -S -c \
  'import platform,sys;sys.exit(not (sys.implementation.name=="cpython" and sys.version_info[:2]==(3,13) and platform.machine()=="arm64" and sys.platform=="darwin" and sys.implementation.cache_tag=="cpython-313"))'; then
    echo 'LocalTable requires arm64 Python 3.13. Run brew install python@3.13 or set LOCALTABLE_PYTHON to its absolute path.' >&2
    return 1
fi
export PYTHON
