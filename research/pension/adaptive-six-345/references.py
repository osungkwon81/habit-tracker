from review import *
def compile_reference():
    y,a=data()
    basic=read(prev/'tables.json')['stats']
    results={}
    for key in ['A','walk','wide','control','exclude']:
        m=basic[key]
        item=[m['2']['periods'][j]['cum']+m['4']['periods'][j]['cum'] for j in range(6)]
        item.append(m['2']['all']['cum']+m['4']['all']['cum'])
        item.append([round(sum(row[j] for row in item[1:5]),5) for j in range(12)])
        assert all(abs(sum(row[j] for row in item[:6])-item[6][j])<.0001 for j in range(12))
        results[key]=item
    assert aggregate(sequence(a,y))==results['A']
    save('references.json',dict(results=results,source=sha(prev/'tables.json'),prior='install-a-345',date=now()))
    print('prior replay benchmarks')
    for k,v in results.items():print(k,v[6],v[5])
if __name__=='__main__':compile_reference()
