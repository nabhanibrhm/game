"""bomb() against pictures, no phone. bombtest.py <picture with a slime in view> [picture of an empty view]"""
import sys, os, tempfile, numpy as np; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); from PIL import Image; import nummatch as n
im=Image.open(sys.argv[1]).convert('RGB').resize((540,1140)); arr=np.asarray(im)
def bar(c): a=arr.copy(); a[975:1025,60:480]=c; return Image.fromarray(a)
gray,orange,offer=bar((130,130,130)),bar((250,150,20)),Image.fromarray(arr//4)
plus=arr.copy(); plus[1010:1050,222:262]=(60,200,60); plus=Image.fromarray(plus)
n.HERE=tempfile.mkdtemp(); os.mkdir(n.HERE+'/new'); n.time=type('T',(),{'time':staticmethod(lambda:0),'sleep':staticmethod(lambda x:None)})
b=n.clear_read(arr.astype(np.int16),n.grid(arr.astype(np.int16))); print('slimes',n.slime_goal(arr.astype(np.int16)),'pairs',n.pairs(b),'stock',n.stock(arr.astype(np.int16),225))
p=n.Player.__new__(n.Player); p.behind=lambda a: None; p.lost=0; p.bombed=[None,0,0]
def run(name,shots,lost,level=346,first=im,again=1):
    p.level,p.lost=level,lost; p.seen_last=np.asarray(first,dtype=np.int16)
    for k in range(again):
        q=list(shots); T=[]; n.screencap=lambda: q.pop(0) if len(q)>1 else q[0]; p.tap=lambda s,*k: T.append([(int(x),int(y)) for x,y in s])
        print(name,k,'->',p.bomb(b),T)
run('normal',[im,gray,orange,im],0,again=4); run('offer',[im,offer],1); run('not chosen',[im,gray,gray],2); run('green plus',[plus],3,first=plus); run('other level',[im,gray,orange,im],4,level=400)
if len(sys.argv)>2:  # a view of the empty lower end: it must scroll up, then bomb
    e=Image.open(sys.argv[2]).convert('RGB').resize((540,1140)); p.look=lambda low,a: print('  scrolls','down' if low else 'up')
    run('empty view',[e,im,gray,orange,im],7)
