import os
import sys


def solve_one(u, masks):
    full = (1 << u) - 1
    union = 0
    uniq = []
    seen = set()
    for m in masks:
        union |= m
        if m and m not in seen:
            seen.add(m)
            uniq.append(m)
    if union != full:
        return -1
    if full in seen:
        return 1
    masks = uniq
    sizes = [m.bit_count() for m in masks]
    max_size = max(sizes)

    # Greedy upper bound: repeatedly take the subset covering the most
    # elements that are still uncovered.
    uncovered = full
    ub = 0
    while uncovered:
        best_gain = 0
        best_mask = 0
        for m in masks:
            g = (m & uncovered).bit_count()
            if g > best_gain:
                best_gain = g
                best_mask = m
        uncovered &= ~best_mask
        ub += 1

    # Lower bound from the largest subset sizes: even the biggest
    # subsets together must reach u elements.
    total = 0
    lb = 0
    for s in sorted(sizes, reverse=True):
        total += s
        lb += 1
        if total >= u:
            break

    # cooccur[e] is every element sharing a subset with e. A packing is
    # a set of elements no two of which share a subset; each of them
    # needs its own subset in any cover, so a packing's size is also a
    # lower bound. Visiting elements whose co-occurrence set is smallest
    # first makes the greedy packing larger.
    cooccur = [0] * u
    for m in masks:
        x = m
        while x:
            b = x & -x
            cooccur[b.bit_length() - 1] |= m
            x ^= b
    porder = [(1 << e, cooccur[e])
              for e in sorted(range(u), key=lambda e: cooccur[e].bit_count())]
    rest = full
    pack = 0
    for bit, co in porder:
        if rest & bit:
            pack += 1
            rest &= ~co
            if not rest:
                break
    if pack > lb:
        lb = pack
    if lb >= ub:
        return ub

    # Drop dominated subsets: one contained in another is never needed
    # in a smallest cover, since swapping in the larger one still covers.
    kept = []
    for s, m in sorted(zip(sizes, masks), reverse=True):
        dominated = False
        for km in kept:
            if m & ~km == 0:
                dominated = True
                break
        if not dominated:
            kept.append(m)
    masks = kept

    elem_sets = [[] for _ in range(u)]
    for m in masks:
        x = m
        while x:
            b = x & -x
            elem_sets[b.bit_length() - 1].append(m)
            x ^= b

    # Order the subsets covering an element by rarity score: elements
    # covered by few subsets are worth more, so a subset holding rare
    # elements is tried before a merely large one. This finds covers
    # near the lower bound much sooner than size order alone.
    weight = [len(elem_sets[e]) ** -0.5 for e in range(u)]
    score = {}
    for m in masks:
        s = 0.0
        x = m
        while x:
            b = x & -x
            s += weight[b.bit_length() - 1]
            x ^= b
        score[m] = s
    elem_sets = [sorted(es, key=lambda m: -score[m]) for es in elem_sets]

    # Branch on the uncovered element covered by the fewest subsets.
    # The order is fixed, so the first uncovered element in it is that
    # element; no per-node scan of every uncovered element is needed.
    border = [(1 << e, tuple(elem_sets[e]))
              for e in sorted(range(u), key=lambda e: len(elem_sets[e]))]
    caps = [d * max_size for d in range(65)]
    failed = {}

    def dfs(unc, depth):
        if not unc:
            return True
        if depth == 0:
            return False
        if depth > 2 and failed.get(unc, -1) >= depth:
            return False
        if unc.bit_count() > caps[depth]:
            return False
        if depth <= 4:
            # Packing lower bound, stopping once it exceeds the depth.
            # Deeper than four subsets left it rarely prunes, and the
            # scan costs more than it saves there.
            rest = unc
            pk = 0
            for bit, co in porder:
                if rest & bit:
                    pk += 1
                    if pk > depth:
                        return False
                    rest &= ~co
                    if not rest:
                        break
        for bit, cand in border:
            if unc & bit:
                best = cand
                break
        nd = depth - 1
        for m in best:
            if dfs(unc & ~m, nd):
                return True
        if depth > 2 and failed.get(unc, -1) < depth:
            failed[unc] = depth
        return False

    # Iterative deepening from the lower bound: the first depth at
    # which a cover exists is the minimum, and the greedy cover caps
    # the search from above.
    for limit in range(lb, ub):
        if dfs(full, limit):
            return limit
    return ub


def main():
    out_path = None
    try:
        names = os.listdir("/input")
    except OSError:
        names = []
    if names:
        # The grader gives one input file and expects the answer in the
        # matching output file; standard input is empty there.
        name = names[0]
        with open("/input/" + name, "rb") as f:
            data = f.read()
        stem = name[:-3] if name.endswith(".in") else name
        out_path = "/output/" + stem + ".out"
    else:
        data = sys.stdin.buffer.read()
    if not data:
        return
    nums = list(map(int, data.split()))
    pos = 1
    answers = []
    for _ in range(nums[0]):
        u = nums[pos]
        m_count = nums[pos + 1]
        pos += 2
        masks = []
        append = masks.append
        for _ in range(m_count):
            k = nums[pos]
            pos += 1
            mask = 0
            for j in range(pos, pos + k):
                mask |= 1 << nums[j]
            pos += k
            append(mask)
        answers.append(str(solve_one(u, masks)))
    text = "\n".join(answers) + "\n"
    if out_path is not None:
        with open(out_path, "w") as f:
            f.write(text)
    else:
        sys.stdout.write(text)


main()
