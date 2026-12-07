ICES ESAS × BEJAB VPTS 区域匹配核验数据包
整理日期：2026-10-30
用途：公开船载鸟类实地记录与BEJAB天气雷达生物目标剖面的区域级、同时间窗交叉核验。

一、主分析范围和筛选
- 研究区：比利时Belgian Belgica船载ESAS调查；雷达站BEJAB/Jabbeke（51.1919°N, 3.0641°E）。
- 时段：2014–2023。对公开BEJAB逐日VPTS存档作前缀核查，2014年前未找到相应日档案。
- 主分析空间范围：观测位置距雷达5–35 km。该期Belgian公开调查共有30,143条位置记录，其中14,259条在5–35 km范围（47.3%）；该范围内有154个campaign、150个有鸟记录调查日。
- 鸟类主分析筛选：ESAS鸟类记录；ObservationDistance=F（飞行中）；Transect=True（标准样带内）。全部样本元数据为船舶平台、300 m样带、方法1。ESAS标准记录不含与单只鸟对应的飞行高度，不能按转子高度直接分层核验。
- 主分析共3,536条样带内飞行鸟记录、5,207个Count观测计数。Count未按探测距离校正；重复样段可能重复记录同一只鸟，不能解释为去重的迁徙个体总数或全年鸟流。

二、雷达匹配覆盖与结果
- UTC时间按15 min向下分箱；VPTS密度以0至不足2,000 m范围内有效、非角向缺口的200 m层积分。
- 150个有鸟调查日中，116日有公开雷达日文件（77.3%）；112日形成精确的同日同UTC时窗配对。34日无日文件，另4日虽有文件但没有可配对的样线时间窗。
- 样线时间窗共2,204个，精确配对1,459个（66.2%），覆盖112日；配对部分包括2,258条飞行鸟记录、3,418个Count计数，样线面积累计1,792.662 km²。
- 样线内飞行鸟观测计数率与雷达0–<2,000 m柱积分密度几乎无单调关联：Spearman ρ=0.004，p=0.879；按112个调查日聚类bootstrap 3,000次的95% CI为−0.074至0.082。
- 将空间半径放宽至5–50 km作为敏感性分析：168个campaign、163个有鸟调查日；2,487/3,626个时窗匹配（68.6%），覆盖123日；ρ=0.031，p=0.128；95% CI为−0.034至0.095。扩大范围提高样本覆盖，但没有得到稳定的计数—雷达密度关系。
- 方向比较仅为探索性：主分析范围内332个有方向配对窗、789条方向记录；绝对方向差中位数105.6°，20.8%不超过45°。ESAS航向记录与雷达群体速度矢量并非个体轨迹同一量，不能当作方向探测准确率。

三、如何解释与使用
ESAS是实地船测记录/估计，不是探测率校正后的真实总量；VPTS是区域雷达垂直剖面。两者在调查对象、空间取样体积和探测机制上并非完全相同。本次结果可报告为区域级独立对照和匹配覆盖率；相关接近零、分期关联不稳定，因此不能据此校准615/NLDHL场址密度、推算该场址实际年死亡数或称为雷达精度验证。

四、文件
- ESAS_BEJAB_exact_15min_matched_bins_2014_2023.csv：5–35 km主分析逐窗配对。
- ESAS_BEJAB_survey_effort_15min_2014_2023.csv：主分析全部样线时间窗及观测努力。
- ESAS_BEJAB_date_match_status_2014_2023.csv：主分析与5–50 km敏感性分析逐日档案和匹配状态。
- ESAS_BEJAB_monthly_observed_and_matched_counts_2014_2023.csv：主分析的逐月样带内飞行鸟记录数、Count汇总、调查日期及雷达匹配窗数；Count不是去重个体数。
- 扩展半径_35_50km/：5–50 km敏感性分析的补充ESAS记录、匹配结果和分析代码；新增雷达日文件已并入根目录VPTS文件夹。
- 原始VPTS逐日/：127个去重后的BEJAB日文件；来源、日期、大小和原始链接见VPTS_source_manifest.csv。
- analyze_esas_bejab_vpts_match.py：5–35 km主分析复算；扩展半径_35_50km/analyze_5_50km.py：5–50 km敏感性分析。
- ESAS_BEJAB_matching_coverage_summary_2014_2023.json：量化覆盖和匹配结果。

五、来源与许可
- ESAS入口、数据接口和数据字段说明：https://esas.ices.dk/inventory ; https://esas.ices.dk/webservices ; https://esas-docs.ices.dk/tables/ 。ICES公开ESAS数据采用CC BY 4.0；比利时记录数据权利方为INBO。再分发时请保留来源和许可信息。ICES不对基于ESAS数据得出的解释背书。
- VPTS日文件来自Aloft的UVA/BALTRAD档案，原始文件链接见VPTS_source_manifest.csv。公开bucket可下载不等于底层雷达数据没有限制；底层欧洲雷达数据受EUMETNET/OPERA研究用途许可约束，仅按学术研究用途使用并保留以下致谢：We acknowledge the European Operational Program for Exchange of Weather Radar Information (EUMETNET/OPERA) for providing access to European weather radar data, facilitated through a research-only license agreement between EUMETNET/OPERA members and ENRAM.
