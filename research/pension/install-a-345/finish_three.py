from input import *
import sys
tmp=Path(sys.argv[1])
p=Path('../../../app/src/main/java/com/habittracker/data/lotto/PensionFourDigits.kt')
body=p.read_text()
suffix=body[body.index('        val four = reduce(thousandsFrequency'):body.index('\n    }',body.index('        val four = reduce(thousandsFrequency'))]
extended=body.replace('    fun suffix(slot: Int)', '    fun fromThree(three: Int): String {\n'+suffix+'\n    }\n\n    fun suffix(slot: Int)')
assert extended!=body
(tmp/'StudySuffix.kt').write_text(extended)
save('third-issue.json',dict(locked=sha('third-locked.dat'),raw=sha('three.dat'),source=sha(p),derived=sha(tmp/'StudySuffix.kt'),created=utc()))
