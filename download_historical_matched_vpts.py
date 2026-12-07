from __future__ import annotations
import concurrent.futures as cf,json,time
from pathlib import Path
from urllib.request import Request,urlopen
OUT=Path(__file__).resolve().parent
VPTS=OUT/'原始VPTS逐日'
match=json.loads((OUT/'ESAS_BE_2014_2019_any_bird_dates_with_vpts.json').read_text(encoding='utf-8'))
items=[]
for date,sources in sorted(match.items()):
    source='baltrad' if 'baltrad' in sources else 'uva'
    ymd=date.replace('-',''); year=ymd[:4]
    name=f'bejab_vpts_{ymd}.csv'
    url=f'https://aloftdata.s3-eu-west-1.amazonaws.com/{source}/daily/bejab/{year}/{name}'
    target=VPTS/year/name; target.parent.mkdir(parents=True,exist_ok=True)
    items.append((date,source,url,target))
def get(item):
    date,source,url,target=item
    if target.exists() and target.stat().st_size>0:
        return {'date':date,'source':source,'status':'EXISTS','bytes':target.stat().st_size,'url':url}
    part=target.with_suffix('.csv.part')
    try:
        with urlopen(Request(url,headers={'User-Agent':'research-data-audit/1.0'}),timeout=120) as resp, part.open('wb') as f:
            while True:
                chunk=resp.read(1024*1024)
                if not chunk: break
                f.write(chunk)
        if not part.stat().st_size: raise RuntimeError('empty response')
        part.replace(target)
        return {'date':date,'source':source,'status':'DOWNLOADED','bytes':target.stat().st_size,'url':url}
    except Exception as e:
        part.unlink(missing_ok=True)
        return {'date':date,'source':source,'status':'FAILED','error':repr(e),'url':url}
results=[]
with cf.ThreadPoolExecutor(max_workers=4) as ex:
    fs=[ex.submit(get,x) for x in items]
    for f in cf.as_completed(fs):results.append(f.result())
results.sort(key=lambda x:x['date'])
sumry={'period':'2014-2019; all bird-record days with available VPTS','source_selection':'BALTRAD preferred when same daily key exists; otherwise UVA','requested_survey_dates':len(items),'downloaded_or_existing':sum(x['status'] in {'DOWNLOADED','EXISTS'} for x in results),'failures':[x for x in results if x['status']=='FAILED'],'files':results}
(OUT/'historical_VPTS_download_summary_2014_2019.json').write_text(json.dumps(sumry,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'requested':len(items),'available':sum(x['status'] in {'DOWNLOADED','EXISTS'} for x in results),'failed':sum(x['status']=='FAILED' for x in results),'bytes':sum(x.get('bytes',0) for x in results),'source_counts':{s:sum(x['source']==s and x['status'] in {'DOWNLOADED','EXISTS'} for x in results) for s in ['baltrad','uva']}},indent=2))

