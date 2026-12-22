package com.habittracker.data.lotto
import java.io.File
import java.util.concurrent.Executors
fun main(args:Array<String>){
    val h=File("draws.tsv").readLines().mapIndexed {i,line->
        val a=line.split("\t").map(String::toInt)
        check(a.size==8 && a[0]==i+1 && a.drop(1).toSet().size==7 && a.drop(1).all{it in 1..45})
        a.subList(1,7)
    }
    check(h.size==1255)
    val threads=Executors.newFixedThreadPool(3)
    fun seed(p:Int,t:Int)=(0x4449524543543235L+p*0x1D2BA63L) xor (1000003L*t)
    fun fresh(p:Int,t:Int):List<Long>{
        val prior=h.subList(0,t-1).asReversed()
        val s=seed(p,t)
        val g=LottoBalancedI09.generate(prior,s)
        val a=LottoBalancedI09.compress(g.masks,g.ranked,s,emptySet()).take(10).map(g.masks::get)
        val seen=a.toMutableSet()
        fun get(label:String):List<Long>{
            val v=requireNotNull(LottoLaboratoryPool.Variant.forSource(label))
            val b=LottoLaboratoryPool.generate(prior,s,v,t)
            check(b.order.size==12000)
            val games=LottoLaboratoryPool.compress(b.order,s,seen,v).final
            check(games.size==10 && games.all{seen.add(it)})
            return games
        }
        return listOf(t.toLong(),p.toLong(),s)+a+get(LottoLaboratoryPool.SECOND_SOURCE_LABEL)+get(LottoLaboratoryPool.SOURCE_LABEL)
    }
    try{
        for(p in (3301..3316)+(3321..3336)+(3341..3356)+(2001..2016)+(2101..2200)+(3001..3010)){
            val first=if(p>=3301)505+150*((p-3301)/20) else if(p<2101)955 else 1106
            val root=if(p in 3001..3010)File(args[0],"extra") else File(args[0])
            val old=File(root,"fixed/$p.tsv")
            val saved=if(old.exists() && p<3301) old.readLines().associate{v->
                val a=v.split("\t").take(33).map(String::toLong)
                a[0].toInt() to a
            } else emptyMap()
            val base=File(args[1],"base/$p.tsv").readLines()
            check(base.size==150)
            val dest=File("input/$p.tsv")
            if(dest.exists())continue
            val jobs=(first..first+149).map { t->threads.submit<String>{
                val cache=saved[t]
                val x=if(cache!=null && t!=first+p%149) cache else fresh(p,t).also{check(cache==null||it==cache)}
                check(x.size==33 && x.take(13).joinToString("\t")==base[t-first] && x[2]==seed(p,t))
                check(x.drop(3).toSet().size==30 && x.drop(3).all{it.countOneBits()==6 && it ushr 45==0L})
                x.joinToString("\t")
            }}
            val part=File("input/$p.part")
            part.bufferedWriter().use{w->jobs.forEach{w.write(it.get());w.newLine()}}
            check(part.renameTo(dest))
            println("$p\t$first\t"+System.currentTimeMillis()/1000)
        }
    }finally{threads.shutdownNow()}
}
