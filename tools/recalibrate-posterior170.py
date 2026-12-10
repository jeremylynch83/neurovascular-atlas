from pathlib import Path
path=Path(__file__).with_name('refine-posterior170.py');s=path.read_text();exec(s[:s.index('for i in ids:')]);cached=json.load(open(A/'anatomy/source/posterior/inputs170.json'));perfs=cached['perfs'];curves={i:np.array(q) for i,q in cached['curves'].items()};modifications=[m for m in cached['modifications'] if m['type']!='perforator reconstruction']
for i in perfs:
 p,f,_=g.mesh(rows[i]['asset']['node']);source[i]=(p,f)
exec(s[s.index('for i in perfs:'):s.index("print('Prepared smooth inputs'")])
for i,(p,f) in shapes.items():np.savez_compressed(A/'anatomy/source/posterior'/('input-'+str(ids.index(i))+'.npz'),p=p,f=f)
cached['modifications']=modifications;(A/'anatomy/source/posterior/inputs170.json').write_text(json.dumps(cached))
