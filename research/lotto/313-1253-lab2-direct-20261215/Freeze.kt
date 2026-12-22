package com.habittracker.data.lotto

import java.io.File
import java.nio.ByteOrder
import java.nio.ByteBuffer
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

fun main(args:Array<String>) {
    val folder = File(args[0])
    val history = File("draws.tsv").readLines().mapIndexed { i,line ->
        val x = line.trim().split("\t").map(String::toInt)
        check(x.first()==i+1 && x.size==8 && x.drop(1).distinct().size==7 && x.drop(1).all { it in 1..45 })
        x.subList(1,7)
    }
    check(history.size==1253)
    val exec = Executors.newFixedThreadPool(4)
    val start = System.nanoTime()
    val c5 = LottoLaboratoryPool.Variant.C5
    val deadline = args[1].toLong()
    fun run(panel:Int, from:Int, to:Int) {
        val path=File(folder,"raw-$panel-$from-$to.dat")
        if (path.exists()) return
        val tmp=File(folder,path.name+".partial")
        val tasks = (from..to).map { round ->
            exec.submit<ByteArray> {
                val seed = (0x4449524543543235L + panel*0x1D2BA63L) xor (round * 1000003L)
                val prior = history.subList(0,round-1).asReversed()
                val raw=LottoLaboratoryPool.generate(prior,seed,c5)
                val comp=LottoLaboratoryPool.compress(raw.order,seed,emptySet(),c5)
                val row=ByteBuffer.allocate(8*(2+12000)+2*(160+48+10+6000)).order(ByteOrder.LITTLE_ENDIAN)
                row.putInt(round).putInt(panel).putLong(seed)
                val pos=HashMap<Long,Int>(18000)
                raw.order.forEachIndexed { i,m ->
                    check(m.countOneBits()==6 && (m ushr 45)==0L && pos.put(m,i)==null)
                    row.putLong(m)
                }
                var prev=pos.keys.toSet()
                for ((games,n) in listOf(comp.initial to 160,comp.middle to 48,comp.final to 10)) {
                    check(games.size==n && games.distinct().size==n && games.all { it in prev })
                    games.forEach { row.putShort(pos.getValue(it).toShort()) }
                    prev=games.toSet()
                }
                raw.raw.masks.take(6000).forEach { row.putShort(pos.getValue(it).toShort()) }
                check(!row.hasRemaining())
                row.array()
            }
        }
        tmp.outputStream().buffered().use { out ->
            tasks.forEach { out.write(it.get()) }
        }
        check(tmp.renameTo(path))
        println("ready "+path.name+" "+((System.nanoTime()-start)/1e9).toInt()+"s")
    }
    try {
        val jobs=mutableListOf<Triple<Int,Int,Int>>()
        for(p in 1..6) jobs.add(Triple(p,313,700))
        for(p in 7..12) jobs.add(Triple(p,701,1000))
        for(p in 13..72) jobs.add(Triple(p,1001,1253))
        for((p,a,b) in jobs) for (x in a..b step 50) {
            if (System.currentTimeMillis()/1000L >= deadline) return
            run(p,x,minOf(x+49,b))
        }
    } finally { exec.shutdownNow() }
}
