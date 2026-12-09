import type {Bet, RouletteContext} from '~/types';
import {BetHelper} from '~/utils/betHelper';
import {BaseStrategy} from './baseStrategy';

/** Two-dozen coverage (flat): bet one unit on the 1st and 2nd dozens.
 *  Wins 24/37 of spins for a net +1 unit; loses 2 units on the 3rd dozen or zero. */
export class DozenPairStrategy extends BaseStrategy {
    private baseAmount: number;

    get name(): string { return 'Two-Dozen Coverage Strategy'; }

    constructor(initialBalance: number, baseAmount: number = 1, maxBetAmount: number = Number.MAX_SAFE_INTEGER) {
        super(initialBalance, maxBetAmount);
        this.baseAmount = baseAmount;
    }

    protected getNextBetListImpl(context: RouletteContext): Bet[] {
        const perDozen = Math.min(this.baseAmount, this.maxBetAmount);
        if (perDozen > 0 && this.currentBalance >= perDozen * 2) {
            return [BetHelper.createFirstDozenBet(perDozen), BetHelper.createSecondDozenBet(perDozen)];
        }
        return [];
    }
}
