package com.habittracker.data.lotto
import com.habittracker.data.local.entity.PensionLotteryDrawEntity
import java.io.File
import java.util.SplittableRandom
import kotlin.math.min
private val policies=listOf("legacy4","prefer5","onlyA")
private val cases=listOf("original","one","secondRefusal","tenRefusals")
private fun joint(x:String,y:String):Int{
    var k=0
    while(k<6&&x[5-k]==y[5-k])k++
    return k
}
private class Result{
    var calls=0L;var failed=0L;var unchanged=0L;var keepFive=0L;var keepFour=0L
    var exactSets=0L;var sameTiming=0L;var bothTiming=0L;var surviving=0L;var sameBatch=0L
    val totals=LongArray(6)
    fun record(base:List<String>,issued:List<String>,result:List<String>?,n:Int,index:Int,y:String){
        calls++
        if(result==null){failed++;return}
        check((0 until n).all{result[it].length==6&&result[it].all{c->c in '0'..'9'}})
        check(result.take(n).map{it.last()}==base.take(n).map{it.last()})
        if(result.take(n)==base.take(n))unchanged++
        exactSets+=(0 until n).count{result[it]==base[it]}
        if(index>=0){
            check(result[index]!=issued[index]&&(0 until n).all{it==index||result[it]==issued[it]})
            val held=joint(issued[index],result[index])
            check(held>=4)
            if(held==5)keepFive++ else keepFour++
        }
        if(result.take(n)==issued.take(n))sameBatch++
        if((0 until n).any{base[it]==y&&result[it]==y})surviving++
        val best=(0 until n).maxOf{joint(result[it],y)}
        for(i in 0 until best)totals[i]++
    }
    fun row():String=listOf(calls,failed,unchanged,exactSets,keepFive,keepFour,bothTiming,sameTiming,surviving,sameBatch,*totals.toTypedArray()).joinToString(",")
}
private class Day(val r:Int,val history:List<PensionLotteryDrawEntity>,val base:List<String>,val y:String){
    val previous=history.map{it.winningNumber}.toSet()
    val alternatives=base.map{v->(0..99).map{it.toString().padStart(2,'0')+v.takeLast(4)}.filter{it !in previous}}
    fun replacement(mode:Int,issued:List<String>,ix:Int,ban:Set<String>,root:Long):String?{
        val slot=ix+1
        val old=issued[ix]
        val fixed=issued.indices.filter{it!=ix}.associate{it+1 to issued[it]}
        val draw=SplittableRandom(root)
        if(mode!=0){
            val start=draw.nextInt(10)
            for(delta in 0..9){
                val x=((start+delta)%10).toString()+old.takeLast(5)
                if(x in ban||x in previous||x==old)continue
                if(mode==2||listOfNotNull(fixed[slot-1],fixed[slot+1]).all{z->z.indices.count{z[it]!=x[it]}>=3})return x
            }
            if(mode==2){
                val a=alternatives[ix].filter{it !in ban&&it!=old}
                return if(a.isEmpty())null else a[draw.nextInt(a.size)]
            }
        }
        val seed=draw.nextLong(1L shl 33)*32+15+slot
        return try{replace(history,seed,ban,slot,fixed,old)}
        catch(e:IllegalStateException){if(e.message?.contains("조건에 맞는 번호를 생성하지 못했습니다.")!=true)throw e;null}
    }
    fun issue(mode:Int,seed:Long):List<String>?{
        val t=base.toMutableList()
        for(off in listOf(0,2)){
            if(mode!=2&&!valid(t.subList(off,off+2))){
                val pair=t.take(off+2)
                t[off+1]=replacement(mode,pair,off+1,pair.toSet(),seed+off)?:return null
            }
            if(mode!=2)check(valid(t.subList(off,off+2)))
        }
        check(t.toSet().size==4&&t.map{it.last()}==base.map{it.last()})
        return t
    }
    fun run(mode:Int,seed:Long,rows:Array<Array<Result>>,deep:Boolean){
        val issued=issue(mode,seed)
        if(issued==null){
            for(a in 0..1)rows[a][0].record(base,base,null,2*a+2,-1,y)
            return
        }
        val immediate=mutableListOf<String?>()
        for(a in 0..1){
            val n=a*2+2
            val first=issued.take(n)
            val results=rows[a]
            results[0].record(base,issued,issued,n,-1,y)
            for(ix in 0 until n){
                val blocked=first.toMutableSet()
                val changed=first.toMutableList()
                val tickets=first.mapIndexed{i,v->Ticket(i+1,v,((seed and 0x1fffffffL)*32)+16+i)}
                for(depth in 1..(if(deep)10 else 2)){
                    val x=replacement(mode,changed,ix,blocked,seed+23761L*depth+1009L*ix)
                    if(x!=null){
                        check(x !in previous&&blocked.add(x))
                        changed[ix]=x
                        if(mode!=2)check(valid(changed.subList(ix/2*2,ix/2*2+2)))
                        if(depth==1){
                            val occupied=(1..n).toSet()
                            val remaining=missingTickets(tickets.subList(ix/2*2,ix/2*2+2),ix/2,occupied,first.toSet()-first[ix])
                            check(remaining.isEmpty())
                        }
                    }
                    if(depth==1||depth==2||depth==10){
                        results[min(depth,3)].record(base,issued,if(x!=null)changed else null,n,ix,y)
                    }
                    if(depth==1&&ix<2){
                        if(n==2)immediate+=x else{
                            results[1].bothTiming++
                            if(x!=null&&x==immediate[ix])results[1].sameTiming++
                        }
                    }
                    if(x==null)break
                }
            }
        }
    }
}
fun main(args:Array<String>){
    val stop=args.single().toLong()
    val history=drawList()
    val data=File("replayed.dat").readLines()
    val days=(4..345).map{r->Day(r,history.take(r-1).asReversed(),data[r-2].split(" ").drop(1),history[r-1].winningNumber)}
    val out=Array(3){Array(2){Array(4){Result()}}}
    var cycles=0
    var next=System.currentTimeMillis()/1000
    File("retail-progress.csv").printWriter().use{log->
        log.println("epoch,seeds")
        do {
            for(day in days){
                val seed=20261219330217L+10000019L*cycles+100003L*day.r
                for(mode in 0..2)day.run(mode,seed,out[mode],cycles%16==0)
            }
            cycles++
            val now=System.currentTimeMillis()/1000
            if(now>=next){
                log.println(now.toString()+","+cycles);log.flush()
                next=now+30
            }
        }while(System.currentTimeMillis()/1000<stop)
        log.println((System.currentTimeMillis()/1000).toString()+","+cycles)
    }
    File("retail.csv").printWriter().use{w->
        w.println("policy,size,scenario,calls,failed,unchanged,setsRetained,retained5,retained4,timingN,timingSame,firstKept,sameAsIssued,g7,g6,g5,g4,g3,g1")
        for(m in 0..2)for(a in 0..1)for(c in 0..3){
            w.println(listOf(policies[m],a*2+2,cases[c],out[m][a][c].row()).joinToString(","))
        }
    }
    println("Finished retail seeds $cycles")
}
