import type {Bet, RouletteContext, Spot} from '~/types';
import {BetHelper} from '~/utils/betHelper';
import {BaseStrategy} from './baseStrategy';

/** 1-3-2-4: cycle through bet sizes 1, 3, 2, 4 units on consecutive wins; any loss restarts the cycle. */
export class OneThreeTwoFourStrategy extends BaseStrategy {
    private baseAmount: number;
    private readonly steps: number[] = [1, 3, 2, 4];
    private index: number = 0;

    get name(): string { return '1-3-2-4 Strategy'; }

    constructor(initialBalance: number, baseAmount: number = 1, maxBetAmount: number = Number.MAX_SAFE_INTEGER) {
        super(initialBalance, maxBetAmount);
        this.baseAmount = baseAmount;
    }

    protected getNextBetListImpl(context: RouletteContext): Bet[] {
        const betAmount = Math.min(this.steps[this.index] * this.baseAmount, this.maxBetAmount);
        if (this.currentBalance >= betAmount && betAmount > 0) {
            return [BetHelper.createRedBet(betAmount)];
        }
        return [];
    }

    override updateStrategyParameter(betList: Bet[], spot: Spot): void {
        super.updateStrategyParameter(betList, spot);
        if (betList.length > 0) {
            if (this.wasLastBetWon({getLastSpot: () => spot} as RouletteContext)) {
                this.index = (this.index + 1) % this.steps.length;
            } else {
                this.index = 0;
            }
        }
    }
}
