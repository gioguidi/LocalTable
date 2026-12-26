# Contributing to LocalTable

For setup, see [installation](docs/INSTALL.md). For the test commands and benchmark, see [development](docs/DEVELOPMENT.md).

## Report a recognition issue

Please start with a small invented table that reproduces the issue. Include the Mac architecture, macOS and Excel versions, LocalTable version, input type, number convention, and whether the optional reader is enabled. Show the expected and actual cells in plain text. Mention the warning and elapsed time if relevant.

Never attach a client document, real financial statement, personal workbook, clipboard dump, installation folder, or full task pane URL. For a security issue, use the [private reporting instructions](SECURITY.md).

## Submit a change

1. Fork the project and make a focused branch
2. Add a regression test. For image cases, use synthetic data and keep the expected grid separate from the recognition code
3. Run the relevant [checks](docs/DEVELOPMENT.md#development-checks). For accuracy changes, compare both benchmark groups on the same machine and report timing alongside errors and values left as text
4. Describe any new dependency, its license, and why it is needed. Keep acquisition separate from scanning. Pin and verify build downloads
5. Review the [README](README.md) with every change. Refresh the instructions, screenshots, limitations, and measured results when they change
6. Explain which checks used a real Excel workbook and which used a simulation. Keep generated builds, credentials, and private samples out of the pull request

Contributions to original LocalTable code are made under the [MIT license](LICENSE).
