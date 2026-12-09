import sys, random, statistics
sys.path.insert(0,'/home/hatch/workspace/roulette-analysis')
from backtest import *

class AIFinal(Strat):
    """Exact TS logic to be shipped: 2-dozen recovery, per-dozen amount = base+cycleLoss,
    total per spin clamped to maxBet, max 4 recovery steps then reset, profit lock +3*base, loss lock -50*base"""
    name="AI Final (dozpair, total-capped)"
    def reset_state(self): self.cycle_loss=0; self.step=0; self.locked=False
    def bets(self,hist):
        if self.locked: return []
        if self.bal>=self.init+3*self.base: self.locked=True; return []
        if self.bal<=self.init-50*self.base: self.locked=True; return []
        want=self.base+self.cycle_loss
        per=min(want, self.maxbet//2, self.bal//2)
        if per<self.base: return []
        return [('doz1',per),('doz2',per)]
    def update(self,bets,n,net):
        if net>0: self.cycle_loss=0; self.step=0
        elif net<0:
            self.cycle_loss+=-net; self.step+=1
            if self.step>=4: self.cycle_loss=0; self.step=0

class AIRed(Strat):
    name="AI Red variant (total-capped trivially)"
    def reset_state(self): self.cycle_loss=0; self.step=0; self.locked=False
    def bets(self,hist):
        if self.locked: return []
        if self.bal>=self.init+3*self.base: self.locked=True; return []
        if self.bal<=self.init-50*self.base: self.locked=True; return []
        a=min(self.base+self.cycle_loss, self.maxbet, self.bal)
        return [('red',a)] if a>=self.base else []
    def update(self,bets,n,net):
        if net>0: self.cycle_loss=0; self.step=0
        elif net<0:
            self.cycle_loss+=-net; self.step+=1
            if self.step>=4: self.cycle_loss=0; self.step=0

def run(make, seqs):
    finals=[]; wag=[]
    for seq in seqs:
        s=make(); hist=[]; w=0
        for n in seq:
            if s.bal<=0: break
            bs=[(k,a) for k,a in s.bets(hist) if a>0]; tot=sum(a for _,a in bs)
            if tot>s.bal: bs=[]; tot=0
            if bs:
                pay=sum(a+a*payout_of(k) for k,a in bs if bet_win(k,n)); net=pay-tot
                s.bal+=net; w+=tot; s.update(bs,n,net)
            hist.append(n)
        finals.append(s.bal); wag.append(w)
    S=len(seqs); finals_s=sorted(finals)
    return f"P(profit)={sum(1 for f in finals if f>1000)/S*100:.1f}% ruin={sum(1 for f in finals if f<=0)/S*100:.1f}% mean={statistics.mean(finals):.0f} median={statistics.median(finals):.0f} p5={finals_s[int(S*0.05)]} wagered={statistics.mean(wag):.0f}"

for rounds in (100,500,1000):
    for seed in (42,123,777):
        rng=random.Random(seed); seqs=[[rng.randrange(37) for _ in range(rounds)] for _ in range(3000)]
        print(f"rounds={rounds} seed={seed} DOZPAIR-FINAL: {run(lambda: AIFinal(), seqs)}")
        print(f"rounds={rounds} seed={seed} RED-FINAL    : {run(lambda: AIRed(), seqs)}")
