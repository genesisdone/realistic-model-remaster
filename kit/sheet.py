import sys
from PIL import Image,ImageDraw
o=sys.argv[1];n=sys.argv[2:];c=3;w,h=860,860;r=-(-len(n)//c);S=Image.new('RGB',(c*w,r*h),'#222')
for i,k in enumerate(n):im=Image.open(f'proof/{k}.png').convert('RGB');im.thumbnail((w-4,h-18));S.paste(im,(i%c*w,i//c*h+16));ImageDraw.Draw(S).text((i%c*w+4,i//c*h+2),k,fill='white')
S.save(o,quality=92)
