import csv
import os
import tempfile
import threading
import unittest
from importlib.util import find_spec
from pathlib import Path

from core.scanner import scan_folder
from reports.exporters import _pdf_text, export_csv, export_html, export_pdf, format_number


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

    def test_localized_csv_headers(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "example.txt").write_text("Atlas test", encoding="utf-8")
            result = scan_folder(folder, threading.Event())
            target = os.path.join(folder, "report-es.csv")
            export_csv(result, target, language="es")
            with open(target, encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.reader(stream, delimiter=";"))
            self.assertEqual(rows[0][:4], ["Nombre", "Ruta", "Carpeta", "Extensión"])

    def test_localized_html_and_rtl_direction(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "example.txt").write_text("Atlas test", encoding="utf-8")
            result = scan_folder(folder, threading.Event())
            target = os.path.join(folder, "report-ar.html")
            export_html(result, target, language="ar")
            with open(target, encoding="utf-8") as stream:
                content = stream.read()
            self.assertIn('<html lang="ar" dir="rtl">', content)
            self.assertIn("تقرير التخزين", content)

    def test_locale_number_formatting(self):
        self.assertEqual(format_number(1234567, "pt-BR"), "1.234.567")
        self.assertEqual(format_number(1234567, "en"), "1,234,567")
        self.assertEqual(format_number(1234567, "fr"), "1 234 567")

    def test_arabic_pdf_text_is_shaped_and_reordered(self):
        if find_spec("arabic_reshaper") is None or find_spec("bidi") is None:
            self.skipTest("Arabic shaping dependencies are not installed")
        source = "تقرير التخزين"
        self.assertNotEqual(_pdf_text(source, "ar"), source)

    def test_pdf_export_with_non_latin_languages(self):
        if find_spec("reportlab") is None:
            self.skipTest("ReportLab não está instalado")
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "example.txt").write_text("Atlas test", encoding="utf-8")
            result = scan_folder(folder, threading.Event())
            for language in ("zh-CN", "ja", "ko", "ar", "he"):
                target = Path(folder, f"report-{language}.pdf")
                export_pdf(result, target, language=language)
                self.assertGreater(target.stat().st_size, 0)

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
