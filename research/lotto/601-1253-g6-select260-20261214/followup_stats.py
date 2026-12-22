from confirm import *
from report import read_summary
import runpy
stats=runpy.run_path(str(HERE/'compare.py'))
paired,wait_for=stats['paired'],stats['wait_for']
from post_first import identify_final
def detail(taglist,label):
    picked=identify_final()
    if taglist!=NEW:
        heap=read_summary(taglist)
        ids=[0,*picked]
        g=heap['grades'][:,ids];app=heap['app'];auto=heap['random']
    else:
        for p in range(102,126):
            wait_for(f'check-{p}.npz')
            wait_for(f'finalist-{p}.npz')
        for t in NEW:wait_for(f'app-{t}.npz')
        g=np.concatenate([np.load(HERE/f'finalist-{p}.npz')['grades'] for p in range(102,126)])
        t3=np.concatenate([np.load(HERE/f'check-{p}.npz')['grades'][:,0:1] for p in range(102,126)])
        app=np.concatenate([np.load(HERE/f'app-{t}.npz')['grades'] for t in NEW])
        auto=np.concatenate([np.load(HERE/f'app-{t}.npz')['random'] for t in NEW])
        g=np.concatenate((t3,g),axis=1);ids=[0,*picked]
    paired(label,ids,g,app,auto)
    print('CI verified',label,now(),flush=True)
if __name__=='__main__':
    detail(PRIMARY,'기본최종1등')
    detail(NEW,'새시드최종1등')
