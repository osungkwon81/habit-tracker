package com.habittracker.data.lotto
import java.io.File
import Lead
fun main(){
    val history=drawList()
    val original=File("frozen.dat").readLines()
    File("third-output.dat").printWriter().use{w->
        for(row in File("three.dat").readLines()){
            val r=row.substringBefore(' ').toInt()
            val three=row.split(" ").drop(1).map{it.toInt()}
            val inputs=history.take(r-1)
            val engine=PensionFourDigits(inputs.asReversed())
            val lead=Lead(inputs.map{it.winningNumber})
            val expected=original[r-2].split(" ").drop(1)
            for(value in expected)check(lead.fill(engine.fromThree(value.takeLast(3).toInt()))==value)
            val made=three.mapIndexed{i,x->
                val value=lead.fill(engine.fromThree(x))
                check(value.takeLast(2)==expected[i%4].takeLast(2))
                value
            }
            w.println(r.toString()+" "+made.joinToString(" "))
        }
    }
}
