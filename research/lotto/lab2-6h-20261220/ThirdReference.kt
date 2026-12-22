package com.habittracker.data.lotto
import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder

fun main(){
    val prior=File("draws.tsv").readLines().map { it.split("\t").subList(1,7).map(String::toInt) }
    val table=ByteBuffer.wrap(File("signals.bin").readBytes()).order(ByteOrder.LITTLE_ENDIAN)
    val p=2101
    val bytes=File("../1106-1255-lab3-20261219/result/prediction/$p.decks").readBytes()
    val reference=ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
    val lab=LottoLaboratoryPool.Variant.forSource("실험실 3")!!
    var tested=0
    for(t in 505..1255){
        val h=prior.subList(0,t-1).asReversed()
        val scores=LottoLaboratory2162.scores(h)
        for(i in 0..44)check(scores[i]==table.getInt(((t-505)*24*45+13*45+i)*4)){"$t at $i"}
        if(t<1106)continue
        val seed=(0x4449524543543235L+p*0x1D2BA63L) xor (1000003L*t)
        val v=LottoLaboratoryPool.generate(h,seed,lab,t)
        val g=v.raw.masks
        check(g.size==12000 && g.toSet().size==12000 && g==v.order)
        val first=LottoLaboratoryPool.compress(g,seed,emptySet(),lab).final
        check(first.size==10 && first.indices.all { first[it]==reference.getLong(((t-1106)*12*10+6*10+it)*8) })
        val skip=setOf(g[0],g[18])
        check(LottoLaboratoryPool.compress(g,seed,skip,lab).final==g.subList(20,30))
        check(LottoLaboratory2162.select(g, skip, 20)==(20..39).toList())
        for(b in g.indices step 10){
            var all=0L
            for(i in b until b+10){
                check(g[i].countOneBits()==6&&g[i] ushr 45==0L)
                for(j in b until i)check((g[i] and g[j]).countOneBits()==if(i<b+6)1 else 0)
                all=all or g[i]
            }
            check(all.countOneBits()==45)
            tested++
        }
    }
    println("scores=751 draws=150 groups=$tested")
}
