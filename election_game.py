"""Tables 1 and 2 of The Election Game coursework."""

from collections import Counter
from fractions import Fraction
from functools import lru_cache
from itertools import combinations_with_replacement
from pathlib import Path


# 1. Set up the ten positions and the voters at each position.
POSITIONS = tuple(range(1, 11))
VOTERS = 10


# 2. Calculate votes using the two-step tie rule (R3).
@lru_cache(maxsize=None)
def votes_by_position(occupied):
    """Total votes at each occupied position, before candidates share them."""
    votes = {s: Fraction(0) for s in occupied}
    for x in POSITIONS:
        distance = min(abs(s - x) for s in occupied)
        nearest = [s for s in occupied if abs(s - x) == distance]
        for s in nearest:
            votes[s] += Fraction(VOTERS, len(nearest))
    return votes


def payoff(counts):
    """Payoff of one candidate at each occupied position; counts[s] is n_s."""
    occupied = tuple(s for s in POSITIONS if counts.get(s, 0) > 0)
    votes = votes_by_position(occupied)
    return {s: votes[s] / counts[s] for s in occupied}


# 3. Check every unilateral move, then group pure equilibria as in Table 1.
def profitable(counts):
    """Return a profitable move (s, q), or None if the profile is an equilibrium."""
    current = payoff(counts)
    for s in current:
        for q in POSITIONS:
            if q == s:
                continue
            moved = counts.copy()
            moved[s] -= 1
            moved[q] = moved.get(q, 0) + 1
            occupied = tuple(t for t in POSITIONS if moved.get(t, 0) > 0)

            # Recalculate votes after the move, including any emptied position.
            new_payoff = votes_by_position(occupied)[q] / moved[q]
            if new_payoff > current[s]:
                return s, q
    return None


def psne(N):
    """Pure equilibria up to candidate relabelling, as sorted profiles."""
    equilibria = []
    for profile in combinations_with_replacement(POSITIONS, N):
        if profitable(Counter(profile)) is None:
            equilibria.append(profile)
    return equilibria


def equilibrium_classes(N):
    """Keep one representative for each profile and its reflection s -> 11-s."""
    representatives = set()
    for profile in psne(N):
        reflected = tuple(11 - s for s in reversed(profile))
        representatives.add(min(profile, reflected))
    return sorted(representatives)


# 4. Calculate Table 2 using the distribution derived in Section 6.2.
SIGMA = {
    3: Fraction(1, 32),
    4: Fraction(5, 16),
    5: Fraction(5, 32),
    6: Fraction(5, 32),
    7: Fraction(5, 16),
    8: Fraction(1, 32),
}


def U3(a, sigma):
    """Expected payoff at a against two independent rivals using sigma."""
    total = Fraction(0)
    for b, probability_b in sigma.items():
        for c, probability_c in sigma.items():
            counts = Counter((a, b, c))
            total += probability_b * probability_c * payoff(counts)[a]
    return total


def verify_mixed(sigma):
    """Verify the proposed distribution; this does not search other supports."""
    assert set(sigma) <= set(POSITIONS), "Positions must be between 1 and 10."
    assert all(p >= 0 for p in sigma.values()), "Probabilities must be nonnegative."
    assert sum(sigma.values()) == 1, "Probabilities must sum to one."
    expected = {a: U3(a, sigma) for a in POSITIONS}
    target = Fraction(100, 3)

    # Used positions must give 100/3; no position may give more.
    assert all(expected[a] == target for a, p in sigma.items() if p > 0)
    assert all(value <= target for value in expected.values())
    return expected


# 5. Export complete LaTeX tables using the layout in the report.
def write_tex_tables(classes_by_N, expected, folder):
    table1 = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{4pt}",
        r"\renewcommand{\arraystretch}{1.12}",
        r"\begin{tabular}{@{}cr>{\raggedright\arraybackslash}p{0.86\linewidth}@{}}",
        r"\toprule",
        r"$N$ & \# & Equilibrium classes (one representative each) \\",
        r"\midrule",
    ]
    for N, classes in classes_by_N.items():
        profiles = [r"\mbox{$(" + ",".join(map(str, p)) + r")$}" for p in classes]
        table1.append(f"{N} & {len(classes)} & " + ", ".join(profiles) + r" \\")
    table1.extend([
        r"\bottomrule",
        r"\end{tabular}",
        r"\caption{Pure equilibria for $4\leq N\leq10$. We list one representative "
        r"per equivalence class, up to reflection $s\mapsto11-s$ and candidate relabelling.}",
        r"\label{tab:pure-equilibria}",
        r"\end{table}",
    ])

    table2 = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\small",
        r"\setlength{\tabcolsep}{4pt}",
        r"\begin{tabular}{@{}l*{10}{c}@{}}",
        r"\toprule",
        r"Position $a$ & " + " & ".join(map(str, POSITIONS)) + r" \\",
        r"\midrule",
        r"$\sigma_a$ & "
        + " & ".join(f"${SIGMA.get(a, Fraction(0))}$" for a in POSITIONS) + r" \\",
        r"$U(a;\sigma)$ & "
        + " & ".join(f"${expected[a]}$" for a in POSITIONS) + r" \\",
        r"\bottomrule",
        r"\end{tabular}",
        r"\caption{A symmetric mixed equilibrium for $N=3$. The six positions "
        r"$3,\ldots,8$ all earn exactly $100/3$; the four remaining positions earn "
        r"less, so no pure deviation pays.}",
        r"\label{tab:mixed-equilibrium}",
        r"\end{table}",
    ]
    paths = (folder / "table1.tex", folder / "table2.tex")
    for path, lines in zip(paths, (table1, table2)):
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return paths


# 6. Compute the results, print them, and save the LaTeX tables.
def main():
    print("Table 1: Pure-equilibrium classes for 4 <= N <= 10")
    print("Profiles are grouped up to candidate relabelling and reflection.")
    classes_by_N = {}
    for N in range(4, 11):
        classes = equilibrium_classes(N)
        classes_by_N[N] = classes
        print(f"\nN = {N}: {len(classes)} classes", flush=True)
        for profile in classes:
            print("  (" + ",".join(map(str, profile)) + ")")

    expected = verify_mixed(SIGMA)
    print("\nTable 2: Symmetric mixed equilibrium for N = 3")
    print(f"{'Position a':>12} {'sigma_a':>12} {'U(a; sigma)':>16}")
    for a in POSITIONS:
        print(f"{a:>12} {str(SIGMA.get(a, Fraction(0))):>12} {str(expected[a]):>16}")
    print("\nVerified: probabilities sum to one, used positions are indifferent,")
    print("and none of the ten pure deviations is profitable.")
    paths = write_tex_tables(classes_by_N, expected, Path(__file__).resolve().parent)
    for path in paths:
        print(f"Saved: {path}")


if __name__ == "__main__":
    main()
