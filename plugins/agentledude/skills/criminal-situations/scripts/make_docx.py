#!/usr/bin/env python3
"""Render a document description (JSON) into a .docx file using only the Python standard library.

Usage: python3 make_docx.py <document.json> <output.docx>

The JSON has a list of blocks, in order:
  {"type": "heading", "text": "고  소  장", "size": 22, "align": "center"}        # bold; size in pt (default 14)
  {"type": "paragraph", "text": "...", "align": "both", "indent": true,
   "bold": false, "underline": false, "size": 12, "box": false, "color": "0055CC"}
  {"type": "paragraph", "runs": [{"text": "증 제1호증", "bold": true}, {"text": " 등기부등본"}]}
  {"type": "table", "header": ["순번", "증거번호", "내용"], "rows": [["1", "증 제1호증", "..."]], "widths": [10, 25, 65]}
  {"type": "pagebreak"}
  {"type": "spacer", "lines": 3}
Text may contain "\n" for line breaks. align: left | center | right | both (justified).
Top-level options: "font" (default "Batang"), "size" (default 12), "lineSpacing" (default 1.7),
"pageNumbers" (default true, "n/N" centered in the footer).

The script reads and writes local files only. It does not use the network or start other programs.
"""

import json
import sys
import zipfile
from xml.sax.saxutils import escape

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" ' \
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'

# A4, margins 25/20/25/25 mm (1 mm = 56.7 twips)
PAGE = '<w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1417" w:right="1417" w:bottom="1134" w:left="1417" w:header="709" w:footer="567" w:gutter="0"/>'
ALIGN = {"left": "left", "center": "center", "right": "right", "both": "both", "justify": "both"}


def run(text, bold=False, underline=False, size=None, color=None):
    props = ""
    if bold:
        props += "<w:b/>"
    if underline:
        props += '<w:u w:val="single"/>'
    if color:
        props += f'<w:color w:val="{escape(color)}"/>'
    if size:
        props += f'<w:sz w:val="{int(size * 2)}"/><w:szCs w:val="{int(size * 2)}"/>'
    parts = []
    for i, line in enumerate(str(text).split("\n")):
        if i:
            parts.append("<w:br/>")
        parts.append(f'<w:t xml:space="preserve">{escape(line)}</w:t>')
    return f"<w:r>{'<w:rPr>' + props + '</w:rPr>' if props else ''}{''.join(parts)}</w:r>"


def paragraph(block, default_size):
    align = ALIGN.get(block.get("align", "both"), "both")
    ppr = f'<w:jc w:val="{align}"/>'
    if block.get("indent"):
        ppr += '<w:ind w:firstLine="400"/>'
    if block.get("box"):
        ppr = ('<w:pBdr><w:top w:val="single" w:sz="4" w:space="4" w:color="000000"/><w:left w:val="single" w:sz="4" w:space="4" w:color="000000"/>'
               '<w:bottom w:val="single" w:sz="4" w:space="4" w:color="000000"/><w:right w:val="single" w:sz="4" w:space="4" w:color="000000"/></w:pBdr>'
               '<w:ind w:left="400" w:right="400"/>') + ppr
    size = block.get("size", default_size)
    if "runs" in block:
        runs = "".join(run(r.get("text", ""), r.get("bold", False), r.get("underline", False), r.get("size", size), r.get("color", block.get("color")))
                       for r in block["runs"])
    else:
        runs = run(block.get("text", ""), block.get("bold", False), block.get("underline", False), size, block.get("color"))
    return f"<w:p><w:pPr>{ppr}</w:pPr>{runs}</w:p>"


def table(block, default_size):
    header = block.get("header") or []
    rows = block.get("rows") or []
    columns = max([len(header)] + [len(r) for r in rows] + [1])
    widths = block.get("widths") or [100 / columns] * columns
    total = 9072  # text width in twips (A4 minus margins)
    grid = "".join(f'<w:gridCol w:w="{int(total * w / sum(widths))}"/>' for w in widths)
    border = "".join(f'<w:{side} w:val="single" w:sz="8" w:space="0" w:color="000000"/>' for side in ("top", "left", "bottom", "right", "insideH", "insideV"))

    def cell(text, head):
        shade = '<w:shd w:val="clear" w:color="auto" w:fill="E7E6E6"/>' if head else ""
        jc = "center" if head else "left"
        return (f"<w:tc><w:tcPr>{shade}</w:tcPr><w:p><w:pPr><w:jc w:val=\"{jc}\"/><w:spacing w:line=\"276\" w:lineRule=\"auto\"/></w:pPr>"
                f"{run(text, bold=head, size=default_size)}</w:p></w:tc>")

    body = ""
    if header:
        body += "<w:tr>" + "".join(cell(h, True) for h in header) + "</w:tr>"
    for r in rows:
        cells = list(r) + [""] * (columns - len(r))
        body += "<w:tr>" + "".join(cell(c, False) for c in cells) + "</w:tr>"
    return f'<w:tbl><w:tblPr><w:tblW w:w="{total}" w:type="dxa"/><w:tblBorders>{border}</w:tblBorders></w:tblPr><w:tblGrid>{grid}</w:tblGrid>{body}</w:tbl>'


def render(doc):
    size = doc.get("size", 12)
    parts = []
    for block in doc.get("blocks", []):
        kind = block.get("type")
        if kind == "heading":
            parts.append(paragraph({**block, "bold": True, "align": block.get("align", "center"), "size": block.get("size", 14)}, size))
        elif kind == "paragraph":
            parts.append(paragraph(block, size))
        elif kind == "table":
            parts.append(table(block, size))
            parts.append("<w:p/>")
        elif kind == "pagebreak":
            parts.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
        elif kind == "spacer":
            parts.extend(["<w:p/>"] * int(block.get("lines", 1)))
        else:
            raise SystemExit(f"unknown block type: {kind!r}")
    footer_ref = '<w:footerReference w:type="default" r:id="rIdFooter"/>' if doc.get("pageNumbers", True) else ""
    body = "".join(parts) + f"<w:sectPr>{footer_ref}{PAGE}</w:sectPr>"
    return f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {W}><w:body>{body}</w:body></w:document>'


def styles(doc):
    font = escape(doc.get("font", "Batang"))
    size = int(doc.get("size", 12) * 2)
    line = int(240 * float(doc.get("lineSpacing", 1.7)))
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {W}><w:docDefaults><w:rPrDefault><w:rPr>'
            f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:eastAsia="{font}" w:cs="{font}"/><w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
            f'<w:lang w:val="ko-KR" w:eastAsia="ko-KR"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr>'
            f'<w:spacing w:after="0" w:line="{line}" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
            '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style></w:styles>')


FOOTER = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr {W}><w:p><w:pPr><w:jc w:val="center"/></w:pPr>'
          '<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r>'
          '<w:r><w:t>/</w:t></w:r>'
          '<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> NUMPAGES </w:instrText></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r>'
          '</w:p></w:ftr>')

CONTENT_TYPES = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                 '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                 '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                 '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
                 '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>')

ROOT_RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
             '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')

DOC_RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
            '<Relationship Id="rIdFooter" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/></Relationships>')


def main(argv):
    if len(argv) != 3:
        raise SystemExit("usage: make_docx.py <document.json> <output.docx>")
    with open(argv[1], encoding="utf-8") as f:
        doc = json.load(f)
    with zipfile.ZipFile(argv[2], "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("_rels/.rels", ROOT_RELS)
        z.writestr("word/_rels/document.xml.rels", DOC_RELS)
        z.writestr("word/document.xml", render(doc))
        z.writestr("word/styles.xml", styles(doc))
        z.writestr("word/footer1.xml", FOOTER)
    print(argv[2])


if __name__ == "__main__":
    main(sys.argv)
