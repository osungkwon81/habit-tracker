from baseline import *
import sys,subprocess,os
work=Path(sys.argv[1])
root=Path('../../../app/src/main/java/com/habittracker')
def cut(path,s,e):
    text=(root/path).read_text()
    i=text.index(s)
    return text[i:text.index(e,i)].replace('private fun ','internal fun ')
def java(cmd):
    subprocess.run(cmd,check=True)
if sys.argv[2]=='virtual':
    (work/'Dto.kt').write_text('package com.habittracker.data.local.entity\ndata class PensionLotteryDrawEntity(val roundNo:Int,val winningNumber:String)\n')
    v=cut('ui/lotto/PensionLotteryGeneratorViewModel.kt','private fun differingPositionCount(', 'private const val GENERATOR_ANALYSIS_WEEKS')
    ar=cut('data/lotto/LotteryCandidateArchive.kt','private fun requirePensionPair(numbers:', 'private fun readPensionReceipts(')
    (work/'Check.kt').write_text('package com.habittracker.data.lotto\n'+v+ar)
    cache=Path.home()/'.gradle/caches/modules-2/files-2.1'
    packages=['org.jetbrains.kotlin/'+x+'/2.0.21' for x in ('kotlin-compiler-embeddable','kotlin-stdlib','kotlin-script-runtime','kotlin-daemon-embeddable')]+['org.jetbrains.kotlin/kotlin-reflect/1.6.10','org.jetbrains.kotlinx/kotlinx-coroutines-core-jvm/1.6.4','org.jetbrains.intellij.deps/trove4j/1.0.20200330','org.jetbrains/annotations/13.0']
    jars=[str(next((cache/p).glob('*/'+p.split('/')[1]+'-'+p.split('/')[2]+'.jar'))) for p in packages]
    cp=str(work)+':'+jars[1]
    (work/'cp').write_text(cp)
    if not (work/'Lead.class').exists(): java(['javac','--release','17','-d',work,'../first-digit-345/Head.java',prev/'Lead.java'])
    java(['java','-Xmx512m','-cp',':'.join(jars),'org.jetbrains.kotlin.cli.jvm.K2JVMCompiler','-no-stdlib','-no-reflect','-jvm-target','17','-cp',cp,'-d',work,work/'Dto.kt',work/'Check.kt',root/'data/lotto/PensionFourDigits.kt',prev/'Replay.kt','Audit.kt'])
else:
    for name,items in [('A',a),('P',p)]:
        Path('issued-'+name+'.dat').write_text(''.join(str(i)+' '+' '.join(row)+'\n' for i,row in items.items()))
java(['java','-Xmx512m','-cp',(work/'cp').read_text(),'com.habittracker.data.lotto.AuditKt',*sys.argv[2:]])
