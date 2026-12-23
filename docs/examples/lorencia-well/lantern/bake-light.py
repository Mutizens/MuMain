import sys,struct,math
from pathlib import Path
src,dst=map(Path,sys.argv[1:])
orig=src.read_bytes(); a=bytearray(orig)
off=4+struct.unpack_from('<I',a,14)[0]
assert len(a)==off+256*256*3 and a[4:6]==b'BM'
count=0
for y in range(114,122):
 for x in range(143,151):
  distance=math.hypot(x-146.5,y-117.3)
  if distance>=2.6:continue
  weight=(1-(distance/2.6)**2)**2
  i=off+(y*256+x)*3
  for c,v in enumerate((16,56,112)):a[i+c]=min(255,a[i+c]+round(v*weight))
  count+=1
assert 12<count<28
dst.write_bytes(a)
print('Localized light pixels',count)
