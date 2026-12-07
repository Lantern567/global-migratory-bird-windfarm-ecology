from __future__ import annotations
import concurrent.futures as cf, json, time
from pathlib import Path
from urllib.request import Request,urlopen
import pandas as pd
OUT=Path(__file__).resolve().parent
API='https://esas.ices.dk/api'
CAND=json.loads((OUT/'ESAS_BE_candidate_campaigns_5_35km.json').read_text(encoding='utf-8'))
CAMP={str(x['campaignID']):x for x in CAND if str(x.get('startDate',''))[:4] in {str(y) for y in range(2014,2020)}}
pos=pd.read_csv(OUT/'ESAS_BE_positions_5_35km_BEJAB.csv',dtype={'campaignID':str,'sampleID':str,'positionID':str})
pos=pos[pos.campaignID.isin(CAMP)].copy()
keys=set(zip(pos.campaignID,pos.positionID))
def get_json(url):
    last=None
    for i in range(4):
        try:
            req=Request(url,headers={'User-Agent':'research-data-audit/1.0'})
            with urlopen(req,timeout=90) as r: return json.load(r)
        except Exception as e: last=e; time.sleep(1.5*(i+1))
    raise RuntimeError(f'{url}: {last}')
def fetch(cid,kind):
    url=f'{API}/get{kind}Records?CampaignID={cid}&limit=10000&offset=0'
    return cid,url,get_json(url).get('results',[])
results=[]; errors=[]
with cf.ThreadPoolExecutor(max_workers=6) as pool:
    fs={pool.submit(fetch,cid,'Observation'):cid for cid in CAMP}
    for f in cf.as_completed(fs):
        try: results.append(f.result())
        except Exception as e: errors.append({'campaignID':fs[f],'error':repr(e)})
results.sort(key=lambda x:x[0])
raw=OUT/'ESAS_BE_2014_2019_ring_observations_raw.jsonl'
joined_rows=[]
with raw.open('w',encoding='utf-8') as out:
    for cid,url,rows in results:
        for row in rows:
            posid=str(row.get('positionID',''))
            if (str(cid),posid) not in keys: continue
            row['campaignID']=str(cid); row['campaign_date']=CAMP[str(cid)]['startDate']; row['_api_url']=url
            out.write(json.dumps(row,ensure_ascii=False)+'\n'); joined_rows.append(row)
obs=pd.DataFrame(joined_rows)
for c in ['campaignID','positionID']: obs[c]=obs[c].astype(str)
for c in ['campaignID','positionID']: pos[c]=pos[c].astype(str)
obs=obs.merge(pos[['campaignID','positionID','sampleID','time','latitude','longitude','area','distance','radar_distance_km']],on=['campaignID','positionID'],how='left',validate='many_to_one')
obs['count']=pd.to_numeric(obs['count'],errors='coerce').fillna(0)
obs['datetime_utc']=pd.to_datetime(obs['campaign_date'].astype(str)+' '+obs['time'].astype(str),utc=True,errors='coerce')
obs['bin_utc']=obs.datetime_utc.dt.floor('15min')
obs['bird']=obs.speciesCodeType.astype(str).eq('ESAS')
obs['flight']=obs.observationDistance.astype(str).str.upper().eq('F')
obs['in_transect']=obs.transect.astype(str).str.lower().eq('true')
obs.to_csv(OUT/'ESAS_BE_2014_2019_birds_at_BEJAB_5_35km.csv',index=False,encoding='utf-8-sig')
flight=obs[obs.bird & obs.flight & obs.in_transect]
summary={'campaigns_queried':len(CAMP),'campaign_query_failures':errors,'ring_positions':len(pos),'observation_records_in_ring':len(obs),'bird_records_in_ring':int(obs.bird.sum()),'bird_count_all':float(obs.loc[obs.bird,'count'].sum()),'flying_bird_records_all_transect_status':int((obs.bird&obs.flight).sum()),'flying_bird_counts_all_transect_status':float(obs.loc[obs.bird&obs.flight,'count'].sum()),'primary_flight_records':int(len(flight)),'primary_flight_counts_not_unique':float(flight['count'].sum()),'primary_flight_dates':int(flight.campaign_date.nunique()),'primary_flight_campaigns':int(flight.campaignID.nunique()),'primary_flight_dates_by_year':flight.groupby(flight.campaign_date.str[:4]).agg(records=('count','size'),counts=('count','sum'),campaigns=('campaignID','nunique')).to_dict('index'),'note':'Counts are field records in repeated ESAS ship survey bins; not de-duplicated unique migrants.'}
(OUT/'ESAS_BE_2014_2019_observation_inventory.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
