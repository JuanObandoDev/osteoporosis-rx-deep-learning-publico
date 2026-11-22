import json, sys

path = sys.argv[1]
idxs = [int(x) for x in sys.argv[2].split(",")]
out = sys.argv[3]
with open(path, encoding="utf-8") as f:
    nb = json.load(f)

with open(out, "w", encoding="utf-8") as fo:
    for i in idxs:
        c = nb["cells"][i]
        fo.write(f"\n===== CELL {i} [{c['cell_type']}] =====\n")
        fo.write("".join(c.get("source", [])))
        if c["cell_type"] == "code":
            for o in c.get("outputs", []):
                if o.get("output_type") == "stream":
                    txt = "".join(o.get("text", []))
                    fo.write("\n----- output (stream) -----\n" + txt[:1500])
                elif o.get("output_type") in ("execute_result", "display_data"):
                    d = o.get("data", {})
                    if "text/plain" in d:
                        fo.write("\n----- output (text/plain) -----\n" + "".join(d["text/plain"])[:800])
                    else:
                        fo.write("\n----- output (" + ",".join(d.keys()) + ") -----")
                elif o.get("output_type") == "error":
                    fo.write("\n----- output (error) -----\n" + o.get("ename", "") + ": " + o.get("evalue", ""))
print("ok")
