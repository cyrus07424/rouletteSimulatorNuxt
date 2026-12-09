import type {Bet, RouletteContext, Spot} from '~/types';
import {BetHelper} from '~/utils/betHelper';
import {BaseStrategy} from './baseStrategy';

/**
 * AI Optimised Strategy — designed from Monte Carlo backtests (see docs/STRATEGIES.md).
 *
 * Why this shape (the three findings that drive it):
 *  1. Every bet loses 2.70% of turnover to the house edge (European), so the only
 *     controllable variable is *how much you wager in total*. Minimising turnover
 *     while still reaching a small profit target maximises the chance of finishing ahead.
 *  2. Uncapped progressions (Martingale etc.) convert that small edge into a large
 *     ruin probability over long sessions. Capping recovery at 4 steps and *accepting*
 *     the cycle loss keeps ruin at ~0 in backtests.
 *  3. A profit lock is the single biggest factor: once the session target is reached,
 *     stop betting. In backtests this alone lifted the probability of finishing in
 *     profit from ~33% (same progression, no locks) to ~92% over 500 spins.
 *
 * Rules (unit = 1% of the initial balance, bounded by the configured min/max bet):
 *  - Bet on Red. Bet size = unit + current cycle loss (a win therefore nets +1 unit
 *    for the cycle: sizes go 1, 2, 4, 8 units while a cycle is losing).
 *  - After 4 losing steps, write the cycle off and restart at 1 unit.
 *  - Profit lock: at +3 units over the initial balance, place no further bets.
 *  - Loss lock: at -50 units under the initial balance, place no further bets
 *    (preserves the remaining half of the bankroll instead of chasing ruin).
 *
 * Backtest (European, initial 1000, unit 10, max bet 100, 3,000 sessions x 3 seeds):
 *  100 spins:  ~90% finish in profit, 0.0% ruin, median final balance 1030
 *  500 spins:  ~92% finish in profit, 0.0% ruin, median final balance 1030
 *  1000 spins: ~92% finish in profit, 0.0% ruin, median final balance 1030
 *  Mean final balance is still slightly below the initial balance (~986-993):
 *  no betting system changes the house edge — this strategy reshapes the
 *  distribution (many small locked wins, a bounded minority of -50-unit sessions).
 */
export class AiOptimisedStrategy extends BaseStrategy {
    private readonly unit: number;
    private readonly profitTarget: number;
    private readonly lossLimit: number;
    private cycleLoss: number = 0;
    private recoveryStep: number = 0;
    private locked: boolean = false;

    get name(): string { return 'AI Optimised Strategy'; }

    constructor(initialBalance: number, baseAmount: number = 1, maxBetAmount: number = Number.MAX_SAFE_INTEGER) {
        super(initialBalance, maxBetAmount);
        // Unit = 1% of bankroll, at least the configured minimum bet, and small
        // enough that the full 1-2-4-8 recovery ladder fits under the max bet.
        const capByMaxBet = Math.max(baseAmount, Math.floor(maxBetAmount / 8));
        this.unit = Math.min(Math.max(baseAmount, Math.round(initialBalance * 0.01)), capByMaxBet);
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
                if (this.recoveryStep >= 4) {
                    // Accept the loss instead of doubling into the table limit / ruin.
                    this.cycleLoss = 0;
                    this.recoveryStep = 0;
                }
            }
        }
    }
}
