import re

path = r"C:\Users\RYZEN7~1\AppData\Local\Temp\docx_current\word\document.xml"
with open(path, "r", encoding="utf-8") as f:
    xml = f.read()

start_marker = "Actividad 2"
end_marker = "Actividad 3"

start_idx = xml.find(start_marker)
end_idx = xml.find(end_marker)
print("start_idx", start_idx, "end_idx", end_idx, "len", len(xml))

# expand to paragraph boundaries: find the <w:p that contains start_marker's paragraph start
p_start = xml.rfind("<w:p ", 0, start_idx)
p_end = xml.find("<w:p ", end_idx)  # start of the paragraph containing "Actividad 3"

segment = xml[p_start:p_end]
with open(r"C:\Users\RYZEN7~1\AppData\Local\Temp\claude\C--Users-Ryzen-7-Downloads-INVEST\a1029603-ca56-4ef9-b240-fa932f80b470\scratchpad\segment_act2.xml", "w", encoding="utf-8") as f:
    f.write(segment)
print("segment length", len(segment))
