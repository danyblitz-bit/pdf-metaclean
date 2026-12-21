import runpy
import tempfile
import unittest
from pathlib import Path

app = runpy.run_path(str(Path(__file__).with_name("__main__.py")))

import io
from pypdf import PdfReader, PdfWriter


class DocumentTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.src = Path(folder.name) / "in.pdf"
        self.out = self.src.with_name("out.pdf")
        writer = PdfWriter()
        writer.add_blank_page(150, 100)
        writer.add_outline_item("Navigation", 0)
        writer.metadata = None
        writer.xmp_metadata = b'<x:xmpmeta xmlns:x="adobe:ns:meta/">private-xmp</x:xmpmeta>'
        writer.write(str(self.src))

    def test_xmp_only_is_not_reported_clean(self):
        self.assertTrue(app["audit"](self.src)["has_metadata"])

    def test_preserve_outline_and_remove_hidden_stream(self):
        app["clean"](self.src, self.out)
        document = PdfReader(io.BytesIO(self.out.read_bytes()), strict=True)
        self.assertEqual(document.outline[0].title, "Navigation")
        self.assertNotIn(b"private-xmp", self.out.read_bytes())
        self.assertFalse(app["audit"](self.out)["has_metadata"])

    def test_copy_cannot_replace_existing_file(self):
        self.out.write_bytes(b"keep")
        with self.assertRaises(FileExistsError):
            app["clean"](self.src, self.out)
        self.assertEqual(self.out.read_bytes(), b"keep")

    def test_invalid_input_never_replaces_original(self):
        from pypdf.errors import PdfReadError

        self.src.write_bytes(b"bad")
        with self.assertRaises(PdfReadError):
            app["clean"](self.src, self.src)
        self.assertEqual(self.src.read_bytes(), b"bad")

    def test_in_place_failure_retains_the_original(self):
        from unittest.mock import patch

        before = self.src.read_bytes()
        with patch.object(Path, "replace", side_effect=PermissionError), self.assertRaises(PermissionError):
            app["clean"](self.src, self.src)
        self.assertEqual(self.src.read_bytes(), before)
        self.assertEqual(list(self.src.parent.iterdir()), [self.src])

    def test_report_omits_file_names_and_values(self):
        from unittest.mock import patch

        with patch("sys.argv", ["pdfmetaclean", str(self.src), "--verbose", "--report"]), \
                patch("webbrowser.open") as draft:
            app["main"]()
        self.assertNotIn(self.src.name, draft.call_args.args[0])
        self.assertNotIn("XMP", draft.call_args.args[0])
