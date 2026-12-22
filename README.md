# PDF MetaClean

Remove sensitive metadata from PDF files before you share them. One command, three modes.

## Why

A PDF exported from your business software can silently carry your **name, company, software, and even editing timestamps** — freelancers leak their identity this way all the time. This tool targets document-level information and XMP.

## Install and run

[Download the Windows x64 executable](https://github.com/danyblitz-bit/pdf-metaclean/releases/latest/download/pdf-metaclean.exe) or use [Scoop](https://github.com/danyblitz-bit/scoop-bucket). The portable file runs directly as `pdf-metaclean.exe`. Package managers provide the shorter `pdfmetaclean` command.

On macOS or Linux with [Homebrew](https://github.com/danyblitz-bit/homebrew-tap), run `brew install danyblitz-bit/tap/pdf-metaclean`.

To install the Python package from [this release](https://github.com/danyblitz-bit/pdf-metaclean/releases/tag/v1.0.2), run the following command in a virtual environment.

```sh
python -m pip install https://github.com/danyblitz-bit/pdf-metaclean/releases/download/v1.0.2/pdf_metaclean-1.0.2-py3-none-any.whl
```

### Examples

```sh
pdfmetaclean --version

# Inspect what's hidden in a PDF
pdfmetaclean report.pdf

# Inspect document metadata
pdfmetaclean report.pdf --verbose

# Write a sanitized copy
pdfmetaclean report.pdf --clean
# -> report_clean.pdf

# Overwrite the original
pdfmetaclean report.pdf --in-place

# Verify the tool works on your machine
pdfmetaclean --self-check
```

## Options

| Flag | Description |
|------|-------------|
| `--clean` | Write cleaned copy as `<name>_clean.pdf` |
| `--in-place` | Overwrite the original file after cleaning |
| `--verbose` | List all metadata found before cleaning |
| `--self-check` | Run a built-in correctness test |

## What the cleaner checks

The cleaner removes the PDF document information dictionary and catalog XMP with pypdf. It reopens the output and checks the page count and these two metadata locations before saving. Text, annotations, attachments and metadata inside embedded images can still identify people. Review the content separately.

Use a copy first. The tool refuses to overwrite an existing output copy and skips rewriting encrypted files or documents with detected signature fields. Preserve your originals.

## Report a bug

[Open an issue](https://github.com/danyblitz-bit/pdf-metaclean/issues/new/choose) with your version, operating system, reproduction steps and the expected and actual results. Use a synthetic example. Keep personal files, configurations, tokens and sensitive logs out of public reports.

## License

MIT
