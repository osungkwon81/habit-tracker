from st_bank import *
sources=['wheel','repair','forge','steps','crest']
def main():
 for tag in sources:
    c=wait(folder(tag)/'done.json',600)
    assert list(c['files'])==list(map(str,seeds))
    assert all(sha(f'work/{tag}/{k}.bin')==v['exact'] for k,v in c['files'].items())
 save('통합계획.json',dict(when=time.time(),banks=sources,proof={t:sha(folder(t)/'done.json') for t in sources},random='0xe14578e416c92751'))
 loader['produce']('united',244,4)
if __name__=='__main__':main()
