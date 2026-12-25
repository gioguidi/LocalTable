# Security and privacy

## Report a vulnerability

Use [GitHub private vulnerability reporting](https://github.com/gioguidi/LocalTable/security/advisories/new) to contact the repository maintainer. Include the version, impact, a minimal synthetic example, and any relevant configuration. Please keep vulnerability details out of public issues. Never send live tokens, certificates, actual workbook data, or personal screenshots.

## Local data handling

- LocalTable reads a clipboard snapshot when you request it. Image processing, text extraction, and number conversion run on the Mac. The helper does not save a scan history or log request bodies
- The pending preview, optional label corrections, and last insert record can contain document data in the open pane. Close the pane to end that session. Clearing a preview alone does not undo a write or clear the system clipboard
- The Excel add-in has document read/write permission. A loopback service checks the local origin and installation token on processing requests. Its web resources are restricted by a content security policy
- The per-user certificate, token, manifest, and full task pane address are private. Local software with access to your user files can potentially read them. Remove and reinstall if you suspect exposure
- Excel, operating system services, backup tools, and clipboard managers may synchronize data independently. Check those settings when working with confidential material

## Build and update

Starting with 1.5.0, release tags include a signed SHA-256 inventory of the source files. The release key is separate from the local HTTPS certificate. Its public key file has SHA-256 fingerprint `1be714bda045f5d827ea4079fba4ceb968f7a16668d479a246eddf4afa09e2da`. Keep an independently trusted copy of that fingerprint and the [verification script](script/verify_source.sh). An untrusted download cannot establish its own authenticity.

Homebrew checks the source archive, pinned key, signature, and source files before building. For a manual build, use a trusted copy of the verifier in a clean release directory. The inventory covers the tracked source, excluding the inventory itself and its detached signature. Use a fresh directory so local build caches cannot affect results.

Build downloads have pinned digests. The installer checks the staged runtime file inventory and compares the installed copy against the local package. This catches drift after compilation. The compiled Swift worker varies by build environment. The source signature does not attest to the local compiler or machine.

The optional reader has a separate pinned file inventory. Setup, helper startup with the reader enabled, and `localtable check` verify the installed libraries and model locally. The helper keeps a fingerprint of verified file metadata in memory and repeats the full check on changes. The worker checks the fingerprint before importing native libraries and hashes the model itself. A failed helper check disables the optional reader for affected scans and pauses automatic image insertion. These checks help detect drift. They cannot protect a compromised user account or changes to the verifier itself.

When available, the [financial layout model](Tests/StructureModel/README.md) runs in an isolated child process using the same verified libraries. Its SHA-256 is part of the signed source. Staging checks the model and license, and the child checks the bytes again before loading them. Both readers disable ONNX Runtime telemetry before importing the library. Disabling the third reader turns off both model paths.

The sidebar does not make periodic update requests. Reinstall after upgrading the package. Run `localtable check` to verify the registered helper, serving files, and a sample import. Review [dependency notices](THIRD_PARTY_NOTICES.md) and [installation details](docs/INSTALL.md) before distributing any derived build.


## Maintainer checks before signing

The [release check](script/security_check.py) uses authenticated, read-only GitHub requests. It lists open code and secret scanning alerts, checks code quality findings where available, verifies the pinned Actions revision, and queries GitHub's reviewed advisories for nine dependency pins. It reports unavailable Code Quality separately. It never prints secret values or sends workbook contents, images, or local OCR results.

The pinned Pillow 13.0.0 wheel has an [ImageMath advisory](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9). Starting in 2.6, the OCR package omits both `ImageMath` and its native extension. The [package check](Pane/ocr_vendor/check.py) rejects either module before loading vendor code. The release check reports this advisory and its withdrawn duplicate. It requires another review if the pinned version, advisory severity, extraction code, or package guard changes. This mitigation only covers the LocalTable runtime. It does not update other Python installations.

The check runs on the publishing Mac before signing. It has no scheduler, mailing list, issue creation, or AI Scan trigger. Users of the installed sidebar do not need GitHub credentials. Existing GitHub account and repository notification settings are independent. The advisory search covers the explicit Python, Office.js, and GitHub Actions pins. It does not establish the safety of bundled native libraries, model weights, or the host system. See the [release checklist](docs/DEVELOPMENT.md#release-checklist).
