import random, statistics, math
from dataclasses import dataclass

RED={1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36}
def is_red(n): return n in RED
def is_black(n): return 1<=n<=36 and n not in RED
def dozen(n): return 0 if n==0 else (n-1)//12+1

# Bet representation: (kind, amount) kind: 'red','black','even','odd','low','high','doz1','doz2','doz3','straight0' etc
PAYOUT={'red':1,'black':1,'even':1,'odd':1,'low':1,'high':1,'doz1':2,'doz2':2,'doz3':2}
def bet_win(kind,n):
    if kind=='red': return is_red(n)
    if kind=='black': return is_black(n)
    if kind=='even': return n>0 and n%2==0
    if kind=='odd': return n>0 and n%2==1
    if kind=='low': return 1<=n<=18
    if kind=='high': return 19<=n<=36
    if kind.startswith('doz'): return dozen(n)==int(kind[3])
    if kind.startswith('straight'): return n==int(kind[8:])
    if kind.startswith('cover'): return False
    return False
def payout_of(kind):
    if kind.startswith('doz'): return 2
    if kind.startswith('straight'): return 35
    return 1

class Strat:
    name="base"
    def __init__(self, bal=1000, base=10, maxbet=100):
        self.bal=bal; self.init=bal; self.base=base; self.maxbet=maxbet
        self.reset_state()
    def reset_state(self): pass
    def bets(self, hist): return []  # list of (kind, amt)
    def update(self, bets, n, net): pass
    def clamp(self, amt): return max(0, min(amt, self.maxbet, self.bal))

# --- classic strategies (even-money red unless noted) ---
class Fixed(Strat):
    name="Fixed (flat)"
    def bets(self,hist):
        a=self.clamp(self.base); return [('red',a)] if a>0 else []
class Martingale(Strat):
    name="Martingale"
    def reset_state(self): self.cur=self.base
    def bets(self,hist):
        a=self.clamp(self.cur); return [('red',a)] if a>0 else []
    def update(self,bets,n,net):
        self.cur=self.base if net>0 else self.cur*2
class GrandMartingale(Strat):
    name="Grand Martingale"
    def reset_state(self): self.cur=self.base
    def bets(self,hist):
        a=self.clamp(self.cur); return [('red',a)] if a>0 else []
    def update(self,bets,n,net):
        self.cur=self.base if net>0 else self.cur*2+self.base
class ReverseMartingale(Strat):
    name="Paroli / Reverse Martingale (3-step)"
    def reset_state(self): self.cur=self.base; self.streak=0
    def bets(self,hist):
        a=self.clamp(self.cur); return [('red',a)] if a>0 else []
    def update(self,bets,n,net):
        if net>0:
            self.streak+=1
            self.cur=self.base if self.streak>=3 else self.cur*2
            if self.streak>=3: self.streak=0
        else:
            self.cur=self.base; self.streak=0
class DAlembert(Strat):
    name="D'Alembert"
    def reset_state(self): self.cur=self.base
    def bets(self,hist):
        a=self.clamp(self.cur); return [('red',a)] if a>0 else []
    def update(self,bets,n,net):
        if net>0: self.cur=max(self.base, self.cur-self.base)
        elif net<0: self.cur+=self.base
class ReverseDAlembert(Strat):
    name="Reverse D'Alembert"
    def reset_state(self): self.cur=self.base
    def bets(self,hist):
        a=self.clamp(self.cur); return [('red',a)] if a>0 else []
    def update(self,bets,n,net):
        if net>0: self.cur+=self.base
        elif net<0: self.cur=max(self.base, self.cur-self.base)
class Fibonacci(Strat):
    name="Fibonacci"
    def reset_state(self): self.seq=[1,1]; self.i=0
    def bets(self,hist):
        a=self.clamp(self.seq[self.i]*self.base); return [('red',a)] if a>0 else []
    def update(self,bets,n,net):
        if net>0: self.i=max(0,self.i-2)
        elif net<0:
            self.i+=1
            while len(self.seq)<=self.i: self.seq.append(self.seq[-1]+self.seq[-2])
class Labouchere(Strat):
    name="Labouchere (1-2-3-4)"
    def reset_state(self): self.seq=[1,2,3,4]
    def bets(self,hist):
        if not self.seq: self.seq=[1,2,3,4]
        unit=self.seq[0]+self.seq[-1] if len(self.seq)>1 else self.seq[0]
        a=self.clamp(unit*self.base); return [('red',a)] if a>0 else []
    def update(self,bets,n,net):
        if net>0:
            if len(self.seq)>1: self.seq=self.seq[1:-1]
            elif self.seq: self.seq=[]
        elif net<0:
            unit=(bets[0][1]//self.base) if bets else 0
            self.seq.append(unit)
class OscarsGrind(Strat):
    name="Oscar's Grind"
    def reset_state(self): self.cur=self.base; self.cycle_profit=0
    def bets(self,hist):
        a=self.clamp(self.cur); return [('red',a)] if a>0 else []
    def update(self,bets,n,net):
        self.cycle_profit+=net
        if self.cycle_profit>=self.base:
            self.cycle_profit=0; self.cur=self.base
        elif net>0:
            # raise by 1 unit but not beyond needed to reach +1 unit cycle profit
            need=self.base-self.cycle_profit
            self.cur=min(self.cur+self.base, max(self.base,need))
class OneThreeTwoFour(Strat):
    name="1-3-2-4"
    def reset_state(self): self.seq=[1,3,2,4]; self.i=0
    def bets(self,hist):
        a=self.clamp(self.seq[self.i]*self.base); return [('red',a)] if a>0 else []
    def update(self,bets,n,net):
        if net>0:
            self.i+=1
            if self.i>=len(self.seq): self.i=0
        else: self.i=0
class Cocomo(Strat):
    name="Cocomo (existing, x1.5, opposite colour)"
    def reset_state(self): self.cur=self.base
    def bets(self,hist):
        a=self.clamp(self.cur)
        if a<=0: return []
        if not hist: return [('red',a)]
        last=hist[-1]
        return [('black',a)] if is_red(last) else [('red',a)]
    def update(self,bets,n,net):
        self.cur=self.base if net>0 else int(self.cur*1.5)
class JamesBond(Strat):
    name="James Bond (scaled /10, cap-aware)"
    # original: 14 on high(19-36), 5 on sixline 13-18 (here approx doz? use street coverage via doz is wrong) -> implement as high 14, second dozen partial: use 'high' + straight coverage not available; approximate with high + low-dozen combo is inaccurate, so implement via multiple straights in engine below separately
    pass
class DozenPair(Strat):
    name="2-Dozen coverage (flat)"
    def bets(self,hist):
        a=self.clamp(self.base)
        # need 2*a <= bal
        if self.bal<2*a: return []
        return [('doz1',a),('doz2',a)]
class DozenPairMartingale(Strat):
    name="2-Dozen Martingale"
    def reset_state(self): self.cur=self.base
    def bets(self,hist):
        a=self.clamp(self.cur)
        if self.bal<2*a: a=self.bal//2
        if a<=0: return []
        return [('doz1',a),('doz2',a)]
    def update(self,bets,n,net):
        # net for pair: win => +amt, lose => -2amt ; need double+ to recover: multiply by 3? classic: double the pair each loss? Use x2 progression on unit, net win resets
        self.cur=self.base if net>0 else self.cur*2
class ContraDAlembertDozen(Strat):
    name="Dozen rotation flat"
    def reset_state(self): self.i=0
    def bets(self,hist):
        a=self.clamp(self.base); return [(f'doz{self.i%3+1}',a)] if a>0 else []
    def update(self,bets,n,net): self.i+=1

def run_one(strat_cls, spins_seq, bal=1000, base=10, maxbet=100, **kw):
    s=strat_cls(bal=bal, base=base, maxbet=maxbet, **kw) if kw else strat_cls(bal=bal, base=base, maxbet=maxbet)
    hist=[]; peak=bal; maxdd=0; wagered=0; ruined=False
    for n in spins_seq:
        if s.bal<=0: ruined=True; break
        bs=s.bets(hist)
        bs=[(k,a) for k,a in bs if a>0]
        total=sum(a for _,a in bs)
        if total>s.bal: # scale down proportionally like TS would fail to bet? TS strategies check individually; approximate: skip
            bs=[]; total=0
        if bs:
            payout=sum(a + a*payout_of(k) for k,a in bs if bet_win(k,n))
            net=payout-total
            s.bal+=net; wagered+=total
            s.update(bs,n,net)
        hist.append(n)
        peak=max(peak,s.bal); maxdd=max(maxdd, peak-s.bal)
    if s.bal<=0: ruined=True
    return dict(final=s.bal, profit=s.bal-bal, ruined=ruined, maxdd=maxdd, wagered=wagered)

def benchmark(classes, sessions=4000, rounds=500, bal=1000, base=10, maxbet=100, seed=42):
    rng=random.Random(seed)
    # common random numbers: pre-generate all spin sequences
    seqs=[[rng.randrange(37) for _ in range(rounds)] for _ in range(sessions)]
    rows=[]
    for cls in classes:
        res=[run_one(cls, seq, bal, base, maxbet) for seq in seqs]
        finals=[r['final'] for r in res]
        rows.append(dict(name=cls.name,
            p_profit=sum(1 for r in res if r['profit']>0)/sessions,
            p_ruin=sum(1 for r in res if r['ruined'])/sessions,
            p_target10=sum(1 for r in res if r['profit']>=100)/sessions,
            mean=statistics.mean(finals), median=statistics.median(finals),
            p5=sorted(finals)[int(sessions*0.05)], avg_dd=statistics.mean(r['maxdd'] for r in res),
            avg_wagered=statistics.mean(r['wagered'] for r in res)))
    return rows

if __name__=="__main__":
    classes=[Fixed,Martingale,GrandMartingale,ReverseMartingale,DAlembert,ReverseDAlembert,Fibonacci,Labouchere,OscarsGrind,OneThreeTwoFour,Cocomo,DozenPair,DozenPairMartingale]
    for rounds in (100,500,1000):
        rows=benchmark(classes, sessions=3000, rounds=rounds)
        print(f"\n=== European, init 1000, base 10, maxBet 100, rounds={rounds}, sessions=3000 (common spins) ===")
        print(f"{'strategy':42} {'P(profit)':>9} {'P(+10%)':>8} {'P(ruin)':>8} {'mean':>8} {'median':>8} {'p5':>7} {'avgDD':>7} {'wagered':>9}")
        for r in sorted(rows, key=lambda x:-x['p_profit']):
            print(f"{r['name']:42} {r['p_profit']*100:8.1f}% {r['p_target10']*100:7.1f}% {r['p_ruin']*100:7.1f}% {r['mean']:8.0f} {r['median']:8.0f} {r['p5']:7.0f} {r['avg_dd']:7.0f} {r['avg_wagered']:9.0f}")
