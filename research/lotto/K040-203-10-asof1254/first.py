from bridge import *
for q in [c,a,j,u,l]:
    for leaf in ['scratch','runs']:loc(q,leaf+'/unused')
for leaf in ['chosen','fit','fixed']:loc(c,leaf+'/unused')
for leaf in ['secondary','refined']:loc(a,leaf+'/unused')
for fi in ['draws.tsv','template-P.tsv','template-Q.tsv']:shutil.copyfile(c/fi,loc(c,fi))
dest=loc(c,'fixed/2101.tsv')
dest.write_text((c/'fixed/2101.tsv').read_text().strip()+'\n'+(out/'anchor.tsv').read_text())
jobs=[(c,'propose'),(c,'fit'),(a,'hybrid'),(a,'anneal'),(a,'relabel'),(j,'joint'),(u,'fusion'),(u,'near'),(l,'swap')]
batch(jobs)
if not loc(c,'chosen/2101.bin').exists():run(c,'propose')
for file in ['chosen/2101.bin','chosen/2101.pool']:confirm(c,file)
run(c,'fit');confirm(c,'fit/2101.bin')
for program,dest in [('hybrid','runs'),('anneal','secondary'),('relabel','refined')]:
    run(a,program,dest+'/2101.dat','scratch/'+program+'.tmp')
    confirm(a,dest+'/2101.dat')
run(j,'joint');confirm(j,'runs/2101.dat')
