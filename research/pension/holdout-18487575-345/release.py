from review import *
frozen=json.loads(Path('frozen.json').read_text())
assert all(sha(k)==v for k,v in frozen['hashes'].items())
for local,old,target in [('prior.in','rounds345.in','eval.in'),('overlay.in','issued-H4.dat','eval-overlay.in')]:
    blob=Path('../pair-18296151-345',old).read_bytes()
    assert blob.startswith(Path(local).read_bytes())
    with open(target,'xb') as out:out.write(blob)
Path('opened.json').write_text(json.dumps(dict(time=int(time.time()),lock=sha('frozen.json'),data=sha('eval.in'),overlay=sha('eval-overlay.in'))))
