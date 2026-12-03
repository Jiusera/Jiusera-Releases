"""Read-only X operations in the existing account tools panel."""
import json

from .x_operations import OPTIONAL_READ_SCOPES, PARTITIONED_LIKE_STREAMS, PARTITIONED_STREAMS, STREAM_SAMPLES, READS, STREAM_ENDPOINTS, X_STREAM_PARTITIONS

OPTIONS = json.dumps({name: (route.label, route.target, route.minimum, tuple(
    scope for scope in route.scopes if scope in OPTIONAL_READ_SCOPES or scope == 'follows.read'),route.maximum)
    for name, route in READS.items()}, ensure_ascii=False)

SCRIPT = r'''
function OAXOperations({current, call, authorize, openLink, prepareFollow, ui}){
 const options=__X_READ_OPTIONS__;
 const samples=new Set(__STREAM_SAMPLES__);
 const likeSamples=new Set(__LIKE_STREAM_SAMPLES__);
 const partitionLimits=__PARTITION_LIMITS__;
 const make=(name,label,kind)=>{
   const node=document.createElement(name);
   if(label)ui.set(node,label);
   if(kind)node.type=kind;
   return node;
 };
 const section=make('section');
 section.className='oa-capability-details';section.id='xOperationsRead';
 const title=make('h3','X 运营读取');title.className='oa-content-heading';
 const caption=make('p','选择要读取的内容，再查询当前页。X API 读取可能计费。');
 const form=make('form');form.className='oa-x-recovery';
 const select=make('select');ui.attr(select,'aria-label','读取内容');
 for(const [operation,[name]] of Object.entries(options)){
   const option=make('option',name);option.value=operation;select.append(option);
 }
 const resource=make('input','','text');
 const pageSize=make('input','','number');pageSize.max=100;pageSize.value=20;ui.attr(pageSize,'aria-label','每页条数');
 const age=make('input','','number');age.min=1;age.max=720;ui.attr(age,'aria-label','新闻最早距今小时数');
 ui.attr(age,'placeholder','距今小时数');
 const countOptions=make('details');countOptions.style.gridColumn='1 / -1';
 const countTitle=make('summary','计数筛选条件');countOptions.append(countTitle);
 const countFields={};
 for(const [key,label,hint] of [
   ['start_time','计数开始时间','开始时间，如 2026-12-01T00:00:00Z'],
   ['end_time','计数结束时间','结束时间，如 2026-12-01T12:00:00Z'],
   ['since_id','起始帖子 ID','起始帖子 ID'],['until_id','终止帖子 ID','终止帖子 ID']
 ]){
   const input=make('input','','text');countFields[key]=input;
   ui.attr(input,'aria-label',label);ui.attr(input,'placeholder',hint);countOptions.append(input);
 }
 const granularity=make('select');countFields.granularity=granularity;ui.attr(granularity,'aria-label','计数间隔');
 const countUnits=new Set(['minute','hour','day']);
 for(const [value,label] of [['','X 默认间隔'],['minute','按分钟'],['hour','按小时'],['day','按天'],
                            ['hourly','按小时'],['daily','按天'],['weekly','按周'],['total','合计']]){
   const opt=make('option',label);opt.value=value;granularity.append(opt);
 }
 countOptions.append(granularity);
 const sort=make('select');countFields.sort_order=sort;ui.attr(sort,'aria-label','全历史排序');
 for(const [value,label] of [['','X 默认排序'],['recency','按时间'],['relevancy','按相关性']]){
   const opt=make('option',label);opt.value=value;sort.append(opt);
 }
 countOptions.append(sort);
 const mediaLocale=make('input','','text');
 ui.attr(mediaLocale,'aria-label','媒体分类语言');ui.attr(mediaLocale,'placeholder','媒体分类语言，如 zh-CN');
 const noteOperations=new Set(['notes_written','notes_eligible_posts']);
 const noteMode=make('select');ui.attr(noteMode,'aria-label','社群笔记读取范围');
 for(const [value,label] of [['','选择社群笔记范围'],['true','测试数据'],['false','正式数据']]){
   const option=make('option',label);option.value=value;noteMode.append(option);
 }
 const noteHint=make('p','仅供社群笔记工作使用，需 X 开发者 AI 权限和 AI 笔记作者资格。');
 noteHint.style.gridColumn='1 / -1';
 const days=make('input','','number');days.min=1;days.max=90;
 ui.attr(days,'aria-label','用量天数');ui.attr(days,'placeholder','用量天数（默认 7）');
 const streamPartition=make('input','','number');streamPartition.min=1;streamPartition.step=1;
 ui.attr(streamPartition,'aria-label','X 公开流分区');
 const streamStatus=make('select');ui.attr(streamStatus,'aria-label','连接状态');
 for(const [value,label] of [['active','活动中'],['inactive','已断开'],['all','全部连接']]){
   const option=make('option',label);option.value=value;streamStatus.append(option);
 }
 const endpoint=make('select');ui.attr(endpoint,'aria-label','流类型');
 const anyEndpoint=make('option','所有流类型');anyEndpoint.value='';endpoint.append(anyEndpoint);
 for(const value of __STREAM_ENDPOINTS__){
   const option=make('option');option.textContent=value;option.value=value;endpoint.append(option);
 }
 const ruleIds=make('input','','text');ui.attr(ruleIds,'aria-label','规则 ID');ui.attr(ruleIds,'placeholder','规则 ID（可留空，逗号分隔）');
 const activityUser=make('input','','text');activityUser.pattern='[0-9]{1,19}';
 ui.attr(activityUser,'aria-label','订阅关联用户 ID');ui.attr(activityUser,'placeholder','订阅关联用户 ID（可留空）');
 const complianceType=make('select');ui.attr(complianceType,'aria-label','合规对象');
 for(const [value,label] of [['tweets','帖子'],['users','用户']]){
   const option=make('option',label);option.value=value;complianceType.append(option);
 }
 const complianceStatus=make('select');ui.attr(complianceStatus,'aria-label','合规任务状态');
 for(const [value,label] of [['','全部任务'],['created','已创建'],['in_progress','处理中'],['failed','失败'],['complete','已完成']]){
   const option=make('option',label);option.value=value;complianceStatus.append(option);
 }
 const broadcastIds=make('input','','text');ui.attr(broadcastIds,'aria-label','直播 ID 列表');
 ui.attr(broadcastIds,'placeholder','直播 ID（可留空，逗号分隔）');
 const oldest=make('input','','text'),newest=make('input','','text');
 for(const [field,label] of [[oldest,'最早预约起始毫秒'],[newest,'最晚预约起始毫秒']]){
   field.pattern='[0-9]{1,17}';field.inputMode='numeric';ui.attr(field,'aria-label',label);ui.attr(field,'placeholder',label);
 }
 const chatFilters=make('details');chatFilters.style.gridColumn='1 / -1';chatFilters.append(make('summary','会话筛选'));
 const chatFields={};
 for(const [name,label,choices] of [
   ['chat_type','会话类型',[['direct','单聊'],['group','群聊']]],
   ['chat_unread','仅未读',[['true','仅未读'],['false','不限未读']]],
   ['chat_archived','归档状态',[['true','已归档'],['false','未归档']]],
   ['chat_muted','会话静音状态',[['true','已静音'],['false','未静音']]],
   ['chat_peer_ids','参与者 ID（逗号分隔）'],['chat_participant_query','参与者名称或用户名'],
   ['chat_start_time','从此时间开始'],['chat_end_time','截至此时间']
 ]){
   const control=make(choices?'select':'input','',choices?'':'text');ui.attr(control,'aria-label',label);
   if(choices)for(const [value,caption] of [['','不限'],...choices]){
     const option=make('option',caption);option.value=value;control.append(option);
   }
   else ui.attr(control,'placeholder',label);
   chatFields[name]=control;chatFilters.append(control);
 }
 const chatInbox=make('select');ui.attr(chatInbox,'aria-label','消息请求分类');
 for(const [value,label] of [['you_may_know','优先消息请求'],['low_quality','隐藏消息请求']]){
   const option=make('option',label);option.value=value;chatInbox.append(option);
 }
 const countRead=new Set(['recent_post_counts','all_post_counts']);
 const spaceState=make('select');ui.attr(spaceState,'aria-label','Space 状态');
 for(const [value,label] of [['all','全部状态'],['live','直播中'],['scheduled','已安排']]){
   const opt=make('option',label);opt.value=value;spaceState.append(opt);
 }
 const submit=make('button','读取本页','submit'),next=make('button','下一页','button');
 const grant=make('button','授权所需读取权限','button');
 const status=make('output');status.setAttribute('role','status');
 const list=make('ol');list.style.overflowWrap='anywhere';
 const blueFilter=make('label'),blueOnly=make('input','','checkbox');
 blueFilter.append(blueOnly,make('span','只看蓝标'));
 const blueCount=make('output'),followHint=make('p');blueCount.setAttribute('aria-live','polite');
 form.append(select,resource,pageSize,age,mediaLocale,days,spaceState,streamPartition,streamStatus,endpoint,ruleIds,activityUser,complianceType,complianceStatus,broadcastIds,oldest,newest,chatFilters,chatInbox,noteMode,countOptions,noteHint,submit,next,grant);section.append(title,caption,form,status,list);
 let scope='',cursor='',run=0,busy=false;
 status.after(blueFilter,blueCount,followHint);
 function filterSearchPage(){
   const search=select.value==='user_search';
   blueFilter.hidden=!search;
   const rows=search?[...list.children]:[];
   const blue=rows.filter(row=>row.dataset.blue==='yes').length;
   for(const row of rows)row.hidden=blueOnly.checked&&row.dataset.blue!=='yes';
   blueCount.hidden=!search||!list.hasAttribute('data-search-page');
   if(!blueCount.hidden)ui.set(blueCount,'本页蓝标 {0} / {1}',blue,rows.length);
   followHint.hidden=!search||!blue;
   if(!followHint.hidden)ui.set(followHint,'搜索结果未核对关注关系。「去 X 关注」使用浏览器登录的账号，请在 X 核对 @{0}。',current()?.username||current()?.account_id);
 }
 blueOnly.onchange=filterSearchPage;
 const owner=row=>row?JSON.stringify([row.connection_id,row.account_id,row.binding_revision]):'';
 const missing=()=>{
   const granted=current()?.authorization?.scopes||[];
   return options[select.value][3].find(scope=>!granted.includes(scope))||'';
 };
 function controls(){
   const [,type,minimum,,maximum]=options[select.value];
   const labels={user:'用户 ID',post:'帖子 ID',list:'列表 ID',folder:'收藏文件夹 ID',
     post_ids:'帖子 ID（逗号分隔）',user_ids:'用户 ID（逗号分隔）',usernames:'用户名（逗号分隔）',
     media_key:'媒体键',media_keys:'媒体键（逗号分隔）',query:'用户搜索词',conversation:'私信会话 ID',dm_event:'私信事件 ID',
     program:'Amplify 计划 ID',news:'新闻 ID',news_query:'新闻搜索词',count_query:'帖子计数搜索式',woeid:'趋势地区 ID',
     archive_query:'全历史搜索式',community:'社区 ID',community_query:'社区搜索词',
     space:'Space ID',space_query:'Space 搜索词',space_ids:'Space ID（逗号分隔）',
     webhook_id:'本应用 Webhook ID',scheduled_call:'X 预约通话 ID',
     creator_ids:'创建者 ID（逗号分隔）',compliance_job:'原合规任务 ID',broadcast:'原直播 ID',broadcast_source:'原推流源 ID',xchat:'原 X Chat 会话 ID',xchat_group:'原 X Chat 群 ID',xchat_peer:'原 X Chat 私信对象 ID'};
   resource.hidden=resource.disabled=!type;resource.required=!!type;
   if(type){ui.attr(resource,'aria-label',labels[type]);ui.attr(resource,'placeholder',labels[type]);}
   const numeric=['user','post','list','folder','dm_event','news','woeid','community','compliance_job','webhook_id','scheduled_call'].includes(type);
   resource.pattern=numeric?'[0-9]{1,19}':['space','broadcast'].includes(type)?'[A-Za-z0-9]{1,24}':
     type==='broadcast_source'?'[0-9]{19}':type==='program'?'[A-Za-z0-9_\\-]{1,64}':'.+';
   resource.inputMode=numeric?'numeric':'text';
   age.hidden=age.disabled=select.value!=='news_search';
   mediaLocale.hidden=mediaLocale.disabled=select.value!=='media_library_categories';
   days.hidden=days.disabled=select.value!=='app_post_usage';
   const partitionMax=partitionLimits[select.value];
   streamPartition.hidden=streamPartition.disabled=!partitionMax;
   streamPartition.required=!!partitionMax;
   if(partitionMax)streamPartition.max=partitionMax;
   streamStatus.hidden=streamStatus.disabled=select.value!=='app_stream_connections';
   endpoint.hidden=endpoint.disabled=streamStatus.disabled;
   ruleIds.hidden=ruleIds.disabled=select.value!=='app_filter_rules';
   activityUser.hidden=activityUser.disabled=select.value!=='app_activity_subscriptions';
   complianceType.hidden=complianceType.disabled=select.value!=='app_compliance_jobs';
   complianceStatus.hidden=complianceStatus.disabled=complianceType.disabled;
   broadcastIds.hidden=broadcastIds.disabled=select.value!=='broadcasts';
   oldest.hidden=oldest.disabled=newest.hidden=newest.disabled=select.value!=='scheduled_broadcasts';
   chatFilters.hidden=select.value!=='chat_conversations';
   chatInbox.hidden=chatInbox.disabled=select.value!=='chat_message_requests';
   noteMode.hidden=noteMode.disabled=noteHint.hidden=!noteOperations.has(select.value);
   noteMode.required=!noteMode.disabled;
   spaceState.hidden=spaceState.disabled=select.value!=='space_search';
   const analytics=['post_analytics','media_analytics'].includes(select.value);
   const archive=select.value==='all_posts_search';
   const scheduled=select.value==='scheduled_calls';
   ui.set(countTitle,scheduled?'预约时间范围':'计数筛选条件');
   countOptions.hidden=!scheduled&&!analytics&&!archive&&!countRead.has(select.value);
   if(analytics)countOptions.open=true;
   for(const [key,control] of Object.entries(countFields)){
     control.hidden=(scheduled&&!['start_time','end_time'].includes(key))||
       (analytics&&['since_id','until_id'].includes(key))||
       (archive&&key==='granularity')||(!archive&&key==='sort_order');
     control.disabled=countOptions.hidden||control.hidden;
     if(key==='start_time'||key==='end_time'){
       const edge=key==='start_time'?'开始':'结束';
       ui.attr(control,'aria-label',(scheduled?'预约':'计数')+edge+'时间');
     }
     control.required=analytics&&['start_time','end_time'].includes(key);
   }
   for(const opt of granularity.options){
     opt.hidden=opt.disabled=!!opt.value&&((analytics===countUnits.has(opt.value)||select.value==='media_analytics'&&opt.value==='weekly'));
   }
   if(granularity.selectedOptions[0]?.disabled)granularity.value='';
   pageSize.hidden=pageSize.disabled=!minimum;pageSize.min=minimum;
   pageSize.max=maximum;if(Number(pageSize.value)>maximum)pageSize.value=maximum;
   if(minimum&&Number(pageSize.value)<minimum)pageSize.value=minimum;
   const need=missing();
   ui.set(caption,select.value==='app_sample_activity_stream'?'短时读取本应用的活动，只显示能核对到本号的事件资料。主动读取可能计费。':
     select.value==='app_sample_post_label_stream'?'短时读取最多 5 条 X 标签事件。主动读取可能计费。':
     likeSamples.has(select.value)?'短时连接本应用的 X 点赞流，最多读取 5 条点赞事件。主动读取可能计费。':
     samples.has(select.value)?'短时连接本应用的 X 流，最多读取 5 条帖子。主动读取可能计费。':
       '选择要读取的内容，再查询当前页。X API 读取可能计费。');
   section.hidden=!scope;grant.hidden=!need;grant.disabled=busy;
   submit.disabled=!scope||busy||!!need;
   next.hidden=!cursor;next.disabled=busy||!!need;
 }
 function reset(){
   ++run;cursor='';busy=false;list.replaceChildren();delete list.dataset.searchPage;filterSearchPage();ui.set(status,'');controls();
 }
 function refresh(){
   const id=owner(current());
   if(id!==scope){
     blueOnly.checked=false;
     scope=id;resource.value='';age.value='';mediaLocale.value='';days.value='';streamPartition.value='';spaceState.value='all';streamStatus.value='active';endpoint.value='';ruleIds.value='';activityUser.value='';complianceType.value='tweets';complianceStatus.value='';broadcastIds.value='';oldest.value='';newest.value='';chatFilters.open=false;chatInbox.value='you_may_know';noteMode.value='';
     for(const node of Object.values(chatFields))node.value='';countOptions.open=false;
     for(const control of Object.values(countFields))control.value='';
     reset();
   }else controls();
 }
 async function load(continuation){
   const row=current(),identity=owner(row),operation=select.value;
   if(!identity||busy||missing()||!form.reportValidity())return;
   const [,type,minimum]=options[operation];
   const values=resource.value.trim();
   const fields=['post_ids','user_ids','creator_ids','space_ids','usernames','media_keys'].includes(type)?
     {[['post_ids','user_ids','creator_ids'].includes(type)?'ids':type]:values.split(',').map(value=>value.trim())}:
     (type==='query'||type.endsWith('_query'))?{query:values}:
     type==='media_key'?{media_key:values}:type?{resource_id:values}:{};
   if(operation==='media_library_categories'&&mediaLocale.value.trim())fields.media_language=mediaLocale.value.trim();
   if(operation==='news_search'&&age.value)fields.max_age_hours=Number(age.value);
   if(partitionLimits[operation])fields.stream_partition=Number(streamPartition.value);
   if(operation==='app_stream_connections'){
     fields.stream_status=streamStatus.value;
     if(endpoint.value)fields.stream_endpoints=[endpoint.value];
   }
   if(operation==='app_filter_rules'&&ruleIds.value.trim())fields.rule_ids=ruleIds.value.trim().split(',').map(value=>value.trim());
   if(operation==='app_activity_subscriptions'&&activityUser.value.trim())fields.activity_user_id=activityUser.value.trim();
   if(operation==='app_compliance_jobs'){
     fields.compliance_type=complianceType.value;
     if(complianceStatus.value)fields.compliance_status=complianceStatus.value;
   }
   if(operation==='broadcasts'&&broadcastIds.value.trim())fields.broadcast_ids=broadcastIds.value.trim().split(',').map(id=>id.trim());
   if(operation==='scheduled_broadcasts'){
     if(oldest.value.trim())fields.oldest_start_time=oldest.value.trim();
     if(newest.value.trim())fields.newest_start_time=newest.value.trim();
   }
   if(operation==='chat_message_requests')fields.chat_inbox=chatInbox.value;
   if(noteOperations.has(operation))fields.note_test_mode=noteMode.value==='true';
   if(operation==='chat_conversations')for(const [key,input] of Object.entries(chatFields)){
     if(!input.value.trim())continue;
     fields[key]=key==='chat_peer_ids'?input.value.split(',').map(v=>v.trim()):
       ['chat_unread','chat_archived','chat_muted'].includes(key)?input.value==='true':input.value.trim();
   }
   if(operation==='app_post_usage'&&days.value)fields.days=Number(days.value);
   if(operation==='space_search')fields.space_state=spaceState.value;
   if(countRead.has(operation)||['post_analytics','media_analytics','all_posts_search','scheduled_calls'].includes(operation)){
     for(const [key,control] of Object.entries(countFields)){
       if(!control.disabled&&control.value.trim())fields[key]=control.value.trim();
     }
   }
   const ticket=++run;
   const valid=()=>ticket===run&&owner(current())===identity&&!section.hidden;
   if(!continuation)cursor='';
   busy=true;controls();ui.set(status,'正在从 X 读取…');
   if(operation==='user_search'){list.replaceChildren();delete list.dataset.searchPage;filterSearchPage();}
   try{
     const reply=await call('OPERATIONS_READ',{connection_id:row.connection_id,operation,
       ...fields,...(minimum?{max_results:Number(pageSize.value)}:{}),
       ...(continuation?{pagination_token:continuation}:{})});
     if(!valid())return;
     if(reply.connection_id!==row.connection_id||reply.operation!==operation||!Array.isArray(reply.items))
       throw Error('X_READ_RESOURCE_MISMATCH');
     list.replaceChildren(...reply.items.map(item=>{
       const li=make('li'),text=make('span');
       text.textContent=countRead.has(operation)?
         [item.start,item.end,item.post_count].join(' · '):
         [item.text||item.name||item.title,item.username?'@'+item.username:'',item.id===item.name?'':item.id,
          Number.isInteger(item.tweet_count)?item.tweet_count:''].filter(value=>value!==''&&value!=null).join(' · ');
       li.append(text);
       if(operation==='user_search'){
         const blue=item.verified_type==='blue'&&(item.verified===true||item.verified===undefined);
         li.dataset.blue=blue?'yes':'no';
         if(blue){
           li.append(document.createTextNode(' · '),make('span','蓝标'));
           if(item.id!==row.account_id)li.append(OAXBlueFollow({user:item,row,openLink,prepareFollow,ui,
             valid:()=>valid()&&!busy&&!li.hidden}));
         }
       }
       if(operation==='account_activity_webhook_subscription'){
         ui.set(text,'Webhook {0} · {1}',item.id,item.subscribed?'本号已订阅':'本号未订阅');
       }
       if(operation==='scheduled_calls'||operation==='scheduled_call'){
         ui.raw(text,[item.title,item.calendar==='outlook'?'Outlook':'X',item.start_time,item.end_time,
           item.status==='cancelled'?'已取消':item.status==='scheduled'?'已预约':item.status,item.id].filter(Boolean).join(' · '));
       }
       if(['chat_user_key_versions','chat_users_key_versions'].includes(operation)){
         ui.set(text,'用户 {0} · 公钥版本 {1}',item.user_id,item.public_key_version);
       }
       if(operation==='developer_account'){
         ui.raw(text,[item.name,item.id,item.created_at].filter(Boolean).join(' · '));
       }
       if(operation==='notes_written'){
         ui.raw(text,[item.info?.text,item.info?.post_id,item.info?.rating_status||item.status,item.id].filter(Boolean).join(' · '));
         for(const score of item.test_result?.evaluation_outcome||[]){
           const line=make('p');ui.raw(line,[score.evaluator_type,score.evaluator_score_bucket].join(' · '));li.append(line);
         }
       }
       if(operation==='chat_conversation'||operation==='chat_conversations'){
         ui.raw(text,[item.id,item.type,item.unread===true?'未读':item.unread===false?'没有未读':'',item.updated_at].filter(Boolean).join(' · '));
       }
       if(operation==='chat_conversation_events'){
         ui.raw(text,[item.id,item.sender_id,item.created_at,item.is_trusted===true?'X 标记为可信':''].filter(Boolean).join(' · '));
       }
       if(operation==='chat_message_requests'||operation==='chat_message_request'){
         ui.raw(text,[item.id,item.sender_id||item.participant_id,item.message_request_state].filter(Boolean).join(' · '));
       }
       if(operation==='chat_privacy_settings'){
         const audiences={all:'所有人',verified:'已认证账号',following:'我关注的账号'};
         ui.set(text,'可发私信 {0} · 低质量请求过滤 {1} · 已读回执 {2}',
           audiences[item.allow_dms_from]||item.allow_dms_from||'—',item.dm_quality_filter??'—',item.dm_receipt_settings??'—');
         if(item.av_settings){
           const yes=value=>value===true?'开启':value===false?'关闭':'暂缺';
           const line=make('p');ui.set(line,'音视频通话 {0} · 增强通话隐私 {1}',
             yes(item.av_settings.has_av_calls_enabled),yes(item.av_settings.has_enhanced_call_privacy_enabled));
           li.append(line);
         }
       }
       if(['broadcasts','broadcast_by_id','scheduled_broadcasts','scheduled_broadcast_by_id'].includes(operation)){
         ui.raw(text,[item.title,item.id,item.state,item.scheduled_start_ms,
           item.scheduled_broadcast_id?ui.format('预约编号 {0}',[item.scheduled_broadcast_id]):null].filter(Boolean).join(' · '));
         if(item.total_watching!==undefined||item.total_watched!==undefined){
           const line=make('p');ui.set(line,'当前观看 {0} · 累计观看 {1}',item.total_watching??'—',item.total_watched??'—');li.append(line);
         }
       }
       if(operation==='media_library_categories'){
         ui.set(text,'{0} · {1} · {2}',item.category_type==='video'?'视频分类':'广告分类',item.name,item.category_id);
       }
       if(['amplify_programs','amplify_program'].includes(operation)){
         const states={active:'有效',inactive:'停用',deleted:'已删除'};
         ui.raw(text,[item.name,item.id,states[item.state]].filter(Boolean).join(' · '));
         const line=make('p');ui.set(line,'广告主 {0} · 发布者 {1}',item.advertiser_ids.length,item.publisher_ids.length);li.append(line);
       }
       if(operation==='amplify_program_posts'){
         ui.raw(text,[item.id,item.added_at,item.promotion_ends_at].filter(Boolean).join(' · '));
       }
       if(operation==='media_analytics'){
         const names={video_views:'视频观看',watch_time_ms:'观看时长（毫秒）',playback_start:'开始播放',
           playback25:'播放到 25%',playback50:'播放到 50%',playback75:'播放到 75%',playback_complete:'播放完成',
           cta_url_clicks:'链接点击',cta_watch_clicks:'观看按钮点击',play_from_tap:'点击播放'};
         const facts=metrics=>Object.entries(metrics||{}).map(([key,value])=>[names[key]||key,value??'暂缺'].join(' ')).join(' · ');
         ui.raw(text,[item.id,item.timestamp,facts(item.metrics)].filter(Boolean).join(' · '));
         if(item.timestamped_metrics?.length){
           const details=make('details');details.append(make('summary','分时数据'));
           for(const bucket of item.timestamped_metrics){
             const line=make('p');ui.raw(line,[bucket.timestamp||'时间暂缺',facts(bucket.metrics)||'指标暂缺'].join(' · '));details.append(line);
           }
           li.append(details);
         }
       }
       if(operation==='my_personalized_trends'){
         ui.raw(text,[item.name,item.category,item.trending_since].filter(Boolean).join(' · '));
         if(item.post_count!==undefined){
           const summary=make('p');ui.set(summary,'X 返回帖数 {0}',item.post_count);li.append(summary);
         }
       }
       if(operation==='broadcast_chat_history'){
         ui.raw(text,[item.author_username?'@'+item.author_username:item.author_name,item.text,item.created_at_ms].filter(Boolean).join(' · '));
       }
       if(['broadcast_sources','broadcast_source_by_id'].includes(operation)){
         ui.raw(text,[item.name,item.id,item.region,item.is_stream_active===true?'正在推流':item.is_stream_active===false?'未推流':''].filter(Boolean).join(' · '));
         for(const field of ['rtmps_url','rtmp_url']){
           if(item[field]){const line=make('p');ui.raw(line,item[field]);li.append(line);}
         }
       }
       if(operation==='broadcast_muted_users'){
         ui.raw(text,[item.id,item.end_at_ms].filter(Boolean).join(' · '));
       }
       if(operation==='app_activity_subscriptions'){
         ui.raw(text,[item.id,item.event_type,item.tag,item.filter?.user_id,item.expires_at].filter(Boolean).join(' · '));
       }
       if(operation==='app_webhooks'){
         ui.raw(text,[item.id,item.created_at,item.valid===true?'已验证':item.valid===false?'未验证':''].filter(Boolean).join(' · '));
       }
       if(operation==='app_stream_links'){
         ui.raw(text,[item.webhook_id,item.instance_id,item.created_at].filter(Boolean).join(' · '));
       }
       if(operation==='app_compliance_jobs'||operation==='app_compliance_job'){
         ui.raw(text,[item.id,item.name,item.type,item.status,item.created_at].filter(Boolean).join(' · '));
       }
       if(operation==='app_sample_activity_stream'){
         ui.set(text,'活动 {0} · {1}',item.id,item.event_type);
         text.append(document.createTextNode(' · '+item.created_at));
       }
       if(operation==='app_sample_post_label_stream'){
         const label=item.label_action==='apply'?'已应用标签':'已移除标签';
         ui.set(text,'原帖 {0} · {1}',item.post_id,ui.format(label));
         text.append(document.createTextNode(' · '+[item.label_type||ui.format('帖子不可见标记'),item.event_at].join(' · ')));
       }
       if(likeSamples.has(operation)){
         ui.set(text,'点赞事件 {0} · 原帖 {1}',item.id,item.liked_tweet_id);
         if(item.tweet_author_id)text.append(document.createTextNode(' · '+ui.format('作者 {0}',item.tweet_author_id)));
         if(item.created_at)text.append(document.createTextNode(' · '+item.created_at));
       }
       if(operation==='app_stream_connections'){
         ui.raw(text,[item.endpoint_name,item.id,item.connected_at,item.disconnected_at,item.disconnect_reason].filter(Boolean).join(' · '));
       }
       if(operation==='app_filter_rules'){
         ui.raw(text,[item.id,item.tag,item.value].filter(Boolean).join(' · '));
       }
       if(operation==='app_filter_rule_counts'){
         ui.set(text,'项目规则 {0} / {1} · 此应用 {2} / {3}',item.project_rules_count,item.cap_per_project,
           item.client_app_rules_count.rule_count,item.cap_per_client_app);
         for(const app of item.all_project_client_apps||[]){
           const line=make('p');ui.set(line,'应用 {0} · 规则 {1}',app.client_app_id??'—',app.rule_count);li.append(line);
         }
       }
       if(operation==='app_activity_subscriptions_count'){
         ui.set(text,'活动订阅 {0} · 其中私信 {1} · 配给 {2}',item.subscriptions_count_all??'—',
           item.subscriptions_count_direct_messages??'—',item.provisioned_count??'—');
         if(item.account_name){const line=make('p');ui.raw(line,item.account_name);li.append(line);}
       }
       if(operation==='app_post_usage'){
         ui.set(text,'帖子用量 {0} · 上限 {1}',item.project_usage??'—',item.project_cap??'—');
         if(item.cap_reset_day!==undefined)li.append(make('p',ui.format('每月重置日 {0}',[item.cap_reset_day])));
         if(item.daily_usage==null)li.append(make('p','X 未提供每日用量明细'));
         for(const day of item.daily_usage||[]){
           const line=make('p');line.textContent=day.date+' · '+(day.usage??'—');li.append(line);
         }
       }
       if(operation==='post_analytics'){
         const metricLabels={app_install_attempts:'尝试安装',app_opens:'打开应用',bookmarks:'收藏',
           detail_expands:'展开详情',email_tweet:'邮件分享',engagements:'互动',follows:'关注',
           hashtag_clicks:'话题点击',impressions:'展示',likes:'点赞',media_views:'媒体观看',
           permalink_clicks:'永久链接点击',quote_tweets:'引用',replies:'回复',retweets:'转发',
           shares:'分享',unfollows:'取消关注',unlikes:'取消点赞',url_clicks:'网址点击',user_profile_clicks:'主页点击'};
         for(const [stamp,metrics] of [[item.timestamp,item.metrics],
            ...(item.buckets||[]).map(row=>[row.timestamp,row.metrics])]){
           const row=make('p');
           const values=Object.entries(metrics||{}).map(([key,value])=>ui.format(metricLabels[key]||key)+' '+(value??'—'));
           row.textContent=[stamp,...values].filter(Boolean).join(' · ')||ui.format('X 未返回该段统计');
           li.append(row);
         }
       }
       if(operation==='my_post_drafts'&&item.media_ids?.length){
         const line=make('p');ui.set(line,'媒体数量 {0}',item.media_ids.length);li.append(line);
       }
       if(operation==='my_post_drafts'&&(item.thread_length>1||item.incomplete_fields?.length)){
         li.append(make('p','草稿含会话或更多内容，请在 X 继续查看。'));
       }
       if(item.description&&operation.startsWith('community')){
         const row=make('p');ui.raw(row,item.description);li.append(row);
       }
       if(item.summary||item.disclaimer){
         for(const value of [item.summary,item.disclaimer]){
           if(value){const line=make('p');line.textContent=value;li.append(line);}
         }
       }
       return li;
     }));
     cursor=reply.next_token||'';
     if(operation==='user_search'){list.dataset.searchPage='true';filterSearchPage();}
     const sampleEmpty={app_sample_activity_stream:'流已连接，本次未收到能核对到本号的事件',
       app_sample_post_label_stream:'流已连接，本次未收到标签事件'};
     const label=reply.sample_scope==='BOUNDED_SAMPLE'&&!reply.items.length?(sampleEmpty[operation]||
       (likeSamples.has(operation)?'流已连接，本次未收到点赞样本':'流已连接，本次未收到帖子样本')):
       reply.state==='PARTIAL'?'仅取得部分结果 · {0} 条':reply.sample_scope==='BOUNDED_SAMPLE'?'短时采样 · {0} 条':'本页 · {0} 条';
     ui.set(status,label,reply.items.length);
     if(Number.isInteger(reply.total_post_count)){
       status.append(document.createTextNode(' · '+ui.format('X 返回计数 {0}',[reply.total_post_count])));
     }
     if(reply.read_contract==='METADATA_ONLY'){
       status.append(document.createTextNode(' · '+ui.format('只显示会话或事件资料，消息正文需在 X Chat 查看')));
     }
     if(Number.isInteger(reply.max_bots)){
       status.append(document.createTextNode(' · '+ui.format('项目 Bot 上限 {0}',[reply.max_bots])));
     }
     if(reply.pagination==='UNREPORTED'){
       status.append(document.createTextNode(' · ' + ui.format('X 未提供后续页信息')));
     }
   }catch(error){
     if(valid()){
       const messages={X_READ_RATE_LIMITED:'X 已限流，请稍后查同一页。',
         X_READ_QUOTA_EXCEEDED:'X 应用额度不足，请核对账单。',
         X_READ_PERMISSION_DENIED:'X 拒绝本次读取，请检查当前应用和账号权限。',
         X_SPEND_PUBLICATION_ONLY:'此次未访问 X。只有正在发帖的必要请求可以产生费用。',
         X_APP_BEARER_REQUIRED:'请在本号的 X 开发者设置保存同应用的 Bearer Token。',
         X_APP_OWN_APPLICATION_REQUIRED:'此能力需要绑定自己的 X 开发者应用。',
         X_KEYCHAIN_ACCESS_REQUIRED:'无法读取本机钥匙串，请在开发者设置检查访问权限。',
         X_OPERATIONS_SCOPE_REQUIRED:'请给当前账号授权所需读取权限。',
         X_READ_RESOURCE_UNAVAILABLE:operation==='developer_account'?'X 未返回当前账号关联的开发者账户。':'X 未返回所选对象。',
         X_SPACE_OWNER_UNVERIFIED:'未确认当前账号是该售票 Space 的创建者。'};
       ui.set(status,messages[error.message]||'本页读取未确认，请按原条件重试。');
     }
   }finally{if(valid()){busy=false;controls();}}
 }
 form.onsubmit=event=>{event.preventDefault();if(event.isTrusted)void load('');};
 next.onclick=event=>{if(event.isTrusted&&cursor)void load(cursor);};
 grant.onclick=event=>{const need=missing(),row=current();if(event.isTrusted&&need&&row)void authorize(row,need);};
 select.addEventListener('change',()=>{
   if(select.value==='post_analytics')countOptions.open=true;
   noteMode.value='';
   streamPartition.value='';
   reset();
 });
 for(const node of [resource,pageSize,age,days,spaceState,streamPartition,streamStatus,endpoint,ruleIds,activityUser,complianceType,complianceStatus,broadcastIds,oldest,newest,chatInbox,noteMode,...Object.values(chatFields),...Object.values(countFields)])node.addEventListener('change',reset);
 return {section,refresh,reset,findBlue(){
   if(!current())return;
   select.value='user_search';blueOnly.checked=true;resource.value='';reset();resource.focus();
 }};
}
'''.replace('__X_READ_OPTIONS__', OPTIONS).replace('__STREAM_ENDPOINTS__', json.dumps(STREAM_ENDPOINTS)).replace(
    '__STREAM_SAMPLES__',json.dumps(sorted(STREAM_SAMPLES))).replace(
    '__LIKE_STREAM_SAMPLES__',json.dumps(sorted(PARTITIONED_LIKE_STREAMS))).replace('__PARTITION_LIMITS__',json.dumps(
    {operation:X_STREAM_PARTITIONS[path] for operation,(path,_) in PARTITIONED_STREAMS.items()}))
