"""python pieces_check.py [model folder ...] : names every piece the near level has that a farther level leaves out.
Every piece stays at the first two farther levels, only simpler. The farthest may show small fasteners as paint. A piece nobody can see goes in "unseen" in fit.json with the reason."""
import sys,json
from pathlib import Path
ok=True
for d in map(Path,sys.argv[1:] or ['.']):
 P=json.loads((d/'art/pieces.json').read_text());u=json.loads((d/'fit.json').read_text(encoding='utf8')).get('unseen',{}) if (d/'fit.json').exists() else {};stamp={q['name'] for q in json.loads((d/'art/stamps.json').read_text())};bad=[]
 for l in(1,2,3):
  gone=[n for n in P['0'] if n not in P[str(l)] and not {n+'_hex',n+'_pt12'}&set(P[str(l)]) and not any(n.startswith(k) for k in u) and not(l>2 and (n in stamp or n.removesuffix('_hex').removesuffix('_pt12') in stamp))]
  if gone and l<3:bad.append(f'LOD{l} has lost {len(gone)} of {len(P["0"])}: '+', '.join(gone[:14])+(' ...' if len(gone)>14 else ''))
  elif gone:print(f'   LOD3 leaves out {len(gone)} of {len(P["0"])}: '+', '.join(gone[:14]))
 w=json.loads((d/'art/widths.json').read_text()) if (d/'art/widths.json').exists() else {}
 for l,least in((1,.6),(2,.55),(3,.4)): # a piece may get simpler, never so thin that it can no longer be seen
  thin=[f'{n} {a:.1f} to {w[str(l)][n]:.1f} mm' for n,a in w.get('0',{}).items() if a>=1.5 and 0<w.get(str(l),{}).get(n,0)<least*a and not any(n.startswith(k) for k in u)]
  if thin:bad.append(f'LOD{l} has made {len(thin)} pieces too thin: '+', '.join(thin[:10]))
 print(('FAIL ' if bad else 'ok   ')+str(d),*bad,sep='\n     ' if bad else '');ok&=not bad
sys.exit(not ok)
