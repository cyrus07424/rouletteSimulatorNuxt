import type {Bet, RouletteContext, Spot} from '~/types';
import {BetHelper} from '~/utils/betHelper';
import {BaseStrategy} from './baseStrategy';

/** Fibonacci: advance one step after a loss, go back two steps after a win. */
export class FibonacciStrategy extends BaseStrategy {
    private baseAmount: number;
    private sequence: number[] = [1, 1];
    private index: number = 0;

    get name(): string { return 'Fibonacci Strategy'; }

    constructor(initialBalance: number, baseAmount: number = 1, maxBetAmount: number = Number.MAX_SAFE_INTEGER) {
        super(initialBalance, maxBetAmount);
        this.baseAmount = baseAmount;
    }

    private unitAt(index: number): number {
        while (this.sequence.length <= index) {
            this.sequence.push(this.sequence[this.sequence.length - 1] + this.sequence[this.sequence.length - 2]);
        }
        return this.sequence[index];
    }

    protected getNextBetListImpl(context: RouletteContext): Bet[] {
        const betAmount = Math.min(this.unitAt(this.index) * this.baseAmount, this.maxBetAmount);
        if (this.currentBalance >= betAmount && betAmount > 0) {
            return [BetHelper.createRedBet(betAmount)];
        }
        return [];
    }

    override updateStrategyParameter(betList: Bet[], spot: Spot): void {
        super.updateStrategyParameter(betList, spot);
        if (betList.length > 0) {
            if (this.wasLastBetWon({getLastSpot: () => spot} as RouletteContext)) {
                this.index = Math.max(0, this.index - 2);
            } else {
                this.index++;
            }
        }
    }
}
