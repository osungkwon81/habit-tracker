from observed import *
def create():
 meta=wait('고정메뉴.json',100);x=actual()
 names=meta['keys'];a=atoms()
 scores=x['h'];sponsors=x['f']
 def line(vals):return ''.join(map(str,vals.astype(int).tolist()))
 titles=['설치 방식 10번 원본과 95998번 압축','이전 H 기준','이전 B 기준','이전 V 기준','이전 Z-S4 기준','Z 원본 내 균등 10게임','균등 10게임','통합 원본 내 균등 10게임']
 for key,p,q,g in meta['plans'][8:]:
    titles.append((choices[key.split('_')[0]]+'　'+a[p][0]+' → '+a[q][0]) if g else '항상 '+a[p][0])
 data=dict(keys=names,main=names.index(meta['goals']['main']),ref=4,guard=names.index(meta['goals']['guard']),seeds=seeds,description=titles,
     fixed=[line(r) for r in sponsors],grades=[[line(h) for h in row.T] for row in scores])
 assert len(titles)==len(names)
 doc=Path('viewer.html').read_text()
 text=json.dumps(data,ensure_ascii=False,separators=(',',':'))
 assert '<' not in text
 doc=doc.replace('DATA_HERE',text)
 target=out/'회차비교.html'
 with target.open('x') as fp:fp.write(doc)
 q=json.loads(target.read_text().split('type="application/json">',1)[1].split('</script>')[0])
 assert np.array_equal(np.array([[list(h) for h in row] for row in q['grades']],dtype='u1').transpose(0,2,1),x['h'])
 assert np.array_equal(np.array([list(h) for h in q['fixed']],dtype='u1'),x['f'])
 print('viewer',sha(target),len(names),time.time())
if __name__=='__main__':create()
