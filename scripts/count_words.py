"""Word count for the report: each CJK character counts 1, each English word or number counts 1."""
import re
import sys

s = open(sys.argv[1]).read()
for part in re.split(r"\n(?=## )", s):
    n = len(re.findall(r"[一-鿿]", part)) + len(re.findall(r"[A-Za-z]+|\d+(?:[.,]\d+)*", part))
    print(f"{n:5d}  {part.splitlines()[0][:40]}")
print(f"{len(re.findall(r'[一-鿿]', s)) + len(re.findall(r'[A-Za-z]+|[0-9]+(?:[.,][0-9]+)*', s)):5d}  total")
