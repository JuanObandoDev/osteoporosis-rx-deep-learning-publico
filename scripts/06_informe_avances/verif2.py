import json, sys, urllib.request, urllib.parse, time
sys.stdout.reconfigure(encoding="utf-8")
UA={"User-Agent":"verificacion-referencias-tesis/1.0 (mailto:bermudezpaola42@gmail.com)"}
def get(u):
    return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=40))
OUT={}
DC={"ds_zenodo_rod":"10.5281/zenodo.20053147","ds_mend_rod":"10.17632/fxjm8fb6mw.2","ds_chen":"10.17632/56rmx5bjcr.1",
"ds_fracatlas":"10.6084/m9.figshare.22363012","ds_mend_cad":"10.17632/zm6bxzhmfz.1","ds_pelvix":"10.34747/f06m-m978",
"ds_hxt":"10.17632/hxt48yk462.2","ds_73n":"10.17632/73n3kz2k4k.3","ds_dentex":"10.5281/zenodo.7812323","ds_cluj":"10.5281/zenodo.15487430",
"w_oai":"10.5281/zenodo.11479344"}
for k,d in DC.items():
    try:
        a=get("https://api.datacite.org/dois/"+urllib.parse.quote(d))["data"]["attributes"]
        OUT[k]={"doi":d,"tipo":"dataset","titulo":a["titles"][0]["title"],"autores":[(c.get("givenName",""),c.get("familyName",c.get("name",""))) for c in a["creators"]],
                "editor":a.get("publisher") if isinstance(a.get("publisher"),str) else (a.get("publisher") or {}).get("name"),"anio":a.get("publicationYear"),"version":a.get("version")}
        print(k,OUT[k]["anio"],OUT[k]["editor"],"|",OUT[k]["titulo"][:90],"|",OUT[k]["autores"][:3],len(OUT[k]["autores"]))
    except Exception as e: print(k,"ERR",e)
CR={"c1":"10.1007/bf00197459","c2":"10.1007/bf00348859","c3":"10.7759/cureus.23131","c4":"10.3390/diagnostics14020207",
"c6":"10.11138/ccmbm/2016.13.2.119","c8":"10.3390/diagnostics16182914","c9":"10.1016/j.eprac.2023.05.001","c10":"10.1177/19714009251395719",
"c11":"10.1016/j.ejrad.2023.111032","fracatlas":"10.1038/s41597-023-02432-4","pelvixnet":"10.1038/s41467-021-21311-3",
"dentex":"10.1007/978-3-031-43987-2_38","tiulpin2018":"10.1038/s41598-018-20132-7","nyul":"10.1109/42.836373","pizer":"10.1016/s0734-189x(87)80156-1",
"hxt":"10.1117/1.jmi.2.4.044003","radimagenet":"10.1148/ryai.210315","kl":"10.1136/ard.16.4.494","numpy":"10.1038/s41586-020-2649-2"}
for k,d in CR.items():
    try:
        m=get("https://api.crossref.org/works/"+urllib.parse.quote(d))["message"]
        OUT[k]={"doi":d.lower(),"tipo":m.get("type"),"titulo":(m.get("title") or [""])[0],"revista":(m.get("container-title") or [""])[-1],
                "anio":(m.get("issued",{}).get("date-parts") or [[None]])[0][0],"vol":m.get("volume"),"num":m.get("issue"),"pag":m.get("page"),
                "art":m.get("article-number"),"autores":[(a.get("given",""),a.get("family",a.get("name",""))) for a in m.get("author",[])]}
        o=OUT[k]; print(k,o["anio"],o["revista"][:50],o["vol"],o["num"],o["pag"],o["art"],"|",o["titulo"][:70],"|",o["autores"][:2],len(o["autores"]))
    except Exception as e: print(k,"ERR",e)
    time.sleep(0.2)
r=get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&id=17879856&retmode=json")["result"]["17879856"]
OUT["c5"]={"tipo":"journal-article","titulo":r["title"],"revista":r["fulljournalname"],"anio":2007,"vol":r["volume"],"num":r["issue"],"pag":r["pages"],"autores":[(a["name"].split(" ",1)[1] if " " in a["name"] else "", a["name"].split(" ")[0]) for a in r["authors"]],"pmid":"17879856"}
print("c5",OUT["c5"])
json.dump(OUT,open(sys.argv[1],"w",encoding="utf-8"),ensure_ascii=False,indent=1)
