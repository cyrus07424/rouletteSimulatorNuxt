import type {Bet, RouletteContext, Spot} from '~/types';
import {BetHelper} from '~/utils/betHelper';
import {BaseStrategy} from './baseStrategy';

/** Grand Martingale: after a loss bet double plus one base unit, so a win also nets one extra unit. */
export class GrandMartingaleStrategy extends BaseStrategy {
    private baseAmount: number;
    private currentAmount: number;

    get name(): string { return 'Grand Martingale Strategy'; }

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
        super.updateStrategyParameter(betList, spot);
        if (betList.length > 0) {
            if (this.wasLastBetWon({getLastSpot: () => spot} as RouletteContext)) {
                this.currentAmount = this.baseAmount;
            } else {
                this.currentAmount = this.currentAmount * 2 + this.baseAmount;
            }
        }
    }
}
