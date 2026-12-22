package com.habittracker.data.lotto

import java.io.BufferedReader
import java.io.InputStreamReader

fun main() {
    val reader = BufferedReader(InputStreamReader(System.`in`))
    while (true) {
        val header = reader.readLine() ?: return
        val (draw, unsignedSeed) = header.split(' ')
        val seed = unsignedSeed.toULong().toLong()
        val past = List(312) { reader.readLine().split(' ').map(String::toInt) }
        val result = LottoLaboratoryPool.generate(past, seed)
        val order = result.order
        val raw = result.raw.masks
        check(order.size == 12000 && raw.size == 12000 && order.toSet().size == 12000 && order.toSet() == raw.toSet())
        check(order.all { it > 0 && it ushr 45 == 0L && it.countOneBits() == 6 })
        println("$draw $unsignedSeed " + order.joinToString(" "))
    }
}
