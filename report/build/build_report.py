import csv
import json
import os
import re
import shutil
import statistics
import zipfile
from collections import defaultdict

from docxgen import Images, para, run
import content_static as CS
import content_results as CR

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # the project folder
BUILD = ROOT / "report" / "build"
TPL = str(BUILD / "template") + "/"  # the unzipped course template .docx (not in git: course material)
OUT_DIR = os.environ.get("REPORT_OUT_DIR", str(ROOT / "report")).rstrip("/\\") + "/"  # set REPORT_OUT_DIR to build elsewhere
OUT = OUT_DIR + "G36_P11_Phase2_Report_DRAFT.docx"

doc = open(TPL + "word/document.xml", encoding="utf-8").read()


def top_level(body):
    stack, items = [], []
    for m in re.finditer(r"<(/?)w:(p|tbl|sectPr)\b[^>]*?(/?)>", body):
        close, tag, selfclose = m.groups()
        if close:
            st = stack.pop()
            if not stack:
                items.append((st[1], m.end()))
        elif selfclose:
            if not stack:
                items.append((m.start(), m.end()))
        else:
            stack.append((tag, m.start()))
    return items


b0 = doc.index("<w:body>") + len("<w:body>")
b1 = doc.index("</w:body>")
body = doc[b0:b1]
items = top_level(body)
texts = ["".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", body[s:e])) for s, e in items]
i_before = next(i for i, t in enumerate(texts) if t.startswith("BEFORE YOU START"))
i_s1 = next(i for i, t in enumerate(texts) if t == "1. Executive Summary")
i_appA = next(i for i, t in enumerate(texts) if t.startswith("Appendix A"))

head = body[:items[i_before][0]]
tail = body[items[i_appA][0]:]


def fill_cell(xml, label, value):
    i = xml.index(f">{label}<")
    row_end = xml.index("</w:tr>", i)
    j = xml.index("</w:tc>", i)  # end of label cell
    k = xml.index("</w:pPr></w:p>", j, row_end)
    ins = run(value, size=21)
    return xml[:k + len("</w:pPr>")] + ins + xml[k + len("</w:pPr>"):]


def fill_member(xml, label, name, sid):
    i = xml.index(f">{label}<")
    rs = xml.rfind("<w:tr>", 0, i)
    re_ = xml.index("</w:tr>", i)
    row = xml[rs:re_]
    cells = row.split("</w:tc>")
    for idx, value in ((1, name), (2, sid)):
        cells[idx] = cells[idx].replace("</w:pPr></w:p>", "</w:pPr>" + run(value, size=21) + "</w:p>", 1)
    return xml[:rs] + "</w:tc>".join(cells) + xml[re_:]


head = fill_cell(head, "Project title", "Sports Scheduler")
head = fill_cell(head, "Project number and idea", "#11 – Sports Tournament Scheduling")
head = fill_cell(head, "Group number", "36")
head = fill_cell(head, "TA name", "[TO DO: TA name]")
members = [("1 (team leader)", "Omar Ahmed Elmokhtar", "251357"), ("2", "Omar Farahat", "250820"),
           ("3", "Mohamed Soliman", "254559"), ("4", "Nancy Ahmed", "259254"),
           ("5", "Nour Eldeen Waheed", "257455")]
team_tbl_start = head.index(">Team members<")
pre, post = head[:team_tbl_start], head[team_tbl_start:]
for label, name, sid in members:
    post = fill_member(post, label, name, sid)
head = pre + post
head = head.replace(run("[TO DO: TA name]", size=21),
                    run("[TO DO: TA name]", size=21, bold=True, highlight="yellow"))

img = Images()
sections = [
    CR.section1(),
    CS.section2(img),
    CS.section3(img),
    CS.section4(CR.calibration(), CR.environment()),
    CR.section5(img),
    CR.section6(img),
    CR.section7(),
    CS.section8(),
]
new_body = head + "".join(sections) + tail
new_doc = doc[:b0] + new_body + doc[b1:]

work = str(BUILD / "_work") + "/"
if os.path.exists(work):
    shutil.rmtree(work)
shutil.copytree(TPL, work)
open(work + "word/document.xml", "w", encoding="utf-8").write(new_doc)
rels = open(work + "word/_rels/document.xml.rels", encoding="utf-8").read()
extra = ""
for rid, name, path in img.items:
    shutil.copy(path, work + "word/media/" + name)
    extra += (f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
              f'relationships/image" Target="media/{name}"/>')
rels = rels.replace("</Relationships>", extra + "</Relationships>")
open(work + "word/_rels/document.xml.rels", "w", encoding="utf-8").write(rels)

os.makedirs(OUT_DIR, exist_ok=True)
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for root, _, files in os.walk(work):
        for f in files:
            full = os.path.join(root, f)
            arc = os.path.relpath(full, work).replace("\\", "/")
            z.write(full, arc)
print("written", OUT, "images:", len(img.items))
