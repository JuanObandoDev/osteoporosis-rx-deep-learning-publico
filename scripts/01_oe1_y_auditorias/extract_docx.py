import re
import sys

path = sys.argv[2] if len(sys.argv) > 2 else r"C:\Users\Ryzen 7\AppData\Local\Temp\docx_extract\word\document.xml"
with open(path, "r", encoding="utf-8") as f:
    xml = f.read()

# Split into paragraphs by <w:p ...>...</w:p>
paragraphs = re.findall(r"<w:p[ >].*?</w:p>", xml, re.DOTALL)

out_lines = []
for p in paragraphs:
    # check if heading style
    style_match = re.search(r'<w:pStyle w:val="([^"]+)"', p)
    style = style_match.group(1) if style_match else ""
    texts = re.findall(r"<w:t[^>]*>(.*?)</w:t>", p, re.DOTALL)
    text = "".join(texts)
    text = text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&apos;", "'")
    if text.strip() == "":
        out_lines.append("")
        continue
    if style:
        out_lines.append(f"[{style}] {text}")
    else:
        out_lines.append(text)

with open(sys.argv[1], "w", encoding="utf-8") as f:
    f.write("\n".join(out_lines))
