import sys

path = r"C:\Users\RYZEN7~1\AppData\Local\Temp\docx_live\word\document.xml"
with open(path, "r", encoding="utf-8") as f:
    xml = f.read()

start_marker = xml.find("Actividad 3")
end_marker = xml.find("Actividad 4")
p_start = xml.rfind("<w:p ", 0, start_marker)
if p_start == -1:
    p_start = xml.rfind("<w:p>", 0, start_marker)
p_end = xml.find("<w:p ", end_marker)
if p_end == -1 or (xml.find("<w:p>", end_marker) != -1 and xml.find("<w:p>", end_marker) < p_end):
    alt = xml.find("<w:p>", end_marker)
    if alt != -1 and (p_end == -1 or alt < p_end):
        p_end = alt

segment = xml[p_start:p_end]
out = r"C:\Users\RYZEN7~1\AppData\Local\Temp\claude\C--Users-Ryzen-7-Downloads-INVEST\a1029603-ca56-4ef9-b240-fa932f80b470\scratchpad\segment_act3_full.xml"
with open(out, "w", encoding="utf-8") as f:
    f.write(segment)
print("p_start", p_start, "p_end", p_end, "len", len(segment))
