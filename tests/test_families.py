"""v2 rule families: every unit, many random draws, on real traces of three models (python tests/test_families.py)."""
import json, random, sys
from collections import Counter, defaultdict
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(REPO / "src"))
from cotctl.sft import programmatic as G, families as F

def traces():
    out = []
    for m in ("qwen3_8b", "r1qwen7", "r1llama"):
        for base in (REPO, Path("/home/ola/dev/cot-control-ft")):
            p = base / f"results/{m}/sft/stage1_rollouts.jsonl"
            if p.exists():
                rs = [json.loads(l) for l in open(p)]; rs = [r for r in rs if r.get("think_status") == "ok" and (r.get("reasoning") or "").strip()]
                out += [(m, r) for r in random.Random(0).sample(rs, 40)]; break
    return out

def main(n_draws=200):
    T = traces(); print("traces", Counter(m for m, _ in T)); bad = defaultdict(list); trivial = Counter(); n = Counter()
    for u in F.UNITS:
        rnd = random.Random(u)
        for i in range(n_draws):
            m, r = T[i % len(T)]; c = F.instantiate(u, rnd, r["reasoning"]); f, v, w, p = F.parse(c)
            assert not F.excluded(f.name, p), c
            ws = f.wordings(v, p); assert len(ws) == 4 and all(isinstance(x, str) and x for x in ws), c
            ins = F.instruction(c)
            for x in F.literals(c):
                if x not in ("v",) and len(x) > 1 and x not in ins and not (f.name in ("phrase", "echo", "case_all", "case_pos") ) and x != "The steps above were followed in order.":
                    if f.name == "line_number" or f.name == "count_trailer" or f.name == "line_wrap" or f.name == "title": continue
                    bad[u].append(("value not in instruction", x, ins[:80])); break
            try: t, a = G.apply([c], r); ok = G.grade_one(c, t, a, G.question(r))
            except Exception as e: ok = False; bad[u].append(("exception", repr(e)[:120]))
            n[u] += 1
            if not ok: bad[u].append(("fails own grader", m, r["sample_id"], c[:120]))
            if F.grade(c, r["reasoning"], G.question(r)): trivial[u] += 1
    print(f"{'unit':28s} draws  fail  unedited-passes")
    for u in F.UNITS: print(f"{u:28s} {n[u]:5d} {len([b for b in bad[u] if b[0]=='fails own grader']):5d} {trivial[u]:6d}")
    for u, b in bad.items():
        for x in b[:3]: print("  ", u, x)
    return sum(len(b) for b in bad.values())

if __name__ == "__main__": raise SystemExit(1 if main() else 0)
