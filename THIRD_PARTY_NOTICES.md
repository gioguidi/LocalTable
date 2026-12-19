# Third-party notices

The MIT license covers LocalTable’s original source. Third-party components retain their own licenses. This repository contains build scripts and attribution files. The scripts fetch the dependencies separately when building a local copy.

## Excel sidebar

[The Office.js setup script](Pane/office/prepare.sh) verifies the pinned `@microsoft/office-js` 2.0.0 archive and extracts the Excel modules unchanged, along with Microsoft’s license. [The local adapter](Pane/office/index.js) connects those modules to the sidebar. The Microsoft modules are absent from the source tree.

The package metadata lists MIT, but the archive contains separate [Microsoft Office JavaScript API library terms](https://github.com/OfficeDev/office-js/blob/release/LICENSE.md). Review the exact copy in `dist/pane/stage/public/office/LICENSE.md` before using or distributing a build. Keep generated installers and the staged library private. An MIT notice alone does not address Microsoft’s distribution conditions.

Microsoft [documents local references for internal use, development, and debugging](https://learn.microsoft.com/en-us/office/dev/add-ins/develop/referencing-the-javascript-api-for-office-library-from-its-cdn#api-versioning-and-backward-compatibility) and requires its CDN for Marketplace publication. Microsoft has no responsibility for LocalTable maintenance, updates, or support.

## Local image recognition

[The OCR build script](Pane/ocr_vendor/prepare.py) checks the downloads against pinned hashes. It copies the following packages’ license files and [additional library notices](Pane/ocr_vendor/licenses/NOTICES.txt) into `dist/pane/stage/ocr-vendor/licenses/` during staging.

| Component | Terms |
| --- | --- |
| [Pillow 13.0.0](https://pypi.org/project/pillow/13.0.0/) | MIT-CMU, with additional notices in the wheel |
| [tesserocr 2.13.0](https://pypi.org/project/tesserocr/2.13.0/) | MIT |
| [Tesseract 5.5.4](https://github.com/tesseract-ocr/tesseract/blob/5.5.4/LICENSE) and [tessdata_fast 4.1.0](https://github.com/tesseract-ocr/tessdata_fast/blob/4.1.0/LICENSE) English recognition data | [Apache License 2.0](Pane/ocr_vendor/licenses/Tesseract-and-tessdata_fast.txt) |
| Leptonica 1.87.0 | [Leptonica license](Pane/ocr_vendor/licenses/leptonica.txt) |

This software is based in part on the work of the Independent JPEG Group. See the [JPEG notices](Pane/ocr_vendor/licenses/jpeg.txt) and [IJG acknowledgment](Pane/ocr_vendor/licenses/README.ijg).

## Optional VBA build

The [macro build script](Excel/build_addin.py) uses [pyOpenVBA 6.6.0](https://pypi.org/project/pyOpenVBA/6.6.0/) to create an Excel add-in from a template. Its [MIT license and copyright notice](Excel/build/pyOpenVBA-LICENSE.md) are included here. The [bootstrap script](Excel/build/bootstrap.sh) uses [uv 0.13.15](https://pypi.org/project/uv/0.13.15/) under the MIT or Apache 2.0 license. These tools are separate from the sidebar runtime.

## Table structure

[Microsoft Table Transformer v1.1 Fin](https://huggingface.co/microsoft/table-transformer-structure-recognition-v1.1-fin/tree/c8e8338b3aad32867e015e81a7a4fc48b4c955d1) is copyright Microsoft Corporation and licensed under the [MIT license](Tests/StructureModel/LICENSE.txt). LocalTable [exports the original weights to ONNX](Tests/StructureModel/README.md) without retraining. Homebrew and builds containing `table-structure-fin-v1.1.onnx` include the license in `dist/pane/stage/ocr-vendor/licenses/TableTransformer-MIT.txt`. The model shares the third reader’s ONNX Runtime.

## Optional third reader

The [separate installer](Pane/setup_third_reader.py) verifies the model, license, and wheels against pinned SHA-256 hashes. Homebrew bundles these files. For source builds and personal ZIPs, the reader setup and packaging commands can explicitly fetch them or load them from a local folder. The source repository omits these files. Registration and scanning use only local files.

- [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) English PP-OCRv5 mobile text recognition model, ONNX export from [RapidOCR](https://rapidai.github.io/RapidOCRDocs/latest/en/model_licenses/), Apache 2.0. See the installed `PaddleOCR-LICENSE.txt`
- [ONNX Runtime 1.32.0](https://pypi.org/project/onnxruntime/1.32.0/), MIT, Microsoft and contributors. The wheel includes its license and third-party notices
- [NumPy 2.5.5](https://pypi.org/project/numpy/2.5.5/), BSD-3-Clause, NumPy Developers and additional bundled licenses in the wheel
