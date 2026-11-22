"""Resuelve una lista de DOIs candidatos en Crossref y guarda los metadatos (autores, titulo, revista, anio, volumen, paginas)."""
import json, sys, time, urllib.request, urllib.parse, os
sys.stdout.reconfigure(encoding="utf-8")
SP = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "verificacion-referencias-tesis/1.0"}
DOIS = {
 "sing2023": "10.1002/jbmr.4821", "compston2019": "10.1016/S0140-6736(18)32112-3", "sozen2017": "10.5152/eurjrheum.2016.048",
 "salari2021": "10.1186/s13018-021-02772-0", "link2012": "10.1148/radiol.12110462", "fernandez2021": None,
 "guglielmi2011": "10.1148/rg.315105712", "hong2023": "10.1002/jbmr.4814", "kanis2000": "10.1007/s001980070064",
 "kanis2008": "10.1007/s00198-007-0543-5", "medina2025": None, "litjens2017": "10.1016/j.media.2017.07.005",
 "esteva2021": "10.1038/s41746-020-00376-2", "willemink2020": "10.1148/radiol.2020192224", "holzinger2019": "10.1002/widm.1312",
 "zech2018": "10.1371/journal.pmed.1002683", "chen2024": None, "cabitza2017": "10.1001/jama.2017.7797",
 "bisong2019": "10.1007/978-1-4842-4470-8_7", "hochreiter1997": "10.1162/neco.1997.9.8.1735", "cho2014": "10.3115/v1/D14-1179",
 "shamshad2023": "10.1016/j.media.2023.102802", "schlemper2019": "10.1016/j.media.2019.01.012", "liu2021swin": "10.1109/ICCV48922.2021.00986",
 "woo2018": "10.1007/978-3-030-01234-2_1", "kim2022": "10.1186/s12880-022-00793-7", "salehi2023": "10.3390/su15075930",
 "tjoa2021": "10.1109/TNNLS.2020.3027314", "vandervelden2022": "10.1016/j.media.2022.102470", "salahuddin2022": "10.1016/j.compbiomed.2021.105111",
 "hadjiiski2023": "10.1002/mp.16188", "mongan2020": "10.1148/ryai.2020200029", "tejani2024": "10.1148/ryai.240300",
 "varoquaux2022": "10.1038/s41746-022-00592-y", "kornblith2019": "10.1109/CVPR.2019.00277", "saporta2022": "10.1038/s42256-022-00536-x",
 "teng2022": "10.1007/s00530-022-00960-4", "trevethan2017": "10.3389/fpubh.2017.00307", "fawcett2006": "10.1016/j.patrec.2005.10.010",
 "chicco2020": "10.1186/s12864-019-6413-7", "chicco2017": "10.1186/s13040-017-0155-3", "martinez2021": "10.1109/TKDE.2019.2962680",
 "jordan2015": "10.1126/science.aaa8415", "kohli2017": "10.1007/s10278-017-9976-3", "shorten2019": "10.1186/s40537-019-0197-0",
 "mali2021": "10.3390/jpm11090842", "barredo2020": "10.1016/j.inffus.2019.12.012", "amann2020": "10.1186/s12911-020-01332-6",
 "maierhein2024": "10.1038/s41592-023-02151-z", "reinke2024": "10.1038/s41592-023-02150-0", "davenport2019": "10.7861/futurehosp.6-2-94",
 "kelly2019": "10.1186/s12916-019-1426-2", "roberts2021": "10.1038/s42256-021-00307-0", "lecun2015": "10.1038/nature14539",
 "he2016": "10.1109/CVPR.2016.90", "huang2017": "10.1109/CVPR.2017.243", "selvaraju2017": "10.1109/ICCV.2017.74",
 "ribeiro2016": "10.1145/2939672.2939778", "tharwat2021": "10.1016/j.aci.2018.08.003", "castro2020": "10.1038/s41467-020-17478-w",
 "bossuyt2015": "10.1136/bmj.h5527", "gebru2021": "10.1145/3458723", "collins2024": "10.1136/bmj-2023-078378",
 "park2018": "10.1148/radiol.2017171920", "oakden2020": "10.1016/j.acra.2019.10.006", "geirhos2020": "10.1038/s42256-020-00257-z",
 "degrave2021": "10.1038/s42256-021-00338-7", "delong1988": "10.2307/2531595", "mcnemar1947": "10.1007/BF02295996",
 "obuchowski1995": "10.1080/03610919508813243", "youden1950": "10.1002/1097-0142(1950)3:1<32::AID-CNCR2820030106>3.0.CO;2-3",
 "vancalster2019": "10.1186/s12916-019-1466-7", "klemetti1994": "10.1111/j.1600-0722.1994.tb01156.x", "taguchi2006": "10.1007/s00198-005-2029-7",
 "devlin2007": "10.1016/j.tripleo.2007.06.026", "koot1996": "10.1302/0301-620X.78B5.0780831", "cannon2009": "10.1016/j.jemermed.2007.12.039",
 "mitchell2019": "10.1145/3287560.3287596", "wani2023": "10.1007/s11042-022-13911-y", "lee2019dmfr": "10.1259/dmfr.20170344",
 "yamamoto2020": "10.3390/biom10111534", "kivunja2017": "10.5430/ijhe.v6n5p26", "nikitsina2024": None, "ramwala2024": None,
 "trojani2024": None, "hettikankanamage2025": None, "conforti2025": "10.3390/medicina62010027", "metalr2023": "10.1007/978-3-031-43907-0_67",
 "teng": None, "yoon2024": None, "wang2021": "10.1038/s41467-021-26216-9", "smith2018": None,
}
out = {}
for k, doi in DOIS.items():
    if not doi:
        continue
    try:
        with urllib.request.urlopen(urllib.request.Request("https://api.crossref.org/works/" + urllib.parse.quote(doi), headers=UA), timeout=30) as r:
            m = json.load(r)["message"]
        au = m.get("author", [])
        out[k] = {"doi": doi, "titulo": (m.get("title") or [""])[0], "revista": (m.get("container-title") or [""])[0],
                  "anio": ((m.get("published-print") or m.get("published-online") or m.get("issued") or {}).get("date-parts") or [[None]])[0][0],
                  "vol": m.get("volume"), "num": m.get("issue"), "pag": m.get("page") or m.get("article-number"),
                  "autores": [(a.get("given", ""), a.get("family", a.get("name", ""))) for a in au], "tipo": m.get("type")}
        print("OK ", k, "|", out[k]["anio"], "|", out[k]["titulo"][:90], "|", out[k]["revista"][:40])
    except Exception as e:
        print("ERR", k, doi, e)
    time.sleep(0.25)
json.dump(out, open(os.path.join(SP, "dois_verificados.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
