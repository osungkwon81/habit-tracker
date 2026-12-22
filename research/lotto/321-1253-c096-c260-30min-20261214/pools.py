from inputs import HERE,WORK,PREV,ORIG
import time,sys,json,hashlib,numpy as np
import collect as old
import run as control
old.HERE=HERE
control.HERE=HERE
def base(p):
    tag=f'p{p}'
    old.PANELS[tag]=(p,1001,1253)
    t=time.time()
    while not old.ready(tag):
        if time.time()-t>540:raise TimeoutError(tag)
        time.sleep(4)
    old.gather(tag)
    control.score(tag)
if __name__=='__main__':
    for p in sys.argv[2:]:base(int(p))
