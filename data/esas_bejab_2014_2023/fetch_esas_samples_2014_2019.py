import json,concurrent.futures as cf,time
from pathlib import Path
from urllib.request import Request,urlopen
OUT=Path(r'03_审查与验证/20261030_ESAS_Bejab匹配'); c=json.load(open(OUT/'ESAS_BE_candidate_campaigns_5_35km.json',encoding='utf-8')); ids=[x['campaignID'] for x in c if '2014'<=x['startDate'][:4]<='2019']
def get(cid):
 u=f'https://esas.ices.dk/api/getSampleRecords?CampaignID={cid}&limit=10000&offset=0'
 for i in range(4):
  try:
   with urlopen(Request(u,headers={'User-Agent':'research-data-audit/1.0'}),timeout=60) as r:return json.load(r)['results']
  except Exception as e:
   if i==3: raise
   time.sleep(i+1)
rows=[];errors=[]
with cf.ThreadPoolExecutor(max_workers=6) as ex:
 fs={ex.submit(get,cid):cid for cid in ids}
 for f in cf.as_completed(fs):
  try:rows.extend(f.result())
  except Exception as e:errors.append({'campaignID':fs[f],'error':repr(e)})
import pandas as pd
pd.DataFrame(rows).to_csv(OUT/'ESAS_BE_candidate_samples_2014_2019.csv',index=False,encoding='utf-8-sig')
(OUT/'ESAS_BE_candidate_samples_2014_2019.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
print('campaigns',len(ids),'sample rows',len(rows),'errors',errors)
print('methods',pd.Series([x.get('samplingMethod') for x in rows]).value_counts(dropna=False).to_dict())
print('platforms',pd.Series([x.get('platformClass') for x in rows]).value_counts(dropna=False).to_dict())
print('width',pd.Series([x.get('transectWidth') for x in rows]).value_counts(dropna=False).to_dict())
