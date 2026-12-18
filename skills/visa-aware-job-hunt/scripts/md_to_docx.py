#!/usr/bin/env python3
"""Turn a simple Markdown CV or letter into a clean one-column Word file. Standard library only, no network.

python3 md_to_docx.py cv.md "Name - Company - CV.docx" [--letter]   (--letter = US Letter page, default A4)
Supports: # name, ## section, ### role | dates, - bullets, **bold**, plain lines.
"""
import argparse
import re
import zipfile
from xml.sax.saxutils import escape

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
TYPES = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
         '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
         '<Default Extension="xml" ContentType="application/xml"/>'
         + "".join(f'<Override PartName="/word/{n}.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.{t}+xml"/>'
                   for n, t in (("document", "document.main"), ("styles", "styles"), ("numbering", "numbering"))) + "</Types>")
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
RELS = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{}</Relationships>'


def style(sid, name, size, before, after, extra="", bold=False, color="222222"):
    return (f'<w:style w:type="paragraph" w:styleId="{sid}"><w:name w:val="{name}"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>'
            f'<w:pPr>{extra}<w:spacing w:before="{before}" w:after="{after}"/></w:pPr>'
            f'<w:rPr>{"<w:b/>" if bold else ""}<w:color w:val="{color}"/><w:sz w:val="{size}"/></w:rPr></w:style>')


RULE = '<w:keepNext/><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="2" w:color="9AA5B1"/></w:pBdr>'
STYLES = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {W}><w:docDefaults><w:rPrDefault><w:rPr>'
          '<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:eastAsia="Calibri" w:cs="Calibri"/><w:sz w:val="22"/></w:rPr></w:rPrDefault>'
          '<w:pPrDefault><w:pPr><w:spacing w:after="80" w:line="259" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
          '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
          + style("Title", "Title", 36, 0, 40, bold=True, color="1F3A5F")
          + style("Heading1", "heading 1", 25, 220, 90, RULE, True, "1F3A5F")
          + style("Heading2", "heading 2", 22, 120, 40, "<w:keepNext/>TABS", True)
          + style("ListBullet", "List Bullet", 22, 0, 40, '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>')
          + "</w:styles>")
NUMBERING = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:numbering {W}><w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0">'
             '<w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="&#8226;"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="360" w:hanging="260"/></w:pPr>'
             '</w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>')


def runs(text):
    out = []
    for i, part in enumerate(re.split(r"\*\*(.+?)\*\*", text)):
        for j, piece in enumerate(part.split("\t")):
            if j:
                out.append("<w:r><w:tab/></w:r>")
            if piece:
                out.append(f'<w:r>{"<w:rPr><w:b/></w:rPr>" if i % 2 else ""}<w:t xml:space="preserve">{escape(piece)}</w:t></w:r>')
    return "".join(out)


def para(text, sid=None):
    return f'<w:p>{f"<w:pPr><w:pStyle w:val={chr(34)}{sid}{chr(34)}/></w:pPr>" if sid else ""}{runs(text)}</w:p>'


def body(md):
    out = []
    md = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", md)
    for line in (raw.strip() for raw in md.splitlines()):
        if not line or line == "---":
            continue
        if line.startswith("### "):
            out.append(para(re.sub(r"\s*\|\s*(?=[^|]*$)", "\t", line[4:]), "Heading2"))
        elif line.startswith("## "):
            out.append(para(line[3:], "Heading1"))
        elif line.startswith("# "):
            out.append(para(line[2:], "Title"))
        elif re.match(r"[-*] ", line):
            out.append(para(line[2:], "ListBullet"))
        else:
            out.append(para(line))
    return "".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("markdown")
    ap.add_argument("output")
    ap.add_argument("--letter", action="store_true")
    a = ap.parse_args()
    with open(a.markdown, encoding="utf-8-sig") as f:
        content = body(f.read())
    if not content:
        raise SystemExit("The Markdown file is empty.")
    width, height = (12240, 15840) if a.letter else (11906, 16838)
    margin = 1080
    tabs = f'<w:tabs><w:tab w:val="right" w:pos="{width - 2 * margin}"/></w:tabs>'
    doc = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {W}><w:body>{content}<w:sectPr><w:pgSz w:w="{width}" w:h="{height}"/>'
           f'<w:pgMar w:top="{margin}" w:right="{margin}" w:bottom="{margin}" w:left="{margin}" w:header="600" w:footer="600" w:gutter="0"/></w:sectPr></w:body></w:document>')
    with zipfile.ZipFile(a.output, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", TYPES)
        z.writestr("_rels/.rels", RELS.format(f'<Relationship Id="rId1" Type="{REL}/officeDocument" Target="word/document.xml"/>'))
        z.writestr("word/_rels/document.xml.rels", RELS.format("".join(
            f'<Relationship Id="rId{i}" Type="{REL}/{n}" Target="{n}.xml"/>' for i, n in enumerate(("styles", "numbering"), 1))))
        z.writestr("word/document.xml", doc)
        z.writestr("word/styles.xml", STYLES.replace("TABS", tabs))
        z.writestr("word/numbering.xml", NUMBERING)
    print(f"Saved {a.output}")


if __name__ == "__main__":
    main()
