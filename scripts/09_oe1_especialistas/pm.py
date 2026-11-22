import sys, json, time, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding="utf-8")
B="https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"tesis/1.0"}),timeout=40).read().decode()
if sys.argv[1]=="s":
    for q in sys.argv[2:]:
        ids=json.loads(get(B+"esearch.fcgi?db=pubmed&retmode=json&retmax=12&sort=relevance&term="+urllib.parse.quote(q)))["esearchresult"]["idlist"]
        if not ids: print("##",q,"-> 0"); continue
        r=json.loads(get(B+"esummary.fcgi?db=pubmed&retmode=json&id="+",".join(ids)))["result"]
        print("##",q)
        for i in ids: print(" ",i,r[i].get("pubdate","")[:4],"|",r[i]["title"][:150],"|",r[i].get("source"))
        time.sleep(0.4)
else:
    print(get(B+"efetch.fcgi?db=pubmed&rettype=abstract&retmode=text&id="+",".join(sys.argv[2:])))
