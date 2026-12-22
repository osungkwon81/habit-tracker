package com.habittracker.data.lotto
import java.io.File
import java.util.concurrent.Executors
fun main(args:Array<String>) {
    val h=File("draws.tsv").readLines().mapIndexed { i, line ->
        val v=line.split("\t").map(String::toInt)
        check(v.size==8 && v[0]==i+1 && v.drop(1).distinct().size==7 && v.drop(1).all{it in 1..45})
        v.subList(1,7)
    }
    check(h.size==1255)
    val pool=Executors.newFixedThreadPool(3)
    fun generate(p:Int,t:Int):String {
        val seed=(0x4449524543543235L+p*0x1D2BA63L) xor (1000003L*t)
        val r=LottoBalancedI09.generate(h.subList(0,t-1).asReversed(),seed)
        val g=LottoBalancedI09.compress(r.masks,r.ranked,seed,emptySet()).take(10).map(r.masks::get)
        check(g.size==10 && g.toSet().size==10 && r.masks.size==12000)
        return (listOf(t.toLong(),p.toLong(),seed)+g).joinToString("\t")
    }
    val saved=File(args.first())
    try {
        for (p in (2001..2016)+(2101..2171)+(3001..3010)+(2172..2200)){
            val dir=if(p>=3001)File(saved,"extra") else saved
            val f=File(dir,"fixed/$p.tsv")
            val first=if(p<2101)955 else 1106
            val range=first..first+149
            val rows=if(p<=2171 || p>=3001) f.readLines().associate { line ->
                val fields=line.split("\t").take(13)
                fields[0].toInt() to fields.joinToString("\t")
            } else emptyMap()
            val path=File("base/$p.tsv")
            check(!path.exists())
            val jobs=range.map {t -> pool.submit<String> {
                val old=rows[t]
                if(old!=null && t!=first+(p%149)) old else {
                    val fresh=generate(p,t)
                    check(old==null || old==fresh) { "cache mismatch $p $t" }
                    fresh
                }
            }}
            val data=jobs.map{it.get()}
            check(data.size==150)
            path.writeText(data.joinToString("\n",postfix="\n"))
            println("$p\t${System.currentTimeMillis()/1000}")
        }
    } finally {pool.shutdownNow()}
}
