# Release history

## 1.5.0

- Start the clipboard snapshot immediately. Use the content delivered by ⌘V and never reread the clipboard for a retry
- Validate Excel values separately for each table, currency, and unit. Flag mixed percentages, ambiguous scales, and numbers left as text. Preserve rounding allowances and redacted blanks
- Check every stacked table before insertion. Show the affected tables and ask before keeping unresolved warnings
- Reject inconsistent copied amounts and footnotes that could change a number. Improve hidden-row alignment, PDF totals, and page-specific previews
- Pause automatic writes for misleading inherited formats and guard insertion and Undo against overlapping edits
- Keep the last working sidebar until startup checks pass. Recover from damaged certificates, renew expiring ones during setup, and preserve optional reader preferences
- Move to arm64 CPython 3.13 and refreshed OCR libraries. Sign release source checksums, verify installed files against the package, and test clean installation, upgrade, and rollback on macOS

Save your work, quit Excel, and run `brew upgrade gioguidi/tap/localtable && localtable install`. Homebrew installs Python 3.13. An existing optional third reader needs two updated libraries during migration, including when disabled. See the [installation guide](docs/INSTALL.md) for offline upgrades. Reopen Excel after setup.

## 1.4.1

- Pause Auto-insert for conflicting figures or ambiguous separators, even when a retry favors one reading
- Recheck the actual Excel values after edits and number format changes, including every table in a stacked import. Keep rounding allowances and skip year headings
- Preserve arithmetic warnings when reusing corrected labels, and avoid treating mixed decimal conventions as evidence for rescaling a percentage
- Respect clipboard fragment boundaries and hidden cells. Use image fallback for PDF text whose visibility or column placement cannot be verified
- Protect formulas changed between insertion and readback from Undo
- Recover interrupted registration on retry, verify the installed release, login helper, and certificate, and report progress during Vision preparation

For Homebrew upgrades, save your work, quit Excel, and run `brew upgrade gioguidi/tap/localtable && localtable install`. Reopen Excel after setup. See the [update guide](docs/INSTALL.md#update).

## 1.4.0

First public source release for Excel on Apple silicon Macs.

- Added direct imports for copied tables, tab-separated cells, and supported PDF text
- Added optional local PP-OCRv5 checks for disputed readings and expanded rounding-aware financial checks
- Added Ready, Check, and Review needed states, optional yellow worksheet highlights, and stricter automatic insertion checks
- Added approximate source formatting, optional column sizing, per-session label corrections, and one guarded Undo
- Included synthetic benchmarks, a screenshot walkthrough, and a [source installation guide](docs/INSTALL.md)

### Known limitations

Windows and Intel Macs are unsupported. Complex PDFs may require a screenshot. Recognition errors can remain even when readers agree. The public release contains source and build scripts. The private installer and optional model are built or fetched separately.
