import json,math,pathlib,collections
root=pathlib.Path(__file__).resolve().parents[1]
line=next(l for l in (root/'visualizations/maps/berkeley_sb79_map_small.html').open() if 'FeatureCollection' in l)
fs=json.JSONDecoder().raw_decode(line[line.index('{'):])[0]['features']
x0=-122.27*111319.49
y0=6378137*math.asinh(math.tan(math.radians(37.865)))
pts=[]
for f in fs:
 a,b,c,d=f['bbox']
 pts.append([round((122.27+(a+c)/2)*111319),round((37.865-(b+d)/2)*141030),int(f['properties']['sb79_units'])])
print(len(pts),collections.Counter(p[2] for p in pts).most_common(12),flush=True)
props=[f['properties'] for f in fs]
print(collections.Counter(p['band'] for p in props),flush=True)
ids={p['APN'] for p in props}
soft={}
for l in (root/'data/raw/parcels.geojson').open():
 if '"APN":"' not in l:continue
 apn=l.split('"APN":"',1)[1].split('"',1)[0]
 if apn in ids:
  p=json.loads(l.rstrip(', \n'))['properties']
  if p['Land'] and p['Imps']!=None:soft[apn]=int(p['Imps']<p['Land']*.5)
tracts=[]
for f in json.load(open(root/'data/raw/epc_data.geojson'))['features']:
 g=f['geometry']
 for poly in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']):
  xs,ys=zip(*[p[:2] for p in poly[0]])
  if min(xs)<-122.24 and max(xs)>-122.30 and min(ys)<37.89 and max(ys)>37.84:tracts.append((min(xs),max(xs),min(ys),max(ys),poly,f['properties']['epc_class']))
def inside(x,y,r):
 return sum(1 for (a,b,*_),(c,d,*_) in zip(r,r[1:]) if (b>y)!=(d>y) and x<a+(y-b)*(c-a)/(d-b))%2
for pt,p,f in zip(pts,props,fs):
 a,b,c,d=f['bbox'];x,y=(a+c)/2,(b+d)/2
 e=next((v for l,r,t,u,poly,v in tracts if l<=x<=r and t<=y<=u and sum(inside(x,y,k) for k in poly)%2),'Outside')
 pt.extend([p['band'],e,soft.get(p['APN'],-1)])
print(collections.Counter(p[4] for p in pts),collections.Counter(p[5] for p in pts))
paths=[]
for l in (root/'data/raw/parcels.geojson').open():
 try:
  x,y=map(float,l.split('[[[')[1].strip('[').split(']')[0].split(','))
 except: continue
 if abs(x-x0)>5500 or abs(y-y0)>5200:continue
 g=json.loads(l.rstrip(', \n'))['geometry']
 for p in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']):
  xy=list(dict.fromkeys((round(a-x0),round(y0-b)) for a,b,*_ in p[0]))
  paths.append('M'+' '.join('%s,%s'%v for v in xy)+'Z')
print(len(paths))
(root/'site/map.js').open('w').write('const points='+json.dumps(pts)+', streets=new Path2D("'+''.join(paths)+'");')
