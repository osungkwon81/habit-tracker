from pathlib import Path
import time, subprocess,sys,os,hashlib
d=Path(sys.argv[1])
origin=Path("Freeze.kt").read_text()
x=origin[:origin.index('        for(p in 1..4)')]+'''        for(i in 0..15){
            jobs.add(Triple(49+i,313,600))
            jobs.add(Triple(65+i,1001,1253))
        }
'''+origin[origin.index('        for((p,a,b) in jobs)'):]
src=d/"FreezeExtra.kt"
src.write_text(x)
jdk=Path(subprocess.check_output(['/usr/libexec/java_home','-v','21'],text=True).strip())
kt=Path('/Applications/Android Studio 3.app/Contents/plugins/Kotlin/kotlinc')
jar=d/'extra.jar'
subprocess.run([kt/'bin/kotlinc','-jvm-target','17','-d',jar,d/'LottoLaboratoryPool.kt',d/'LottoHedgePool.kt',src],check=True,env=dict(os.environ,JAVA_HOME=str(jdk)))
start=int(Path('start.utc').read_text())
Path('extra-freeze.sha256').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in (src,jar,Path('추가설계.md'),Path('extra_freeze.py'))))
while not (d/'raw-48-1251-1253.dat').is_file():
    if time.time()>start+1630: raise TimeoutError('primary generation')
    time.sleep(3)
subprocess.run([jdk/'bin/java','-Xmx1800m','-XX:ActiveProcessorCount=5','-cp',str(jar)+':'+str(kt/'lib/kotlin-stdlib.jar'),'com.habittracker.data.lotto.FreezeExtraKt',d,str(start+1710)],check=True)
