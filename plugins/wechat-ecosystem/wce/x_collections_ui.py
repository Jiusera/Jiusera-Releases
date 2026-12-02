"""Collection controls mounted in the existing X account tools."""
import json

from .x_operations import STREAM_ENDPOINTS

from .x_collections import AMPLIFY_POST, CALL_SCHEDULE, MUTATIONS, NOTE_TAGS, SOURCE_REGIONS, XCHAT_GROUP_ADMIN, XCHAT_SESSION

OPTIONS = json.dumps({name: (r.label,r.required,r.optional,list(r.scopes)+(['list.read'] if r.owned else [])+(['dm.read'] if r.family in (XCHAT_SESSION,XCHAT_GROUP_ADMIN) else [])
                         +(['media.library.read','tweet.read','users.read'] if r.family==AMPLIFY_POST else [])
                         +(['calls.read'] if r.family==CALL_SCHEDULE and name!='create_x_call_schedule' else []))
                      for name,r in MUTATIONS.items()},ensure_ascii=False)

SCRIPT = r'''
function OAXCollections({current,call,authorize,ui}){
 const specs=__X_OPTIONS__;
 const regions=__X_REGIONS__;
 const streamEndpoints=__X_STREAM_ENDPOINTS__;
 const make=(tag,text='',type='')=>{
   const elem=document.createElement(tag);if(text)ui.set(elem,text);if(type)elem.type=type;return elem;
 };
 const section=make('section');section.id='xCollections';section.className='oa-capability-details';
 const title=make('h3','X 收藏、帖子与账号操作');title.className='oa-content-heading';
 const owner=make('p');owner.className='help';
 const form=make('form');form.className='oa-x-recovery';
 const operation=make('select');ui.attr(operation,'aria-label','管理操作');
 for(const [name,[label]] of Object.entries(specs)){const o=make('option',label);o.value=name;operation.append(o);}
 const inputs=make('div');inputs.className='actions';inputs.style.flexWrap='wrap';
 const settingsHint=make('p');settingsHint.className='help';settingsHint.hidden=true;
 const confirmation=make('label');const confirm=make('input','','checkbox');
 const confirmText=make('span','确认向当前 X 账号提交此操作');confirmation.append(confirm,confirmText);
 const submit=make('button','提交所选操作','submit');
 const grant=make('button','授权所需权限','button');
 const status=make('output');status.setAttribute('role','status');
 const viewer=make('a','打开直播观看页');viewer.target='_blank';viewer.rel='noopener noreferrer';viewer.hidden=true;
 const results=make('ul');results.hidden=true;results.style.overflowWrap='anywhere';
 const lookup=make('div');lookup.className='oa-x-recovery oa-x-collection-receipt';
 const attempt=make('input','','text');attempt.pattern='(?:[A-Za-z0-9_]|-){1,128}';attempt.maxLength=128;
 attempt.required=true;ui.attr(attempt,'aria-label','操作原任务 ID');ui.attr(attempt,'placeholder','操作原任务 ID');
 const check=make('button','查询本地回执','button');
 const verify=make('button','向 X 核对原对象','button');
 lookup.append(attempt,check,verify);form.append(operation,settingsHint,inputs,confirmation,submit,grant);
 section.append(title,owner,form,lookup,status,viewer,results);
 let scope='',serial=0,busy=false,preparedFollow=null;
 const accountKey=row=>row?JSON.stringify([row.connection_id,row.binding_revision]):'';
 const last=row=>'jiusera-x-collection-attempt-v1:'+row.connection_id;
 const labels={tweet_id:'帖子 ID',tweet_ids:'帖子 ID 列表（逗号分隔）',folder_id:'收藏文件夹 ID',
   list_id:'列表 ID',user_id:'目标用户 ID',name:'名称',description:'描述',private:'可见范围',
   draft_id:'帖子草稿 ID',quote_tweet_id:'引用帖子 ID',text:'草稿正文',
   message_ttl_ms:'消息保留时长（毫秒）',blocking:'阻止截屏',detection:'发送截屏通知',
   allow_dms_from:'谁可以发送私信',dm_quality_filter:'低质量请求过滤',dm_receipt_settings:'已读回执',
   always_allow_dms_from_subscribers:'订阅者始终可发私信',
   has_av_calls_enabled:'音视频通话',has_enhanced_call_privacy_enabled:'增强通话隐私',
   accept_calls_from_addressbook:'接受通讯录联系人的通话',accept_calls_from_everyone:'接受所有人的通话',
   accept_calls_from_following:'接受关注账号的通话',accept_calls_from_verified:'接受已认证账号的通话',
   chat_id:'原 X Chat 会话或对方用户 ID',dm_text:'私信正文',conversation_id:'原私信会话 ID',event_id:'原私信事件 ID',
   participant_ids:'收件用户 ID（逗号分隔）',
   user_ids:'本群成员 ID（逗号分隔）',add_member:'邀请成员',edit_group_info:'编辑群资料',
   send_message:'发送群消息',start_call:'发起群通话',edit_message_ttl:'修改消息保留时长',
   block_screen_capture:'修改截屏规则',
   upload_attempt_ids:'原媒体上传任务 ID（逗号分隔）',made_with_ai:'披露 AI 媒体',
   paid_partnership:'披露付费合作',reply_settings:'可回复的用户',hidden:'回复显示状态',
   upload_attempt_id:'本号原媒体上传任务 ID',alt_text:'替代文字',allow_download:'允许下载',
   source_name:'推流源名称',source_id:'推流源 ID',region:'推流区域',broadcast_id:'原直播 ID',
   scheduled_broadcast_id:'原预约编号',scheduled_start_ms:'开始时间（Unix 毫秒）',
   scheduled_end_ms:'结束时间（Unix 毫秒）',manual_publish:'开播方式',
   title:'标题',locale:'语言地区',chat_option:'聊天范围',available_for_replay:'回放',
   is_locked:'直播锁定',thumbnail_media_id:'预告封面媒体 ID',
   live_chat_option:'聊天范围',live_category_id:'直播分类 ID',should_not_tweet:'开播公告',
   live_message:'公开直播聊天内容',reply_to:'回复原聊天消息 ID',
   end_at_ms:'禁言结束时间（Unix 毫秒）',message_id:'原聊天消息 ID',
   amplify_program_ids:'Amplify 计划 ID（逗号分隔）',amplify_promotion_ends_at:'推广结束时间（RFC 3339）',
   amplify_blocked_advertiser_ids:'屏蔽广告主 ID（逗号分隔）',
   video_upload_attempt_id:'原普通视频上传任务 ID',subtitle_upload_attempt_id:'原字幕上传任务 ID',
   subtitle_language:'字幕语言（两位大写）',subtitle_display_name:'字幕显示名称',
   stream_connection_ids:'活跃连接 ID（逗号分隔）',stream_endpoint:'X 流类型',
   compliance_job_id:'当前开发者应用的原合规任务 ID',
   bot_id:'项目 Bot 用户 ID',bot_display_name:'Bot 显示名称',bot_handle:'Bot 用户名',
   bot_dm_permission:'谁可以向 Bot 发私信',
   library_add_attempt:'加入媒体库的原任务 ID',library_name:'媒体库名称',library_label:'媒体库标签',
   library_title:'播放器卡片标题',library_description:'播放器卡片描述',
   call_schedule_id:'X 原预约通话 ID',call_start_time:'开始时间（RFC 3339）',duration_minutes:'通话时长（分钟）',
   invitee_ids:'受邀用户 ID（逗号分隔）',notify_invitees:'向受邀者发送邮件',call_rsvp:'回复通话邀请',
   note_id:'社群笔记 ID',note_post_id:'原帖子 ID',note_text:'笔记正文',
   note_test_mode:'社群笔记发布范围',note_trustworthy:'资料来源可信',note_media:'媒体笔记',
   note_classification:'社群笔记分类',note_tags:'误导原因（可多选）'};
 const formOptions={
   stream_endpoint:streamEndpoints.map(value=>[value,value]),
   bot_dm_permission:[['everyone','所有人'],['premium','已认证发送者']],
   note_test_mode:[['true','测试（不可公开查看）'],['false','正式（可能公开）']],
   note_trustworthy:[['true','是'],['false','否']],note_media:[['true','是'],['false','否']],
   note_classification:[['misinformed_or_potentially_misleading','误导或可能误导'],['not_misleading','不误导']],
   notify_invitees:[['true','通知'],['false','不发邮件']],
   call_rsvp:[['accepted','接受'],['declined','拒绝'],['tentative','暂定参加']],
   allow_download:[['true','允许下载'],['false','禁止下载']],
   allow_dms_from:[['all','所有人'],['verified','已认证账号'],['following','我关注的账号']],
   dm_quality_filter:[['enabled','启用'],['disabled','关闭']],
   dm_receipt_settings:[['all_enabled','发送和接收'],['all_disabled','关闭']],
   private:[['true','私人'],['false','公开']],
   made_with_ai:[['true','披露'],['false','不披露']],
   paid_partnership:[['true','披露'],['false','不披露']],
   hidden:[['true','隐藏回复'],['false','恢复显示']],
   should_not_tweet:[['true','不发公告帖子'],['false','发公告帖子']],
   manual_publish:[['true','手动开播'],['false','到预约时间自动发布']],
   available_for_replay:[['true','允许回放'],['false','禁止回放']],
   is_locked:[['true','锁定'],['false','不锁定']],
   region:regions.map(value=>[value,value]),
   chat_option:[['0','使用默认规则'],['1','关闭聊天'],['2','所有人'],['3','已认证账号'],
     ['4','主播关注的账号'],['5','主播的订阅者'],['6','主播关注的账号所关注的人']],
   reply_settings:[['following','我关注的人'],['mentionedUsers','提及的用户'],['subscribers','订阅者'],['verified','已认证用户']]
 };
 const chatFlags=['blocking','detection','always_allow_dms_from_subscribers','has_av_calls_enabled',
   'has_enhanced_call_privacy_enabled','accept_calls_from_addressbook','accept_calls_from_everyone',
   'accept_calls_from_following','accept_calls_from_verified'];
 const adminFlags=['add_member','edit_group_info','send_message','start_call','edit_message_ttl','block_screen_capture'];
 for(const field of chatFlags)formOptions[field]=[['true','是'],['false','否']];
 for(const field of adminFlags)formOptions[field]=[['true','仅管理员'],['false','群成员可用']];
 formOptions.live_chat_option=formOptions.chat_option;
 const fields=new Map();
 function draw(){
   preparedFollow=null;
   const [,required,optional]=specs[operation.value];inputs.replaceChildren();fields.clear();
   const live=operation.value.endsWith('_live_schedule')||operation.value.endsWith('_live_source')||
      operation.value.endsWith('_live_broadcast')||operation.value==='start_scheduled_live'||operation.value.endsWith('_live_chat_message')||operation.value==='set_media_metadata'||operation.value==='set_chat_privacy';
   const groupAdmin=['request_chat_admin','approve_chat_admin_request','reject_chat_admin_request',
     'add_chat_admins','remove_chat_admins','set_chat_admin_settings','disable_chat_invite','reject_chat_join_requests'].includes(operation.value);
   const callSchedule=operation.value.endsWith('_x_call_schedule');
   const library=operation.value.endsWith('_x_library_media');
   const hints={
     mute_user_in_one_broadcast:'仅作用于指定的正在直播的本号频道，可选择同时移除原聊天消息。',
     unmute_user_in_one_broadcast:'仅解除指定直播的禁言。',
     mute_live_chat_user:'此操作针对主播的直播聊天范围。只处理某一场时，请选单场直播操作。',
     ensure_x_developer_account:'可能为当前 X 账号开通开发者账户。此操作不购买余额或申领奖励。',
     add_owned_post_to_amplify:'会将本号已发视频加入这些有发布资格的活动计划。请选择实际目标并确认。',
     attach_x_media_subtitle:'先上传字幕文件，再使用同账号的普通视频和字幕上传任务。',
     remove_x_media_subtitle:'按原视频和语言移除字幕，其余字幕不受影响。',
     add_x_library_media:'沿用本号已成功上传的媒体。加入后请保留原任务 ID。',
     update_x_library_media:'只修改本号此前加入的原项目。',
     remove_x_library_media:'移除项目可能取消仍使用该素材的 API 定时帖子。已发表帖子和原素材仍保留。',
     create_x_call_schedule:'如填写受邀者，X 默认发送邮件。可显式关闭邮件通知。',
     update_x_call_schedule:'适用于所选预约的全部场次。填写受邀者会替换当前受邀名单。',
     cancel_x_call_schedule:'取消原预约的全部场次。X 可能通过邮件通知受邀者。',
     answer_x_call_schedule:'仅回应当前账号收到的原预约邀请。',
     create_community_note:'先选择测试或正式范围。提交前会检查该帖可写笔记。',
     delete_community_note:'只删除当前账号在所选范围写过的原笔记。',
     evaluate_community_note:'评估正文并读取 X 返回的分数。不会提交笔记。',
     set_chat_privacy:'修改音视频通话时，请填写全部六项通话选项。',
     set_chat_admin_settings:'仅提交已选择的群权限。截屏规则在 X API 中始终限管理员。',
     delete_chat_for_self:'从当前账号删除所选会话；其他参与者的会话不受影响。若原回执未知，请查询同一个操作。',
     accept_chat_request:'仅接受当前账号收到的这份待处理私信请求。',
     disable_chat_invite:'需要本群管理员身份。关闭后原邀请链接不能用于加入。',
     reject_chat_join_requests:'只拒绝当前群里已收到的申请，现有成员不受影响。',
     cancel_x_compliance_job:'仅撤销当前开发者应用中尚未完成的原任务。X 会将任务状态改为失败。',
     terminate_x_stream_connections:'先从当前开发者应用的活跃流连接列表取原 ID。终止会中断这些连接。',
     terminate_x_stream_endpoint:'终止该应用选定类型下的所有活跃连接。',
     terminate_all_x_stream_connections:'终止当前开发者应用的所有活跃流连接，其中可能有其他客户端。',
     update_x_project_bot:'只修改此账号已配置的开发者应用里能独立查到的 Bot。私信权限可见 X 受理回执。',
     delete_x_project_bot:'X 将删除此项目 Bot 账号。可按原任务复查它是否仍在项目名单中。',
     revoke_x_project_bot_token:'现有 Bot 令牌会失效。Bot 账号保留，X 的受理回执可按原任务查询。',
     leave_chat_group:'以当前 X 账号退出所选群；不会操作其他成员。'
   };
   settingsHint.hidden=!hints[operation.value];
   ui.set(settingsHint,hints[operation.value]||'');
   const moderation=['mute_live_chat_user','unmute_live_chat_user','add_live_moderator','remove_live_moderator',
     'mute_user_in_one_broadcast','unmute_user_in_one_broadcast'].includes(operation.value);
   ui.set(confirmText,operation.value==='mute_live_chat_user'
     ?'确认对该主播的直播聊天应用禁言及选填的消息移除'
     : ['mute_user_in_one_broadcast','unmute_user_in_one_broadcast'].includes(operation.value)
       ?'确认仅对所选这一场直播执行操作'
     : ['start_live_broadcast','start_scheduled_live'].includes(operation.value)
       ?'确认立即在当前 X 账号公开开播'
       : operation.value==='send_live_chat_message'?'确认向这场直播公开发送消息'
       : operation.value==='remove_live_chat_message'?'确认从这场直播移除原消息'
       : operation.value==='leave_chat_group'?'确认以当前 X 账号退出此群'
       : groupAdmin?'确认向此 X 群提交所选管理员操作'
       : ['set_chat_message_ttl','remove_chat_message_ttl','set_chat_screen_capture'].includes(operation.value)
         ?'确认修改此会话所有参与者的设置'
       : operation.value==='terminate_all_x_stream_connections'?'确认中断此应用的所有活跃流连接'
       : operation.value==='terminate_x_stream_endpoint'?'确认中断该类型的所有流连接'
       : operation.value==='terminate_x_stream_connections'?'确认中断所选流连接'
       : operation.value==='cancel_x_compliance_job'?'确认撤销本应用的这项原合规任务'
       : operation.value==='delete_x_project_bot'?'确认删除这个项目 Bot 账号'
       : operation.value==='revoke_x_project_bot_token'?'确认使该 Bot 的现有令牌失效'
       : operation.value==='update_x_project_bot'?'确认修改所选开发者项目里的 Bot'
       : operation.value==='ensure_x_developer_account'?'确认在当前 X 账号开通或获取开发者账户'
       : operation.value==='delete_chat_for_self'?'确认从当前 X 账号删除所选会话'
       : operation.value==='delete_live_broadcast'?'确认删除直播和回放':'确认向当前 X 账号提交此操作');
   const stacked=live||groupAdmin||callSchedule||library||operation.value==='update_x_project_bot'||operation.value.endsWith('_community_note');
   form.style.gridTemplateColumns=(stacked||moderation)?'minmax(0,1fr)':'';
   form.style.justifyItems=stacked?'start':'';
   operation.style.width=stacked?'min(100%, 24rem)':'';
   inputs.style.display=stacked?'grid':'';
   inputs.style.width=stacked?'100%':'';
   inputs.style.gridTemplateColumns=stacked?'repeat(auto-fit,minmax(min(100%, 11rem),1fr))':'';
   confirmation.style.display=stacked?'flex':'';
   confirmation.style.alignItems=stacked?'center':'';
   confirmation.style.gap=stacked?'0.5rem':'';
   for(const name of [...required,...optional]){
     if(name==='bot_binding_revision'||name==='app_binding_revision')continue;
     const fieldLabel=name==='chat_id'&&(groupAdmin||operation.value==='leave_chat_group')?'原 X Chat 群 ID':name==='message_id'&&operation.value==='mute_live_chat_user'?'同时移除的聊天消息 ID':
       name==='user_ids'&&operation.value==='reject_chat_join_requests'?'待处理入群申请的用户 ID（逗号分隔）':
       name==='title'&&operation.value.endsWith('_live_schedule')?'预约标题':labels[name];
     const label=make('label',fieldLabel);let field;
     if(name==='note_tags'){
       field=make('select');field.multiple=true;field.size=4;
       const texts=['将争议说法当事实','事实错误','媒体内容被操纵','讽刺被误解','缺少重要背景','其他','信息过时'];
       for(const [index,value] of __NOTE_TAGS__.entries()){
         const opt=make('option',texts[index]);opt.value=value;field.append(opt);
       }
     }else if(formOptions[name]){
       field=make('select');
       field.required=required.includes(name);
       for(const [value,text] of [['',field.required?'选择操作':groupAdmin?'保持当前值':'保持官方默认或当前值'],...formOptions[name]]){
         const opt=make('option',text);opt.value=value;field.append(opt);
       }
     }else if(['text','dm_text','live_message','alt_text','note_text'].includes(name)){
       field=make('textarea');field.rows=3;field.maxLength=name==='alt_text'?1000:name==='live_message'?140:name==='dm_text'?10000:name==='note_text'?8192:25000;
       field.required=required.includes(name);
     }else{
       field=make('input','','text');
       if(name==='chat_id'){field.pattern=(groupAdmin||operation.value==='leave_chat_group')?'g[0-9]{1,19}':'(?:g[0-9]{1,19}|[0-9]{1,19}(?:-[0-9]{1,19})?)';}
       else if(name==='conversation_id'){field.pattern='(?:[0-9]{1,19}-[0-9]{1,19}|[0-9]{15,19})';}
       else if(name==='broadcast_id'){field.pattern='[A-Za-z0-9]{1,24}';}
       else if(name==='source_id'){field.pattern='[0-9]{19}';field.inputMode='numeric';}
       else if(name==='live_category_id'){field.maxLength=64;}
       else if(['upload_attempt_id','library_add_attempt','video_upload_attempt_id','subtitle_upload_attempt_id'].includes(name)){field.maxLength=128;}
       else if(name.endsWith('_id')||name.endsWith('_ms')||name==='reply_to'){field.pattern='[0-9]{1,19}';field.inputMode='numeric';}
       if(name==='subtitle_language'){field.pattern='[A-Z]{2}';field.maxLength=2;}
       if(name==='bot_handle'){field.pattern='[A-Za-z0-9_]{5,15}';field.maxLength=15;}
       if(name==='bot_display_name')field.maxLength=50;
       if(name==='library_title')field.maxLength=70;
       if(name==='library_description')field.maxLength=200;
       if(name==='name')field.maxLength=25;
       if(name==='description')field.maxLength=operation.value.endsWith('_live_schedule')?4096:100;
       if(name==='source_name')field.maxLength=256;
       if(name==='title')field.maxLength=callSchedule?100:1024;
       if(name==='duration_minutes'){field.type='number';field.min=1;field.max=44640;}
       if(name==='call_start_time')field.placeholder='2026-12-02T09:00:00+08:00';
       if(name==='locale')field.maxLength=64;
       if(name==='message_ttl_ms')field.placeholder='86400000 表示一天';
       if(name==='scheduled_end_ms'&&operation.value==='update_live_schedule')field.placeholder='填 0 表示无固定结束时间';
       field.required=required.includes(name);
     }
     ui.attr(field,'aria-label',fieldLabel);fields.set(name,field);label.append(field);
     if(name==='alt_text'||(name==='description'&&operation.value==='update_list')||
        (name==='live_category_id'&&operation.value==='update_live_broadcast')){
       const use=make('input','','checkbox');const message=name==='alt_text'?'更新替代文字':name==='description'?'更新描述':'更新直播分类';
       const text=make('span',message+'，留空即清空');
       ui.attr(use,'aria-label',message);field.disabled=true;
       use.onchange=()=>{field.disabled=!use.checked;confirm.checked=false;controls();};label.append(use,text);
     }
     inputs.append(label);
   }
   confirm.checked=false;controls();
 }
 function need(){
   const required=[...specs[operation.value][3]];
   if(operation.value==='bookmark'&&fields.get('folder_id')?.value)required.push('bookmark.read');
   return required.find(s=>!current()?.authorization?.scopes?.includes(s))||'';
 }
 function controls(){
   const row=current();section.hidden=!scope;
   const missing=need();
   const emptyAdminSettings=operation.value==='set_chat_admin_settings'&&adminFlags.every(k=>!fields.get(k)?.value);
   const emptyBotEdit=operation.value==='update_x_project_bot'&&
     ['bot_handle','bot_display_name','bot_dm_permission'].every(k=>!fields.get(k)?.value);
   const noteMode=fields.get('note_test_mode');
   submit.disabled=busy||!row||!confirm.checked||!!missing||emptyAdminSettings||emptyBotEdit||!!(noteMode&&!noteMode.value);
   grant.hidden=!missing;grant.disabled=busy;
   check.disabled=verify.disabled=busy||!row;
 }
 function reset(){
   serial++;busy=false;confirm.checked=false;ui.set(status,'');viewer.hidden=true;viewer.removeAttribute('href');showItems();draw();
 }
 function refresh(){
   const row=current(),key=accountKey(row);
   if(key!==scope){
     scope=key;attempt.value='';
     if(row)try{attempt.value=localStorage.getItem(last(row))||'';}catch(_){}
     reset();
   }
   if(row)ui.set(owner,'当前账号 @{0}',row.username||row.account_id);
   controls();
 }
 function prepareFollow(target,showTools){
   const row=current();
   if(busy||!row||typeof target?.id!=='string'||!/^[1-9][0-9]{0,18}$/.test(target.id)||
       target.id===row.account_id||typeof target.username!=='string'||!/^[A-Za-z0-9_]{1,15}$/.test(target.username))return false;
   const origin=accountKey(row);
   if(!showTools()||busy||accountKey(current())!==origin)return false;
   refresh();
   operation.value='follow_user';draw();
   const field=fields.get('user_id');field.value=target.id;field.readOnly=true;
   preparedFollow={origin,id:target.id};
   ui.set(confirmText,'确认以 @{0} 关注 @{1}（ID {2}）',row.username||row.account_id,target.username,target.id);
   ui.set(status,'');viewer.hidden=true;viewer.removeAttribute('href');showItems();
   queueMicrotask(()=>{
     if(fields.get('user_id')===field&&accountKey(current())===origin){
       confirm.scrollIntoView({block:'center'});
       confirm.focus({preventScroll:true});
     }
   });
   return true;
 }
 function readFields(){
   const out={};
   for(const [key,input] of fields){
     if(input.disabled)continue;
     if(key==='note_tags'){out[key]=[...input.selectedOptions].map(option=>option.value);continue;}
     const value=input.value;
     if(value)out[key]=['tweet_ids','upload_attempt_ids','participant_ids','user_ids','invitee_ids','amplify_program_ids','amplify_blocked_advertiser_ids','stream_connection_ids'].includes(key)?value.split(',').map(s=>s.trim()):
       ['live_chat_option','duration_minutes'].includes(key)?Number(value):
       ['private','made_with_ai','paid_partnership','hidden','manual_publish','available_for_replay','is_locked','should_not_tweet','allow_download','notify_invitees','note_test_mode','note_trustworthy','note_media',...chatFlags,...adminFlags].includes(key)?value==='true':value;
     else if(key==='alt_text'||(key==='description'&&operation.value==='update_list')||
        (key==='live_category_id'&&operation.value==='update_live_broadcast'))out[key]='';
   }
   return out;
 }
 function showItems(items=[]){
   const labels={BOOKMARKED:'已收藏',FAILED:'收藏失败',UNVERIFIED:'结果未确认'};
   results.replaceChildren(...items.map(item=>{
     const line=make('li');ui.set(line,'帖子 {0} · {1}',item.tweet_id,ui.format(labels[item.state]||labels.UNVERIFIED));
     return line;
   }));
   results.hidden=!items.length;
 }
 async function invoke(action){
   const row=current(),id=accountKey(row);
   if(!row||busy)return;
   if(action==='submit'&&(!confirm.checked||need()||!form.reportValidity()))return;
   if(action==='submit'&&preparedFollow&&(id!==preparedFollow.origin||operation.value!=='follow_user'||
       fields.get('user_id')?.value!==preparedFollow.id))return;
   if(action!=='submit'&&!attempt.reportValidity())return;
   const currentAttempt=action==='submit'?'x-collection-'+crypto.randomUUID():attempt.value;
   const input=action==='submit'?readFields():null;
   if(action==='submit'){
     if(specs[operation.value][1].includes('bot_binding_revision'))input.bot_binding_revision=row.binding_revision;
     if(specs[operation.value][1].includes('app_binding_revision'))input.app_binding_revision=row.binding_revision;
     for(const key of ['dm_text','live_message','note_text'])if(fields.has(key))fields.get(key).value='';
     attempt.value=currentAttempt;
     try{localStorage.setItem(last(row),currentAttempt);}catch(_){}
   }
   const ref=++serial;const valid=()=>ref===serial&&accountKey(current())===id;
   busy=true;confirm.checked=false;controls();viewer.hidden=true;viewer.removeAttribute('href');showItems();
   ui.set(status,action==='submit'?'正在提交…':'正在核对…');
   try{
     const result=await call('COLLECTIONS',{connection_id:row.connection_id,attempt_id:currentAttempt,action,
       ...(action==='submit'?{operation:operation.value,confirm:true,...input}:{})});
     if(!valid()||result.connection_id!==row.connection_id)return;
     attempt.value=result.attempt_id||currentAttempt;
     try{localStorage.setItem(last(row),attempt.value);}catch(_){}
     const messages={PENDING_APPROVAL:'关注请求已送出，等待对方批准',SUCCEEDED:'X 已响应原操作',PARTIAL:'部分成功，未重试失败项',
       RESULT_UNKNOWN:'结果未知，只查询原任务',ORIGINAL_UNKNOWN:'已有未决原任务，只查询原任务',
       REJECTED:'X 拒绝原操作',NOT_FOUND:'本号没有这条原任务'};
     const states={MATCHED:'独立读回匹配',NOT_VISIBLE:'原对象目前不可见',NO_PROVIDER_ID:'缺少可信的原对象 ID',
       DIFFERENT:'原对象当前状态不同',UNVERIFIED:'现有读回不足以确认'};
     let outcome=messages[result.state]||result.state;
     if(result.operation==='follow_user'){
       const checked=result.readback?.state;
       if(checked==='MATCHED')outcome=ui.format('当前已关注');
       else if(checked==='DIFFERENT')outcome=ui.format('当前未关注');
       else if(checked)outcome=ui.format('当前关注状态待核对');
       else if(result.state==='SUCCEEDED'&&result.result?.following===true&&result.result.pending_follow===false)
         outcome=ui.format('已关注');
       if(result.input?.user_id)outcome=ui.format('目标 ID {0} 的关注回执 · {1}',[result.input.user_id,outcome]);
     }
     if(result.state==='SUCCEEDED'&&result.result?.dm_event_id)outcome='X 已接受发送 · 原私信事件 '+result.result.dm_event_id;
     if(result.state==='SUCCEEDED'&&result.operation==='delete_dm_event')outcome='X 已接受从本号删除私信';
     if(result.state==='REJECTED'&&result.result?.failed_ids?.length)outcome='本批收藏全部失败';
     if(result.state==='SUCCEEDED'&&result.operation==='ensure_x_developer_account')
       outcome=result.result.created?'X 返回开发者账户已开通':'X 返回本号原开发者账户';
     if(result.state==='SUCCEEDED'&&result.operation==='create_post_draft')outcome='已保存到 X 草稿箱';
     if(result.state==='SUCCEEDED'&&result.operation==='cancel_x_compliance_job')outcome='X 已受理撤销，任务状态为失败';
     if(result.result?.receipt_basis==='PLATFORM_ACK_ONLY')
       outcome=result.operation==='delete_post_draft'?'X 已返回删除回执':
          result.result.hidden?'X 返回回复已隐藏':'X 返回回复已恢复显示';
     const observed=result.operation==='delete_post_draft'&&result.readback?.state==='NOT_VISIBLE'
       ?'独立读回：原草稿已不在本号列表':result.operation==='delete_dm_event'&&result.readback?.state==='NOT_VISIBLE'
       ?'独立读回：本号已看不到该事件':result.readback?.reason==='NO_OFFICIAL_HIDDEN_READBACK'
       ?'X 未提供独立的隐藏状态查询':result.readback?.reason==='DM_GROUP_PARTICIPANTS_UNVERIFIED'
       ?'原消息已读回，X 未提供可核对的群组成员':result.readback?.reason==='DM_GROUP_PARTICIPANTS_DIFFERENT'
       ?'原消息已读回，群组成员与选定名单不同':result.readback?.reason==='DELEGATED_BROADCAST_READBACK_UNAVAILABLE'
       ?'代管其他主播的禁言状态无法从本号列表独立确认':result.readback?.reason==='LIVE_CHAT_REPLAY_NOT_READY'
       ?'直播进行中，回放聊天尚不可查':result.readback?.reason==='LIVE_CHAT_REPLAY_NOT_AVAILABLE'
       ?'X 未确认可用回放聊天，保留原请求回执':result.readback?.reason==='MEDIA_DOWNLOAD_POLICY_NOT_IN_READBACK'
       ?(result.readback.alt_text_match?'替代文字已核对，下载设置无独立读回':'下载设置无独立读回')
       :result.readback?.reason==='DM_BLOCK_NO_INDEPENDENT_READBACK'?'平台未提供独立的私信屏蔽列表读取'
       :result.readback?.reason==='CHAT_TYPING_DISPLAY_UNOBSERVED'?'提示已受理，对方客户端显示未核'
       :result.readback?.reason==='CHAT_UNREAD_MARKER_NOT_IN_READBACK'?'X 已响应，手动未读标记无独立字段'
       :result.readback?.reason==='CHAT_ADMIN_REQUEST_SELF_NOT_IN_READBACK'?'X 已响应，申请人暂无独立的待审状态'
       :result.readback?.reason==='X_MEDIA_LIBRARY_NO_INDEPENDENT_READBACK'?'平台只返回本次操作回执，媒体库成员状态待核'
       :result.readback?.reason==='X_MEDIA_CAPTIONS_NO_INDEPENDENT_READBACK'?'平台只返回字幕操作回执，字幕列表待核'
       :result.readback?.reason==='X_DEVELOPER_ORIGINAL_ACK_UNKNOWN'?'已观察到本号有开发者账户，原开通请求回执待核'
       :result.readback?.reason==='X_BROADCAST_SCOPED_MUTE_NO_READBACK'?'收到本场操作回执，X 未提供单场禁言列表读回'
       :result.readback?.basis==='OFFICIAL_JOB_STATUS_ONLY'
         ?(result.readback.job_status==='failed'?'独立读回：原任务处于失败状态':result.readback.job_status?ui.format('独立读回：原任务当前状态 {0}',[result.readback.job_status]):'独立读回未确认原任务状态')
       :result.readback?.basis==='ACTIVE_STREAM_LIST_ONLY'
         ?ui.format('原 {0} 条连接现有 {1} 条仍活跃',[result.readback.original_count,result.readback.recent_active_original_count])
       :states[result.readback?.state];
     const appointment=result.result?.scheduled_broadcast_id;
     const streamCounts=Number.isInteger(result.result?.terminated_connections)
       ?ui.format('X 回执 终止 {0} 条，失败 {1} 条',[result.result.terminated_connections,result.result.failed_connections]):'';
     const details=[outcome,result.error,observed,streamCounts,result.result?.id,
       appointment?ui.format('预约编号 {0}',[appointment]):null,
       Number.isFinite(result.result?.claim_opinion_score)?ui.format('观点评分 {0}',[result.result.claim_opinion_score]):null,
       result.result?.broadcast_state,
       result.result?.message_id?ui.format('原聊天消息 ID {0}',[result.result.message_id]):null,
       result.result?.announcement_post_id?ui.format('公告帖子 {0}',[result.result.announcement_post_id]):null,
       result.result?.message_removal_readback==='UNVERIFIED'?ui.format('消息移除未独立证实'):null].filter(Boolean).join(' · ');
     ui.raw(status,details);
     if(result.result?.share_url){viewer.href=result.result.share_url;viewer.hidden=false;}
     showItems(result.result?.items);
   }catch(error){
     if(valid()){
       const messages={X_COLLECTION_SCOPE_REQUIRED:'权限不足，未提交。',
         X_COLLECTION_READBACK_SCOPE_REQUIRED:'请先授权此操作需要的读取权限。',
         X_COLLECTION_OWNER_UNVERIFIED:'无法核实该对象属于当前账号，未提交。',
       X_APP_STREAM_SCOPE_UNVERIFIED:'当前应用的原活跃连接未核对通过，未提交新操作。',
       X_APP_STREAM_OPERATION_PENDING:'此应用已有未确认的原流操作，请从发起账号核对原任务。',
       X_APP_COMPLIANCE_JOB_NOT_CANCELLABLE:'这项合规任务的当前状态不允许撤销。',
       X_APP_COMPLIANCE_OPERATION_PENDING:'该应用已有同一合规任务的未确认操作，请从发起账号核对原任务。',
       X_PROJECT_BOT_UNVERIFIED:'当前开发者项目未返回这个 Bot，修改未提交。',
       X_PROJECT_BOT_OPERATION_PENDING:'此项目已有未确认的原操作，请从发起账号核对原任务。',
       X_APP_BEARER_REQUIRED:'请在本号的 X 开发者设置保存同应用的 Bearer Token。',
       X_MEDIA_NOT_AVAILABLE:operation.value==='set_media_metadata'?'本号的原上传不可用，元数据未提交。':'当前账号下的原媒体不可用，草稿未提交。',
         X_COLLECTION_LIVE_BROADCAST_UNVERIFIED:'无法确认该直播正在进行，请核对原直播 ID。',
         X_CHAT_ADMIN_UNVERIFIED:'无法确认本号是此群管理员，未提交修改。',
         X_CHAT_GROUP_MEMBERSHIP_UNVERIFIED:'无法确认本号在该群内，未提交修改。',
         X_AMPLIFY_VIDEO_UNVERIFIED:'未核实为本号已发表的原视频帖。',
         X_AMPLIFY_PROGRAM_UNVERIFIED:'本号未证实在所选有效计划内具有发布资格。',
         X_LIBRARY_SOURCE_UNVERIFIED:'未找到当前账号的有效加入媒体库原任务。',
         X_LIBRARY_ALREADY_ADDED:'原素材已有加入媒体库回执。请查询原任务。',
         X_NOTE_ORIGINAL_UNVERIFIED:'未能核实本号在所选范围可操作该原对象。',
         X_CHAT_REQUEST_CHANGED:'原私信请求已变化，请重开当前账号的请求。',
         X_CHAT_INVITE_UNVERIFIED:'暂无法确认本群原邀请链接为启用状态。',
         X_CHAT_ADMIN_TARGET_CHANGED:'原群成员、管理员或待审申请已变化，请重新读取。',
         X_CHAT_CALL_SETTINGS_INCOMPLETE:'请选择要修改的设置，修改通话选项时填完整六项。',
         X_COLLECTION_LIVE_SOURCE_INACTIVE:'原推流源尚未收到视频，预约未开播。',
         X_COLLECTION_LIVE_STATE_CHANGED:'当前直播状态无法执行此操作，请重新读取原直播。',
         X_COLLECTION_LIVE_SCHEDULE_CHANGED:'预约编号或状态已变化，请重新读取原预约。',
         X_COLLECTION_INPUT_INVALID:'请核对操作要求的输入。'};
       ui.set(status,messages[error.message]||'当前请求未确认，请使用原任务 ID 核对。');
     }
   }finally{if(valid()){busy=false;controls();}}
 }
 operation.onchange=draw;
 inputs.addEventListener('input',()=>{confirm.checked=false;controls();});
 confirm.onchange=controls;
 form.onsubmit=e=>{e.preventDefault();if(e.isTrusted)void invoke('submit');};
 check.onclick=e=>{if(e.isTrusted)void invoke('status');};verify.onclick=e=>{if(e.isTrusted)void invoke('verify');};
 grant.onclick=e=>{const row=current(),missing=need();if(e.isTrusted&&missing&&row)void authorize(row,missing);};
 return {section,refresh,reset,prepareFollow,get busy(){return busy;},
   choose(name){if(specs[name]){operation.value=name;draw();operation.focus();}}};
}
'''.replace('__X_OPTIONS__', OPTIONS).replace('__NOTE_TAGS__',json.dumps(NOTE_TAGS)).replace('__X_STREAM_ENDPOINTS__',json.dumps(STREAM_ENDPOINTS)).replace('__X_REGIONS__', json.dumps(SOURCE_REGIONS))
