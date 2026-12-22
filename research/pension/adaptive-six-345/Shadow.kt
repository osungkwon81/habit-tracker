package com.habittracker.data.lotto
import com.habittracker.data.local.entity.PensionLotteryDrawEntity
import java.io.File
import java.util.SplittableRandom
fun main(args:Array<String>){
    val initial=File("../install-a-345/history.dat").useLines{rows->
        rows.take(282).map{PensionLotteryDrawEntity(it.substringBefore(' ').toInt(),it.substringAfter(' '))}.toList()
    }
    check(initial.size==282)
    val ref=File("../install-a-345/frozen.dat").useLines{it.first{v->v.startsWith("283 ")}.split(" ").drop(1)}
    File(args.single()).printWriter().use{out->
        for(i in 0 until 4096){
            val h=initial.toMutableList()
            val random=SplittableRandom(20261219102613L+10000019L*i)
            for(r in 283..345){
                val batch=generate(h,1..4)
                if(r==283)check(batch==ref)
                if(r==345)check(generate(h,1..2)+generate(h,3..4)==batch)
                val number=random.nextInt(1000000).toString().padStart(6,'0')
                out.println(i.toString()+" "+r+" "+batch.joinToString(" ")+" "+number)
                h+=PensionLotteryDrawEntity(r,number)
            }
            if(i%256==255)out.flush()
        }
    }
    println("4096 blocks, 258048 simulated targets")
}
