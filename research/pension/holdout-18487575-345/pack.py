from review import *
hist,base=loadInputs(345)
with open('history.dat','w') as out:
    for i,v in hist.items():print(i,v,file=out)
for code,rows in base.items():
    with open('issued-'+code+'.dat','w') as out:
        for i,x in rows.items():print(i,*x,file=out)
for name,fp in json.loads(Path('frozen.json').read_text())['models'].items():
    assert Path('issued-'+name+'.dat').read_bytes().startswith(Path('dev-'+name+'.dat').read_bytes())
    assert sha('dev-'+name+'.dat')==fp['pathHash']
