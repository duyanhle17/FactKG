import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "k5_analyze.py"), encoding="utf-8").read().split("for m in full:")[0])
for m in full:
    F=preds(full[m]); M=preds(K5+f"k5_{m}_relmask_dev/predictions.pkl"); NB=preds(K5+f"k5_{m}_nobridge_dev/predictions.pkl")
    print("==",m)
    for g in ["one-hop","multi-hop","conjunction","negation"]:
        idx=gi[g]
        ch=[i for i in idx if F[i]!=M[i]]; toT=sum(M[i]==1 for i in ch)
        ch2=[i for i in idx if F[i]!=NB[i]]; toT2=sum(NB[i]==1 for i in ch2)
        print("  %-12s full→relmask đổi %4d câu, %5.1f%% sang True | full→nobridge đổi %4d, %5.1f%% sang True"%(g,len(ch),100*toT/max(1,len(ch)),len(ch2),100*toT2/max(1,len(ch2))))
