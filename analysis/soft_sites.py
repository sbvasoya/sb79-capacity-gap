"""Generate an offline threshold map from the published story and assessor data."""
from pathlib import Path
import json, sys, re


ROOT = Path(__file__).resolve().parents[1]
MAPS = ROOT / 'visualizations/maps'

def background(path):
    """Embed a local reference layer for use without street tiles."""
    from PIL import Image, ImageDraw
    import math, base64, io
    def merc(lat):
        return math.degrees(math.asinh(math.tan(math.radians(lat))))
    image=Image.new("P",(4200,3900),0)
    image.putpalette([230,237,240,248,247,242,215,216,207,241,242,234]+[0]*756)
    draw=ImageDraw.Draw(image)
    top=merc(37.98)
    for feature in json.loads(path.read_text())["features"]:
        value=3 if "Unincorporated" in feature["properties"]["municipality_name"] else 1
        for poly in feature["geometry"]["coordinates"]:
            ring=[(round((x+122.41)*5000),round((top-merc(y))*5000)) for x,y,*_ in poly[0]]
            if len(ring)>2:
                draw.polygon(ring,fill=value,outline=2)
    buf=io.BytesIO()
    image.save(buf,format="PNG",bits=2)
    return "data:image/png;base64,"+base64.b64encode(buf.getvalue()).decode()

def extract(raw):
    html = (MAPS/'sb79_story_map.html').read_text()
    def data(name):
        return json.loads(html.split('const '+name+' = ',1)[1].split(';\n',1)[0])
    p = data('P')
    wanted = set(p['apn'])
    values = {}
    with raw.open() as source:
        for line in source:
            match = re.search(r'"APN"\s*:\s*"([^"]+)"',line)
            if not match or match[1] not in wanted:
                continue
            fields = json.loads(line.rstrip(', \n'))['properties']
            land, imp = fields['Land'], fields['Imps']
            if land and imp is not None:
                # Smallest slider tick (hundredths) strictly above the assessed ratio.
                values[match[1]] = min(101, int(imp)*100//int(land)+1)
    ticks = [values.get(apn, -1) for apn in p['apn']]
    if ticks.count(-1) or any((t <= 50) != bool(v) for t,v in zip(ticks,p['soft'])):
        raise ValueError("Check assessor data. Missing values or soft-site classifications differ from the story map.")
    rows = list(zip(p['lon'],p['lat'],p['units'],ticks,p['epc']))
    print(f"{len(rows):,} parcels matched. At 0.50, {sum(r[2] for r in rows if r[3]<=50):,} soft-site units.")
    return dict(rows=rows,zones=data('ZONES'))
if __name__ == '__main__':
    raw=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'data/raw/parcels.geojson'
    obj=extract(raw)
    template=(ROOT/'analysis/templates/soft_sites.html').read_text()
    template=template.replace('__BACKGROUND__',background(raw.parent/'alameda_zoning_prerelease.geojson'))
    (MAPS/'soft_sites.html').write_text(template.replace('__DATA__',json.dumps(obj,separators=(',',':'))))
