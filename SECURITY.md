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

The build fetches pinned dependencies over HTTPS and verifies their hashes. Optional model setup is separate. The installed sidebar uses local files and receives updates when you rebuild and reinstall. Review [dependency notices](THIRD_PARTY_NOTICES.md) and [installation details](docs/INSTALL.md) before distributing any derived build.
