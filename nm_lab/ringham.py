"""Endgames with rings on a small board, through the real finish_huge() and hammer(). ringham.py <folder> <first> <count>"""
import sys,random,io,contextlib; sys.path.insert(0,sys.argv[1])
import numpy as np, nummatch as n, planner as p
if hasattr(n, 'HOLES'): n.HOLES[0] = False  # drawn blanks have no faint numbers
n.time=type('T',(),{'time':staticmethod(__import__('time').time),'sleep':staticmethod(lambda x:None),'strftime':staticmethod(lambda *a:'')})
n.slime_goal=lambda a:0; n.button=lambda a:None; HAVE=int(sys.argv[4]) if len(sys.argv)>4 else 9; IMG=np.zeros((1140,540,3),dtype=np.int16); D=(1,1,2,2,3,3,4,4,5)
class F(n.Player):
    def __init__(s,b): s.b=b; s.level=0; s.depth={}; s.huge=s.covered=s.restarted=False; s.refused=s.synced=s.struck=s.unsure=0; s.ended=None,None; s.hammers=HAVE; s.seen_last=None; s.showing=None; s.reopened=0.0; s.unmeasured=0; s.ready=lambda: False; s.slow=lambda: None; s.counted=[]; s.left=99; s.sel=None; s.seen=None; s.used=0
    def survey(s,down=True): return [r[:] for r in s.b],[(0,0,[r[:] for r in s.b],IMG)]
    def look(s,low=None,unlike=None): return [r[:] for r in s.b],0,IMG
    def refuse(s,dead,pair,*k): dead.update({tuple(pair),tuple(pair[::-1])})
    def resync(s): return False
    def tap(s,spots,extra=None):
        for x,y in spots:
            c=int(round((y-n.Y0)/n.DY)),int(round((x-n.X0)/n.DX))
            if s.sel is None: s.sel=c; continue
            q,s.sel=(s.sel,c),None
            if p.pairs(s.b) and frozenset(q) in {frozenset(z) for z in p.pairs(s.b)}: s.b=p.after(s.b,sorted(q))
    def strike(s,x,y):
        r,c=int(round((y-n.Y0)/n.DY)),int(round((x-n.X0)/n.DX)); s.b[r][c]=0; s.used+=1; s.hammers-=1
        full=[w for w in s.b if any(w)]; s.b=full+[[0]*9]*(len(s.b)-len(full)); s.b=[w[:] for w in s.b]; return True
won=used=0; a,k=int(sys.argv[2]),int(sys.argv[3])
for seed in range(a,a+k):
    g=random.Random(seed); random.seed(seed); b=[[g.choice(D) if g.random()<.3 else 0 for _ in range(9)] for _ in range(g.choice((8,9,10,11)))]
    cells=[(r,c) for r in range(len(b)) for c in range(9)]; g.shuffle(cells)
    for _ in range(3): r,c=cells.pop(); b[r][c]=p.RING+g.choice(D)
    for _ in range(3): r,c=cells.pop(); b[r][c]=-6
    for _ in range(9): r,c=cells.pop(); b[r][c]=10+g.choice(D)
    b=[r for r in b if any(r)]; f=F(b)
    with contextlib.redirect_stdout(io.StringIO()):
        for _ in range(6):
            if not p.goals(f.b) or not p.pairs(f.b): break
            f.finish_huge()
    won+=not p.goals(f.b); used+=f.used
print(sys.argv[1],'stock',HAVE,'won',won,'of',k,'hammers',used)
