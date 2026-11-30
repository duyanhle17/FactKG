import sys
sys.path.insert(0, r"C:/Duy Anh Le Code/FactKG/fever2026_bridge")
from common import five_group, label_of, load_factkg, read_pickle
from flip_compare import mcnemar_p
R=r"C:/Duy Anh Le Code/FactKG/fever2026_bridge/"
K5=R+"results_20261130_k5/"
rows=load_factkg(r"C:/Duy Anh Le Code/FactKG/fever2026_official/runnable/data/factkg/factkg_dev.pickle")
claims=[c for c,_ in rows]; gold=[label_of(r) for _,r in rows]; groups=[five_group(r["types"]) for _,r in rows]
inj=read_pickle(K5+"inj_bridge5relmask_val.pkl.stats.json") if False else None
def preds(p):
    d=read_pickle(p); assert d["claim"]==claims, p; return [int(x) for x in d["prediction"]]
fever=preds(R+"from_gpu03_20261124/out/p0_fever_dev/predictions.pkl")
full={"bridge5":R+"from_gpu03_20261124/out/p2_bridge5_dev/predictions.pkl",
      "bridge5_s43":R+"results_20261127_s43/p2_bridge5_s43_dev/predictions.pkl",
      "bridge5_fix_s57":R+"results_20261128_fix_s57/p2_bridge5_fix_s57_dev/predictions.pkl"}
name={"bridge5":"P2 s57 cũ","bridge5_s43":"P2 s43 cũ","bridge5_fix_s57":"P2 s57 sửa"}
G=["one-hop","multi-hop","conjunction","existence","negation"]
N=range(len(claims))
def acc(p,idx): return 100*sum(p[i]==gold[i] for i in idx)/len(idx)
gi={g:[i for i in N if groups[i]==g] for g in G}; gi["overall"]=list(N)
print("FEVER P0 dev:", " ".join("%s=%.2f"%(g,acc(fever,gi[g])) for g in ["overall"]+G))
for m in full:
    P={"full":preds(full[m]),"relmask":preds(K5+f"k5_{m}_relmask_dev/predictions.pkl"),"nobridge":preds(K5+f"k5_{m}_nobridge_dev/predictions.pkl")}
    print("\n==",name[m])
    print("%-12s"%"group"+"".join("%10s"%k for k in P)+"   Δmask  p(mask)   Δnobr  p(nobr)")
    for g in ["overall"]+G:
        idx=gi[g]; a={k:acc(v,idx) for k,v in P.items()}
        def mc(k):
            x=sum(P["full"][i]==gold[i]!=P[k][i] for i in idx); y=sum(P[k][i]==gold[i]!=P["full"][i] for i in idx); return mcnemar_p(x,y)
        print("%-12s"%g+"".join("%10.2f"%a[k] for k in P)+"  %+6.2f %8.2g  %+6.2f %8.2g"%(a["relmask"]-a["full"],mc("relmask"),a["nobridge"]-a["full"],mc("nobridge")))
    # multi-hop by label
    for lab in (1,0):
        idx=[i for i in gi["multi-hop"] if gold[i]==lab]
        print("  multi-hop/%s n=%d  "%("True" if lab else "False",len(idx))+"  ".join("%s=%.2f"%(k,acc(v,idx)) for k,v in P.items()))
    agree=sum(P["full"][i]==P["relmask"][i] for i in gi["multi-hop"])/len(gi["multi-hop"])
    print("  multi-hop: relmask giữ nguyên dự đoán ở %.1f%% claim"%(100*agree))
