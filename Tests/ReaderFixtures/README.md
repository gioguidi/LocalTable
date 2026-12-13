# LocalTable reader fixtures

We generated all ten images for LocalTable using synthetic financial data and macOS text rendering. They contain no private screenshots or workbook data. The three US account images repeat the same table at different sizes or with different borders. The cash, fund, and FX examples were generated after the initial seven to test the same image cleanup settings on fresh tables.

Run from the project root with the local sidebar helper already running.

```sh
/usr/bin/python3 -I -B Pane/verify_readers.py "$HOME/Library/Application Support/LocalTable"
```

For a staged helper, pass its install directory and `--port PORT`. The script uses the directory's token and pinned certificate to send each PNG to the loopback helper. It reads the matching JSON locally for scoring. The engines never receive the expected answers or the renderer's geometry.

Each image has one table. The JSON `cells` field gives its original text, including blank cells. A match requires exact text in the right row and column before Excel number conversion. A flag means Vision and Tesseract returned different strings. Shared errors are identical wrong readings, which comparison alone cannot flag. The reports measure this synthetic dataset and are not a guarantee of accuracy on real images. The test verifies the service response and derives review counts. Browser tests cover actual highlights and review controls.
