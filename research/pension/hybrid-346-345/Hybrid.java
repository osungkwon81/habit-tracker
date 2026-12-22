import java.util.*;

final class Hybrid {
    static final int B = 12, PER = B*6*6*5*6*4*4, START = 34600000;
    static final int[] SPAN = {5,9,16,25,40,64};
    static final int[] MEMORY = {3,6,10,16,32,60};
    static final double[] STEP = {.06,.12,.20,.32,.48};
    static final int[][] REWARD = {{0,1},{1,1},{2,1},{0,3},{1,3},{1,5}};
    static final double[] PRIOR = {0,.35,.8,1.5}, GATE = {.2,.55,1,1.8};

    static int[] experts(int b) {
        int shortTerm = (b%4)+12*(b/4)+96*(5+b%3)+768*(b%2)+6144*((b+3)%6);
        int longTerm = (6+b%6)+12*(4+(b/3)%4)+96*(4+b%4)+768*(b%3+1)+6144*((b+1)%6);
        int flexible = (3+b%6)+12*((b+2)%8)+96*(3+b%5)+768*((b+4)%7)+6144*((b+5)%6);
        return new int[]{Reference.BASE,3000001+shortTerm,3000001+longTerm,3000001+flexible};
    }
    // Replay caches offers and their payoffs separately. pick() cannot access payoffs.
    static final class Bank {
        final int[][] paths;
        final int[] any,extra,two,three,overlap;
        final double[] noise;
        final int base;
        Bank(int b,int end,int n,int startOffset,int stride) {
            base=(end-64)*4;
            int size=n*base;
            paths=new int[size][4];
            any=new int[size]; extra=new int[size]; two=new int[size]; three=new int[size];
            overlap=new int[size]; noise=new double[size];
            var ids=experts(b);
            var players=new Directions.Player[4];
            for (int j=0;j<4;j++) players[j]=new Directions.Player(Directions.Spec.from(ids[j]));
            int[] masks=new int[4];
            for(int s=0;s<n;s++) for(int r=65;r<=end;r++) {
                int i=s*base+(r-65)*4;
                long seed=Compare.seed(r,startOffset+stride*s);
                var rng=new SplittableRandom(seed^0x45a0ff346fc12L);
                for(int j=0;j<4;j++) {
                    int[] p=players[j].predict(Directions.frames[r],seed,true);
                    Campaign.check(p,true,ids[j],r);
                    System.arraycopy(p,0,paths[i+j],0,4);
                    noise[i+j]=-Math.log(-Math.log(Math.max(1e-16,rng.nextDouble())));
                    int mask=0;
                    for(int x:p) mask|=1<<(x%10);
                    masks[j]=mask;
                }
                for(int j=0;j<4;j++) for(int k=0;k<4;k++) if(k!=j)
                    overlap[i+j]+=Integer.bitCount(masks[j]&masks[k]);
                int y=Directions.targets[r];
                for(int j=i;j<i+4;j++) for(int x:paths[j]) if(x%10==y%10) {
                    extra[j]=any[j]; any[j]=1;
                    if(x%100==y%100) two[j]=1;
                    if(x%1000==y%1000) three[j]=1;
                }
            }
        }
    }
    static final class Strategy {
        final int id,policy,bank,span,memory,bonus,depth;
        final double rate,prior,gate,decay;
        final double[] w=new double[4], score=new double[4];
        final int[] recent=new int[4], dry=new int[4], ring;
        int last,at;
        Strategy(int id) {
            this.id=id;
            int v=id-START-1;
            policy=v%6; v/=6;
            bank=v%B; v/=B;
            span=SPAN[v%6]; v/=6;
            memory=MEMORY[v%6]; v/=6;
            rate=STEP[v%5]; v/=5;
            bonus=REWARD[v%6][0]; depth=REWARD[v%6][1]; v/=6;
            prior=PRIOR[v%4]; gate=GATE[v/4]; decay=1-2./(memory+1);
            ring=new int[4*span];
        }
        void reset() {
            last=0; at=0;
            Arrays.fill(w,0); Arrays.fill(recent,0); Arrays.fill(ring,0); Arrays.fill(dry,0);
        }
        int pick(int i, double[] noise, int[] overlap) {
            int best=0;
            double scale=1./Math.sqrt(span);
            for(int j=0;j<4;j++) {
                double a=recent[j]*scale+w[j]+(j==0 ? prior:0);
                score[j]=switch(policy) {
                    case 0 -> a+gate*noise[i+j];
                    case 1 -> a+(last==j?gate:0);
                    case 2,4 -> a;
                    case 3 -> a+gate*overlap[i+j]/2;
                    case 5 -> a-gate*Math.min(dry[j],10)/3;
                    default -> throw new IllegalStateException();
                };
                if(score[j]>score[best]) best=j;
            }
            if(policy==2) {
                int second=best==0?1:0;
                for(int j=0;j<4;j++) if(j!=best&&score[j]>score[second]) second=j;
                if(score[second]+gate*noise[i+second]>score[best]+gate*noise[i+best]) best=second;
            }
            if(policy==4 && (recent[best]<=recent[0] || w[best]<=w[0] || score[best]-score[0]<gate)) best=0;
            return best;
        }
        void update(Bank b,int i,int chosen) {
            for(int j=0;j<4;j++) {
                int k=i+j;
                int reward=2*b.any[k]-1+bonus*b.extra[k]+depth*b.two[k]+2*b.three[k];
                recent[j]+=reward-ring[at+j]; ring[at+j]=reward;
                dry[j]=b.any[k]==1?0:dry[j]+1;
                w[j]=Math.max(-5,Math.min(5,w[j]*decay+(j==chosen ? rate*reward : 0)));
            }
            last=chosen; at+=4; if(at==ring.length) at=0;
        }
        String description(){
            return id+" "+(policy+1)+" "+Arrays.toString(experts(bank))+" "+span+" "+memory+" "+rate+" "+bonus+" "+depth+" "+prior+" "+gate;
        }
    }
}
