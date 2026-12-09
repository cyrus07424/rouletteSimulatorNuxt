import type {Bet, RouletteContext, Spot} from '~/types';
import {BetHelper} from '~/utils/betHelper';
import {BaseStrategy} from './baseStrategy';

/** Paroli / Reverse Martingale: double after a win, bank the profit after 3 consecutive wins. */
export class ParoliStrategy extends BaseStrategy {
    private baseAmount: number;
    private currentAmount: number;
    private winStreak: number = 0;

    get name(): string { return 'Paroli Strategy'; }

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
                this.winStreak++;
                if (this.winStreak >= 3) {
                    this.winStreak = 0;
                    this.currentAmount = this.baseAmount;
                } else {
                    this.currentAmount *= 2;
                }
            } else {
                this.winStreak = 0;
                this.currentAmount = this.baseAmount;
            }
        }
    }
}
