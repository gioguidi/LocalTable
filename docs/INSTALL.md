# Install LocalTable on Mac

[Back to the walkthrough](../README.md) · [Homebrew](#homebrew) · [Dependencies](#dependencies) · [Manual install](#build-and-install) · [Optional reader](#optional-third-reader) · [Update](#update) · [Remove](#remove) · [Troubleshooting](#troubleshooting)

Choose Homebrew or a manual source build. Both use the same local sidebar and require an internet connection for the first build. An optional third reader has its own one-time setup.

## Homebrew

Check the [requirements](#dependencies) below. If you have [Homebrew](https://brew.sh), save your work, quit Excel with **⌘Q**, and run the following in Terminal.

```sh
brew install gioguidi/tap/localtable && localtable install
```

1. **Homebrew builds LocalTable.** The fully qualified name selects the project’s [formula](https://github.com/gioguidi/homebrew-tap/blob/main/Formula/localtable.rb). Homebrew adds the [tap](https://github.com/gioguidi/homebrew-tap), verifies the release and four resources, compiles the Swift worker, and installs the `localtable` command. See [Homebrew’s formula trust guide](https://docs.brew.sh/Tap-Trust)
2. **LocalTable registers the sidebar.** The command after `&&` runs only when the build succeeds. If prompted, approve the **LocalTable on localhost** certificate in your login keychain. Setup tests a synthetic image and may take longer while macOS prepares Vision
3. **Open Excel.** Wait for **LocalTable is ready**. Choose **Home → LocalTable**. If the button is missing, load it once from **Home → Add-ins**. Follow the [sample walkthrough](../README.md#your-first-import)

**Sharing with someone else?** Send them the command above or [this guide](https://github.com/gioguidi/LocalTable/blob/main/docs/INSTALL.md#homebrew). Homebrew [adds the public tap automatically](https://docs.brew.sh/How-to-Create-and-Maintain-a-Tap). A fresh Mac needs the full name `gioguidi/tap/localtable`. Each person creates a separate local identity. Never share your installed folder, certificate, or generated Excel manifest.

Already installed manually? The command updates the same sidebar and reuses its identity. If you ran only `brew install`, quit Excel and run `localtable install` to finish. Skip the manual build instructions below.

| Command | What it does |
| --- | --- |
| `localtable --version` | Prints the version installed by Homebrew |
| `localtable check` | Verifies the installed sidebar version, Excel registration, login helper, and certificate, then tests local OCR and conversion with the sample |
| `brew test gioguidi/tap/localtable` | Tests the packaged command and readers without registering the add-in |
| `localtable --help` | Lists available commands |

## Dependencies

| Component | Required for | How to check |
| --- | --- | --- |
| Apple silicon and macOS 26 or later | Apple Vision table recognition and the native OCR libraries | `uname -m` should print `arm64`. Check `sw_vers -productVersion` |
| Desktop Excel for Mac with ExcelApi 1.16 | The Home ribbon and worksheet integration | Open **Excel → About Microsoft Excel**. Microsoft [lists 16.64 as the Mac minimum for the API](https://learn.microsoft.com/en-us/javascript/api/requirement-sets/excel/excel-api-requirement-sets). Use a current build that allows local add-ins |
| Apple Command Line Tools or Xcode with Swift 6.2+ and a macOS 26+ SDK | Building from source | `xcrun swift --version` and `xcrun --sdk macosx --show-sdk-version` |
| Apple arm64 CPython 3.9 at `/usr/bin/python3` | Installer and login helper | Check the interpreter below. The native wheels target this specific architecture and Python version |
| Git | Cloning or updating the source | `git --version`. You can also use a source ZIP |

The sidebar uses macOS Vision, PDFKit, and AppKit. The build uses [Office.js 2.0.0](../Pane/office/prepare.sh), [Pillow 11.3.0, tesserocr 2.12.0, and English tessdata_fast 4.1.0](../Pane/ocr_vendor/prepare.py) from the npm registry, Python package hosting, and GitHub. Tesseract 5.5.3 is included in the native reader. The build verifies hashes before extraction. Homebrew is optional. No global `pip install`, Node.js, API key, or Excel macro is needed.

### Check your Mac

In Terminal, run the following commands. If Apple's developer tools are missing, run `xcode-select --install` and finish Apple’s installation before repeating the checks. See [Apple’s Command Line Tools guide](https://developer.apple.com/documentation/xcode/installing-the-command-line-tools).

```sh
uname -m
sw_vers -productVersion
xcode-select -p
xcrun swift --version
xcrun --sdk macosx --show-sdk-version
/usr/bin/python3 -I -B -c 'import platform, sys; print(platform.machine(), sys.version.split()[0])'
```

Expect `arm64 3.9.x` on the final line. Other Python installations can coexist. Changing your shell’s default Python does not change the interpreter used by the helper.

**Windows support.** This release depends on Mac clipboard access, PDFKit, Vision, an Apple silicon OCR build, Keychain, and a macOS login agent. Installing Python on Windows alone cannot run it. Excel for the web and Intel Macs are also unsupported.

## Build and install

### 1. Get the source

Choose one method. For the tagged release, open Terminal and run the commands below from a folder where you keep projects.

```sh
git clone --branch v1.4.1 https://github.com/gioguidi/LocalTable.git
cd LocalTable
```

Alternatively, download **Source code (zip)** from [Releases](https://github.com/gioguidi/LocalTable/releases), expand the ZIP, type `cd` followed by a space in Terminal, drag the expanded folder into Terminal, and press Return. Check that `ls` shows `Package.swift` and `Pane`. The directory name can vary with the release.

### 2. Prepare the files

```sh
./Pane/stage.sh
```

Wait for the local Tesseract check to pass. The script compiles `LocalTableOCR`, checks the required packages, and prepares `dist/pane/stage`. Cached dependencies in `.build` are reused if their hashes match. If the build fails, fix the reported issue before installing.

To use a particular full Xcode installation, set `DEVELOPER_DIR` for the build only.

```sh
DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer ./Pane/stage.sh
```

### 3. Register the sidebar

Save your work, quit Excel completely with **⌘Q**, then run the installer in the same directory. Review the [installer](../Pane/installer.py) and [certificate script](../Pane/new_certificate.sh) first if you wish.

```sh
./Install\ Sidebar.command
```

- The installer verifies the native reader, creates a private installation identity, and asks macOS for trust in your login keychain if needed
- Verify that the request is for **LocalTable on localhost**. The certificate is self-signed, restricted to SSL for `localhost`, and valid for one year. Do not change your system-wide trust or disable security checks
- The installer starts the per-user helper and tests the local HTTPS connection, recognition, and number conversion using a synthetic picture. The first run may take longer while macOS prepares Vision
- Wait for **LocalTable is ready**. No Excel workbook is opened or modified by the installation test

### 4. Load it and check the result

Open Excel and create a blank workbook. Look for **LocalTable** on the **Home** ribbon. If it is missing, choose **Home → Add-ins → LocalTable** once. Some versions show local add-ins in a **Developer Add-ins** section. See [Microsoft’s Mac sideloading guide](https://learn.microsoft.com/en-us/office/dev/add-ins/testing/sideload-an-office-add-in-on-mac).

Select **C3** and click **Try a sample table → Insert table**. Confirm **D4** contains `1250` and **F4** displays `40%`. Click **Undo** before editing. Follow the [screenshot walkthrough](../README.md#your-first-import) for a clipboard import.

## Optional third reader

The default installation uses Apple Vision and Tesseract. Enable the PP-OCRv5 English mobile recognizer if you want another opinion on difficult numeric crops. This adds a small amount of work on disputed scans. It does not replace a value with a new prediction. It can miss signs or punctuation.

For **Homebrew**, run `localtable third-reader --install`. Use `localtable third-reader --sources` to inspect the downloads or `localtable third-reader --disable` to turn it off. For offline setup, add `--offline "/path/to/verified-files"` to the install command.

For a **manual installation**, run this from the project directory.

```sh
/usr/bin/python3 -I -B Pane/setup_third_reader.py --install
```

Setup downloads the pinned ONNX model from ModelScope, PaddleOCR license from GitHub, and NumPy 2.0.2 and ONNX Runtime 1.19.2 wheels from Python package hosting. It verifies hashes and reads a synthetic number before enabling the reader. The assets live under the installed helper’s `third-vendor` directory. The next eligible scan can use it. A summary appears only when crops are checked.

To inspect the filenames, download addresses, and SHA-256 hashes, run `/usr/bin/python3 -I -B Pane/setup_third_reader.py --sources`. For an offline installation, obtain those files in advance under the listed filenames and point setup to their folder.

```sh
/usr/bin/python3 -I -B Pane/setup_third_reader.py --install --offline "/path/to/verified-files"
```

To return to two readers, run the following. Disabling leaves the verified assets on disk. Re-enable with `--install`.

```sh
/usr/bin/python3 -I -B Pane/setup_third_reader.py --disable
```

## What gets installed

| Per-user location | Purpose |
| --- | --- |
| `~/Library/Application Support/LocalTable/` | Python helper, Swift worker, OCR data, local web resources, and private identity |
| `~/Library/LaunchAgents/local.gguidi.LocalTable.plist` | Starts the helper when you sign in |
| `~/Library/Containers/com.microsoft.Excel/Data/Documents/wef/LocalTable.xml` | Registers the ribbon button and pane with Excel |

The add-in requests `ReadWriteDocument` to read the worksheet selection, check the destination, insert values, and restore the last insert. The helper listens on `127.0.0.1:43827`. No router configuration or external port is needed. Keep the generated XML, token, private key, and full pane URL private. See [security and privacy](../SECURITY.md).

### Make a personal offline installer

After staging, package the verified runtime for your own use.

```sh
/usr/bin/python3 -I -B Pane/package.py
```

Expand `dist/LocalTable-Mac.zip` and keep its contents together. Run **Install Sidebar.command** in that folder. The target Mac still needs compatible Excel, macOS, and Apple’s arm64 Python 3.9. The ZIP contains the two-reader runtime and a setup script for the optional reader. It omits your certificate, token, and the optional model. Keep this build private. See [third-party terms](../THIRD_PARTY_NOTICES.md).

## Update

Save work and quit Excel. **Homebrew** manages the packaged files. Run `localtable install` after upgrading to refresh the copy registered with Excel.

```sh
brew update
brew upgrade gioguidi/tap/localtable && localtable install
```

For a **manual installation** from a clean clone on `main`, run the following from the project folder.

```sh
git pull --ff-only
./Pane/stage.sh && ./Install\ Sidebar.command
```

For a tagged checkout or source ZIP, get the desired [release](https://github.com/gioguidi/LocalTable/releases) in a fresh folder and repeat the build and install steps. A normal upgrade keeps the existing identity, certificate, and optional third reader. Check the sample after reopening Excel.

If setup stops during registration, rerun the same installer. It can restore the previous registration before retrying. If you saw **Sidebar registered**, the remaining step is verification. Run `localtable check` or the [manual check](#troubleshooting). First-time setup can take several minutes while macOS prepares Vision. The installer checks progress using a built-in picture and leaves your clipboard alone.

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

It unloads the helper, removes the matching certificate and trust, and moves matching installation files to Trash. Your source checkout and workbooks remain intact. The trashed support folder contains private files. For certificate renewal, remove and reinstall, then re-enable the optional reader if desired.

## Troubleshooting

| Symptom | What to do |
| --- | --- |
| `brew` is missing | See [Homebrew installation](https://brew.sh) or use the [manual source build](#build-and-install) |
| `localtable` is missing after a build | Check `brew list --versions gioguidi/tap/localtable`. If installed, run `"$(brew --prefix gioguidi/tap/localtable)/bin/localtable" install` |
| Setup pauses while preparing recognition | Let the first sample finish. Avoid running multiple installs or checks together. If the final sample check timed out, wait for Vision to finish preparing, then run `localtable check` once |
| “Missing files” | Confirm you are in the project root. Run `./Pane/stage.sh` successfully before the installer |
| Incompatible Python or architecture | Run the preflight above in a native Terminal session. The current wheels require arm64 and Python 3.9. Avoid substituting a different interpreter |
| Download or checksum error | Check the network and retry staging. Never bypass a checksum. A managed network may block a dependency host |
| LocalTable is absent from Home | Quit Excel completely, reopen a workbook, then check **Home → Add-ins**. If your organization disallows sideloading, ask its administrator |
| Blank pane or certificate warning | Check the helper below. Renew an expired certificate by removing and reinstalling. Never accept an unrelated certificate |
| Insert disabled or blocked | Open the pane in Excel, select one empty cell in a writable sheet, and check the full destination for formulas and merged cells |
| Wrong decimal separator | Select **US**, **Italian**, or **Keep as text** in the preview. Use **Undo** before retrying an existing import |
| Partial image or PDF | Crop to one table including its headers. For scanned PDFs, capture each page separately. Skipped pages stop automatic insertion |
| A large table fails | Limit an import to 30,000 cells. For formatting or highlighting, use blocks of up to 2,000 cells. Fit widths supports up to 128 columns |

Check the installation using the bundled example, without opening a workbook or reading the clipboard. For Homebrew, run `localtable check`. For a source checkout, run the following.

```sh
/usr/bin/python3 -I -B Pane/check_install.py "$HOME/Library/Application Support/LocalTable"
```

For a reproducible bug, follow the [contribution guide](../CONTRIBUTING.md). Please use invented examples and exclude all private installation files.
