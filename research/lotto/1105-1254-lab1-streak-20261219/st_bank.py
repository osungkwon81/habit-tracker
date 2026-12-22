from seqbase import *
import runpy
loader=runpy.run_path(str(root/'produce.py'),run_name='streak_data')
fetch=loader['fetch']
dataTypeFor=loader['dataTypeFor']
folder=loader['folder']
from controls import allrefs
