import sys
from aureka.service import Assistant
print(Assistant().build(*(sys.argv[1:2])))
