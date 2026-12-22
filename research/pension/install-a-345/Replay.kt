package com.habittracker.data.lotto
import com.habittracker.data.local.entity.PensionLotteryDrawEntity
import Lead
import java.io.File
internal fun drawList()=File("history.dat").readLines().map { row ->
    val (r,x)=row.split(" ")
    PensionLotteryDrawEntity(r.toInt(),x)
}
internal fun generate(history:List<PensionLotteryDrawEntity>,range:IntRange):List<String>{
    val endings=PensionFourDigits(history.asReversed())
    val lead=Lead(history.map{it.winningNumber})
    return range.map{lead.fill(endings.suffix(it))}
}
fun main(){
    val history=drawList()
    val data=File("frozen.dat").readLines()
    var matches=IntArray(6)
    val result=mutableListOf<String>()
    for(r in 2..345){
        val fresh=generate(history.take(r-1),1..4)
        val ref=data[r-2].split(" ").drop(1)
        for(i in 0..3)for(k in 1..6)if(fresh[i].takeLast(k)==ref[i].takeLast(k))matches[k-1]++
        result+="$r "+fresh.joinToString(" ")
        if(fresh!=ref&&r<6)println("Mismatch $r $fresh $ref")
    }
    println("1..6 digits matched "+matches.toList())
    check(matches.all{it==1376})
    File("replayed.dat").printWriter().use{w->result.forEach{w.println(it)}}
}
