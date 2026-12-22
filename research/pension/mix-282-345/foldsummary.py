import struct,csv,gzip,json
from scoring import METRIC,BASE,triple,specs,Path
def summarize():
    trio={s[0] for s in specs('fixed.lst') if triple(s)}
    rows=struct.iter_unpack('<40i',Path('fold.raw').read_bytes())
    groups={};rankings={}
    with gzip.open('folds.csv.gz','xt') as file:
        w=csv.writer(file)
        w.writerow(['id',*[str(r)+'_'+g for r in [93,156,219] for g in METRIC+['lost']]])
        for row in rows:
            w.writerow(row)
            i=row[0]
            parts=[row[j:j+13] for j in [1,14,27]]
            sums=[sum(c) for c in zip(*parts)]
            if i==BASE:base=parts;ref=sums
            g=(i-BASE)//10**6
            if g!=0 and i not in trio:continue
            good=sum(all(x[j]>=y[j] for j in range(7,12)) for x,y in zip(parts,base))
            up=sum(sums[j]>ref[j] for j in range(7,12))
            score=(sums[12],-good,-up,*[-n for n in sums[7:12][::-1]],*[-n for n in sums[1:6][::-1]],i)
            if g==0:groups[str(i)]=dict(id=i,totals=sums,good=good,up=up,parts=parts)
            else:
                for arm in (str(g),'all'):
                    if arm not in rankings or score<rankings[arm]:
                        rankings[arm]=score
                        groups[arm]=dict(id=i,totals=sums,good=good,up=up,parts=parts)
    print('Earlier 189 draws, base and auxiliary',groups[str(BASE)]['totals'],groups['all'])
    with open('earlier.json','x') as f:json.dump(groups,f,indent=2)
if __name__=='__main__':summarize()
