package com.habittracker.data.lotto
import java.io.File
import java.util.SplittableRandom
private fun high(numbers:List<String>,truth:String):Int{
    for(i in 6 downTo 1)if(numbers.any{it.takeLast(i)==truth.takeLast(i)})return i
    return 0
}
fun main(){
    val draws=drawList()
    val base=File("replayed.dat").readLines()
    var changes=0; var same=0;var bad=0
    val grades=Array(2){IntArray(6)}
    File("compatibility.csv").printWriter().use{w->
        w.println("round,changes,originalPair,originalFour,n,keptPairFirst,keptFourFirst,p7,p6,p5,p4,p3,p1,f7,f6,f5,f4,f3,f1")
        for(r in 4..345){
            val before=base[r-2].split(" ").drop(1)
            val history=draws.take(r-1).asReversed()
            val truth=draws[r-1].winningNumber
            val pass=before.chunked(2).map{valid(it)}
            changes+=pass.count{!it}
            if(pass.all{it})same++
            val record=IntArray(12)
            var keptPair=0;var keptFour=0
            for(rep in 0..255){
                val after=before.toMutableList()
                for(pair in 0..1){
                    if(pass[pair])continue
                    val slot=pair*2+2
                    val seed=SplittableRandom(20261218345001L+rep*1000003L+slot*137L+r*1009L).nextLong(1L shl 33)*32+15+slot
                    val fixed=(1 until slot).associateWith{after[it-1]}
                    val replacement=replace(history,seed,after.take(slot).toSet(),slot,fixed,before[slot-1])
                    check(replacement!=before[slot-1]&&replacement.takeLast(4)==before[slot-1].takeLast(4))
                    after[slot-1]=replacement
                }
                if(!after.chunked(2).all{valid(it)})bad++
                check(after[0]==before[0]&&after[2]==before[2]&&after.distinct().size==4)
                if(after.take(2).contains(truth)&&before.take(2).contains(truth))keptPair++
                if(after.contains(truth)&&before.contains(truth))keptFour++
                for(i in 0..1){
                    val best=high(after.take(2*i+2),truth)
                    for(j in 0 until best){grades[i][j]++;record[i*6+j]++}
                }
            }
            w.println(listOf(r,pass.count{!it},high(before.take(2),truth),high(before,truth),256,keptPair,keptFour,*record.toTypedArray()).joinToString(","))
        }
    }
    check(bad==0)
    println("Changes $changes unchanged $same errors $bad")
    for(v in grades)println(v.map{it/256.0})
}
