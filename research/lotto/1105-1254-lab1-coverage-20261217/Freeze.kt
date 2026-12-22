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
        // 3개 묶음 확정 후 원본 진단용 일치 수만 남긴다. 새 후보 선발에서는 이 열을 읽지 않는다.
        val truth=LottoBatchCoverage.mask(history[t-1])
        val diag=listOf(g.masks,rraw,oraw).flatMap { pool ->
            check(pool.size==12000)
            val n=IntArray(7)
            for (m in pool) n[(m and truth).countOneBits()]++
            n.drop(3)
        }
        return out.joinToString("\t")+"\t"+diag.joinToString("\t")
    }
    try {
        for(p in (2001..2016)+(2101..2196)) {
            val path=File("fixed/$p.tsv")
            check(!path.exists())
            val first=if(p<=2016)955 else 1105
            if(System.currentTimeMillis()/1000>=stop) break
            val jobs=(first..first+149).map { t->threads.submit<String>{sample(p,t)} }
            val tmp=File("fixed/$p.part")
            tmp.bufferedWriter().use { f -> for (job in jobs) { f.write(job.get());f.newLine() } }
            check(tmp.renameTo(path))
            println("$p\t"+(System.nanoTime()-start)/1000000+"\t"+System.currentTimeMillis()/1000)
        }
    } finally {threads.shutdownNow()}
}
