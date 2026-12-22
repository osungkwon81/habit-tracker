package com.habittracker.data.lotto
import com.habittracker.data.local.entity.PensionLotteryDrawEntity
import java.io.File
import java.util.SplittableRandom
fun main(args:Array<String>){
    val stop=args.single().toLong()
    val first=File("history.dat").useLines{lines->lines.take(282).map{line->
        PensionLotteryDrawEntity(line.substringBefore(" ").toInt(),line.substringAfter(" "))
    }.toList()}
    check(first.size==282)
    var blocks=0
    val w=System.out.bufferedWriter()
    do{
        val history=first.toMutableList()
        val rng=SplittableRandom(20261219013319L+10000019L*blocks)
        for(r in 283..345){
            val t=generate(history,1..4)
            check(t.distinct().size==4&&t.map{it.last()}==t.map{it.last()}.sorted())
            if(r==283||r==345)check(generate(history,1..2)+generate(history,3..4)==t)
            val gaps=if(valid(t.take(2))&&valid(t.drop(2)))1 else 0
            val answer=rng.nextInt(1000000).toString().padStart(6,'0')
            w.write(blocks.toString()+" "+r+" "+t.joinToString(" ")+" "+gaps+" "+answer+"\n")
            history+=PensionLotteryDrawEntity(r,answer)
        }
        blocks++
        w.flush()
    }while(System.currentTimeMillis()/1000<stop)
    w.close()
}
