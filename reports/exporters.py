import csv
import html
from pathlib import Path

from reports.locales import translate as t


def format_size(value, language="pt-BR"):
    value = max(0, float(value))
    for unit in ("B", "KB", "MB", "GB", "TB", "PB"):
        if value < 1024 or unit == "PB":
            rendered = f"{value:.1f}"
            if language in {"es", "fr", "de", "it", "ru"}:
                rendered = rendered.replace(".", ",")
            return f"{int(value)} B" if unit == "B" else f"{rendered} {unit}"
        value /= 1024


def _pdf_font(language):
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
    from reportlab.pdfbase.ttfonts import TTFont

    cid_fonts = {
        "zh-CN": "STSong-Light",
        "ja": "HeiseiMin-W3",
        "ko": "HYSMyeongJo-Medium",
    }
    if language in cid_fonts:
        font_name = cid_fonts[language]
        if font_name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(UnicodeCIDFont(font_name))
        return font_name

    font_path = r"C:\Windows\Fonts\arial.ttf"
    font_name = "AtlasReport_" + language.replace("-", "_")
    if Path(font_path).is_file():
        if font_name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(font_name, font_path))
        return font_name
    return "Helvetica"


def _pdf_text(value, language):
    text = str(value)
    if language in {"ar", "he"}:
        try:
            from bidi.algorithm import get_display
            if language == "ar":
                import arabic_reshaper
                text = arabic_reshaper.reshape(text)
            text = get_display(text)
        except ImportError:
            pass
    return html.escape(text)


def format_number(value, language="pt-BR"):
    rendered = f"{int(value):,}"
    if language in {"pt-BR", "es"}:
        return rendered.replace(",", ".")
    if language in {"fr", "de", "it", "ru"}:
        return rendered.replace(",", "\u202f")
    return rendered


def _spreadsheet_safe(value):
    text = str(value)
    # Prevent spreadsheet applications from treating filenames as formulas.
    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text
    return text


def export_csv(result, destination, language="pt-BR"):
    with open(destination, "w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream, delimiter=";")
        writer.writerow([t("name", language), t("path", language), t("folder", language), t("extension", language), t("size_bytes", language), t("size", language), t("modified", language)])
        for item in result.files:
            writer.writerow([
                _spreadsheet_safe(item["name"]),
                _spreadsheet_safe(item["path"]),
                _spreadsheet_safe(item["folder"]),
                _spreadsheet_safe(item["extension"]),
                item["size"],
                format_size(item["size"], language),
                item.get("modified", ""),
            ])


def export_html(result, destination, language="pt-BR"):
    summary = result.summary()
    rows = "".join(
        "<tr><td>{}</td><td class='path'>{}</td><td>{}</td><td>{}</td></tr>".format(
            html.escape(item["name"]), html.escape(item["path"]),
            html.escape(item["extension"]), format_size(item["size"], language))
        for item in result.files[:5000]
    )
    extensions = "".join(
        "<li><span>{}</span><strong>{}</strong></li>".format(html.escape(ext), format_size(size, language))
        for ext, size in sorted(summary["extensions"].items(), key=lambda pair: pair[1], reverse=True)
    )
    document = f"""<!doctype html>
<html lang="{html.escape(language)}" dir="{"rtl" if language in {"ar", "he"} else "ltr"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(t("report_title", language))}</title>
<style>
:root{{color-scheme:light;--bg:#f5f5f7;--surface:#fff;--text:#1d1d1f;--muted:#86868b;--blue:#007aff;--line:#e5e5ea}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font:14px -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}}
main{{max-width:1100px;margin:48px auto;padding:0 24px}}header{{margin-bottom:28px}}h1{{font-size:30px;letter-spacing:-.7px;margin:0 0 8px}}
small,.muted{{color:var(--muted)}}.cards{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}}
.card{{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:20px}}
.card span{{display:block;color:var(--muted);font-size:12px;margin-bottom:8px}}.card strong{{font-size:23px}}
section{{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:22px;margin-top:18px}}
h2{{font-size:17px;margin:0 0 14px}}ul{{list-style:none;padding:0;margin:0}}li{{display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid var(--line)}}
table{{width:100%;border-collapse:collapse}}th,td{{text-align:start;padding:11px 9px;border-bottom:1px solid var(--line);vertical-align:top}}
th{{font-size:11px;color:var(--muted);text-transform:uppercase}}td.path{{max-width:450px;overflow-wrap:anywhere}}
footer{{color:var(--muted);font-size:12px;margin:20px 0}}@media(max-width:700px){{.cards{{grid-template-columns:1fr}}main{{margin:24px auto}}}}
</style></head><body><main>
<header><h1>Atlas</h1><div class="muted">{html.escape(t("storage_report", language))}</div>
<small>{html.escape(result.root)} · {html.escape(result.scanned_at)}</small></header>
<div class="cards">
<div class="card"><span>{html.escape(t("analyzed_space", language))}</span><strong>{format_size(result.total_bytes, language)}</strong></div>
<div class="card"><span>{html.escape(t("files", language))}</span><strong>{format_number(len(result.files), language)}</strong></div>
<div class="card"><span>{html.escape(t("folders", language))}</span><strong>{format_number(result.folder_count, language)}</strong></div>
</div>
<section><h2>{html.escape(t("by_type", language))}</h2><ul>{extensions}</ul></section>
<section><h2>{html.escape(t("analyzed_files", language))}</h2><p class="muted">{html.escape(t("up_to_5000", language))}</p>
<table><thead><tr><th>{html.escape(t("name", language))}</th><th>{html.escape(t("location", language))}</th><th>{html.escape(t("type", language))}</th><th>{html.escape(t("size", language))}</th></tr></thead><tbody>{rows}</tbody></table>
</section><footer>{html.escape(t("generated_local", language))}</footer></main></body></html>"""
    Path(destination).write_text(document, encoding="utf-8")


def export_pdf(result, destination, language="pt-BR"):
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.units import mm
    except ImportError as exc:
        raise RuntimeError(t("reportlab_required", language)) from exc

    styles = getSampleStyleSheet()
    font_name = _pdf_font(language)
    rtl = language in {"ar", "he"}
    alignment = 2 if rtl else 0
    for style_name in ("Title", "Heading2", "BodyText"):
        styles[style_name].fontName = font_name
        styles[style_name].alignment = alignment
    small = ParagraphStyle("AtlasSmall", parent=styles["BodyText"], fontName=font_name, alignment=alignment, fontSize=7, leading=9)
    doc = SimpleDocTemplate(str(destination), pagesize=landscape(A4), rightMargin=13*mm,
                            leftMargin=13*mm, topMargin=13*mm, bottomMargin=13*mm)
    data = [[Paragraph(_pdf_text(t(key, language), language), small) for key in ("file", "location", "type", "size")]]
    for item in result.files[:1500]:
        data.append([
            Paragraph(_pdf_text(item["name"], language), small),
            Paragraph(_pdf_text(item["folder"], language), small),
            Paragraph(_pdf_text(item["extension"], language), small),
            format_size(item["size"], language),
        ])
    table = Table(data, repeatRows=1, colWidths=[62*mm, 130*mm, 24*mm, 27*mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F2F2F7")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1D1D1F")),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#E5E5EA")),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FAFAFC")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("PADDING", (0, 0), (-1, -1), 5),
        ("FONTNAME", (0, 0), (-1, -1), font_name),
        ("ALIGN", (0, 0), (-1, -1), "RIGHT" if rtl else "LEFT"),
    ]))
    story = [
        Paragraph(_pdf_text(t("report_title", language), language), styles["Title"]),
        Paragraph(_pdf_text(t("storage_report", language), language), styles["Heading2"]),
        Paragraph(_pdf_text(t("folder_label", language) + " " + result.root, language), styles["BodyText"]),
        Paragraph(_pdf_text(t("generated_at", language) + " " + result.scanned_at, language), styles["BodyText"]),
        Spacer(1, 10),
        Paragraph(_pdf_text(f"{format_number(len(result.files), language)} {t('files', language).lower()} · {format_number(result.folder_count, language)} {t('folders', language).lower()} · {format_size(result.total_bytes, language)}", language), styles["Heading2"]),
        Spacer(1, 8), table,
    ]
    doc.build(story)
