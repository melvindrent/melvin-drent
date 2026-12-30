"""Generate public/cv.pdf from the same public content as the Astro site.

Run with Python 3 and ReportLab. All assets are local, so PDF creation also works
offline. Only public academic entries and non-draft papers are included.
"""
import json
from html import escape, unescape
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
OUTPUT = ROOT / "public" / "cv.pdf"
W, H = A4
LEFT = 46
WIDTH = W - 2*LEFT
TOP, BOTTOM = 42, H-63
INK, BODY, BLUE, RULE = "#102946", "#34465d", "#245aa5", "#d4e0ed"

for name, filename in [
    ("DM", "dm-sans-regular.ttf"),
    ("DMBold", "dm-sans-semibold.ttf"),
    ("Serif", "source-serif-display.ttf"),
]:
    pdfmetrics.registerFont(TTFont(name, str(ROOT / "fonts" / filename)))


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def value(item, key):
    return str(item.get(key) or "").strip()


def txt(raw):
    """Treat CMS fields as text, never as PDF markup."""
    return escape(unescape(str(raw))).replace("\n", "<br/>")


def link(url, label):
    if urlsplit(url).scheme.lower() not in ("https", "http", "mailto"):
        return txt(label)
    return f'<link href="{escape(url, quote=True)}" color="{BLUE}">{txt(label)}</link>'


def website(profile):
    site = value(profile, "website")
    return "https://" + site if site and "://" not in site else site


class Box:
    """Single unsplittable block of wrapped text in one or more columns."""
    def __init__(self):
        self.items = []
        self.height = 0

    def add(self, markup, x=0, width=None, y=None, font="DM", size=10,
            leading=None, color=BODY, align=0):
        if not markup:
            return
        y = self.height if y is None else y
        width = WIDTH-x if width is None else width
        style = ParagraphStyle("cv", fontName=font, fontSize=size,
                               leading=leading or size*1.3, textColor=HexColor(color),
                               alignment=align, splitLongWords=True)
        par = Paragraph(markup, style)
        _, height = par.wrap(width, H)
        self.items.append((par, x, y+height))
        self.height = max(self.height, y+height)

    def draw(self, canvas, top):
        for par, x, bottom in self.items:
            par.drawOn(canvas, LEFT+x, H-top-bottom)


def identity(profile):
    block = Box()
    block.add(txt(value(profile,"name")), font="Serif", size=40, leading=46, color=INK)
    block.add(txt(value(profile,"role")), font="DMBold", size=13, leading=18, color=INK)
    institution = " · ".join(filter(None, (value(profile,k) for k in ("department","university"))))
    block.add(txt(institution), size=10, leading=14)
    block.height += 8
    email = value(profile,"email")
    site = website(profile)
    contacts = [
        link("mailto:"+email,email) if email else "",
        link(site,urlsplit(site).netloc) if site else "",
    ]
    for key,label in (("orcid","ORCID"),("scholar","Google Scholar"),("linkedin","LinkedIn")):
        if value(profile,key):
            contacts.append(link(value(profile,key),label))
    block.add(" &nbsp; · &nbsp; ".join(filter(None,contacts)), size=9.6, leading=14)
    address = value(profile, "address")
    if address:
        block.add(txt(", ".join(line.strip() for line in address.splitlines() if line.strip())), size=9.5)
    if value(profile,"bio"):
        block.height += 10
        block.add(txt(value(profile,"bio")), size=10.4, leading=14.2)
    return block


def academic_row(item):
    block = Box()
    amount = value(item,"amount")
    year = value(item,"year")
    rail = 70 if year else 0
    right = 78 if amount else 0
    block.add(txt(year), width=rail-5, y=0, font="DMBold", size=9.8, leading=14, color=BLUE)
    block.add(txt(amount), x=WIDTH-right, width=right, y=0, font="DMBold",
              size=10.2, leading=14, color=BLUE, align=2)
    block.add(txt(value(item,"title")), x=rail, y=0, width=WIDTH-rail-right,
              font="DMBold", size=10.9, leading=14, color=INK)
    block.add(txt(value(item,"detail")), x=rail, size=9.9, leading=13)
    return block


def publication_row(paper, profile):
    block = Box()
    doi = value(paper,"doi").removeprefix("https://doi.org/").removeprefix("doi:").strip()
    doi_url = ("https://doi.org/"+doi) if doi else ""
    paper_url = value(paper,"url") or doi_url or value(paper,"pdf_url")
    if not paper_url and value(paper,"pdf"):
        paper_url = urljoin(website(profile), value(paper,"pdf"))
    year = value(paper,"year")
    rail = 49 if year else 0
    block.add(txt(year), width=44, y=0, font="DMBold", size=9.8, leading=14, color=BLUE)
    title = value(paper,"title")
    block.add(link(paper_url,title) if paper_url else txt(title), x=rail, y=0,
              font="DMBold", size=10.8, leading=13.7, color=INK)
    authors = [name.strip() for name in value(paper,"authors").split(",")]
    others = [name for name in authors if name and name != value(profile,"name")]
    if others:
        coauthors = " and ".join(others) if len(others) <= 2 else ", ".join(others[:-1]) + ", and " + others[-1]
        block.add("With "+txt(coauthors), x=rail, size=9.8, leading=12.8)
    journal = " · ".join(txt(value(paper,k)) for k in ("venue", "status") if value(paper,k))
    if journal:
        block.add(journal, x=rail, size=9.8, leading=12.8, color=INK)
    if value(paper,"extra") and value(paper,"extra_url"):
        block.add(link(value(paper,"extra_url"),value(paper,"extra")), x=rail, size=9.5)
    if value(paper,"note") and paper.get("category") == "working":
        block.add(txt(value(paper,"note")), x=rail, size=9.5)
    return block


def sort_order(item):
    year = value(item,"year")[:4]
    return (-(int(year) if year.isdigit() else 0), int(item.get("order") or 0), value(item,"title"))


def blocks(profile, academic, papers):
    def records(key, heading):
        return heading, [academic_row(item) for item in academic.get(key, [])
                         if not item.get("draft") and value(item,"title")]

    def category(key, heading):
        data = sorted((p for p in papers if p.get("category") == key), key=sort_order)
        return heading, [publication_row(p,profile) for p in data]

    yield "Academic profile", [
        ("",[identity(profile)]),
        records("positions","Academic appointments"),
        records("education","Education"),
        records("editorial","Editorial appointments"),
        records("service","Academic service"),
        records("courses","Teaching"),
        records("students","Doctoral supervision"),
    ]
    yield "Published research", [
        category("journal","Journal articles"),
    ]
    yield "Further research", [
        category("working","Working papers"),
        category("conference","Refereed conference proceedings"),
        category("professional","Professional publications"),
    ]
    yield "Awards and grants", [
        records("grants","Research funding"),
        records("awards","Research and teaching awards"),
    ]


def heading(text):
    block = Box()
    block.add(txt(text), font="Serif", size=20, leading=25, color=INK)
    return block


def paginate(chapter, groups):
    """Place sections without splitting an entry or stranding its heading."""
    page, used = [], 0
    room = BOTTOM - TOP - 31
    for name, entries in groups:
        if not entries:
            continue
        label = heading(name)
        first = True
        for index, row in enumerate(entries):
            # Leave room for at least two rows under a new heading if possible.
            need = row.height + 6
            if first:
                need += label.height + 12
                if len(entries) > 1:
                    need += entries[1].height + 6
            if page and used + need > room:
                yield chapter, page, used
                page,used = [],0
                if not first:
                    label = heading(name + " (continued)")
                first = True
            if first and name:
                gap = 13 if page else 0
                page.append((label,gap,False))
                used += gap + label.height
            gap = 6 if page else 0
            rule = bool(page and not first)
            page.append((row,gap,rule))
            used += gap + row.height
            if used > room + .1:
                raise ValueError(f"Entry is too long to fit on a page in {chapter}.")
            first = False
    if page:
        yield chapter, page, used


def draw_page(canvas, profile, chapter, page, used, number, total):
    def rule(y, width=WIDTH, color=RULE, thickness=.5):
        canvas.setStrokeColor(HexColor(color))
        canvas.setLineWidth(thickness)
        canvas.line(LEFT,H-y,LEFT+width,H-y)

    canvas.setFillColor(HexColor(BLUE))
    canvas.setFont("DMBold",9.1)
    canvas.drawString(LEFT,H-TOP-7,"CURRICULUM VITAE")
    canvas.setFillColor(HexColor(INK))
    canvas.drawRightString(W-LEFT,H-TOP-7,chapter)
    rule(TOP+17)
    rule(TOP+17,30,BLUE,1.8)
    top = TOP+31
    # Extra space between rows absorbs modest differences in section length.
    extra = max(0, min(18 if chapter == "Published research" else 11,(BOTTOM-top-used)/max(len(page)-1,1)))
    for box, gap, show_rule in page:
        if gap:
            top += gap + extra
        if show_rule and gap+extra >= 10:
            rule(top-(gap+extra)*.5,thickness=.35)
        box.draw(canvas, top)
        top += box.height
    rule(BOTTOM+14)
    canvas.setFillColor(HexColor(BODY))
    canvas.setFont("DM",9.4)
    canvas.drawString(LEFT,32,value(profile,"name"))
    site = website(profile)
    domain = urlsplit(site).netloc
    if domain:
        canvas.setFillColor(HexColor(BLUE))
        canvas.drawCentredString(W/2,32,domain)
        dx = pdfmetrics.stringWidth(domain,"DM",9.4)/2
        canvas.linkURL(site,(W/2-dx,30,W/2+dx,41),relative=0,thickness=0)
    canvas.setFillColor(HexColor(INK))
    canvas.drawRightString(W-LEFT,32,f"{number} / {total}")
    canvas.showPage()


def main():
    profile = load(CONTENT / "profile.json")
    academic = load(CONTENT / "academic.json")
    papers = [load(path) for path in sorted((CONTENT / "papers").glob("*.json"))]
    papers = [p for p in papers if not p.get("draft")]
    pages = [p for name, groups in blocks(profile,academic,papers) for p in paginate(name,groups)]
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    canvas = Canvas(str(OUTPUT), pagesize=A4, pageCompression=1)
    canvas.setTitle(value(profile,"name")+" | Curriculum Vitae")
    canvas.setAuthor(value(profile,"name"))
    canvas.setCreator(website(profile))
    canvas.setSubject(value(profile,"role")+" at "+value(profile,"university"))
    for number,(chapter,page,used) in enumerate(pages,1):
        key = f"page-{number}"
        canvas.bookmarkPage(key)
        if number == 1 or chapter != pages[number-2][0]:
            canvas.addOutlineEntry(chapter,key)
        draw_page(canvas,profile,chapter,page,used,number,len(pages))
    canvas.save()
    print(f"Built public/cv.pdf with {len(papers)} papers on {len(pages)} pages.")


if __name__ == "__main__":
    main()
