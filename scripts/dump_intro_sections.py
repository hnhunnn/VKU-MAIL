import re

html = open(r"d:\DATA\Downloads\index.html", encoding="utf-8").read()
html = re.sub(r'data:image/[^"]+"', 'IMG"', html)

sections = [
    ("SECURITY", r"<!-- SECURITY -->(.*?)(?=<!-- SHOWCASE)"),
    ("SHOWCASE", r"<!-- SHOWCASE -->(.*?)(?=<!-- CTA)"),
    ("CTA", r"<!-- CTA -->(.*?)(?=<footer)"),
    ("FOOTER", r"<footer>(.*?)</footer>"),
    ("CHATBOT", r"<!-- CHATBOT RAG -->(.*?)(?=<!-- WAVE 4)"),
    ("PROBLEM", r"<!-- PROBLEM -->(.*?)(?=<!-- WAVE 2)"),
]

with open(r"d:\NCKH_DATA\vku-auto-email\scripts\intro_sections_dump.txt", "w", encoding="utf-8") as out:
    for name, pattern in sections:
        m = re.search(pattern, html, re.S)
        if m:
            chunk = re.sub(r"\s+", " ", m.group(1)).strip()
            out.write(f"=== {name} ===\n")
            out.write(chunk[:2500])
            out.write("\n\n")
