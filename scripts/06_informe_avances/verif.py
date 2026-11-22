import json, sys, urllib.request, urllib.parse, time
sys.stdout.reconfigure(encoding="utf-8")
UA={"User-Agent":"verificacion-referencias-tesis/1.0 (mailto:bermudezpaola42@gmail.com)"}
def get(u):
    r=urllib.request.Request(u,headers=UA); return json.load(urllib.request.urlopen(r,timeout=30))
out={}
# PMC/PMID -> DOI
ids={"c3":"PMC9007574","c4":"PMC10814351","c6":"PMC5119708","c10":"PMC12592099","c5":"17879856"}

for k,v in ids.items():
    try:
        db="pmc" if v.startswith("PMC") else "pubmed"; vid=v[3:] if db=="pmc" else v
        r=get(f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db={db}&id={vid}&retmode=json")
        res=r["result"][r["result"]["uids"][0]]; print("NCBI",k,[a["value"] for a in res.get("articleids",[]) if a["idtype"]=="doi"],res.get("title","")[:90],res.get("source"),res.get("pubdate"))
    except Exception as e: print("NCBI",k,"ERR",e)
    time.sleep(0.4)

# title queries
Q={"c1":"Interobserver variation in the detection of osteopenia by radiography and comparison with DXA of the lumbar spine",
"c2":"Observer variation in the detection of osteopenia",
"c9":"Physician-Reported Barriers to Osteoporosis Screening: A Nationwide Survey",
"c11":"Work overload and diagnostic errors in radiology",
"c8":"Radiographic Indices for Osteoporosis Screening Using CTI and CCR in Resource-Limited Settings",
"c7":"Guía de práctica clínica multidisciplinaria para la osteoporosis en Colombia",
"fracatlas":"FracAtlas: A Dataset for Fracture Classification, Localization and Segmentation of Musculoskeletal Radiographs",
"pelvixnet":"Application of a deep learning algorithm for detection and visualization of hip fractures on plain pelvic radiographs",
"pelvixnet2":"A scalable physician-level deep learning algorithm detects universal trauma on pelvic radiographs",
"dentex":"Diffusion-Based Hierarchical Multi-Label Object Detection to Analyze Panoramic Dental X-rays",
"vgg":"Very Deep Convolutional Networks for Large-Scale Image Recognition",
"effnet":"EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks",
"xrv":"TorchXRayVision: A library of chest X-ray datasets and models",
"oai_kneel":"Automatic Knee Osteoarthritis Diagnosis from Plain Radiographs: A Deep Learning-Based Approach",
"nyul":"New variants of a method of MRI scale standardization",
"clahe":"Adaptive histogram equalization and its variations",
"tsne":"Visualizing Data using t-SNE",
"adamw":"Decoupled Weight Decay Regularization",
"sklearn":"Scikit-learn: Machine Learning in Python",
"hxt":"Automatic segmentation of mandible in panoramic x-ray",
"pan73":"Panoramic dental X-ray dataset",
"cluj":"panoramic radiography dataset 14 classes Cluj",
"radimagenet":"RadImageNet: An Open Radiologic Deep Learning Research Dataset for Effective Transfer Learning",
"dinov2":"DINOv2: Learning Robust Visual Features without Supervision",
"numpy":"Array programming with NumPy",
"oai":"The Osteoarthritis Initiative: report on the design rationale for the image-based studies",
"kl":"Radiological assessment of osteo-arthrosis",
}
for k,q in Q.items():
    try:
        r=get("https://api.crossref.org/works?rows=3&query.bibliographic="+urllib.parse.quote(q))
        for it in r["message"]["items"][:2]:
            print(k,"|",it.get("DOI"),"|",(it.get("title") or [""])[0][:100],"|",it.get("container-title"),"|",(it.get("issued",{}).get("date-parts") or [[None]])[0][0])
    except Exception as e: print(k,"ERR",e)
    time.sleep(0.3)
