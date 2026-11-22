import glob, os, numpy as np, pandas as pd
from sklearn.metrics import matthews_corrcoef as mcc, f1_score, roc_curve, roc_auc_score
R="G:/Mi unidad/tesis_modelos/pipeline/capa3/mandibula/cv"
C=pd.read_csv("G:/Mi unidad/tesis_corpus/v3/corpus_v3.csv",dtype=str); C["clave"]=C["dataset"]+"::"+C["path"]
m=C[C["hallazgo_capa3"].notna()].drop_duplicates("clave").set_index("clave")["hallazgo_capa3"].astype(int)
ARQ=("resnet50","densenet121","vgg19_bn","efficientnet_b3","swin_t","resnet34_oai")
fs=sorted(glob.glob(R+"/pred__cv__*.npz")); print(len(fs), os.path.basename(fs[0]))
def yd(y,p):
    f,t,u=roc_curve(y,p); u=np.clip(u,0,1); return u[np.argmax(t-f)]
def met(y,c):
    s=(c[y==1]==1).mean(); e=(c[y==0]==0).mean()
    return dict(bal=(s+e)/2,f1=f1_score(y,c,average="macro"),mcc=mcc(y,c),sens=s,esp=e)
T=[];rng=np.random.default_rng(1)
for a in ARQ:
    D=[]
    for k,f in enumerate(x for x in fs if "__"+a+"__" in os.path.basename(x)):
        z=np.load(f,allow_pickle=True); D.append(pd.DataFrame(dict(p=z["proba"][:,1],pl=k),index=z["claves"]))
    D=pd.concat(D); y=m.loc[D.index].values; p=D.p.values; pl=D.pl.values
    t0=yd(y,p); c=np.zeros(len(y),int); ts=[]
    for k in np.unique(pl):
        t=yd(y[pl!=k],p[pl!=k]); ts.append(t); c[pl==k]=(p[pl==k]>=t).astype(int)
    bs=[]
    for _ in range(1000):
        i=rng.integers(0,len(y),len(y)); bs.append(((c[i][y[i]==1]==1).mean(),(c[i][y[i]==0]==0).mean()))
    bs=np.array(bs)
    for n,cc,u in (("0,5",(p>=.5).astype(int),.5),("Youden aparente",(p>=t0).astype(int),t0),("Youden cruzado",c,np.median(ts))):
        T.append(dict(modelo=a,umbral=n,t=u,**met(y,cc),auc=roc_auc_score(y,p)))
    T[-1].update(tmin=min(ts),tmax=max(ts),s_li=np.percentile(bs[:,0],2.5),s_ls=np.percentile(bs[:,0],97.5),e_li=np.percentile(bs[:,1],2.5),e_ls=np.percentile(bs[:,1],97.5))
    n1=(y==1).sum(); n0=(y==0).sum()
print("n",len(y),"lesion",n1,"normal",n0)
T=pd.DataFrame(T); pd.set_option("display.width",250); pd.set_option("display.max_columns",30)
print(T.sort_values(["umbral","bal"],ascending=[True,False]).round(4).to_string(index=False))
