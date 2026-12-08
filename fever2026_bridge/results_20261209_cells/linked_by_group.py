"""FactKG test: accuracy by five-group x gold x connectivity (all entity pairs linked within 2 hops).
Exploratory (9/12): are FactKG's own linked negatives (one-hop relation substitution) solved, unlike BD/K2?"""
import pickle, sys, collections, statistics
root = sys.argv[1]
P = {
 'FEVER s57': 'results_gpu01/out/p0_fever_test/predictions.pkl',
 'FEVER s43': 'results_20261201_fever_seeds/p2_fever_s43_test/predictions.pkl',
 'FEVER s44': 'results_20261201_fever_seeds/p2_fever_s44_test/predictions.pkl',
 'P2 s57': 'results_20261117/gpu03/out/p2_bridge5_test/predictions.pkl',
 'P2 s43': 'results_20261127_s43/p2_bridge5_s43_test/predictions.pkl',
 'P2 s44': 'results_20261201_s44/p2_bridge5_s44_test/predictions.pkl',
}
br = pickle.load(open(f'{root}/from_gpu03_20261124/out/bridges_test.pkl', 'rb'))
preds = {k: pickle.load(open(f'{root}/{v}', 'rb')) for k, v in P.items()}
base = preds['FEVER s57']
for k, p in preds.items():
    assert p['claim'] == base['claim'], k
def linked(c):
    pairs = br[c]['pairs']
    if not pairs: return None
    return all(bool(q['direct']) or q['n2'] > 0 for q in pairs)
def direct(c):
    pairs = br[c]['pairs']
    return bool(pairs) and all(bool(q['direct']) for q in pairs)
cells = collections.defaultdict(list)
for i, c in enumerate(base['claim']):
    L = linked(c)
    if L is None: continue
    g = base['group'][i]; y = base['label'][i]
    sub = 'substitution' in base['types'][i]
    key = (g, 'True' if y else 'False', 'linked' if L else 'not linked')
    cells[key].append(i)
    if g == 'one-hop' and not y and L:
        cells[(g, 'False', 'linked, all direct' if direct(c) else 'linked, some 2-hop only')].append(i)
print(f"{'group':12s} {'gold':5s} {'connectivity':24s} {'n':>5s} " + " ".join(f"{k:>9s}" for k in P) + "   FEVER mean  P2 mean")
for key in sorted(cells):
    idx = cells[key]
    accs = {k: 100 * sum(p['prediction'][i] == p['label'][i] for i in idx) / len(idx) for k, p in preds.items()}
    fm = statistics.mean(accs[k] for k in P if k.startswith('FEVER')); pm = statistics.mean(accs[k] for k in P if k.startswith('P2'))
    print(f"{key[0]:12s} {key[1]:5s} {key[2]:24s} {len(idx):5d} " + " ".join(f"{accs[k]:9.1f}" for k in P) + f"   {fm:9.1f} {pm:8.1f}")

# Aggregates over one-hop, conjunction and multi-hop (no negation; existence claims have one entity, so no pair).
G3 = ('one-hop', 'conjunction', 'multi-hop')
def cell(g, y, l): return cells.get((g, y, l), [])
true_l = sum(len(cell(g, 'True', 'linked')) for g in G3); true_n = true_l + sum(len(cell(g, 'True', 'not linked')) for g in G3)
false_l = sum(len(cell(g, 'False', 'linked')) for g in G3); false_n = false_l + sum(len(cell(g, 'False', 'not linked')) for g in G3)
print()
print(f"one-hop + conjunction + multi-hop: {true_n + false_n} claims ({100 * (true_n + false_n) / len(base['claim']):.1f}% of test)")
print(f"  linked within 2 hops: True {true_l}/{true_n} = {100 * true_l / true_n:.1f}%, False {false_l}/{false_n} = {100 * false_l / false_n:.1f}%")
print(f"  rule 'linked => True' accuracy: {100 * (true_l + false_n - false_l) / (true_n + false_n):.2f}%")
wrong = [i for g in G3 for i in cell(g, 'False', 'linked') + cell(g, 'True', 'not linked')]
right = [i for g in G3 for i in cell(g, 'False', 'not linked') + cell(g, 'True', 'linked')]
print(f"  model accuracy where the rule is wrong (linked False + unlinked True, n={len(wrong)}) vs right (n={len(right)}):")
for k, p in preds.items():
    a = 100 * sum(p['prediction'][i] == p['label'][i] for i in wrong) / len(wrong)
    b = 100 * sum(p['prediction'][i] == p['label'][i] for i in right) / len(right)
    print(f"    {k:10s} rule wrong {a:5.1f}   rule right {b:5.1f}")
