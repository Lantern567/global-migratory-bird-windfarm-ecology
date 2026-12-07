from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
EXT=Path(__file__).resolve().parent
ROOT=EXT.parent
obs=pd.read_csv(EXT/'ESAS_BE_2014_2023_birds_5_50km.csv',dtype={'campaignID':str})
pos=pd.read_csv(EXT/'ESAS_BE_positions_5_50km.csv',dtype={'campaignID':str,'positionID':str})
samples=pd.read_csv(EXT/'ESAS_BE_candidate_samples_2014_2023_5_50km.csv',dtype={'campaignID':str})
obs['datetime_utc']=pd.to_datetime(obs.campaign_date.astype(str)+' '+obs.time.astype(str),utc=True,errors='coerce');obs['bin_utc']=obs.datetime_utc.dt.floor('15min')
pos['datetime_utc']=pd.to_datetime(pos.campaign_date.astype(str)+' '+pos.time.astype(str),utc=True,errors='coerce');pos['bin_utc']=pos.datetime_utc.dt.floor('15min')
meta=samples.copy();meta['campaignID']=meta.campaignID.astype(str);meta=meta[['campaignID','samplingMethod','platformClass','transectWidth','primarySampling']].drop_duplicates('campaignID')
pos=pos.merge(meta,on='campaignID',how='left')
pos_effort=pos.dropna(subset=['bin_utc']).groupby(['campaign_date','bin_utc'],as_index=False).agg(surveyed_area_km2=('area','sum'),survey_positions=('positionID','nunique'),radar_distance_km=('radar_distance_km','median'),campaigns=('campaignID','nunique'))
bird=obs[obs.is_bird.astype(str).str.lower().isin(['true','1','t','yes'])].copy();bird['flight']=bird.observationDistance.astype(str).str.upper().eq('F');bird['in_transect']=bird.transect.astype(str).str.lower().isin(['true','1','t','yes']);bird['count']=pd.to_numeric(bird['count'],errors='coerce').fillna(0);bird['travelDirection']=bird.travelDirection.fillna('').astype(str).str.strip().str.upper()
flight=bird[bird.flight&bird.in_transect]
counts=flight.groupby(['campaign_date','bin_utc'],as_index=False).agg(flight_birds_in_transect=('count','sum'),flight_records=('observationID','nunique'),directional_records=('travelDirection',lambda s:int(s.isin(['N','NE','E','SE','S','SW','W','NW']).sum())))
esas=pos_effort.merge(counts,on=['campaign_date','bin_utc'],how='left');esas[['flight_birds_in_transect','flight_records','directional_records']]=esas[['flight_birds_in_transect','flight_records','directional_records']].fillna(0);esas['bird_count_per_km2_surveyed']=np.where(esas.surveyed_area_km2>0,esas.flight_birds_in_transect/esas.surveyed_area_km2,np.nan);esas['date']=esas.campaign_date.astype(str)
# One selected VPTS file per day, preferring files in the base analysis set; added dates use the selected UVA/BALTRAD source.
paths=list((ROOT/'原始VPTS逐日').glob('*/*.csv'))+list((EXT/'原始VPTS逐日').glob('*/*/*.csv'))
bydate={}
for path in sorted(paths,key=lambda p:(len(p.parts),str(p))):
 date=''.join(c for c in path.stem if c.isdigit())[-8:]
 if len(date)==8: bydate.setdefault(f'{date[:4]}-{date[4:6]}-{date[6:8]}',path)
radar_parts=[];used=[]
for date,path in sorted(bydate.items()):
 try:
  r=pd.read_csv(path)
  if not {'datetime','height','dens','gap','dd','u','v'}.issubset(r.columns):continue
  r['datetime']=pd.to_datetime(r.datetime,utc=True,errors='coerce');r['bin_utc']=r.datetime.dt.floor('15min');r['height']=pd.to_numeric(r.height,errors='coerce');r['dens']=pd.to_numeric(r.dens,errors='coerce');r['gap']=r.gap.astype(str).str.lower().isin(['true','1','t','yes'])
  r=r[(r.height>=0)&(r.height<2000)&(~r.gap)&r.dens.notna()&(r.dens>=0)].copy()
  r['date']=r.datetime.dt.strftime('%Y-%m-%d')
  if r.empty:continue
  layer=r.groupby(['date','bin_utc','height'],as_index=False).agg(dens=('dens','mean'),u=('u','mean'),v=('v','mean'),dd=('dd','mean'),valid_scans=('datetime','nunique'));layer['dens_u']=layer.dens*layer.u;layer['dens_v']=layer.dens*layer.v
  t=layer.groupby(['date','bin_utc'],as_index=False).agg(integrated_density_birds_km2=('dens',lambda x:float(x.sum()*0.2)),mean_volume_density_birds_km3=('dens','mean'),valid_height_layers=('height','nunique'),valid_layer_scans=('valid_scans','sum'),dens_u=('dens_u','sum'),dens_v=('dens_v','sum'),dd=('dd','mean'))
  t['u']=np.where(t.integrated_density_birds_km2>0,t.dens_u/(t.integrated_density_birds_km2/0.2),np.nan);t['v']=np.where(t.integrated_density_birds_km2>0,t.dens_v/(t.integrated_density_birds_km2/0.2),np.nan);t['radar_direction_deg']=(np.degrees(np.arctan2(t.u,t.v))+360)%360;t['radar_source']=path.as_posix();radar_parts.append(t);used.append({'date':date,'file':path.as_posix()})
 except Exception as e:print('SKIP',path,repr(e))
radar=pd.concat(radar_parts,ignore_index=True) if radar_parts else pd.DataFrame();matched=esas.merge(radar,on=['date','bin_utc'],how='inner',suffixes=('_esas','_radar'));matched.to_csv(EXT/'ESAS_BEJAB_exact_15min_matched_bins_5_50km.csv',index=False,encoding='utf-8-sig');esas.to_csv(EXT/'ESAS_BEJAB_survey_effort_15min_5_50km.csv',index=False,encoding='utf-8-sig')
cardinal={'N':0,'NE':45,'E':90,'SE':135,'S':180,'SW':225,'W':270,'NW':315};dd=bird[bird.flight&bird.travelDirection.isin(cardinal)].copy();dd['esas_direction_deg']=dd.travelDirection.map(cardinal);dd['date']=dd.campaign_date.astype(str);dd['dir_x']=np.cos(np.deg2rad(dd.esas_direction_deg))*dd['count'];dd['dir_y']=np.sin(np.deg2rad(dd.esas_direction_deg))*dd['count'];db=dd.groupby(['date','bin_utc'],as_index=False).agg(dir_x=('dir_x','sum'),dir_y=('dir_y','sum'),directional_bird_count=('count','sum'),direction_records=('observationID','nunique'));db['esas_direction_deg']=(np.rad2deg(np.arctan2(db.dir_y,db.dir_x))+360)%360;dm=db.merge(radar[['date','bin_utc','radar_direction_deg']],on=['date','bin_utc'],how='inner')
if len(dm):dm['absolute_direction_difference_deg']=((dm.esas_direction_deg-dm.radar_direction_deg+180)%360-180).abs()
dm.to_csv(EXT/'ESAS_BEJAB_direction_matched_5_50km.csv',index=False,encoding='utf-8-sig')
def corr(x):
 z=x[['bird_count_per_km2_surveyed','integrated_density_birds_km2']].dropna()
 if len(z)<3:return {'n_bins':len(z),'rho':None,'p':None}
 a,b=spearmanr(z.iloc[:,0],z.iloc[:,1]);return {'n_bins':len(z),'rho':float(a),'p':float(b)}
def boot(x,reps=3000,seed=20261031):
 z=x[['date','bird_count_per_km2_surveyed','integrated_density_birds_km2']].dropna();dates=z.date.unique();groups={d:z[z.date==d] for d in dates};rng=np.random.default_rng(seed);vals=[]
 for _ in range(reps):
  b=pd.concat([groups[d] for d in rng.choice(dates,len(dates),replace=True)],ignore_index=True)
  if b.iloc[:,1].nunique()>1 and b.iloc[:,2].nunique()>1:vals.append(float(spearmanr(b.iloc[:,1],b.iloc[:,2]).statistic))
 return {'clusters':len(dates),'reps':len(vals),'ci95':[float(np.quantile(vals,.025)),float(np.quantile(vals,.975))] if vals else [None,None]}
base=json.load(open(ROOT/'ESAS_BEJAB_VPTS_match_summary.json',encoding='utf-8'))
basepos=pd.read_csv(ROOT/'ESAS_BE_positions_5_35km_BEJAB.csv',dtype={'campaignID':str},low_memory=False)
basepos=basepos[basepos.campaign_date.astype(str).str[:4].astype(int).between(2014,2023)]
summary={'spatial_filter':'ESAS positions 5-50 km from BEJAB; 5-35 km remains primary','positions_5_50km':int(len(pos)),'campaigns_with_positions':int(pos.campaignID.nunique()),'distinct_survey_dates_with_birds':int(bird.campaign_date.nunique()),'surveyed_position_date_bins':int(len(esas)),'primary_flight_records':int(len(flight)),'primary_flight_counts_not_unique':float(flight['count'].sum()),'primary_flight_dates':int(flight.campaign_date.nunique()),'vpts_files_read':len(used),'matched_15min_bins':int(len(matched)),'matched_survey_dates':int(matched.date.nunique()),'matched_bin_share':float(len(matched)/len(esas)) if len(esas) else None,'matched_flight_records':int(matched.flight_records.sum()),'matched_flight_counts_not_unique':float(matched.flight_birds_in_transect.sum()),'matched_area_km2_sum':float(matched.surveyed_area_km2.sum()),'all_bins_correlation':corr(matched),'cluster_bootstrap_95_ci':boot(matched),'daily_mean_correlation':corr(matched.groupby('date',as_index=False).agg(bird_count_per_km2_surveyed=('bird_count_per_km2_surveyed','mean'),integrated_density_birds_km2=('integrated_density_birds_km2','mean'))),'matched_direction_bins':len(dm),'direction_record_counts':int(dm.direction_records.sum()) if len(dm) else 0,'median_abs_direction_difference_deg':float(dm.absolute_direction_difference_deg.median()) if len(dm) else None,'within_45_deg':float((dm.absolute_direction_difference_deg<=45).mean()) if len(dm) else None,'comparison_to_primary_5_35km':{'primary_5_35km':{k:base.get(k) for k in ['surveyed_position_date_bins','matched_15min_bins','matched_survey_dates','matched_flight_observation_records','matched_flight_counts_not_unique','exactly_matched_bins_as_share_of_survey_bins','survey effort and count correlations (exploratory, not calibration)']},'additional_position_records_within_2014_2023':int(len(pos)-len(basepos)),'added_campaigns':int(pos.campaignID.nunique()-154),'added_survey_dates':int(bird.campaign_date.nunique()-base['distinct_survey_dates_with_birds'])},'vpts_files_used':used,'note':'Sensitivity analysis only. ESAS sample counts are not unique individuals or detection-corrected abundance; not a site-specific calibration.'}
(EXT/'ESAS_BEJAB_VPTS_match_summary_5_50km.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2,default=str),encoding='utf-8');print(json.dumps(summary,ensure_ascii=False,indent=2,default=str))
