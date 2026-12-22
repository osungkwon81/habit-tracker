package com.habittracker.data.lotto
import java.io.File
import java.util.SplittableRandom

private fun matches(v:String,t:String):Int{
    var j=0
    while(j<6 && v[5-j]==t[5-j])j++
    return j
}
private fun far(x:String,y:String)=x.indices.count{x[it]!=y[it]}>=3
private fun score(t:List<String>,y:String)=t.maxOf{matches(it,y)}
fun main(){
    val history=drawList()
    val original=File("replayed.dat").readLines()
    var failures=0;var n=0
    val repetitions=256
    File("replacement.csv").printWriter().use{w->
        w.println("round,count,slot,method,eligible,original,repeats,failed,distinct,first,after,pairGapFails,p0,p7,p6,p5,p4,p3,p1")
        for(r in 2..345){
            val each=original[r-2].split(" ").drop(1)
            val draws=history.take(r-1).asReversed()
            val previous=draws.map{it.winningNumber}.toSet()
            val y=history[r-1].winningNumber
            for(size in listOf(2,4))for(slot in 1..size){
                val issued=each.take(size)
                val fixed=(1..size).filter{it!=slot}.associateWith{each[it-1]}
                val old=issued[slot-1]
                val excluded=issued.toSet()
                val neighbors=listOfNotNull(fixed[slot-1],fixed[slot+1])
                val available=(0..99).map{it.toString().padStart(2,'0')+old.takeLast(4)}
                    .filter{it !in excluded&&it !in previous}
                val strict=available.filter{x->neighbors.all{far(x,it)}}
                val five=available.filter{it.takeLast(5)==old.takeLast(5)}
                val strict5=strict.filter{it.takeLast(5)==old.takeLast(5)}
                val originalScore=score(issued,y)
                for(mode in listOf("old4","old5fallback","A5")){
                    val freq=IntArray(7)
                    val seen=mutableSetOf<String>()
                    val limit=if(mode=="A5")five.size else repetitions
                    var fail=0;var first="-";var after=-1;var beyond=0
                    val eligible=when(mode){"A5"->five.size;"old4"->strict.size;else->strict5.size}
                    for(rep in 0 until limit){
                        val prng=SplittableRandom(20261218345001L+rep*1000003L+slot*137L+r*1009L)
                        val seed=prng.nextLong(1L shl 33)*32+15+slot
                        check((seed%32L).toInt()-15==slot)
                        val x=when{
                            mode=="A5"->five[rep]
                            mode=="old5fallback"&&strict5.isNotEmpty()->strict5[prng.nextInt(strict5.size)]
                            r<4->{fail++;continue}
                            else->try{replace(draws,seed,excluded,slot,fixed,old)}catch(e:IllegalStateException){
                                if(e.message?.contains("조건에 맞는 번호를 생성하지 못했습니다.")!=true)throw e
                                fail++;continue
                            }
                        }
                        check(x!=old && x in available && x.takeLast(4)==old.takeLast(4))
                        if(mode!="A5")check(x in strict)
                        val updated=issued.mapIndexed{i,v->if(i+1==slot)x else v}
                        check(updated.distinct().size==size&&updated.map{it.last()}==issued.map{it.last()})
                        check(updated.zip(issued).count{(v,u)->v!=u}==1)
                        val result=score(updated,y)
                        check((result>=4)==(originalScore>=4))
                        if(mode=="A5")check((result>=5)==(originalScore>=5))
                        if(rep==0){first=x;after=result}
                        if(size==2&&slot==2&&!far(x,each[2]))beyond++
                        seen+=x;freq[result]++;n++
                    }
                    check(fail+freq.sum()==limit)
                    if(r>=4)failures+=fail
                    w.println(listOf(r,size,slot,mode,eligible,originalScore,limit,fail,seen.size,first,after,beyond,*freq.toTypedArray()).joinToString(","))
                }
            }
        }
    }
    println("Samples $n failures after round 3 $failures")
}
