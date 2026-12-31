"""Plays simulated tall levels through the real Player.finish() of nummatch.py with a pretend phone.
python finish_test.py slime|other [count]"""
import os,sys,random; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.path.join(HERE,'..')]
import io,contextlib
import sim, planner as p, nummatch as n
class Pic:  # stands in for a screenshot
    def __init__(s,l,first): s.l,s.first=l,first
n.time=type('T',(),{'time':staticmethod(__import__('time').time),'sleep':staticmethod(lambda x:None),'strftime':staticmethod(lambda *a:'')})
class Fake(n.Player):
    def __init__(s,L): s.L,s.first,s.sel,s.level,s.scrolls,s.miss,s.m,s.looks=L,0,None,0,0,0,0,0; s.depth={}; s.huge=False; s.covered=False; s.hammers=s.struck=0; s.ended=(None,None); s.refused=s.synced=0; s.restarted=False; s.left=99; s.stuck=set(); s.sh=type('H',(),{'ask':staticmethod(lambda c:(s.stuck.clear(),n.MAIN)[1] if 'force-stop' in c else n.MAIN)})()
    def look(s,low=None,unlike=None):
        s.looks+=1; bottom=max(len(s.L.b)-12,0)
        if low is not None:
            f=bottom if low else 0; s.scrolls+=f!=s.first; s.first=f
        s.first=min(s.first,bottom)
        return ([] if not s.L.left() else s.L.show(s.first,12)),0,Pic(s.L,s.first)
    def tap(s,spots,extra=None):
        for x,y in spots:
            c=(int(round((y-n.Y0)/n.DY))+s.first,int(round((x-n.X0)/n.DX)))
            if s.sel is None: s.sel=c; continue
            q=(s.sel,c); s.sel=None
            ok={frozenset(z) for z in p.pairs(s.L.show())}
            if DESYNC and s.m==12 and not s.stuck and not s.synced: s.stuck={id(s.L)}; s.bad=next(iter(ok),None)
            if s.stuck and frozenset(q) in ok and (q[0][1]+q[1][1])%2==0: s.miss+=1; s.refusals=getattr(s,'refusals',0)+1; continue
            if frozenset(q) in ok: s.L.match(q); s.m+=1; s.first=min(s.first,max(len(s.L.b)-12,0))
            else: s.miss+=1
n.Player.refuse=lambda s,dead,pair,whole,pics: dead.update({tuple(pair),tuple(pair[::-1])})
n.slime_goal=lambda a:a.l.slimes
n.button=lambda a:None
n.empty_view=lambda a:False
DESYNC=bool(os.environ.get('DESYNC'))
def join(t,l):
    k=l[2].first
    if t[2].first!=0 or not t[0] or not l[0]: return None,0
    return t[0][:k]+l[0],k
n.join=join
n.Player.joined=lambda s,t,l,down=True:join(t,l)
def one(seed):
    random.seed(seed); L=sim.Level(seed)
    f=Fake(L); 
    with contextlib.redirect_stdout(io.StringIO()):
        for _ in range(8):
            if not L.left() or not p.pairs(L.show()): break
            f.finish()
    return not L.left(),bool(L.left() and p.pairs(L.show())),f.scrolls,f.looks,f.miss,f.m,f.synced
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    n_=int(sys.argv[2]) if len(sys.argv)>2 else 30
    want=sys.argv[1]=='slime'
    seeds=[x for x in range(50000,51500) if (lambda L:L.rows>=15 and bool(L.slimes)==want)(sim.Level(x))][:n_]
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(one,seeds))
    m=lambda i:sum(r[i] for r in R)/len(R)
    print(sys.argv[1],'levels',len(R),'won',sum(r[0] for r in R),'gave up with pairs left',sum(r[1] for r in R),'scrolls %.1f looks %.1f taps that did nothing %.1f matches %.1f restarts %.1f'%(m(2),m(3),m(4),m(5),m(6)))
