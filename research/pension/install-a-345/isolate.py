from input import *
import sys
work=Path(sys.argv[1])
source=Path('../../../app/src/main/java/com/habittracker')
vm=source/'ui/lotto/PensionLotteryGeneratorViewModel.kt'
archive=source/'data/lotto/LotteryCandidateArchive.kt'
suffix=source/'data/lotto/PensionFourDigits.kt'
v=vm.read_text();a=archive.read_text()
def fragment(text,start,end):
    p=text.index(start);return text[p:text.index(end,p)]
sampler=fragment(v,'private class Pension3019875Sampler(', 'private fun planFirstPensionFour(')
compare=fragment(v,'private fun differingPositionCount(', 'private const val GENERATOR_ANALYSIS_WEEKS')
validate=fragment(a,'private fun requirePensionPair(numbers:', 'private fun readPensionReceipts(')
filtering=fragment(a,'val missing = issued.filterIndexed { i, item -> pair * 2 + i + 1 !in occupiedSlots','if (missing.isNotEmpty())')
assert 'return@withRecordLock missing' in a
body='''package com.habittracker.data.lotto
import com.habittracker.data.local.entity.PensionLotteryDrawEntity
'''+sampler+compare+validate+'''
internal data class Ticket(val slot:Int, val number:String, val seed:Long)
internal fun missingTickets(issued:List<Ticket>, pair:Int, occupiedSlots:Set<Int>, excluded:Set<String>): List<Ticket> {
    '''+filtering+'''
    return missing
}
internal fun valid(t: List<String>):Boolean=try { requirePensionPair(t); true } catch(e:IllegalArgumentException){false}
internal fun replace(draws:List<PensionLotteryDrawEntity>,seed:Long,ban:Set<String>,slot:Int,others:Map<Int,String>,old:String):String =
    Pension3019875Sampler(draws,seed,ban){}.pick(slot,others,others.values.toList(),old.last(),old.takeLast(4))
'''
(work/'Parts.kt').write_text(body)
(work/'Dto.kt').write_text('package com.habittracker.data.local.entity\ndata class PensionLotteryDrawEntity(val roundNo:Int,val winningNumber:String)\n')
save('isolation.json',dict(sources={str(p):sha(p) for p in [vm,archive,suffix,Path('../first-digit-345/Head.java')]},
     fragments={k:hashlib.sha256(s.encode()).hexdigest() for k,s in dict(sampler=sampler,compare=compare,validate=validate,missing=filtering).items()},
     detail="앱의 끝 네 자리 클래스와 발급 묶음 검사·누락 슬롯 계산·품절 교체 함수를 분리 실행한다. 과거 추첨 입력은 회차·여섯 자리만 사용한다. 앞 두 자리는 A 실험용이며 안드로이드 화면, Room, 실제 발급 파일, 서버를 실행하지 않는다."))
