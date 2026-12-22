package com.habittracker.data.lotto
import java.io.File
import java.util.SplittableRandom
private fun difference(a:String,b:String)=a.indices.count{a[it]!=b[it]}
private fun issue(pair:Int,r:Int,values:List<String>,run:Int):List<Ticket>{
    val seed=SplittableRandom(20261218345001L+run*500009L+r).nextLong(1L shl 33)*32+2*pair
    return values.mapIndexed{i,x->
        val stored=seed+16+i
        val slot=(stored%32).toInt()-15
        check(slot==pair*2+1+i)
        Ticket(slot,x,stored)
    }
}
private fun persist(t:List<Ticket>)=t.joinToString("\n"){it.seed.toString()+" "+it.number}
private fun restore(text:String)=text.lines().map{
    val (s,value)=it.split(" ")
    val seed=s.toLong()
    Ticket((seed%32).toInt()-15,value,seed)
}
private fun pending(four:List<Ticket>,occupied:Set<Int>,excluded:Set<String>):List<Ticket>{
    for(pair in 0..1){
        val due=missingTickets(four.subList(pair*2,pair*2+2),pair,occupied,excluded)
        if(due.isNotEmpty())return due
    }
    return emptyList()
}
fun main(){
    val history=drawList()
    val archived=File("frozen.dat").readLines()
    var all=0;var first=0;var second=0;var next=0;var resume=0;var seedTrials=0;var bad=0
    File("split.csv").printWriter().use{w->
        w.println("round,set1,set2,set3,set4,gap12,gap23,gap34,firstOK,secondOK,allOK,noDuplicates,noExtra")
        for(r in 2..345){
            val original=archived[r-2].split(" ").drop(1)
            val prev=history.take(r-1)
            val four=generate(prev,1..4)
            val left=generate(prev,1..2)
            val firstStored=restore(persist(issue(0,r,left,0)))
            val right=generate(history.subList(0,r-1).map{it.copy()},3..4)
            val issued=firstStored+restore(persist(issue(1,r,right,1)))
            val values=issued.map{it.number}
            check(values==four&&four==original&&issued.map{it.slot}==(1..4).toList())
            check(left.last().last()<right.first().last()&&values.all{v->prev.none{it.winningNumber==v}})
            check(values.distinct().size==4&&values.map{it.last()}.distinct().size==4)
            val ok1=valid(left);val ok2=valid(right)
            if(ok1)first++
            if(ok2)second++
            if(ok1&&ok2)all++
            val gaps=(0..2).map{difference(values[it],values[it+1])}
            check(ok1==(gaps[0]>=3)&&ok2==(gaps[2]>=3))
            check(!valid(left.reversed())&&!valid(right.reversed())&&!valid(listOf(left.first(),left.first())))
            for(roll in 0..255){
                val rerun=issue(0,r,left,2*roll)+issue(1,r,right,2*roll+1)
                check(rerun.map{it.number}==values)
                check(rerun.map{it.slot}==issued.map{it.slot})
                seedTrials++
            }
            // absent / draft only / excluded only / saved / already replaced
            for(code in 0 until 625){
                var q=code
                val state=List(4){val s=q%5;q/=5;s}
                val occupied=(1..4).filter{state[it-1] in setOf(1,3,4)}.toMutableSet()
                val excluded=values.filterIndexed{i,_->state[i]==2||state[i]==3}.toMutableSet()
                var remaining=(1..4).filter{state[it-1]==0}
                for(call in 0..2){
                    val expected=remaining.takeWhile{(it-1)/2==(remaining.first()-1)/2}
                    val result=pending(issued,occupied,excluded)
                    if(expected!=result.map{it.slot})bad++
                    check(result.all{it.number==values[it.slot-1]})
                    check(pending(issued,occupied,excluded)==result)
                    next++
                    if(expected.isEmpty())break
                    occupied.addAll(expected)
                    remaining=remaining.drop(expected.size)
                }
                check(remaining.isEmpty()&&pending(issued,occupied,excluded).isEmpty())
                resume++
            }
            w.println(listOf(r,*values.toTypedArray(),*gaps.toTypedArray(),ok1,ok2,ok1&&ok2,true,true).joinToString(","))
        }
    }
    check(bad==0)
    val summary="rounds=344 first=$first second=$second both=$all states=$resume requests=$next mismatches=$bad seeds=$seedTrials"
    File("split-summary.txt").writeText(summary+"\n")
    println(summary)
}
