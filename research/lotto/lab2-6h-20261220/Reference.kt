package com.habittracker.data.lotto
import java.io.File
import java.util.concurrent.Executors
fun main(){
    val h=File("draws.tsv").readLines().mapIndexed { i, line ->
        val v=line.split("\t").map(String::toInt)
        check(v.size==8&&v.first()==i+1&&v.drop(1).distinct().size==7&&v.drop(1).all{it in 1..45})
        v.subList(1,7)
    }
    check(h.size==1255)
    val executor=Executors.newFixedThreadPool(3)
    try {
        for(p in listOf(3321)+(3341..3346)+(2001..2016)+(2101..2200)+(3001..3010)){
            val first=if(p==3321)655 else if(p>=3341)805 else if(p<2101)955 else 1106
            val target=File("data/$p.tsv")
            if(target.exists())continue
            val priorRows=File("../30games-9h-20261220/input/$p.tsv").readLines()
            val jobs=(first..first+149).map { t ->executor.submit<String>{
                val prior=h.subList(0,t-1).asReversed()
                val seed=(0x4449524543543235L+p*0x1D2BA63L) xor (1000003L*t)
                val data=priorRows[t-first].split("\t").map(String::toLong)
                check(data.take(3)==listOf(t.toLong(),p.toLong(),seed))
                val pool=LottoLaboratoryPool.generate(prior,seed)
                val fresh=LottoLaboratoryPool.compress(pool.order,seed,emptySet()).final
                val replay=LottoLaboratoryPool.compress(pool.order,seed,data.subList(3,23).toSet()).final
                check(fresh.size==10&&fresh.distinct().size==10&&replay==data.subList(23,33))
                (data.take(3)+fresh).joinToString("\t")
            }}
            val tmp=File("data/$p.part")
            tmp.bufferedWriter().use { w->jobs.forEach {w.write(it.get());w.newLine()} }
            check(tmp.renameTo(target))
            println("$p "+System.currentTimeMillis()/1000)
        }
    } finally {executor.shutdownNow()}
}
