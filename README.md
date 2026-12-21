# PDF MetaClean

Remove sensitive metadata from PDF files before you share them. One command, three modes.

## Why

A PDF exported from your business software can silently carry your **name, company, software, and even editing timestamps** — freelancers leak their identity this way all the time. This tool targets document-level information and XMP.

## Install & Run

```bash
pip install pdf-metaclean

# Inspect what's hidden in a PDF
pdfmetaclean report.pdf

# See the full metadata list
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

## What the current source checks

The cleaner removes the PDF document information dictionary and catalog XMP with pypdf. It reopens the output and checks the page count and these two metadata locations before saving. Text, annotations, attachments and metadata inside embedded images can still identify people. Review the content separately.

Use a copy first. The tool refuses to overwrite an existing output copy and skips rewriting encrypted files or documents with detected signature fields. Preserve your originals. Installed releases can differ from this source.

## Support the Project

PDF MetaClean is free and open source. Like it?

- [Get your site audited — €49](https://danyblitz.gumroad.com/l/jsuyla) — I run the audit and send you the fixes
- [Buy me a coffee](https://danyblitz.gumroad.com/l/hrvpiu) — one-time support

## Report a bug

[Open an issue](https://github.com/danyblitz-bit/pdf-metaclean/issues/new/choose) with your version, operating system, reproduction steps and the expected and actual results. Use a synthetic example. Keep personal files, configurations, tokens and sensitive logs out of public reports.

## License

MIT