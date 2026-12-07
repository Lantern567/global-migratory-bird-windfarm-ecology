import pandas as pd,xml.etree.ElementTree as ET,json
from urllib.request import urlopen
from urllib.parse import urlencode
from pathlib import Path
root=Path(r'03_审查与验证/20261030_ESAS_Bejab匹配')
x=pd.read_csv(root/'ESAS_BE_2014_2019_birds_at_BEJAB_5_35km.csv')
dates=set(x.loc[x.bird.astype(str).str.lower().eq('true'),'campaign_date'].astype(str))
ns={'s':'http://s3.amazonaws.com/doc/2006-03-01/'}
def list_keys(prefix):
 out=[]; token=None
 while 1:
  q={'list-type':'2','prefix':prefix}
  if token:q['continuation-token']=token
  tree=ET.fromstring(urlopen('https://aloftdata.s3-eu-west-1.amazonaws.com/?'+urlencode(q),timeout=60).read())
  out += [n.text for n in tree.findall('s:Contents/s:Key',ns)]
  token=tree.findtext('s:NextContinuationToken',namespaces=ns)
  if not token:return out
found={}
for y in range(2014,2020):
 for src in ['baltrad','uva']:
  keys=list_keys(f'{src}/daily/bejab/{y}/'); avail={k.split('_')[-1][:8] for k in keys if k.endswith('.csv')}
  for d in dates:
   if d.startswith(str(y)) and d.replace('-','') in avail: found.setdefault(d,[]).append(src)
print('observation dates',len(dates),'with VPTS',len(found),'by year',{str(y):sum(d.startswith(str(y)) for d in found) for y in range(2014,2020)})
print('all dates',sorted(found));
(root/'ESAS_BE_2014_2019_any_bird_dates_with_vpts.json').write_text(json.dumps(found,indent=2),encoding='utf-8')
