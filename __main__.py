"""PDF MetaClean — strip sensitive metadata before sharing PDFs."""
import io
from pypdf.errors import PyPdfError
import sys
import argparse
from pathlib import Path

from pypdf import PdfReader, PdfWriter

if __package__:
    from ._version import __version__
else:
    from _version import __version__


def save_output(source: Path, target: Path, data: bytes) -> None:
    """Never overwrite a prior copy. Replace originals only after a complete write."""
    import os
    from tempfile import NamedTemporaryFile

    if source != target:
        with target.open("xb") as stream:
            stream.write(data)
        return
    if source.is_symlink():
        raise ValueError("refusing to replace a symlink")
    temp = NamedTemporaryFile(dir=target.parent, delete=False)
    staged = Path(temp.name)
    try:
        with temp:
            temp.write(data)
            temp.flush()
            os.fsync(temp.fileno())
        staged.chmod(source.stat().st_mode & 0o777)
        staged.replace(target)
    finally:
        staged.unlink(missing_ok=True)


def audit(path: Path) -> dict:
    reader = PdfReader(io.BytesIO(path.read_bytes()))
    meta = dict(reader.metadata or {})
    if "/Metadata" in reader.root_object:
        meta["XMP"] = "document metadata stream present"
    return {
        "pages": len(reader.pages),
        "metadata": {k: str(v) for k, v in meta.items()} if meta else {},
        "has_metadata": bool(meta),
    }


def clean(path: Path, out: Path) -> dict:
    source = path.read_bytes()
    original = len(source)
    reader = PdfReader(io.BytesIO(source))
    if reader.is_encrypted:
        raise ValueError("encrypted PDFs are not supported")
    if "/Perms" in reader.root_object or any(
        field.get("/FT") == "/Sig" for field in (reader.get_fields() or {}).values()
    ):
        raise ValueError("refusing to rewrite a signed PDF or signature form")
    writer = PdfWriter(clone_from=reader)
    writer.metadata = None
    writer.xmp_metadata = None
    writer.compress_identical_objects(remove_duplicates=False, remove_unreferenced=True)
    buf = io.BytesIO()
    writer.write(buf)
    verified = PdfReader(io.BytesIO(buf.getvalue()), strict=True)
    if verified.metadata or "/Metadata" in verified.root_object or len(verified.pages) != len(reader.pages):
        raise ValueError("verification of the rewritten PDF failed")
    save_output(path, out, buf.getvalue())

    result = out.stat().st_size
    return {"cleaned": True, "input_bytes": original, "output_bytes": result, "saved_bytes": original - result}


def fmt(v: int) -> str:
    return f"{v} B" if v < 1024 else f"{v/1024:.1f} KB"


def self_check() -> int:
    import tempfile

    from pypdf import PdfWriter

    buf = io.BytesIO()
    w = PdfWriter()
    w.add_blank_page(width=595, height=842)
    w.add_metadata({"/Author": "Sensitive Name", "/Title": "secret"})
    w.write(buf)

    with tempfile.TemporaryDirectory() as d:
        src = Path(d) / "in.pdf"
        out = Path(d) / "out.pdf"
        src.write_bytes(buf.getvalue())
        res = clean(src, out)
        assert res["cleaned"]
        assert "/Author" not in out.read_bytes().decode("latin-1"), "Author metadata survived"
        check = audit(out)
        assert not check["has_metadata"], f"Metadata remained: {check['metadata']}"
        assert check["pages"] == 1, "Page count changed"

        # in-place: out is path, so the input size must be read before writing
        ip = Path(d) / "inplace.pdf"
        ip.write_bytes(buf.getvalue())
        res2 = clean(ip, ip)
        assert res2["saved_bytes"] == len(buf.getvalue()) - ip.stat().st_size
        assert not audit(ip)["has_metadata"]
    print("self-check OK: metadata stripped, page preserved")
    return 0


def report_to_email(message: str):
    import webbrowser
    from urllib.parse import quote

    subject = "[TOOL-REPORT] pdf-metaclean bug or issue"
    webbrowser.open(f"mailto:8odd.studios8@gmail.com?subject={quote(subject)}&body={quote(message)}")


def main():
    parser = argparse.ArgumentParser(
        prog="pdf-metaclean",
        description="Remove sensitive metadata from PDF files. Print-audit a file or clean it in place.",
    )
    parser.add_argument("file", nargs="*", help="PDF file(s) to audit or clean")
    parser.add_argument("--self-check", action="store_true", help="Run internal correctness check")
    output_mode = parser.add_mutually_exclusive_group()
    output_mode.add_argument("--clean", action="store_true", help="Write a cleaned copy as <name>_clean.pdf")
    output_mode.add_argument("--in-place", action="store_true", help="Overwrite the original after cleaning")
    parser.add_argument("--verbose", action="store_true", help="Show full metadata before cleaning")
    parser.add_argument("--report", action="store_true", help="Open a pre-filled email to report an issue")
    parser.add_argument("--version", action="version", version=f"PDF MetaClean {__version__}")
    args = parser.parse_args()

    if args.self_check:
        sys.exit(self_check())

    if not args.file:
        parser.error("at least one PDF file is required (or use --self-check)")

    failed = False
    for file_arg in args.file:
        p = Path(file_arg)
        if not p.exists():
            failed = True
            print(f"[SKIP] {p}: not found")
            continue
        if p.suffix.lower() != ".pdf":
            failed = True
            print(f"[SKIP] {p}: not a PDF")
            continue

        try:
            info = audit(p)
        except (OSError, ValueError, PyPdfError) as error:
            print(f"[ERROR] {p.name}: {error}", file=sys.stderr)
            failed = True
            continue
        print(f"\n=== {p.name} ===")
        print(f"  Pages: {info['pages']}  |  Size: {fmt(p.stat().st_size)}")

        if not info["has_metadata"]:
            print("  Metadata: none found", "  (already clean)" if args.clean else "")
            if args.clean and not args.in_place:
                out = p.with_name(p.stem + "_clean.pdf")
                try:
                    save_output(p, out, p.read_bytes())
                except (OSError, ValueError, PyPdfError) as error:
                    print(f"[ERROR] {p.name}: {error}", file=sys.stderr)
                    failed = True
                    continue
                print(f"  Cleaned copy written to {out.name} (no metadata to remove, size unchanged)")
            continue

        if args.verbose:
            print("  Metadata found:")
            for k, v in info["metadata"].items():
                print(f"    {k}: {v[:80]}")

        if args.clean or args.in_place:
            out_path = p if args.in_place else p.with_name(p.stem + "_clean.pdf")
            try:
                res = clean(p, out_path)
            except (OSError, ValueError, PyPdfError) as error:
                print(f"[ERROR] {p.name}: {error}", file=sys.stderr)
                failed = True
                continue
            print(f"  Cleaned -> {out_path.name} ({fmt(res['output_bytes'])}, {fmt(res['saved_bytes'])} saved)")
        else:
            fields = ", ".join(info["metadata"].keys()) or "(none printable)"
            print(f"  Metadata present: {fields}")
            print("  Use --clean to write a sanitized copy, or --in-place to overwrite.")

    if args.report:
        report_to_email(f"Files requested: {len(args.file)}. Errors: {failed}. Share a synthetic example only.")
        print("\n  Requested an email draft. Review it before sending.")

    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
