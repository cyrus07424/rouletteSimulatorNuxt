import numpy as np, random, json, statistics, copy, sys

RED=np.zeros(37,dtype=bool)
for n in [1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36]: RED[n]=True
DOZ=np.zeros(37,dtype=int)
for n in range(1,37): DOZ[n]=(n-1)//12+1
COLOR=np.where(RED,0,2); COLOR[1:37]=np.where(RED[1:37],0,1); COLOR[0]=2

def evaluate(g, spins, init=1000.0, maxbet=100.0):
    S,T=spins.shape
    bal=np.full(S,init); anchor=np.full(S,init)
    cycle_loss=np.zeros(S); step=np.zeros(S,dtype=int)
    locked=np.zeros(S,dtype=bool); cool=np.zeros(S,dtype=int)
    last_col=np.full(S,-1); streak=np.zeros(S,dtype=int)
    wagered=np.zeros(S)
    unit=max(1.0, init*g['unit_pct'])
    for t in range(T):
        if not np.any(~locked & (bal>0)):
            # still need nothing; all locked/ruined -> break
            break
        n=spins[:,t]
        # trigger
        bet=np.ones(S,dtype=bool)
        if g['trigger']>0:
            want_col = 1-last_col if g['trigger_mode']==0 else last_col  # fade / follow
            bet = (streak>=g['trigger']) & (last_col>=0) & (last_col<2)
        else:
            want_col=np.zeros(S,dtype=int)
        active=(~locked)&(bal>0)&bet
        if np.any(active):
            # amount
            if g['prog']==0: amt=unit+g['beta']*cycle_loss
            elif g['prog']==1: amt=unit*(g['mult']**step)
            elif g['prog']==2: amt=np.full(S,unit)
            else: amt=unit+step*unit
            if g['target']==0:  # red (or triggered colour)
                amt=np.minimum(amt, maxbet); amt=np.minimum(amt, bal)
                amt=np.where(amt>=1, amt, 0)
                col=np.where(g['trigger']>0, want_col, 0)
                win=np.zeros(S,dtype=bool)
                win |= (col==0)&RED[n]; win |= (col==1)&(~RED[n])&(n!=0)
                net=np.where(win, amt, -amt)
                w=amt
            else:  # dozen pair 1&2
                per=np.minimum(amt, maxbet/2); per=np.minimum(per, bal/2)
                per=np.where(per>=1, per, 0)
                win=(DOZ[n]==1)|(DOZ[n]==2)
                net=np.where(win, per, -2*per)
                w=2*per
            do=active&(w>0)
            if np.any(do):
                wagered[do]+=w[do]
                bal[do]+=net[do]
                won=do&(net>0); lost=do&(net<0)
                cycle_loss[won]=0; step[won]=0
                cycle_loss[lost]+=-net[lost]; step[lost]+=1
                reset=lost&(step>=g['cap'])
                cycle_loss[reset]=0; step[reset]=0
        # locks
        if g['pl_units']>0:
            hit=(bal>=anchor+g['pl_units']*unit)
            locked|=hit
            if g['cooldown']>0: cool=np.where(hit, g['cooldown'], cool)
        if g['ll_units']>0:
            hit=(bal<=anchor-g['ll_units']*unit)
            locked|=hit
            if g['cooldown']>0: cool=np.where(hit, g['cooldown'], cool)
        # cooldown countdown & re-entry with ratcheted anchor
        if g['cooldown']>0:
            dec=locked&(cool>0); cool[dec]-=1
            re=locked&(cool==0)&(bal>0)
            if np.any(re):
                locked[re]=False; anchor[re]=bal[re]; cycle_loss[re]=0; step[re]=0
        # streak update
        c=COLOR[n]
        same=c==last_col
        streak=np.where(same, streak+1, 1); last_col=c
    profit=bal-init
    p_profit=float(np.mean(profit>0)); p_ruin=float(np.mean(bal<=0))
    p_big=float(np.mean(profit>=0.05*init)); p_bad=float(np.mean(bal<=0.8*init))
    fitness=p_profit + 0.5*p_big - 2.0*p_ruin - 0.25*p_bad - 0.00002*float(np.mean(wagered))
    return dict(fitness=fitness, p_profit=p_profit, p_ruin=p_ruin, p_big=p_big, p_bad=p_bad,
                mean=float(np.mean(bal)), median=float(np.median(bal)), wagered=float(np.mean(wagered)), finals=bal)

GENES=dict(
    target=[0,1], prog=[0,1,2,3], cap=[1,2,3,4,5,6,8], trigger=[0,2,3,4], trigger_mode=[0,1],
    cooldown=[0,20,50,100],
)
def random_genome(rng):
    return dict(target=rng.choice([0,1]), prog=rng.choice([0,1,2,3]), cap=rng.choice([1,2,3,4,5,6,8]),
        unit_pct=float(rng.choice([0.0025,0.005,0.01,0.015,0.02,0.03])),
        beta=float(rng.uniform(0.5,1.5)), mult=float(rng.uniform(1.3,3.0)),
        pl_units=rng.choice([0,1,2,3,4,5,6,8,10,15]), ll_units=rng.choice([0,15,25,35,50,75,100,150]),
        trigger=rng.choice([0,0,2,3,4]), trigger_mode=rng.choice([0,1]), cooldown=rng.choice([0,0,0,20,50,100]))
def mutate(g,rng):
    g=copy.deepcopy(g)
    for k in ('target','prog','cap','trigger','trigger_mode','cooldown'):
        if rng.random()<0.12: g[k]=rng.choice(GENES[k])
    if rng.random()<0.3: g['unit_pct']=float(np.clip(g['unit_pct']*rng.uniform(0.6,1.6),0.001,0.05))
    if rng.random()<0.3: g['beta']=float(np.clip(g['beta']+rng.uniform(-0.3,0.3),0.2,2.0))
    if rng.random()<0.3: g['mult']=float(np.clip(g['mult']+rng.uniform(-0.4,0.4),1.1,3.5))
    if rng.random()<0.2: g['pl_units']=rng.choice([0,1,2,3,4,5,6,8,10,15])
    if rng.random()<0.2: g['ll_units']=rng.choice([0,15,25,35,50,75,100,150])
    return g
def crossover(a,b,rng):
    return {k:(a[k] if rng.random()<0.5 else b[k]) for k in a}

def run_ga(gens=25, popn=48, sessions=600, T=500, seed=1):
    rng=random.Random(seed); npr=np.random.default_rng(seed)
    pop=[random_genome(rng) for _ in range(popn)]
    # seed the shipped AI design as one individual
    pop[0]=dict(target=0, prog=0, cap=4, unit_pct=0.01, beta=1.0, mult=2.0, pl_units=3, ll_units=50, trigger=0, trigger_mode=0, cooldown=0)
    hall=[]
    for gen in range(gens):
        spins=npr.integers(0,37,size=(sessions,T))
        scored=[]
        for g in pop:
            r=evaluate(g, spins); scored.append((r['fitness'], g, r))
        scored.sort(key=lambda x:-x[0])
        hall.append(scored[0])
        print(f"gen {gen:2d} best fit={scored[0][0]:.3f} P(profit)={scored[0][2]['p_profit']*100:.1f}% ruin={scored[0][2]['p_ruin']*100:.1f}% mean={scored[0][2]['mean']:.0f} med={scored[0][2]['median']:.0f} genome={json.dumps(scored[0][1])}", flush=True)
        elites=[g for _,g,_ in scored[:6]]
        children=list(elites)
        while len(children)<popn:
            def tourney():
                cand=rng.sample(scored,3); return max(cand,key=lambda x:x[0])[1]
            children.append(mutate(crossover(tourney(),tourney(),rng),rng))
        pop=children
    return hall

if __name__=="__main__":
    hall=run_ga()
    tops={}
    for fit,g,r in hall:
        tops[json.dumps(g,sort_keys=True)]=g
    print("\n=== distinct hall-of-fame genomes ===")
    for s,g in tops.items(): print(s)
    json.dump(list(tops.values()), open('/home/hatch/workspace/roulette-analysis/ga_hall.json','w'), indent=1)
