"""play() itself on a standing picture, without a phone: python nm_lab/playtest.py <picture> <seconds> prints the first taps. Each tap changes nothing."""
import os,sys,time,json,numpy as np; sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')]
import numpy as np; from PIL import Image; import nummatch as n
class Stop(Exception): pass
im=Image.open(sys.argv[1]).convert('RGB').resize((540,1140)); taps=[]
n.screencap=lambda: im; n.json.dump=lambda *a,**k: None
class E:
    k=0
    def frame(s,seq=-1,t=0): s.k+=1; time.sleep(.03); return s.k,im
    def restart(s): pass
class F(n.Player):
    def tap(s,spots,extra=None):
        s.tapped=time.time(); spots=s.cleared(spots) if spots and s.seen is not None else spots
        taps.append((round(time.time()-T,1),spots,bool(extra))); s.seen=None; return True
    def away(s): return False
    def ready(s): return False
    def slow(s): return None
    def finish(s): print('finish()'); return 0
    def across(s,x): print('across()'); return False
    def look(s,low=None,unlike=None):
        a=np.asarray(im,dtype=np.int16); o=n.grid(a); return n.clear_read(a,o),o,a
    def rescue(s,i,w): print('RESCUE',w); raise Stop
    def refuse(s,*a): pass
    def resync(s): return False
class H:
    def ask(s,c): return n.MAIN
n.Shell,n.Eyes=H,E; T=time.time(); p=F()
import threading,_thread; threading.Timer(float(sys.argv[2]),_thread.interrupt_main).start()
try: p.play()
except (Stop,KeyboardInterrupt): pass
print(len(taps),'taps',taps[:6])
