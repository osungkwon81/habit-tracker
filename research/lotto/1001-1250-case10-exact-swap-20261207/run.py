"""Run optimisation without exposing any draw outcomes to the selector."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import subprocess
import sys

from setup import PANELS

def main():
    work=Path(sys.argv[1])
    tasks=[(p,low,min(low+25,250)) for low in range(0,250,25) for p in PANELS]
    def solve(job):
        p,low,high=job
        dest=work/f'{p}-{low}.out'
        with dest.with_suffix('.stderr').open('w') as err:
            subprocess.run([work/'opt',work/f'{p}.raw',work/f'{p}.start',str(low),str(high),dest],
                           stderr=err,check=True)
        print(p,low,high,flush=True)
    with ThreadPoolExecutor(max_workers=min(6,os.cpu_count() or 1)) as pool:
        list(pool.map(solve,tasks))

if __name__=='__main__': main()
