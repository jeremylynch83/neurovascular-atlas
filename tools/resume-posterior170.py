from pathlib import Path
import sys
path=Path(__file__).with_name('refine-posterior170.py');s=path.read_text();exec(s[:s.index('for i in ids:')]);cached=json.load(open(A/'anatomy/source/posterior/inputs170.json'));assert ids==cached['ids'];perfs=cached['perfs'];curves={i:np.array(q) for i,q in cached['curves'].items()};modifications=cached['modifications']
for k,i in enumerate(ids):
 z=np.load(A/'anatomy/source/posterior'/('input-'+str(k)+'.npz'));p,f=z['p'],z['f'];shapes[i]=(p,f);source[i]=(p.copy(),f.copy());models[i]=solid(i,p,f)
exec(s[s.index('# Every catalogue parent join'):])
