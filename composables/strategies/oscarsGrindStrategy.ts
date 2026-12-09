import type {Bet, RouletteContext, Spot} from '~/types';
import {BetHelper} from '~/utils/betHelper';
import {BaseStrategy} from './baseStrategy';

/** Oscar's Grind: aim for +1 unit per cycle. Bet stays after a loss,
 *  rises by one unit after a win, but never more than needed to close the cycle at +1 unit. */
export class OscarsGrindStrategy extends BaseStrategy {
    private baseAmount: number;
    private currentAmount: number;
    private cycleProfit: number = 0;

    get name(): string { return "Oscar's Grind Strategy"; }

    constructor(initialBalance: number, baseAmount: number = 1, maxBetAmount: number = Number.MAX_SAFE_INTEGER) {
        super(initialBalance, maxBetAmount);
        this.baseAmount = baseAmount;
        this.currentAmount = baseAmount;
    }

    protected getNextBetListImpl(context: RouletteContext): Bet[] {
        const betAmount = Math.min(this.currentAmount, this.maxBetAmount);
        if (this.currentBalance >= betAmount && betAmount > 0) {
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
            this.cycleProfit += net;
            if (this.cycleProfit >= this.baseAmount) {
                this.cycleProfit = 0;
                this.currentAmount = this.baseAmount;
            } else if (net > 0) {
                const needed = this.baseAmount - this.cycleProfit;
                this.currentAmount = Math.min(this.currentAmount + this.baseAmount, Math.max(this.baseAmount, needed));
            }
        }
    }
}
