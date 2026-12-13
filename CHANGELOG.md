# Release history

## 1.4.0

First public source release for Excel on Apple silicon Macs.

- Added direct imports for copied tables, tab-separated cells, and supported PDF text
- Added optional local PP-OCRv5 checks for disputed readings and expanded rounding-aware financial checks
- Added Ready, Check, and Review needed states, optional yellow worksheet highlights, and stricter automatic insertion checks
- Added approximate source formatting, optional column sizing, per-session label corrections, and one guarded Undo
- Included synthetic benchmarks, a screenshot walkthrough, and a [source installation guide](docs/INSTALL.md)

### Known limitations

Windows and Intel Macs are unsupported. Complex PDFs may require a screenshot. Recognition errors can remain even when readers agree. The public release contains source and build scripts. The private installer and optional model are built or fetched separately.
