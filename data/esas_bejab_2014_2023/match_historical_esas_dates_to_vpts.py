import pandas as pd,xml.etree.ElementTree as ET,json
from urllib.request import urlopen
from urllib.parse import urlencode
from pathlib import Path
root=Path(r'03_审查与验证/20261030_ESAS_Bejab匹配')
x=pd.read_csv(root/'ESAS_BE_2014_2019_birds_at_BEJAB_5_35km.csv')
x=x[x.bird.astype(str).str.lower().eq('true') & x.flight.astype(str).str.lower().eq('true') & x.in_transect.astype(str).str.lower().eq('true')]
dates=set(x.campaign_date.astype(str))
ns={'s':'http://s3.amazonaws.com/doc/2006-03-01/'}
def list_keys(prefix):
  out=[]; token=None
  while True:
    q={'list-type':'2','prefix':prefix}
    if token:q['continuation-token']=token
    u='https://aloftdata.s3-eu-west-1.amazonaws.com/?'+urlencode(q)
    r=urlopen(u,timeout=60); tree=ET.fromstring(r.read())
    out += [n.text for n in tree.findall('s:Contents/s:Key',ns)]
    token=tree.findtext('s:NextContinuationToken',namespaces=ns)
    if not token: return out
found={}
for year in range(2014,2020):
 y=str(year)
 for source in ['baltrad','uva']:
   ks=list_keys(f'{source}/daily/bejab/{y}/')
   avail={k.split('_')[-1][:8] for k in ks if k.endswith('.csv')}
   for dt in dates:
    if dt.startswith(y) and dt.replace('-','') in avail:
      found.setdefault(dt,[]).append(source)
print('flying dates',len(dates),'with radar',len(found),'date-source counts',pd.Series([s for v in found.values() for s in v]).value_counts().to_dict())
print('by year', {y:sum(d.startswith(y) for d in found) for y in map(str,range(2014,2020))})
print('matches',json.dumps({d:v for d,v in sorted(found.items())},indent=2))
(root/'ESAS_BE_2014_2019_actual_flight_dates_with_vpts.json').write_text(json.dumps({d:v for d,v in sorted(found.items())},indent=2),encoding='utf-8')
