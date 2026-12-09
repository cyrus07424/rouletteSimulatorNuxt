import type {Bet, RouletteContext, Spot} from '~/types';
import {BetHelper} from '~/utils/betHelper';
import {BaseStrategy} from './baseStrategy';

/** Labouchere (cancellation system) with the classic 1-2-3-4 sequence.
 *  Bet = first + last of the sequence. Win: cross out both ends. Loss: append the bet size. */
export class LabouchereStrategy extends BaseStrategy {
    private baseAmount: number;
    private sequence: number[] = [1, 2, 3, 4];

    get name(): string { return 'Labouchere Strategy'; }

    constructor(initialBalance: number, baseAmount: number = 1, maxBetAmount: number = Number.MAX_SAFE_INTEGER) {
        super(initialBalance, maxBetAmount);
        this.baseAmount = baseAmount;
    }

    protected getNextBetListImpl(context: RouletteContext): Bet[] {
        if (this.sequence.length === 0) {
            this.sequence = [1, 2, 3, 4];
        }
        const units = this.sequence.length > 1
            ? this.sequence[0] + this.sequence[this.sequence.length - 1]
            : this.sequence[0];
        const betAmount = Math.min(units * this.baseAmount, this.maxBetAmount);
        if (this.currentBalance >= betAmount && betAmount > 0) {
            return [BetHelper.createRedBet(betAmount)];
        }
        return [];
    }

    override updateStrategyParameter(betList: Bet[], spot: Spot): void {
        const betUnits = betList.length > 0 ? Math.round(BetHelper.getTotalBetValue(betList) / this.baseAmount) : 0;
        super.updateStrategyParameter(betList, spot);
        if (betList.length > 0) {
            if (this.wasLastBetWon({getLastSpot: () => spot} as RouletteContext)) {
                this.sequence = this.sequence.length > 1 ? this.sequence.slice(1, -1) : [];
            } else if (betUnits > 0) {
                this.sequence.push(betUnits);
            }
        }
    }
}
