"""Business capability inventories derived from the registered product contracts."""
from . import (current_draft_management_protocol as draft_service, own_connection_tools as own,
               wechat_authorized_drafts as drafts, wechat_broadcast_review as review, wechat_content as direct,
               wechat_daily_cards as daily, wechat_daily_delivery as delivery, wechat_managed_write as managed)
from . import wechat_content_ops as direct_ops
from .wechat_daily_group_card import CLICK as DAILY_CLICK
from .wechat_operator_tools import CAPABILITIES as OPERATOR_CAPABILITIES
from . import x_collections, x_operations, x_protocol

WX = 'wechat_official_account'
X = 'x'

# Keep the display text separate from the contract. Only active schema operations are rendered.
WX_LABELS = dict(line.split('=', 1) for line in """
account_templates=读取本号模板
add_conditional_menu=新增个性化菜单
add_service_agent=新增客服席位
analyze_image=识别或裁剪图片
api_server_addresses=查询接口服务器 IP
apply_marketing_codes=申请营销码
apply_template_industries=修改模板行业
article_account_summary=查询账号阅读概览
article_daily_readers=查询文章日阅读
article_daily_shares=查询文章日分享
article_removal_plan=核对文章撤下对象
article_removal_status=查回原撤下
article_stats=查询文章统计
article_summary=查询多篇文章统计
block_readers=拉黑所选读者
blocked_readers_page=读取黑名单
blocked_template_records=查询模板拦截记录
broadcast_audience_status=读取本号已存群发受众
broadcast_news_status=查回群发图文素材
broadcast_preview_status=查回原群发预览
broadcast_push_status=读取群发开关
broadcast_speed=读取群发速度
broadcast_speed_change_status=查回群发速度修改
broadcast_status=查回群发状态
callback_server_addresses=查询回调服务器 IP
capabilities=读取扫码授权能力
channel_qr_status=查回原临时二维码
channel_rule_change_status=查回二维码规则修改
check_account_callback=核对回调网络
check_account_quota_reset=核对清空账号额度
check_membership_change=核对读者归属变更
check_quota_reset=核对接口额度清理
check_reader_change=核对读者修改
check_sdk_ticket=核对网页票据
check_service_avatar=核对客服头像
check_service_session_change=核对客服会话修改
check_store_removal=核对门店撤除
check_tag_change=核对标签修改
check_template_change=核对模板修改
close_article_comments=关闭文章留言
close_service_session=结束客服会话
comment_auto_disable=关闭留言自动操作
comment_auto_enable=开启留言自动操作
comment_auto_status=查看留言自动操作状态
comment_change_status=查回留言修改
comment_take_over=接管留言处理
compose_broadcast_draft=合并八篇草稿
create=新建扫码图文草稿
create_channel_qr=创建临时渠道二维码
create_news=新建图文草稿
create_picture=新建图片草稿
create_short_information=生成短信息
create_status=按原键查回建稿
create_tag=创建读者标签
delete_broadcast_article=撤下群发文章
delete_channel_rule=删除渠道二维码规则
delete_draft=删除原草稿组
delete_material=删除永久素材
delete_published=撤下已发表文章
delete_tag=删除读者标签
download_marketing_code_package=下载密封营销码包
draft_count=查询草稿总数
draft_delete_status=查回删稿状态
feature_comment=精选留言
fill_invoice_title_link=生成填写发票抬头链接
fiscal_order_authorization=查询财政订单授权
followers_page=读取本号关注者
high_quality_voice=读取网页上传的高清语音
image_analysis_status=查回图片识别
inspect_channel_rule=核对原渠道规则
inspect_menu_set=读取默认和个性化菜单
invite_service_worker=邀请客服人员
invoice_settings_read=查看发票设置
invoice_title_link_status=查回发票抬头链接
list_comments=读取文章留言
list_materials=读取永久素材列表
list_published=读取已发表文章列表
list_tags=读取本号标签
marketing_code_activation=查询营销码激活结果
marketing_code_application=查询营销码申请
material_bytes=下载永久素材字节
material_counts=查询永久素材数量
material_details=读取永久素材详情
materials=读取永久素材列表
media_read=查回永久媒体
media_status=查回媒体上传
membership_change_status=查回读者归属修改
menu_api=读取已配置菜单
menu_current=读取当前菜单
menu_set_change_status=查回菜单配置变更
merchant_application=查询门店商户审核
message_statistics=查询消息统计
nontax_notice_fee=查询非税缴费通知
nontax_order=查询非税订单
nontax_order_list=读取非税订单列表
online_service_accounts=查询在线客服数
open_article_comments=开启文章留言
operator_capabilities=查询客服留言及运营权限
operator_comment_policy=读取留言回复规则
operator_comment_policy_set=保存留言回复规则
operator_comment_reply=回复文章留言
operator_comment_status=查回原留言回复
operator_comments=读取文章留言
operator_customer_policy=读取客服回复规则
operator_customer_policy_set=保存客服回复规则
operator_customer_reply=回复客服消息
operator_customer_status=查回原客服回复
operator_inbox=读取客服收件箱
operator_menu_preview=预检菜单变更
operator_menu_status=查回原菜单变更
operator_menu_update=替换菜单
ops_import_money=导入收入数据
ops_list=查看运营账目
ops_put=保存经营台账
overview=读取公众号运营总览
plan_broadcast_group=核对原群发组及预览
plan_menu=核对菜单权限与内容
plan_quota_reset=核对额度清理对象
plan_store_removal=核对待撤除门店
plan_template_industries=核对模板行业变更
poll_broadcast=按原任务轮询群发回执
prepare_broadcast_audience=准备本次群发受众
prepare_broadcast_campaign=准备本次群发任务
prepare_broadcast_news=生成群发图文素材
preview_broadcast=发微信群发预览
preview_menu_for_reader=读取原读者看到的菜单
preview_message=发微信预览消息
product_card=读取原创商品卡
publication_api_quota=查询普通发表接口额度
publication_read=读取原发表及文章链接
publication_status=查回发表原请求
publish_broadcast=向全体关注者群发
publish_channel_rule=发布渠道二维码规则
publish_ordinary=普通发表图文
qr_rule_page=读取小程序渠道二维码规则
read=独立重开原草稿
read_menu=读取菜单
read_published=独立重开已发表文章
readback=查回原图文或素材
reader_batch_info=批量读取所选读者
reader_blacklist_count=查询黑名单人数
reader_cumulative=查询累计关注趋势
reader_info=读取所选读者
reader_service_history=读取所选读者客服历史
reader_service_session=读取所选读者当前客服
reader_summary=查询关注变化统计
reader_tag_ids=读取原读者标签
reader_tags=读取本号标签
readers_total=查询本号关注者总数
register_broadcast_recipient=登记隔离预览收件人
remove_account_template=移除本号模板
remove_all_menus=撤除默认及个性化菜单
remove_comment=删除留言
remove_comment_reply=删除留言回复
remove_conditional_menu=撤除个性化菜单
remove_service_agent=移除客服席位
remove_store=撤除本号门店
remove_subscription_template=移除本号订阅模板
rename_service_agent=改客服昵称
rename_tag=改读者标签名
reply_comment=回复留言
reply_config=读取自动回复配置
request_error_details=查询原请求错误详情
reset_account_quotas=清空本号接口额度
reset_product_card_quota=清空商品卡接口额度
resolve_short_information=查回原短信息
save_channel_rule=保存渠道二维码规则
search_store_map=搜索门店地图资料
select_account_template=选用消息模板
select_invoice_title_link=生成选择发票抬头链接
select_subscription_template=选用订阅模板
send_broadcast=向所选受众群发
send_broadcast_campaign=提交原群发任务
send_one_time_notice=发送一次性通知
send_service_template=发送服务模板消息
send_subscription_notice=发送订阅通知
service_accounts=读取本号客服人员
service_agent_change_status=查回原客服席位变更
service_directory=读取本号客服目录
service_session_change_status=查回原客服会话变更
service_sessions=读取所选客服会话
service_typing_status=发送客服输入提示
service_waiting=查询客服等待队列
set_article_comments=开启或关闭文章留言
set_broadcast_audience=保存本号群发受众
set_broadcast_push=保存本号群发开关
set_broadcast_speed=设置群发速度
set_reader_remark=保存读者备注
set_service_avatar=设置客服头像
speech_recognition_result=查回语音识别结果
start_service_session=开启客服会话
start_speech_recognition=提交语音识别
status=查回原任务状态
status_by_key=按原请求键查状态
store_categories=读取门店类目
store_district_page=读取门店地区目录
store_info=读取本号门店详情
store_list=读取本号门店列表
subscription_categories=读取订阅消息类目
subscription_keywords=读取订阅模板关键词
subscription_templates=读取本号订阅模板
subscription_titles=读取订阅模板目录
tag_change_status=查回标签修改
tag_reader_summary=查询标签读者概况
tag_readers=给所选读者加标签
tag_readers_page=读取标签内读者
template_industries=读取消息模板行业
template_library_change_status=查回模板目录变更
template_library_snapshot=读取模板库快照
temporary_details=读取临时素材内容
temporary_media_status=查回原临时素材上传
translate_text=翻译文字
unblock_readers=为所选读者解除拉黑
unfeature_comment=取消留言精选
untag_readers=移除所选读者的标签
update=改存原图文草稿
update_menu=修改本号菜单
update_news=改存原图文草稿
update_picture=改存原图片草稿
update_status=查回改稿原请求
upload=上传受管媒体
upload_image=上传永久图或正文图
upload_media=上传媒体
upload_media_file=上传本地媒体文件
upload_temporary_media=上传临时素材
list=读取草稿列表
mode=保存本号群发模式
enabled=设置本号群发开关
open=打开原八篇核对卡
preview=发微信单人预览
confirm=确认并群发原组
audience_readers=读取定向受众选项
save_audience=保存本号受众
retract=撤下原群发整组
verify=核对原撤下或群发回执
manual_dispatch=手动群发原组
preview_challenge=获取指定预览加密挑战
targeted_preview=发送指定人预览
associate=关联本号与当前对话
choose=选定本次制作账号
""".strip().splitlines())

WX_DIRECT_TOOLS = {
    'own.connections.list':'读取本机账号列表','own.connections.status':'检查本机连接状态',
    'own.connections.connect':'启动已有账号连接','own.connections.disconnect':'断开本机账号连接',
    'own.drafts.inventory':'读取草稿箱','own.drafts.current.read':'读取原草稿与正文',
    'own.drafts.current.delete':'删除原草稿组','own.drafts.current.merge':'合并多组草稿',
    'own.drafts.current.resume':'续办原草稿任务','own.drafts.current.status':'查回原草稿任务',
    'own.publications.current.dispatch':'提交原稿发表','own.publications.current.poll':'轮询原发表结果',
    'own.publications.current.status':'查回原发表账','own.drafts.locate':'定位原微信草稿',
    'own.editor.preferences.read':'读取本号编辑偏好','own.editor.preferences.update':'保存本号编辑偏好',
    'own.uploads.reconcile':'查回原素材上传','own.assets.import':'导入本机创作素材',
    'wce.ui.wechat.analytics':'查看本号经营统计',
    'own.documents.prepare':'准备图文原版与素材','own.wechat.production.target':'识别当前制作账号',
}

X_FIXED = {
    'x.connections.list':('读取本机 X 账号',(),None),
    'x.profile.read':('读取本号资料',('tweet.read','users.read'),None),
    'x.posts.list':('读取本号帖子',('tweet.read','users.read'),None),
    'x.posts.read':('读取所选帖子',('tweet.read','users.read'),None),
    'x.posts.search':('搜索近期帖子',('tweet.read','users.read'),None),
    'x.posts.context':('读取原帖及上下文',('tweet.read','users.read'),None),
    'x.users.lookup':('按用户名查找 X 用户',('tweet.read','users.read'),None),
    'x.posts.reply':('回复所选帖子',('tweet.read','users.read','tweet.write'),'write:reply'),
    'x.replies.readback':('独立查回原回复',('tweet.read','users.read'),'verified:reply'),
    'x.media.upload':('上传媒体',('media.write',),'write:upload'),
    'x.posts.create':('创建并发布帖子',('tweet.read','users.read','tweet.write'),'write:post'),
    'x.attempt.status':('查回原发布或上传任务',(),None),
    'x.posts.readback':('独立查回原发布帖子',('tweet.read','users.read'),'verified:post'),
    'x.articles.draft.create':('创建 X 长文草稿',('tweet.read','users.read','tweet.write'),'write:article-draft'),
    'x.articles.publish':('发布 X 长文',('tweet.read','users.read','tweet.write'),'write:article-publish'),
    'x.articles.status':('查回原 X 长文任务',(),None),
    'x.setup.draft.submit':('保存本号开发者应用设置',(),None),
}
X_UI = {
    'AUTHORIZE':'登记本号授权目标','APP_DRAFT_READ':'读取开发者应用草案',
    'APP_DRAFT_SAVE':'保存开发者应用草案','APP_DRAFT_AUTHORIZE':'按草案发起授权',
    'READ': '读取本机 X 配置','CONFIGURE':'设置开发者应用','BEGIN':'发起账号授权',
    'CLICK_START':'开始 X 授权','CLICK_CANCEL':'结束本机授权',
    'SETUP_BEGIN':'打开开发者应用配置','SETUP_READ':'读取应用设置状态','SETUP_CANCEL':'关闭应用设置',
    'HOME_LOCAL_POSTS':'查看本号近期发布回执','HOME_LOCAL_OVERVIEW':'查看平台近期发布回执',
    'APP_BEARER_STATUS':'读取本号应用凭据登记','APP_BEARER_BEGIN':'打开应用凭据录入',
    'APP_BEARER_CANCEL':'取消应用凭据录入','APP_BEARER_SAVE':'保存应用凭据',
    'BILLING':'核对本号应用账单入口','RELATIONS_AUTHORIZE':'授权关系操作',
    'RELATIONS_PAGE':'读取本号关注或关注者','RELATIONS_UNFOLLOW':'取消关注选定账号',
    'RECOVERY':'恢复原读取或查回','ATTEMPT_LOCAL_STATUS':'只查本机原任务',
    'OPERATIONS_AUTHORIZE':'补充所选操作权限','CANCEL':'取消进行中的授权',
    'CAPABILITY_EVIDENCE':'核对本号本机实测回执',
    'CAPABILITY_READ':'按原操作独立验证 X 读取',
    'CAPABILITY_POSTS':'独立核对本号帖子读取',
}

def _variants(spec):
    for row in spec.get('oneOf', [spec]):
        action = row.get('properties',{}).get('action',{})
        yield from action.get('enum', [action['const']] if 'const' in action else [])


def _row(key, label, group, **evidence):
    return {'key':key, 'label':label,'group':group,**evidence}


def _wx_group(op):
    groups=(
        ('草稿与发表',('draft','article','publish','preview','broadcast','news','picture','publication')),
        ('读者与标签',('reader','tag','follower','membership')),
        ('素材与识别',('media','image','speech','voice','translate','material')),
        ('客服与留言',('comment','service','operator_inbox','operator_customer')),
        ('菜单与渠道',('menu','channel','qr','short_information')),
        ('模板与通知',('template','notice')),
        ('经营与接口管理',('store','invoice','quota','merchant','address','callback','market','nontax','fiscal','error','ops','stat')),
    )
    return next((group for group,terms in groups if any(term in op for term in terms)), '连接与原任务')


SAFE_WX_READS = {'readers_total','draft_count','material_counts','online_service_accounts'}
WX_MANAGED_READS = SAFE_WX_READS | {
    'menu_current','menu_api','reader_tags','reply_config','service_accounts','reader_blacklist_count',
    'account_templates','template_industries','subscription_categories','subscription_templates',
    'broadcast_speed','overview','api_server_addresses','callback_server_addresses','publication_api_quota',
    'service_waiting','service_directory','inspect_menu_set','store_categories','operator_comment_policy',
    'operator_customer_policy','broadcast_audience_status','broadcast_push_status',
}
# A whole-account pass keeps actual API calls bounded. Every individually
# selectable safe read still has its own annotated endpoint and input.
WX_READ_INPUTS = {
    'reader_summary':(('begin_date','开始日期 YYYY-MM-DD'),('end_date','结束日期 YYYY-MM-DD')),
    'reader_cumulative':(('begin_date','开始日期 YYYY-MM-DD'),('end_date','结束日期 YYYY-MM-DD')),
    'article_summary':(('begin_date','开始日期 YYYY-MM-DD'),('end_date','结束日期 YYYY-MM-DD')),
    'tag_reader_summary':(('tag_id','本号标签 ID','integer'),),
    'subscription_keywords':(('title_id','订阅模板标题 ID','integer'),),
    'media_read':(('media_ref','本号素材引用'),),
    'media_status':(('request_key','原上传请求键'),),
    'material_status':(('request_key','原素材请求键'),),
    'publication_status':(('request_key','原发表请求键'),),
    'request_error_details':(('error_ref','原错误引用'),),
}
WX_DRAFT_INPUTS = {'read':(('draft_ref','本号原草稿引用'),),
                   'read_published':(('article_id','本号原文章编号'),)}
WX_DIRECT_READS = SAFE_WX_READS | set(direct_ops.wechat_operating_reads.ROUTES) | set(direct_ops.wechat_reader_queries.ROUTES) | {
    'read_menu','list_comments','message_statistics','list_materials','material_details','list_published',
    'read_published','article_stats','service_directory','reader_service_session','reader_service_history',
    'qr_rule_page','store_district_page','inspect_menu_set','preview_menu_for_reader','blocked_template_records',
    'template_library_snapshot','plan_template_industries','invoice_settings_read','list_tags','broadcast_speed',
    'request_error_details','article_daily_readers','article_daily_shares','product_card','inspect_channel_rule',
}
WX_INPUT_LABELS = {
    'article_id':'本号文章编号','begin_date':'开始日期 YYYY-MM-DD','end_date':'结束日期 YYYY-MM-DD',
    'data_date':'统计日期 YYYY-MM-DD','tag_id':'本号标签 ID','title_id':'模板标题 ID','media_id':'本号素材 ID',
    'media_type':'素材类型','post_id':'原内容编号','districtid':'原地区 ID','keyword':'地图搜索词',
    'offset':'起始偏移','limit':'读取条数','level':'地区层级','begin':'起始位置','count':'读取条数',
    'page_ref':'本号读者页引用','index':'原对象序号','indices':'原对象序号（逗号分隔）','kf_account':'本号客服账号',
    'operation':'核对范围','primary':'第一行业编号','secondary':'第二行业编号','poi_id':'本号原门店 ID',
    'category_ids':'原类目编号（逗号分隔）','start':'开始值','end':'结束值','audit_id':'本号原审核单 ID',
    'scope':'核对范围','diagnostic_ref':'原错误引用','prefix':'本号原规则前缀','appid':'本号已关联小程序 AppID',
    'linked_mini_appid':'本号已关联小程序 AppID','article_index':'原文章序号','msg_data_id':'原群发编号',
    'msg_id':'原消息编号','product_id':'原商品编号','article_type':'文章类型','card_type':'商品卡类型',
    'page':'页码','size':'每页条数','largest_id':'原拦截编号','blocked_id':'原拦截记录',
    'menu':'读取菜单类型','qr_handle':'原二维码引用','reader_id':'原读者编号','request_key':'原请求键','operation_handle':'原任务引用',
}
WX_ENUM_LABELS={
    'image':'图片','voice':'语音','video':'视频','thumb':'缩略图','news':'图文',
    'draft_read':'草稿查询','publish':'普通发表','poll':'发表查回','current':'当前菜单','programmed':'已配置菜单',
}

def _direct_probe(op,spec,defaults):
    if op not in WX_DIRECT_READS:return {}
    inputs=[]
    for name in spec.get('required',[]):
        if name in ('action','connection_id') or name in defaults:continue
        shape=spec['properties'][name]
        label=WX_INPUT_LABELS.get(name,name.replace('_',' '))
        kind=shape.get('type')
        values=shape.get('enum')
        if values and all(type(v) is str for v in values):
            inputs.append((name,label,'enum',{v:WX_ENUM_LABELS.get(v,v) for v in values}))
        elif kind=='array' and shape.get('items',{}).get('type') in ('string','integer'):
            inputs.append((name,label,'integers' if shape['items']['type']=='integer' else 'array'))
        elif kind in ('string','integer'):
            inputs.append((name,label,kind))
        else:
            # The normal target editor supplies structured original objects;
            # detection only fills simple account-bound lookup fields.
            return {}
    return {'probe':op,'fields':inputs,'defaults':defaults,'batch':not inputs and op!='check_account_callback',
            **({'confirmation':'将让微信对本号登记的回调地址执行 DNS 和 Ping。'} if op=='check_account_callback' else {})}

X_TARGET_NAMES = {
    'post':'原帖子 ID','user':'用户 ID','list':'本号列表 ID','folder':'本号收藏夹 ID','media_key':'原媒体键',
    'media_keys':'原媒体键（逗号分隔）','user_ids':'用户 ID（逗号分隔）','usernames':'用户名（逗号分隔）',
    'post_ids':'帖子 ID（逗号分隔）','conversation':'原私信会话 ID','dm_event':'原私信事件 ID',
    'program':'原 Amplify 计划 ID','news':'新闻 ID','woeid':'地区 WOEID','community':'社区 ID',
    'space':'Space ID','space_ids':'Space ID（逗号分隔）','creator_ids':'创建者 ID（逗号分隔）',
    'compliance_job':'原合规任务 ID','broadcast':'原直播 ID','broadcast_source':'原推流源 ID',
    'webhook_id':'本应用 Webhook ID','scheduled_call':'X 预约通话 ID',
    'xchat':'原 X Chat 会话 ID','xchat_group':'原 X Chat 群 ID','xchat_peer':'原私信对象 ID',
}
X_WX_DAY_FORMAT = ('start_time','开始时间（ISO 8601）'),('end_time','结束时间（ISO 8601）')


def _x_read_inputs(op,target):
    fields=[]
    if target:
        label=X_TARGET_NAMES.get(target, '搜索式')
        if target in x_operations.QUERY_LIMITS:fields.append(('query',label))
        elif target in x_operations.BATCH:
            property_name={'post_ids':'ids','user_ids':'ids','creator_ids':'ids'}.get(target,target)
            fields.append((property_name,label,'array'))
        elif target=='media_key':fields.append(('media_key',label))
        else:fields.append(('resource_id',label))
    if op in x_operations.PARTITIONED_STREAMS:
        limit=x_operations.X_STREAM_PARTITIONS[x_operations.READS[op].path]
        fields.append(('stream_partition',f'X 公开流分区（1–{limit}）','integer'))
    if op in ('post_analytics','media_analytics'):fields.extend(X_WX_DAY_FORMAT)
    if op in x_operations.NOTE_OPERATIONS:fields.append(('note_test_mode','社群笔记范围','boolean'))
    if op=='app_compliance_jobs':fields.append(('compliance_type','合规对象','enum',{'tweets':'帖子','users':'用户'}))
    return fields
WX_OPTIONS = {
    'upload':('kind',{'cover':'永久封面','inline':'正文图','video':'永久视频'}),
    'upload_image':('purpose',{'permanent_image':'永久图片','body_image':'正文图'}),
    'upload_temporary_media':('media_type',{'image':'图片','thumb':'缩略图','voice':'语音','video':'视频'}),
    'analyze_image':('kind',{'crop':'裁剪','codes':'二维码','text':'文字','menu':'菜单','id_card':'身份证',
        'bank_card':'银行卡','business_license':'营业执照','driver_license':'驾驶证','vehicle_license':'行驶证'}),
    'template_library_snapshot':('family',{'ordinary':'普通模板','subscription':'订阅模板'}),
    'message_statistics':('metric',{
        'passive_reply_daily':'被动回复按日','passive_reply_hourly':'被动回复按小时','messages_daily':'消息按日',
        'messages_hourly':'消息按小时','messages_weekly':'消息按周','messages_monthly':'消息按月',
        'distribution_daily':'消息分布按日','distribution_weekly':'消息分布按周','distribution_monthly':'消息分布按月'}),
    'invoice_settings_read':('lookup',{'get_auth_field':'授权字段','get_pay_mch':'支付商户','get_contact':'联系方式'}),
}
WX_FIELDS = {'create':'draft_create','update':'draft_save','publish_ordinary':'ordinary_publish',
             'publish_broadcast':'broadcast'}
WX_SHARED_OPERATOR = {
    'operator_comment_policy':'comment_read','operator_comment_status':'comment_read',
    'operator_customer_policy':'inbox_text_read','operator_customer_status':'inbox_text_read',
    'operator_menu_status':'menu_preview',
}
DAILY_FLAGS = {
    (DAILY_CLICK,'manual_dispatch'):('daily_manual_broadcast','write'),
    (DAILY_CLICK,'targeted_preview'):('daily_targeted_preview','write'),
    (DAILY_CLICK,'preview_challenge'):('daily_targeted_preview','write'),
    (DAILY_CLICK,'retract'):('daily_group_retraction','write'),
    (DAILY_CLICK,'verify'):('daily_group_retraction','read'),
    (DAILY_CLICK,'save_audience'):('broadcast_audience_settings','write'),
    (delivery.TOOL,'read'):('daily_broadcast_policy','read'),
    (delivery.TOOL,'mode'):('daily_broadcast_policy','write'),
    (delivery.TOOL,'enabled'):('daily_broadcast_policy','write'),
}
def _wx_inventory():
    def branch(prefix,variants,channel):
        for op,spec in sorted(variants.items()):
            label=WX_LABELS[op]
            group=channel+' · '+_wx_group(op)
            proof={}
            if prefix=='managed':
                field=WX_FIELDS.get(op)
                if field:proof.update(area='action_permissions',cap=field)
                elif op in OPERATOR_CAPABILITIES or op in WX_SHARED_OPERATOR:
                    proof.update(area='operator_actions',cap=WX_SHARED_OPERATOR.get(op,OPERATOR_CAPABILITIES.get(op)))
                else:proof.update(area='operations',cap=op)
            elif prefix=='drafts':
                proof.update(area='action_permissions',cap='published_read' if op.endswith('published') else 'draft_read')
            if prefix=='direct':
                proof.update(_direct_probe(op,spec,{}))
            if prefix=='managed' and op in WX_MANAGED_READS | WX_READ_INPUTS.keys() | {'capabilities','operator_capabilities'}:
                proof.update(probe=op,batch=op in SAFE_WX_READS | {'capabilities','operator_capabilities'},
                             fields=WX_READ_INPUTS.get(op,()))
                basis={'broadcast_push_status':'local_switch','broadcast_audience_status':'audience',
                       'operator_comment_policy':'site_policy','operator_customer_policy':'site_policy',
                       'media_status':'site_ledger','publication_status':'site_ledger'}.get(op)
                if basis:proof['basis']=basis
            if prefix=='managed' and op=='check_account_callback':
                proof.update(probe=op,confirmation='将让微信对本号登记的回调地址执行 DNS 和 Ping。',
                             fields=(),defaults={'confirm':True},batch=False)
            if prefix=='drafts':
                proof.update(probe=op,fields=WX_DRAFT_INPUTS.get(op,()))
            if op in WX_OPTIONS:
                field,labels=WX_OPTIONS[op]
                values=spec['properties'][field]['enum']
                for value in values:
                    leaf=proof.copy()
                    if prefix=='direct':leaf=_direct_probe(op,spec,{field:value})
                    elif prefix=='managed' and 'probe' in leaf:leaf['defaults']={field:value}
                    if op=='upload' and prefix=='managed':leaf=dict(area='action_permissions',cap=managed.AVAILABLE[value])
                    # Template and statistics variants have distinct grant sets.
                    if op=='template_library_snapshot' and prefix=='managed':
                        permissions=managed.operator.templates.ORDINARY if value=='ordinary' else managed.operator.templates.SUBSCRIPTION
                        leaf.update(area='operator_actions',cap='template_library_'+value,permissions=permissions)
                    if op=='message_statistics' and prefix=='managed':
                        leaf['permissions']=[3 if value.startswith('passive_reply_') else 1]
                    yield _row(f'{prefix}:{op}:{value}',label+' · '+labels[value],group,source=prefix,action=op,**leaf)
            else:
                yield _row(prefix+':'+op,label,group,source=prefix,action=op,**proof)
    indexed=lambda spec:{schema['properties']['action']['const']:schema for schema in spec['oneOf']}
    yield from branch('managed',indexed(managed.SPEC),'扫码受管')
    yield from branch('drafts',indexed(drafts.SPEC),'扫码受管')
    yield from branch('direct',direct.specs(),'直连')
    registered=own.SPECS|draft_service.SPECS
    for name,label in WX_DIRECT_TOOLS.items():
        if name in registered or name=='own.wechat.production.target':
            yield _row(name,label,'本机与直连 · 原工作流',source='local')
    for descriptor in [review.descriptor(),delivery.descriptor(),*daily.DESCRIPTORS]:
        name=descriptor['name']
        variants=list(_variants(descriptor['inputSchema']))
        if not variants:
            yield _row(name,descriptor['title'],'扫码受管 · 原工作流',source='daily')
            continue
        for op in sorted(set(variants)):
            label=WX_LABELS[op]
            if name==delivery.TOOL and op=='read':label='读取本号群发模式'
            if name==review.TOOL and op=='list':label='读取待群发组稿列表'
            proof={}
            if (name,op) in DAILY_FLAGS:
                flag,access=DAILY_FLAGS[(name,op)]
                proof=dict(area='operator_actions',cap=flag,access=access)
            yield _row(name+':'+op,label,'扫码受管 · 原工作流',source='daily',action=op,**proof)


def _x_inventory():
    group={
        'xchat':'私信与群聊','chat_key':'私信与群聊','call':'通话','dm':'私信与群聊','broadcast':'直播与素材','media':'直播与素材',
        'app':'开发者与事件','developer':'开发者与事件','account':'开发者与事件',
        'notes':'社群笔记','note':'社群笔记','list':'收藏和列表','bookmark':'收藏和列表',
        'follow':'账号与互动','mute':'账号与互动','block':'账号与互动','like':'账号与互动',
    }
    def family(op,kind,fallback):
        return next((title for key,title in group.items() if key in op or key in kind),fallback)
    for name in sorted(x_operations.READS):
        r=x_operations.READS[name]
        inputs=_x_read_inputs(name,r.target)
        yield _row('read:'+name,r.label,family(name,r.kind,'帖子与搜索'),scopes=r.scopes,
                   application=name in x_operations.APP_ONLY, probe='operations', action=name,
                   batch=not inputs and name not in x_operations.STREAM_SAMPLES, fields=inputs,
                   defaults=({'max_results':r.minimum} if r.minimum else {}))
    for name in sorted(x_collections.MUTATIONS):
        r=x_collections.MUTATIONS[name]
        scopes=tuple(dict.fromkeys((*r.scopes,*(('list.read',) if r.owned else ()),
                 *(('dm.read',) if r.family in (x_collections.XCHAT_SESSION,x_collections.XCHAT_GROUP_ADMIN)
                   or r.family==x_collections.XCHAT_PREFERENCES else ()),
                 *(('calls.read',) if r.family==x_collections.CALL_SCHEDULE and name!='create_x_call_schedule' else ()),
                 *(('media.library.read','tweet.read','users.read') if r.family==x_collections.AMPLIFY_POST else ()),
                 *(('tweet.read',) if r.family==x_collections.NOTES_WRITE and name!='evaluate_community_note' else ()))))
        yield _row('change:'+name,r.label,family(name,r.family,'帖子与互动操作'),scopes=scopes,
                   receipt='change:'+name,application=r.family in x_collections.APP_MANAGEMENT)
    for name,(label,scopes,receipt) in X_FIXED.items():
        if name in x_protocol.SPECS:
            yield _row(name,label,'账号与发布',scopes=scopes,receipt=receipt,
                       probe='profile' if name=='x.profile.read' else 'posts_list' if name=='x.posts.list' else None,
                       batch=name in ('x.profile.read','x.posts.list'))
    for variant in x_protocol.UI_SPEC['oneOf']:
        op=variant['properties']['operation']['const']
        if op not in ('OPERATIONS_READ','COLLECTIONS'):
            yield _row('ui:'+op,X_UI.get(op,op),'账号、授权与本机工具',scopes=())
    for action,label in (('status','查原账号操作回执'),('verify','独立核对原账号操作')):
        yield _row('collection:'+action,label,'账号与原任务',scopes=())


def inventory():
    return {WX:list(_wx_inventory()),X:list(_x_inventory())}
