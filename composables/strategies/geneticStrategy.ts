import type {Bet, RouletteContext, Spot} from '~/types';
import {BetHelper} from '~/utils/betHelper';
import {BaseStrategy} from './baseStrategy';

/**
 * Genetic Strategy — the champion bred by a genetic algorithm (see docs/STRATEGIES.md).
 *
 * 48 genomes x 25 generations were evolved with fitness =
 *   P(finish in profit) + 0.5 * P(profit >= +5% of bankroll)
 *   - 2 * P(ruin) - 0.25 * P(balance <= 80% of bankroll) - turnover penalty,
 * on fresh spin sequences every generation, then validated on held-out seeds.
 *
 * The GA independently converged to the same family as the hand-tuned AI
 * Optimised strategy (red, recovery sizing with beta = 1.0, profit lock of
 * 3 units, loss lock of 50 units, no streak trigger, no re-entry) — and
 * evolved *away* from streak triggers and dozen-pair betting. Its one real
 * difference is a larger unit (1.7% of bankroll instead of 1.0%), which
 * locks in a bigger profit (+51 on a 1,000 bankroll instead of +30) at a
 * slightly lower hit rate.
 *
 * Held-out validation (4,000 sessions, 500 spins, European):
 *   Genetic:   91.8% in profit, 0.0% ruin, mean 976, median 1051, turnover ~921
 *   AI Optimised: 92.4% in profit, 0.0% ruin, mean 988, median 1030, turnover ~464
 * So this variant is the "bigger target, slightly worse odds" sibling —
 * the GA mapped the trade-off frontier rather than beating the AI design.
 */
export class GeneticStrategy extends BaseStrategy {
    private readonly unit: number;
    private readonly profitTarget: number;
    private readonly lossLimit: number;
    private cycleLoss: number = 0;
    private recoveryStep: number = 0;
    private locked: boolean = false;

    get name(): string { return 'Genetic Strategy'; }

    constructor(initialBalance: number, baseAmount: number = 1, maxBetAmount: number = Number.MAX_SAFE_INTEGER) {
        super(initialBalance, maxBetAmount);
        // Recovery amounts are unit + cycle loss and clamp to the max bet on
        // their own, so the unit only needs to leave headroom of one step.
        const capByMaxBet = Math.max(baseAmount, Math.floor(maxBetAmount / 2));
        this.unit = Math.min(Math.max(baseAmount, Math.round(initialBalance * 0.017)), capByMaxBet);
        this.profitTarget = initialBalance + 3 * this.unit;
        this.lossLimit = initialBalance - 50 * this.unit;
    }

    protected getNextBetListImpl(context: RouletteContext): Bet[] {
        if (this.locked) {
            return [];
        }
        if (this.currentBalance >= this.profitTarget || this.currentBalance <= this.lossLimit) {
            this.locked = true;
            return [];
        }
        const betAmount = Math.min(this.unit + this.cycleLoss, this.maxBetAmount, this.currentBalance);
        if (betAmount >= this.unit) {
            return [BetHelper.createRedBet(betAmount)];
        }
        return [];
    }

    override updateStrategyParameter(betList: Bet[], spot: Spot): void {
        const net = betList.length > 0
            ? BetHelper.getTotalPayout(betList, spot) - BetHelper.getTotalBetValue(betList)
            : 0;
        super.updateStrategyParameter(betList, spot);
        if (betList.length > 0) {
            if (net > 0) {
                this.cycleLoss = 0;
                this.recoveryStep = 0;
            } else if (net < 0) {
                this.cycleLoss += -net;
                this.recoveryStep++;
                if (this.recoveryStep >= 8) {
                    this.cycleLoss = 0;
                    this.recoveryStep = 0;
                }
            }
        }
    }
}
