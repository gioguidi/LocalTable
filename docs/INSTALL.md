# Install LocalTable 2.12.0 on Mac

These instructions install the signed **2.12.0** release. Upgrading from 2.6.1 keeps the same Mac requirements, local recognition models, and signing key.

[Walkthrough](../README.md) · [Homebrew](#homebrew) · [Dependencies](#dependencies) · [Manual install](#build-and-install) · [Optional reader](#optional-third-reader) · [Update](#update) · [Remove](#remove) · [Troubleshooting](#troubleshooting)

**Homebrew is the simplest way to install LocalTable.** The first build downloads dependencies. The sidebar then reads tables on your Mac. Opening it leaves the clipboard untouched until you choose **From Clipboard** or paste. You can also [build from source](#build-and-install) or [prepare a personal offline installer](#make-a-personal-offline-installer).

## Homebrew

Check the [requirements](#dependencies), save your work, and quit Excel with **⌘Q**. In Terminal, run the following.

```sh
brew install gioguidi/tap/localtable && localtable install
```

1. **Homebrew builds LocalTable.** The full name selects the project’s [formula](https://github.com/gioguidi/homebrew-tap/blob/main/Formula/localtable.rb) in the [public tap](https://github.com/gioguidi/homebrew-tap). Homebrew installs **CPython 3.13** automatically, checks the source and dependencies, compiles the Swift worker, and installs the `localtable` command. See [Homebrew’s formula trust guide](https://docs.brew.sh/Tap-Trust)
2. **Follow the four setup steps in Terminal.** The installer checks your Mac and package, prepares the readers and certificate, registers the sidebar, and tests a sample picture. If prompted, approve **LocalTable on localhost** in your login keychain. The first picture can take longer while macOS prepares Apple Vision
3. **Open Excel.** Wait for **LocalTable is ready**. Choose **Home → LocalTable**. If the button is missing, load it once from **Home → Add-ins**. Follow the [sample walkthrough](../README.md#your-first-import)

If you ran only `brew install`, quit Excel and run `localtable install` to finish. A previous manual installation uses the same sidebar and identity. Homebrew includes both [additional models](#optional-third-reader). If you previously disabled the third reader, it stays disabled.

**Want to check first?** After Homebrew builds the package, run `localtable install --check`. You can leave Excel open. The installer shows the package version and, when available, the version already registered with Excel. A successful check ends with **Preflight passed**. Save your work, quit Excel, and run `localtable install` when ready. The normal installer repeats the checks automatically.

**Sharing with someone else?** Send them the full command above or [this guide](https://github.com/gioguidi/LocalTable/blob/main/docs/INSTALL.md#homebrew). Each account creates its own local identity. Keep your installed folder, certificate, and generated Excel manifest private.

| Command | What it does |
| --- | --- |
| `localtable --version` | Prints the version installed by Homebrew |
| `localtable install --check` | Checks prerequisites, package files, and registration conflicts before installing or updating |
| `localtable doctor` | [Diagnoses the installed sidebar](#diagnose-and-repair) without changing it or running OCR |
| `localtable repair` | Restores missing registration files and starts the login helper if it is unloaded |
| `localtable check` | Checks the installed files, Excel registration, login helper, and certificate, then tests OCR and number conversion with the sample |
| `brew test gioguidi/tap/localtable` | Tests the packaged command and readers without registering the add-in |
| `localtable --help` | Lists available commands |

## Dependencies

| Component | Required for | How to check |
| --- | --- | --- |
| Apple silicon and macOS 26 or later | Vision table recognition and the native OCR libraries | `uname -m` should print `arm64`. Check `sw_vers -productVersion` |
| Desktop Excel for Mac with ExcelApi 1.16 | The Home ribbon and worksheet integration | Open **Excel → About Microsoft Excel**. Use a current build with [ExcelApi 1.16](https://learn.microsoft.com/en-us/javascript/api/requirement-sets/excel/excel-api-requirement-sets) and local add-ins enabled |
| Apple Command Line Tools or Xcode with Swift 6.2+ and a macOS 26+ SDK | Building from source, including Homebrew | `xcrun swift --version` and `xcrun --sdk macosx --show-sdk-version` |
| Standard arm64 CPython 3.13 | Installer, login helper, and native OCR libraries | Homebrew installs `python@3.13` automatically with LocalTable. For a manual install, see below |
| Git | Cloning or updating a checkout | `git --version`. A release tarball also works |

The sidebar uses macOS Vision, PDFKit, and AppKit. The build downloads [Office.js 2.0.0](../Pane/office/prepare.sh), [Pillow 13.0.0, tesserocr 2.13.0, and English tessdata_fast 4.1.0](../Pane/ocr_vendor/prepare.py) and verifies their hashes. The native reader includes Tesseract 5.5.4. You don't need global Python packages, Node.js, an API key, or an Excel macro.

### Check your Mac

If Apple’s developer tools are missing, run `xcode-select --install` and finish [Apple’s installation](https://developer.apple.com/documentation/xcode/installing-the-command-line-tools). For a **manual build or personal ZIP**, install arm64 CPython 3.13 if you don't already have it. With [Homebrew](https://brew.sh), run the following.

```sh
brew install python@3.13
```

Use these checks in Terminal.

```sh
uname -m
sw_vers -productVersion
xcode-select -p
xcrun swift --version
xcrun --sdk macosx --show-sdk-version
python3.13 -I -B -S -c 'import platform, sys; print(platform.machine(), sys.version.split()[0], sys.implementation.cache_tag)'
```

Expect `arm64 3.13.x cpython-313` on the last line. Other Python versions can coexist. The scripts prefer `/opt/homebrew/opt/python@3.13/bin/python3.13`. They also recognize the standard Python.org 3.13 framework and `python3.13` on your path. For a custom location, set `LOCALTABLE_PYTHON` to the executable’s absolute path and use that path in place of `python3.13` below. Keep that interpreter installed while using LocalTable.

This release depends on Mac frameworks, Apple silicon OCR libraries, Keychain, and a macOS login agent. Windows, Excel for the web, and Intel Macs are unsupported.

## Build and install

### 1. Get and verify the source

Download **Source code (tar.gz)** from the [2.12.0 release](https://github.com/gioguidi/LocalTable/releases/tag/v2.12.0) and expand it. In Terminal, type `cd` followed by a space, drag the expanded folder into Terminal, and press Return. Alternatively, clone the tag.

```sh
git clone --branch v2.12.0 https://github.com/gioguidi/LocalTable.git
cd LocalTable
```

Before building, check the release signing key against the fingerprint below. Use a trusted copy of this guide or the release notes for the expected value.

```sh
shasum -a 256 release/signing.pub
```

The SHA-256 fingerprint for the 2.12.0 release key is `1be714bda045f5d827ea4079fba4ceb968f7a16668d479a246eddf4afa09e2da`. If it matches, verify the signed source files from the project root.

```sh
./script/verify_source.sh
```

Stop if the fingerprint differs, the signature fails, or the files don't match. Download a fresh release before retrying. This public key verifies the release. Your Mac generates a separate certificate for the local Excel connection during installation.

### 2. Prepare the files

A source build works with Apple Vision and Tesseract alone. To include the same layout model as Homebrew, download [`table-structure-fin-v1.1.onnx`](https://github.com/gioguidi/LocalTable/releases/download/v2.12.0/table-structure-fin-v1.1.onnx) (about 116 MB) separately. Place it in `.build/` at the project root before staging. The script checks the model against the [pinned SHA-256](../Pane/third_integrity.py) and includes its [MIT license](../Tests/StructureModel/LICENSE.txt). This option also needs the [third reader](#optional-third-reader) enabled after registration.

Run the following from the project root.

```sh
./Pane/stage.sh
```

The script compiles `LocalTableOCR`, checks the packages, runs the local Tesseract test, and prepares `dist/pane/stage`. It writes a manifest of the staged files so the installer can check the copy it registers. Cached dependencies in `.build` are reused if their hashes match.

To use a particular full Xcode installation, set `DEVELOPER_DIR` for this build.

```sh
DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer ./Pane/stage.sh
```

### 3. Register the sidebar

Optionally run `./Install\ Sidebar.command --check` from the staged source folder or expanded personal ZIP. This is the same preflight as `localtable install --check` for Homebrew. It reads local files and helper status without installing, downloading anything, or changing trust. It can warn about a missing Excel app in the usual folders. It cannot confirm your Excel license, add-in permissions, or worksheet access. Use the [workbook check](#4-load-it-and-check-the-result) after setup.

Save your work, quit Excel completely with **⌘Q**, and run the installer from the same directory. You can review the [installer](../Pane/installer.py) and [certificate script](../Pane/new_certificate.sh) before proceeding.

```sh
./Install\ Sidebar.command
```

- If prompted by macOS, approve **LocalTable on localhost** in your login keychain. The self-signed certificate is valid for one year and trusted for SSL on `localhost` only. Leave system-wide trust settings alone
- The installer checks the new login helper, sidebar files, and number conversion before committing the update. It then runs a separate picture test using Apple Vision and Tesseract
- Wait for **LocalTable is ready**. The first sample can take longer while macOS prepares Vision. The installer leaves your clipboard and workbooks alone

### 4. Load it and check the result

Open a blank workbook. Look for **LocalTable** on the **Home** ribbon. If it is missing, choose **Home → Add-ins → LocalTable** once. Some versions show local add-ins in a **Developer Add-ins** section. See [Microsoft’s Mac sideloading guide](https://learn.microsoft.com/en-us/office/dev/add-ins/testing/sideload-an-office-add-in-on-mac).

Select **C3** and click **Try a sample table → Insert table**. Confirm **D4** contains `1250` and **F4** displays `40%`. Click **Undo** before editing. Follow the [screenshot walkthrough](../README.md#your-first-import) for a clipboard import.

To try a multipage PDF, choose **Open file** and enter a selection in **Pages** (e.g., `2, 4-6`). Select **Join matching tables** if the same table continues across pages. Choose **Read pages** and compare the source previews with the draft. You can select up to 20 pages per import. Recognition has an eight-second budget per page, so several pages can take longer.

Check the version under **Insert table** at the bottom of the Excel sidebar. After an upgrade, it should read **LocalTable v2.12.0**. If the previous version is still visible, save your work, quit Excel, rerun the registration step, and reopen Excel. The sidebar reads its version locally. The command `localtable --version` shows the Homebrew package version, which can differ until registration is complete.

## Optional third reader

**Homebrew includes both models.** PP-OCRv5 can check difficult numbers. Microsoft Table Transformer estimates row and column boundaries on eligible tables. The OCR readers supply the actual text and numbers. Both models run locally using the same ONNX Runtime. LocalTable disables its telemetry before loading the runtime. No model is downloaded during registration or scanning.

Use `localtable third-reader --disable` to switch off both models and keep Apple Vision and Tesseract. Re-enable them with `localtable third-reader --install`. The files stay on disk. Updates preserve your choice.

**Manual installs** can add PP-OCRv5 after registration with this command in the source or expanded ZIP folder.

```sh
python3.13 -I -B -S Pane/setup_third_reader.py --install
```

Setup uses bundled files when available. Otherwise this explicit command downloads the PP-OCRv5 model from ModelScope, the PaddleOCR license from GitHub, and the NumPy 2.5.5 and ONNX Runtime 1.32.0 wheels from Python package hosting. It checks hashes and reads a synthetic number before enabling the reader. These files live in the installed helper’s `third-vendor` directory. The layout model is separate and must be included [during staging](#2-prepare-the-files).

The local helper verifies the enabled reader at startup and rechecks changed files. If verification fails, the sidebar warns you, skips the optional reader, and pauses Auto-insert for images. Run `localtable check` to verify the installation, including the optional files even when disabled. To replace a damaged reader, quit Excel, move the affected `third-vendor` directory out of the helper folder, and run `localtable third-reader --install` again. Keep the old folder separate until the new installation passes `localtable check`.

For offline setup, list the filenames, download addresses, and SHA-256 hashes. Obtain all four files in advance under the listed filenames and point setup to their folder.

```sh
python3.13 -I -B -S Pane/setup_third_reader.py --sources
python3.13 -I -B -S Pane/setup_third_reader.py --install --offline "/path/to/verified-files"
```

To return to two readers, run the following. Disabling leaves the verified files on disk. Re-enable with `--install`.

```sh
python3.13 -I -B -S Pane/setup_third_reader.py --disable
```

## What gets installed

| Per-user location | Purpose |
| --- | --- |
| `~/Library/Application Support/LocalTable/` | Python helper, Swift worker, OCR data, local web files, and private identity |
| `~/Library/LaunchAgents/local.gguidi.LocalTable.plist` | Starts the helper when you sign in |
| `~/Library/Containers/com.microsoft.Excel/Data/Documents/wef/LocalTable.xml` | Registers the ribbon button and pane with Excel |

The add-in requests `ReadWriteDocument` to read the worksheet selection, check the destination, insert values, and restore the last insert. The helper listens on `127.0.0.1:43827`. Keep the generated XML, token, private key, and full pane URL private. See [security and privacy](../SECURITY.md).

### Make a personal offline installer

After [staging](#2-prepare-the-files), package the verified runtime for your own use. Include the PP-OCRv5 reader and shared ONNX Runtime by running the following.

```sh
python3.13 -I -B -S Pane/package.py --with-reader
```

Use `--offline "/path/to/verified-files"` instead of `--with-reader` if you have the [four reader files](#optional-third-reader) locally. Omit both flags for a smaller ZIP without the reader bundle. The ZIP always includes the layout model if staged. Neither flag downloads it.

Expand `dist/LocalTable-Mac.zip`, keep its contents together, and run **Install Sidebar.command**. The target Mac needs compatible Excel, macOS, and arm64 CPython 3.13. The ZIP excludes your certificate and token. Keep the build private. See [third-party terms](../THIRD_PARTY_NOTICES.md).

## Update

Save work and quit Excel. For **Homebrew**, upgrade the package and refresh the copy registered with Excel.

```sh
brew update
brew upgrade gioguidi/tap/localtable && localtable install
```

If the formula is already current, run `localtable install` directly. For a **manual installation**, get the new release in a fresh folder and repeat [verification, build, and registration](#build-and-install). Check the sample after reopening Excel.

### Migrate an existing third reader

**Homebrew and ZIPs with bundled readers handle this automatically.** Registration reuses an existing verified reader, preserves the enabled or disabled state, and enables the reader on a new install or upgrade with no previous reader.

For a **1.4.x reader with an unbundled source build or ZIP**, obtain the [four reader files](#optional-third-reader) in advance. Register the sidebar using the following command.

```sh
./Install\ Sidebar.command --offline "/path/to/verified-files"
```

### Diagnose and repair

**Start with `localtable doctor`** if the sidebar disappears or will not load. It checks the package, registered files, optional reader, local certificate, and login helper. When those checks pass, it verifies the sidebar scripts and number conversion over localhost. You can leave Excel open. No screenshot, workbook, or clipboard data is needed.

If the result recommends **repair**, save your work, quit Excel, and run `localtable repair`. For a manual build or personal ZIP, use the equivalent commands from the matching release folder.

| Action | Homebrew | Manual build or ZIP |
| --- | --- | --- |
| Inspect only | `localtable doctor` | `./Install\ Sidebar.command --doctor` |
| Apply the suggested repair | `localtable repair` | `./Install\ Sidebar.command --repair` |

Repair can restore a missing Excel registration, restore a missing login item, or start an unloaded helper. It checks the saved copies against the expected ones for your package and private identity. Existing files stay in place. If a later step fails, any missing files already restored remain available for the next attempt. It leaves loaded services, keys, and certificate trust alone. Both commands run locally and on demand.

If either command reports changed files, check and back up your changes before reinstalling. A package upgrade, expired certificate, or interrupted installation needs the [installer](#recovery-and-certificate-renewal). Once setup passes, run `localtable check` or the [manual test](#troubleshooting) for a complete sample scan. A failed sample check automatically looks for local setup problems without applying repairs.

### Recovery and certificate renewal

Setup prepares a fresh copy and preserves your valid identity, optional reader, and existing macro fallback. It keeps the old registration until the new helper responds over local HTTPS and converts a small table. A failed startup restores the previous registration. After an interruption, rerun the same command to finish recovery.

If you saw **Sidebar registered**, the new helper passed its startup test. The longer Vision sample runs separately. If it times out, let Vision finish preparing, then run `localtable check` or the [manual check](#troubleshooting) once.

**No daily check is needed.** LocalTable checks certificate expiry when you install or update. To renew an expired certificate or one with 30 days or less remaining, quit Excel and rerun `localtable install` or `./Install\ Sidebar.command`. The installer keeps a healthy certificate with more than 30 days remaining and preserves your valid token during renewal. It can also replace a missing or damaged certificate or key. Approve **LocalTable on localhost** if prompted. The prior certificate is retired after the new helper passes its startup test.

## Remove

Quit Excel. For **Homebrew**, remove the sidebar first, then the formula.

```sh
localtable remove && brew uninstall gioguidi/tap/localtable
```

Optionally run `brew untap gioguidi/tap` if you no longer use this tap. If you uninstalled the formula first, reinstall it with `brew install gioguidi/tap/localtable` to restore the removal command.

For a **manual installation**, run the removal script from your source or installer folder.

```sh
./Remove\ Sidebar.command
```

Removal stops the helper, removes the matching certificate and trust, and moves the matching files to Trash. Your source checkout and workbooks remain intact. The trashed support folder contains private files. If a damaged older installation lacks a usable certificate fingerprint, setup warns you and leaves unidentified keychain entries untouched. Check Keychain Access before removing any leftover certificate.

## Troubleshooting

If the sidebar reports that LocalTable is busy, wait a few seconds and try again. A canceled scan can still be finishing in the helper. Check that the clipboard still contains the intended picture before you click **From Clipboard** again. The previous preview can remain visible after a failed request.

| Symptom | What to do |
| --- | --- |
| `brew` is missing | See [Homebrew installation](https://brew.sh) or use the [manual source build](#build-and-install) with your own arm64 CPython 3.13 |
| `localtable` is missing after a build | Check `brew list --versions gioguidi/tap/localtable`. If installed, run `"$(brew --prefix gioguidi/tap/localtable)/bin/localtable" install` |
| Preflight passed but LocalTable is missing | Run `localtable install` without `--check` to register it. Use `localtable check` afterward to repeat the sample test |
| Port 43827 is in use | Close the conflicting application if you recognize it. Ask your administrator if you are unsure. Retry with `localtable install --check` |
| Setup stops during certificate approval | Unlock the login keychain and run the installer again. Only approve **LocalTable on localhost** |
| Setup pauses while preparing recognition | Let the first sample finish. If the sample times out, wait for Vision to finish preparing and run `localtable check` once |
| Another LocalTable setup is running | Let the installation, removal, or reader setup finish before retrying. After a forced interruption, rerun the installer first |
| Missing runtime files | From the source directory, run `./Pane/stage.sh` successfully before the installer. For Homebrew, reinstall the formula |
| Incompatible Python or architecture | Run the [checks](#check-your-mac) in a native Terminal session. The current wheels require arm64 CPython 3.13 |
| Download or checksum error | Check the network and retry with a fresh release. Never bypass a checksum. A managed network may block a dependency host |
| LocalTable is absent from Home | Quit Excel completely, reopen a workbook, then check **Home → Add-ins**. If your organization disallows sideloading, ask its administrator |
| Blank pane or certificate warning | Check the helper below. For expiry, follow [certificate renewal](#recovery-and-certificate-renewal). Never accept an unrelated certificate |
| Insert disabled or blocked | Select one empty cell in a writable sheet and check the full destination for formulas and merged cells |
| Wrong decimal separator | Select **US**, **European**, or **Keep as text** in the preview. Use **Undo** before retrying an existing import |
| Partial image or PDF | Include the whole table and its headers. For a PDF, use **Open file → Pages**, enter up to 20 pages (e.g., `2, 4-6`), and choose **Read pages**. Retry a difficult page separately or crop the table |
| A large table fails | Limit an import to 30,000 cells. For formatting or highlighting, use blocks of up to 2,000 cells. Fit widths supports up to 128 columns |

Check the installation using the bundled example without opening a workbook or reading the clipboard. For Homebrew, run `localtable check`. For a staged source checkout or personal ZIP, run the following from the matching release folder.

```sh
python3.13 -I -B -S Pane/check_install.py "$HOME/Library/Application Support/LocalTable"
```

For a reproducible bug, follow the [contribution guide](../CONTRIBUTING.md). Please use invented examples and exclude all private installation files.
