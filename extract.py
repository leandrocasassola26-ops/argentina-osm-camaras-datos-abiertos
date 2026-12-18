"""Derive a national fixed speed-camera POI extract from OpenStreetMap (ODbL).
No location is guessed from a relation's geometry, road kilometre or address.
"""
import argparse, datetime, json, re, xml.etree.ElementTree as ET
from pathlib import Path
def speed(v):
 m=re.fullmatch(r'(\d{1,3})(?:\s*km/?h)?',str(v or '').strip(),re.I)
 n=int(m[1]) if m else None
 return n if n and 10<=n<=150 else None
def tags(el):
 return {t.get('k'):t.get('v') for t in el.findall('tag')}
def extract(path):
 nodes={};relations=[]
 for _,el in ET.iterparse(path,events=('end',)):
  if el.tag=='node':
   t=tags(el)
   nodes[el.get('id')]=(float(el.get('lat')),float(el.get('lon')),t)
   el.clear()
  elif el.tag=='relation':
   t=tags(el)
   if t.get('enforcement')=='maxspeed':
    for m in el.findall('member'):
     if m.get('type')=='node' and m.get('role')=='device':relations.append((m.get('ref'),t))
   el.clear()
  elif el.tag=='way':el.clear()
 compatible={}
 for id,(lat,lon,t) in nodes.items():
  if t.get('highway')=='speed_camera' or t.get('enforcement')=='maxspeed':
   if t.get('mobile') not in ('yes','true') and t.get('temporary') not in ('yes','true'):
    compatible[id]=[speed(t.get('maxspeed'))]
 for id,t in relations:
  if id in nodes:
   if nodes[id][2].get('mobile') in ('yes','true') or t.get('mobile') in ('yes','true') or t.get('temporary') in ('yes','true'):continue
   compatible.setdefault(id,[]).append(speed(t.get('maxspeed')))
 rows=[]
 for id,limits in compatible.items():
  lat,lon,t=nodes[id]
  if not(-56<=lat<=-21 and -74<=lon<=-53):continue
  vals={v for v in limits if v}
  rows.append(dict(id='OSM:n'+id,lat=lat,lon=lon,limit=next(iter(vals)) if len(vals)==1 else None,name=t.get('name','Radar comunitario'),source='OpenStreetMap contributors (ODbL)',kind='speed'))
 return sorted(rows,key=lambda r:r['id'])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('xml');p.add_argument('output');p.add_argument('--date',required=True);a=p.parse_args()
 rows=extract(a.xml)
 if not rows:raise SystemExit('Extracto vacío: no publicar')
 output=dict(source='© OpenStreetMap contributors',sourceUrl='https://www.openstreetmap.org/copyright',downloadUrl='https://download.geofabrik.de/south-america/argentina.html',license='ODbL 1.0',sourceUpdated=a.date,coverage='Argentina, cámara fija comunitaria; cobertura no exhaustiva',rows=rows)
 Path(a.output).write_text(json.dumps(output,ensure_ascii=False,separators=(',',':')))
 print('Cámaras nacionales:',len(rows),'con límite:',sum(r['limit'] is not None for r in rows))
