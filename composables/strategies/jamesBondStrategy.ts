import type {Bet, RouletteContext} from '~/types';
import {BetType, Spot} from '~/types';
import {BetHelper} from '~/utils/betHelper';
import {BaseStrategy} from './baseStrategy';

/** James Bond: per 20 units — 14 on High (19-36), 5 on the six-line 13-18, 1 straight on 0.
 *  Covers 25 of 37 numbers. Nets +8 (high), +15 (13-18) or +16 (zero); loses 20 on 1-12. */
export class JamesBondStrategy extends BaseStrategy {
    private baseAmount: number;

    get name(): string { return 'James Bond Strategy'; }

    constructor(initialBalance: number, baseAmount: number = 1, maxBetAmount: number = Number.MAX_SAFE_INTEGER) {
        super(initialBalance, maxBetAmount);
        this.baseAmount = baseAmount;
    }

    protected getNextBetListImpl(context: RouletteContext): Bet[] {
        // Scale the unit down so the largest component (14 units on High) fits the max bet.
        const unit = Math.min(this.baseAmount, Math.floor(this.maxBetAmount / 14));
        const total = 20 * unit;
        if (unit > 0 && this.currentBalance >= total) {
            const sixLineSpots = [Spot.SPOT_13, Spot.SPOT_14, Spot.SPOT_15, Spot.SPOT_16, Spot.SPOT_17, Spot.SPOT_18];
            return [
                BetHelper.createHighBet(14 * unit),
                BetHelper.createBet(BetType.SIXLINE, sixLineSpots, 5 * unit),
                BetHelper.createStraightBet(Spot.SPOT_0, unit),
            ];
        }
        return [];
    }
}
