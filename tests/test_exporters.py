import csv
import os
import tempfile
import threading
import unittest
from importlib.util import find_spec
from pathlib import Path

from core.scanner import scan_folder
from reports.exporters import export_csv, export_html, export_pdf


class ExportTests(unittest.TestCase):
    def test_csv_and_html_exports(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "example.txt").write_text("Atlas test", encoding="utf-8")
            result = scan_folder(folder, threading.Event())
            csv_path = os.path.join(folder, "report.csv")
            html_path = os.path.join(folder, "report.html")
            export_csv(result, csv_path)
            export_html(result, html_path)
            self.assertGreater(os.path.getsize(csv_path), 0)
            with open(html_path, encoding="utf-8") as stream:
                self.assertIn("Relatório de armazenamento", stream.read())

    def test_csv_formula_injection_is_neutralized(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "=danger.txt").write_text("x", encoding="utf-8")
            result = scan_folder(folder, threading.Event())
            target = os.path.join(folder, "safe.csv")
            export_csv(result, target)
            with open(target, encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.reader(stream, delimiter=";"))
            self.assertTrue(rows[1][0].startswith("'="))

    def test_html_escapes_file_names(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "a&b.txt").write_text("x", encoding="utf-8")
            result = scan_folder(folder, threading.Event())
            target = os.path.join(folder, "report.html")
            export_html(result, target)
            with open(target, encoding="utf-8") as stream:
                content = stream.read()
            self.assertIn("a&amp;b.txt", content)
            self.assertNotIn("a&b.txt", content)

    def test_pdf_export_when_dependency_is_available(self):
        if find_spec("reportlab") is None:
            self.skipTest("ReportLab não está instalado")
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "example.txt").write_text("Atlas test", encoding="utf-8")
            result = scan_folder(folder, threading.Event())
            pdf_path = os.path.join(folder, "report.pdf")
            export_pdf(result, pdf_path)
            self.assertGreater(os.path.getsize(pdf_path), 0)


if __name__ == "__main__":
    unittest.main()
