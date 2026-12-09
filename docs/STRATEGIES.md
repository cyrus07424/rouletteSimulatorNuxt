# Roulette strategies: backtest results and the AI-optimised design

## The honest starting point

Every bet on a European wheel has the same expected value: **-2.70% of the amount
wagered** (American: -5.26%). No progression changes that — the mean final balance
of *every* strategy below is below the 1,000 starting balance, and the loss grows
with total turnover (`mean loss ≈ 2.7% × total wagered`, which the backtest
confirms almost exactly for flat betting: 1,000 wagered → mean 973).

So "most winning" cannot mean "positive expected value". It is defined here as,
over a finite session (100 / 500 / 1,000 spins):

1. **Probability of finishing in profit** (primary)
2. **Probability of ruin** (must stay near zero)
3. Median final balance and 5th-percentile outcome (downside shape)

## Method

`scripts/backtest.py` re-implements the app's exact payout rules in Python and
plays every strategy over the *same* pre-generated spin sequences (common random
numbers), European wheel, initial balance 1,000, base bet 10, max bet 100,
3,000 sessions per configuration. `scripts/validate_ai_strategy.py` re-validates
the shipped AI logic on three independent seeds.

## Classic strategies (no session locks), probability of finishing in profit

| Strategy | 100 spins | 500 spins | 1,000 spins | Ruin @500 | Mean @500 |
|---|---|---|---|---|---|
| Fixed (flat) | 36.3% | 25.8% | 17.2% | 0.0% | 863 |
| Martingale | 48.8% | 35.0% | 24.8% | 39.9% | 701 |
| Grand Martingale | 47.0% | 32.7% | 20.9% | 50.4% | 662 |
| Paroli (3-step) | 38.1% | 29.2% | 22.3% | 6.0% | 775 |
| D'Alembert | 53.0% | 21.8% | 10.8% | 74.0% | 517 |
| Fibonacci | 58.1% | 40.4% | 29.9% | 37.5% | 732 |
| Labouchere (1-2-3-4) | 41.5% | 19.2% | 10.3% | 76.5% | 473 |
| Oscar's Grind | 65.7% | 38.4% | 21.1% | 56.7% | 679 |
| 1-3-2-4 | 39.0% | 29.9% | 21.7% | 8.3% | 754 |
| Cocomo (existing) | 51.8% | 35.0% | 26.4% | 18.5% | 762 |
| Two-dozen coverage (flat) | 36.9% | 20.2% | 12.4% | 0.8% | 733 |
| Two-dozen Martingale | 46.6% | 29.6% | 18.8% | 29.7% | 617 |

Reading: progressions buy a higher *short-session* hit rate by wagering far more
(turnover at 500 spins: flat 5,000 vs Labouchere ~18,900), and the bill arrives as
ruin probability over longer sessions. Oscar's Grind looks best at 100 spins and
is among the worst at 1,000 — its bet size ratchets up after wins and stays large.

## What the grid search found (the "AI" part)

A parameter search over progression type × recovery cap × profit-lock ×
loss-lock produced three robust findings, each confirmed by ablation at 500 spins:

| Variant (all: red, recovery sizing) | P(profit) | Ruin |
|---|---|---|
| Capped recovery (4 steps), **no locks** | 33.0% | 24.2% |
| + loss lock only (-50 units) | 29.2% | 0.0% |
| + profit lock only (+3 units) | 93.3% | 4.5% |
| **+ both locks (shipped)** | **91.6–92.7%** | **0.0%** |

1. **The profit lock does almost all the work.** Expected value is negative per
   spin, so every extra spin after reaching a small target only gives the edge
   more chances to take it back. Quitting at +3 units converts "temporarily
   ahead" (which most sessions reach at some point) into "finished ahead".
2. **Capping recovery at 4 steps and writing the cycle off** removes the
   Martingale blow-up tail (uncapped Martingale ruin @500 spins: ~40%).
3. **The loss lock trades a little profit probability for ruin ≈ 0** and caps the
   bad sessions at -50 units (median bad outcome ≈ 490–500 remaining of 1,000)
   instead of 0.

Betting two dozens instead of red was also tested for the recovery core: with the
per-spin total capped at the table max it was *worse* on every metric (more
turnover for the same cycle profit), so the shipped version bets red.

## Shipped: AI Optimised Strategy

Unit = 1% of the initial balance (bounded by the configured min bet, and by
max-bet ÷ 8 so the whole ladder fits the table limit).

- Bet red, size = unit + cycle loss (ladder 1, 2, 4, 8 units; a win nets +1 unit).
- 4 losing steps → write the cycle off, restart at 1 unit.
- **Profit lock:** balance ≥ initial + 3 units → stop betting for the session.
- **Loss lock:** balance ≤ initial − 50 units → stop betting for the session.

Validation of the exact shipped logic (3 seeds × 3,000 sessions):

| Spins | P(finish in profit) | Ruin | Mean | Median | Avg turnover |
|---|---|---|---|---|---|
| 100 | 89–90% | 0.0% | 990–993 | 1,030 | ~380 |
| 500 | 92–93% | 0.0% | 984–990 | 1,030 | ~470 |
| 1,000 | 92–93% | 0.0% | 986–990 | 1,030 | ~470 |

American wheel (500 spins): 89.1% in profit, 0.0% ruin, median 1,030.

Note the mean is still below 1,000: the distribution is reshaped, not the edge.
~92% of sessions lock in +30; the remaining ~8% typically end at the -500 loss
lock. Anyone using this with real money should expect exactly that trade-off —
and should expect the *average* outcome to be a small loss.

## Genetic algorithm search (scripts/genetic_search.py)

Genomes encoded: bet target (red / two dozens), progression type (recovery /
multiplier ladder / flat / D'Alembert-style), recovery cap (1-8 steps), unit size
(0.25-3% of bankroll), beta, multiplier, profit lock (0-15 units), loss lock
(0-150 units), streak trigger (none / 2-4, follow or fade) and lock cooldown /
re-entry (none / 20-100 spins). Population 48, 25 generations, 600 sessions of
500 spins per genome, fresh spin sequences every generation to avoid seed
overfitting. Fitness = P(profit) + 0.5*P(profit >= +5%) - 2*P(ruin)
- 0.25*P(balance <= 80%) - small turnover penalty.

Held-out validation (seed never used in evolution, 4,000 sessions, 500 spins):

| Genome | P(profit) | P(+5%) | Ruin | Mean | Median | Turnover |
|---|---|---|---|---|---|---|
| GA champion (unit 1.7%, cap 8) | 91.8% | 91.8% | 0.0% | 976 | 1051 | ~921 |
| AI Optimised (unit 1.0%, cap 4) | 92.4% | 0.0% | 0.0% | 988 | 1030 | ~464 |

Findings:
- The GA **independently converged to the AI design's genes**: red target,
  recovery sizing with beta = 1.0, profit lock 3 units, loss lock 50 units.
- Streak triggers (follow/fade after 2-4 same colours) and cooldown re-entry
  were consistently evolved away — they add turnover without adding signal,
  which is what probability theory predicts for independent spins.
- The champion's only real difference is unit size (1.7% vs 1.0%): it locks
  +51 instead of +30, at a slightly lower hit rate, worse mean and ~2x the
  turnover. The GA mapped the frontier of the same trade-off; it did not
  find a design that dominates the hand-tuned one. Both are shipped:
  AI Optimised for the best profit probability, Genetic for the bigger target.

## Implemented strategies in the app

Existing: Martingale, Fixed, Cocomo.
Added: Paroli, Grand Martingale, D'Alembert, Fibonacci, Labouchere,
Oscar's Grind, 1-3-2-4, Two-Dozen Coverage, James Bond (14 high / 5 six-line
13–18 / 1 straight zero, per 20 units), and the AI Optimised strategy above.
