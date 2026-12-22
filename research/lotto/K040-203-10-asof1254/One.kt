package com.habittracker.data.lotto

import java.io.File
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

fun main(args: Array<String>) {
    val history = File("draws.tsv").readLines().mapIndexed { i,line ->
        val x=line.trim().split("\t").map(String::toInt)
        check(x.size==8 && x[0]==i+1 && x.drop(1).distinct().size==7 && x.drop(1).all { it in 1..45 })
        x.subList(1,7)
    }
    check(history.size==1254)
    val stop=args[0].toLong()
    val threads=Executors.newFixedThreadPool(4)
    val start=System.nanoTime()
    fun sample(p:Int,t:Int):String {
        val seed=(0x4449524543543235L+p*0x1D2BA63L) xor (1000003L*t)
        val prior=history.subList(0,t-1).asReversed()
        val g=LottoBalancedI09.generate(prior,seed)
        val balanced=LottoBalancedI09.compress(g.masks,g.ranked,seed,emptySet()).take(10).map(g.masks::get)
        val reserve=balanced.toMutableSet()
        fun plan(source:String):Pair<List<Long>,List<Long>> {
            val v=requireNotNull(LottoLaboratoryPool.Variant.forSource(source))
            val raw=LottoLaboratoryPool.generate(prior,seed,v,t)
            check(raw.order.size==12000 && raw.order.toSet().size==12000)
            val top=LottoLaboratoryPool.compress(raw.order,seed,reserve,v).final
            check(top.all { it in raw.order && reserve.add(it) })
            return top to raw.order
        }
        val (r5,rraw)=plan(LottoLaboratoryPool.SECOND_SOURCE_LABEL)
        val (old,oraw)=plan(LottoLaboratoryPool.SOURCE_LABEL)
        val all=balanced+r5+old
        check(all.size==30 && reserve.size==30 && all.all { it.countOneBits()==6 && it ushr 45==0L })
        check(r5.indices.all { i-> (0 until i).all { j -> (r5[i] and r5[j]).countOneBits()<=1 } })
        val out=listOf(t.toLong(),p.toLong(),seed)+all
        return out.joinToString("\t")
    }
    try { println(sample(2101,1255)) } finally { threads.shutdownNow() }
}
