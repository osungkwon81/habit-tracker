from st_bank import *
def get():
 s,b=allrefs();g=b['g']
 v=subprocess.check_output(['./upper'],input=np.ascontiguousarray(g).tobytes())
 val=np.frombuffer(v,'i4').reshape(*g.shape[:-1],2)
 assert np.all(val[:,:,1:5]==[113500,2350])
 with open('state/upper.npy','xb') as fp:np.save(fp,val)
 table('비교군확률','방식 5등이상 4등이상 3등이상 1등 세방식5등이상',[[name,b['v'][:71,:,j,0].mean()*100/N,*val[:71,:,j].mean((0,1))*100/N,1000/N,b['v'][:71,:,j,1].mean()*100/N] for j,name in enumerate(names)])
 save('확률기준.json',dict(when=time.time(),data=sha('state/upper.npy'),source=sha('upper.cpp'),binary=sha('upper'),count=len(val)*150*len(names)))
 print(val.shape,int(time.time()))
if __name__=='__main__':get()
