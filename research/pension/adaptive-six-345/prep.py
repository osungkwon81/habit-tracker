from review import *
work=Path(sys.argv[1])
suffix=Path('../../../app/src/main/java/com/habittracker/data/lotto/PensionFourDigits.kt')
head=Path('../first-digit-345/Head.java')
for p in [suffix,head]:
    assert read(prev/'isolation.json')['sources'][str(p)]==sha(p)
stub=work/'Dto.kt'
stub.write_text('package com.habittracker.data.local.entity\ndata class PensionLotteryDrawEntity(val roundNo:Int,val winningNumber:String)\n')
save('shadow-inputs.json',dict(created=now(),hashes={str(p):sha(p) for p in (suffix,head,prev/'Lead.java',prev/'Replay.kt','Shadow.kt','shadow-plan.json')}))
