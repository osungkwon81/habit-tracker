package com.habittracker.data.lotto
import com.habittracker.data.local.entity.PensionLotteryDrawEntity
import java.io.File
import java.util.SplittableRandom

private fun permitted(numbers:List<String>, history:List<PensionLotteryDrawEntity>): Boolean {
    return try {
        val left=numbers.take(2)
        val right=numbers.drop(2)
        requirePensionPair(left)
        requirePensionPair(right)
        require(left.last().last()<right.first().last())
        require(differingPositionCount(left.last(),right.first())>=3)
        require(numbers.map { it.takeLast(2) }.distinct().size==4)
        require(history.none {it.winningNumber in numbers})
        true
    } catch (_:IllegalArgumentException){false}
}
fun main(args:Array<String>) {
    val draws=drawList()
    if(args[0]=="virtual"){
        val archive=File("../install-a-345/frozen.dat").readLines()
        for(r in 2..345){
            val current=draws.take(r-1)
            check(generate(current,1..2)+generate(current,3..4)==archive[r-2].split(" ").drop(1))
        }
        println("A matches all 1376 slots")
        File(args[1]).printWriter().use{out->
            for(i in 0 until 1024){
                val history=draws.take(282).toMutableList()
                val random=SplittableRandom(20261219113847L+10000019L*i)
                for(r in 283..345){
                    val a=generate(history,1..4)
                    val y=random.nextInt(1000000).toString().padStart(6,'0')
                    out.println("$i $r "+a.joinToString(" ")+" "+y)
                    history.add(PensionLotteryDrawEntity(r,y))
                }
            }
        }
        println("1024 x 63 complete")
    } else{
        File("app-check.csv").printWriter().use { f->
            f.println("code,round,d12,d23,d34,strictAscending,passed")
            for(code in args){
                var passed=0
                for((index,line) in File("issued-$code.dat").readLines().withIndex()){
                    val data=line.split(' ');val r=data.first().toInt()
                    check(r==index+2)
                    val values=data.drop(1)
                    val gaps=values.zipWithNext {x,y->differingPositionCount(x,y)}
                    val sorted=values.zipWithNext().all{it.first.last()<it.second.last()}
                    val ok=permitted(values,draws.take(r-1))
                    if(ok)passed++
                    f.println("$code,$r,"+gaps.joinToString(",")+",$sorted,$ok")
                }
                if(code!="A" && code!="P")check(passed==344)
                println("$code $passed")
            }
        }
    }
}
