import csv
import html
from pathlib import Path


def format_size(value):
    value = max(0, float(value))
    for unit in ("B", "KB", "MB", "GB", "TB", "PB"):
        if value < 1024 or unit == "PB":
            return f"{int(value)} B" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024


def _spreadsheet_safe(value):
    text = str(value)
    # Prevent spreadsheet applications from treating filenames as formulas.
    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text
    return text


def export_csv(result, destination):
    with open(destination, "w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream, delimiter=";")
        writer.writerow(["Nome", "Caminho", "Pasta", "Extensão", "Tamanho (bytes)", "Tamanho", "Modificado"])
        for item in result.files:
            writer.writerow([
                _spreadsheet_safe(item["name"]),
                _spreadsheet_safe(item["path"]),
                _spreadsheet_safe(item["folder"]),
                _spreadsheet_safe(item["extension"]),
                item["size"],
                format_size(item["size"]),
                item.get("modified", ""),
            ])


def export_html(result, destination):
    summary = result.summary()
    rows = "".join(
        "<tr><td>{}</td><td class='path'>{}</td><td>{}</td><td>{}</td></tr>".format(
            html.escape(item["name"]), html.escape(item["path"]),
            html.escape(item["extension"]), format_size(item["size"]))
        for item in result.files[:5000]
    )
    extensions = "".join(
        "<li><span>{}</span><strong>{}</strong></li>".format(html.escape(ext), format_size(size))
        for ext, size in sorted(summary["extensions"].items(), key=lambda pair: pair[1], reverse=True)
    )
    document = f"""<!doctype html>
<html lang="pt-br"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Atlas · Relatório</title>
<style>
:root{{color-scheme:light;--bg:#f5f5f7;--surface:#fff;--text:#1d1d1f;--muted:#86868b;--blue:#007aff;--line:#e5e5ea}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font:14px -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}}
main{{max-width:1100px;margin:48px auto;padding:0 24px}}header{{margin-bottom:28px}}h1{{font-size:30px;letter-spacing:-.7px;margin:0 0 8px}}
small,.muted{{color:var(--muted)}}.cards{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}}
.card{{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:20px}}
.card span{{display:block;color:var(--muted);font-size:12px;margin-bottom:8px}}.card strong{{font-size:23px}}
section{{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:22px;margin-top:18px}}
h2{{font-size:17px;margin:0 0 14px}}ul{{list-style:none;padding:0;margin:0}}li{{display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid var(--line)}}
table{{width:100%;border-collapse:collapse}}th,td{{text-align:left;padding:11px 9px;border-bottom:1px solid var(--line);vertical-align:top}}
th{{font-size:11px;color:var(--muted);text-transform:uppercase}}td.path{{max-width:450px;overflow-wrap:anywhere}}
footer{{color:var(--muted);font-size:12px;margin:20px 0}}@media(max-width:700px){{.cards{{grid-template-columns:1fr}}main{{margin:24px auto}}}}
</style></head><body><main>
<header><h1>Atlas</h1><div class="muted">Relatório de armazenamento</div>
<small>{html.escape(result.root)} · {html.escape(result.scanned_at)}</small></header>
<div class="cards">
<div class="card"><span>Espaço analisado</span><strong>{format_size(result.total_bytes)}</strong></div>
<div class="card"><span>Arquivos</span><strong>{len(result.files):,}</strong></div>
<div class="card"><span>Pastas</span><strong>{result.folder_count:,}</strong></div>
</div>
<section><h2>Distribuição por tipo</h2><ul>{extensions}</ul></section>
<section><h2>Arquivos analisados</h2><p class="muted">Exibindo até 5.000 registros.</p>
<table><thead><tr><th>Nome</th><th>Local</th><th>Tipo</th><th>Tamanho</th></tr></thead><tbody>{rows}</tbody></table>
</section><footer>Gerado localmente pelo Atlas. Nenhum arquivo foi alterado.</footer></main></body></html>"""
    Path(destination).write_text(document, encoding="utf-8")


def export_pdf(result, destination):
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.units import mm
    except ImportError as exc:
        raise RuntimeError("Para exportar PDF, instale a dependência reportlab.") from exc

    styles = getSampleStyleSheet()
    small = ParagraphStyle("AtlasSmall", parent=styles["BodyText"], fontSize=7, leading=9)
    doc = SimpleDocTemplate(destination, pagesize=landscape(A4), rightMargin=13*mm,
                            leftMargin=13*mm, topMargin=13*mm, bottomMargin=13*mm)
    data = [["Arquivo", "Local", "Tipo", "Tamanho"]]
    for item in result.files[:1500]:
        data.append([
            Paragraph(html.escape(item["name"]), small),
            Paragraph(html.escape(item["folder"]), small),
            Paragraph(html.escape(item["extension"]), small),
            format_size(item["size"]),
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
    ]))
    story = [
        Paragraph("Atlas · Relatório de armazenamento", styles["Title"]),
        Paragraph("Pasta: " + html.escape(result.root), styles["BodyText"]),
        Paragraph("Gerado em: " + html.escape(result.scanned_at), styles["BodyText"]),
        Spacer(1, 10),
        Paragraph(f"{len(result.files)} arquivos · {result.folder_count} pastas · {format_size(result.total_bytes)}", styles["Heading2"]),
        Spacer(1, 8), table,
    ]
    doc.build(story)
