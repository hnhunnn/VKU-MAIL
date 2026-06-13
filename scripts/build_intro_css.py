import re

html = open(r"d:\DATA\Downloads\index.html", encoding="utf-8").read()
css = re.search(r"<style>(.*?)</style>", html, re.S).group(1).strip()

css = css.replace("html{scroll-behavior:smooth}", "")
css = css.replace(
    "body{background:var(--cream);color:var(--char);font-family:'Jost',sans-serif;font-weight:300;overflow-x:hidden;cursor:none}",
    "",
)

root = ".vku-intro"
scoped = f"""{root} {{
  --cream:#f7f5f1;--warm:#fdfcf9;--sage:#7a9e7e;--sage-l:#a8c5a0;
  --sage-d:#3d6b45;--stone:#c5bdb0;--stone-d:#8a7e72;
  --char:#1e2420;--muted:#5a5e58;--acc:#ddd8cc;
  --urgent:#c0392b;--info:#2471a3;--spam:#7d7d7d;
  background:var(--cream);color:var(--char);font-family:'Jost',sans-serif;font-weight:300;
  overflow-x:hidden;cursor:none;scroll-behavior:smooth;
}}
{root} *, {root} *::before, {root} *::after {{ box-sizing:border-box; }}
"""

replacements = [
    (r"\bnav\{", f"{root} nav{{"),
    (r"\bfooter\{", f"{root} footer{{"),
    (r"#hero\{", f"{root} #hero{{"),
    (r"#problem\{", f"{root} #problem{{"),
    (r"#features\{", f"{root} #features{{"),
    (r"#features::before", f"{root} #features::before"),
    (r"#pipeline\{", f"{root} #pipeline{{"),
    (r"#classifier\{", f"{root} #classifier{{"),
    (r"#chatbot\{", f"{root} #chatbot{{"),
    (r"#chatbot::before", f"{root} #chatbot::before"),
    (r"#security\{", f"{root} #security{{"),
    (r"#showcase\{", f"{root} #showcase{{"),
    (r"#cta\{", f"{root} #cta{{"),
    (r"#cta::before", f"{root} #cta::before"),
]

css = re.sub(r":root\{[^}]+\}", "", css)
css = re.sub(r"\*,\*::before,\*::after\{[^}]+\}", "", css)

for pattern, repl in replacements:
    css = re.sub(pattern, repl, css)

css = re.sub(r"(^|})([^{}/]+)\{", lambda m: f"{m.group(1)}{root} {m.group(2).strip()}{{", css)

responsive = f"""
@media (max-width: 1100px) {{
  {root} .features-grid {{ grid-template-columns: repeat(2, 1fr); }}
  {root} .pipeline-steps {{ grid-template-columns: repeat(2, 1fr); gap: 2rem; }}
  {root} .pipeline-steps::before {{ display: none; }}
  {root} .security-grid {{ grid-template-columns: 1fr; }}
}}
@media (max-width: 900px) {{
  {root} nav {{ padding: 18px 24px; }}
  {root} .nav-links {{ display: none; }}
  {root} #hero {{ min-height: 100vh; height: auto; padding: 120px 0 80px; flex-direction: column; }}
  {root} .hero-content {{ padding: 0 24px; max-width: none; }}
  {root} .hero-scene {{ position: relative; right: auto; top: auto; transform: none; width: min(100%, 520px); margin: 2rem auto 0; animation: none; opacity: 1; }}
  {root} .scroll-ind {{ left: 24px; }}
  {root} #problem, {root} #features, {root} #pipeline, {root} #classifier, {root} #chatbot, {root} #security, {root} #showcase, {root} #cta {{ padding-left: 24px; padding-right: 24px; }}
  {root} .problem-grid, {root} .classifier-grid, {root} .chatbot-grid, {root} .showcase-inner {{ grid-template-columns: 1fr; gap: 40px; }}
  {root} .problem-text, {root} .showcase-text {{ padding-left: 0; }}
  {root} .features-grid {{ grid-template-columns: 1fr; }}
  {root} .pipeline-steps {{ grid-template-columns: 1fr; }}
  {root} .accuracy-row {{ grid-template-columns: 1fr; }}
  {root} footer {{ padding: 32px 24px; flex-direction: column; align-items: flex-start; }}
}}
"""

out_path = r"d:\NCKH_DATA\vku-auto-email\FE\resources\css\intro-page.css"
with open(out_path, "w", encoding="utf-8") as f:
    f.write(scoped + css + responsive)

print(out_path)
