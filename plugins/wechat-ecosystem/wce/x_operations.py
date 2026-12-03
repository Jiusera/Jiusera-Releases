"""Bound-account X v2 reads selected from a fixed set of official operations."""
from datetime import datetime, timedelta
from typing import NamedTuple
import re
from unicodedata import category

from .x_spending import block_nonpublication
from .contracts import WCEError
from .x_api import X_STREAM_PARTITIONS
from .own_connection_policy import locked

OPTIONAL_READ_SCOPES = ('bookmark.read', 'like.read', 'list.read', 'bookmark.write', 'list.write', 'dm.read',
                        'like.write', 'space.read', 'tweet.moderate.write', 'mute.read', 'mute.write', 'block.read', 'block.write', 'dm.write', 'broadcast.read', 'broadcast.write', 'timeline.read', 'media.library.read', 'developer.read', 'developer.write', 'calls.read', 'calls.write', 'media.library.write')
BASE_READ = ('tweet.read', 'users.read')
DRAFT = (*BASE_READ, 'tweet.write')
ANALYTICS_METRICS = ('app_install_attempts','app_opens','bookmarks','detail_expands','email_tweet','engagements',
                     'follows','hashtag_clicks','impressions','likes','media_views','permalink_clicks','quote_tweets',
                     'replies','retweets','shares','unfollows','unlikes','url_clicks','user_profile_clicks')
BOOKMARK = ('bookmark.read', *BASE_READ)
LIKE = ('like.read', *BASE_READ)
LIST = ('list.read', *BASE_READ)
ID_PATTERN = r'[0-9]{1,19}'
CURSOR_PATTERN = r'[!-~]{1,1024}'
MEDIA_KEY = r'[0-9]+_[0-9]+'
PROGRAM_ID = r'[A-Za-z0-9_-]{1,64}'
MEDIA_LANG = r'[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*'
MEDIA_METRICS = ('cta_url_clicks','cta_watch_clicks','play_from_tap','playback25','playback50','playback75',
                 'playback_complete','playback_start','video_views','watch_time_ms')
MEDIA_LIBRARY_READ = ('media.library.read',)
USERNAME = r'[A-Za-z0-9_]{1,15}'
BROADCAST_READ = ('broadcast.read',)
REGIONS = ('us-east-1', 'us-west-2')
DM_READ = ('dm.read', *BASE_READ)
ACCOUNT_ACTIVITY_READ = ('dm.read', 'dm.write', *BASE_READ)
CALLS_READ = ('calls.read',)
PARTITIONED_POST_STREAMS = {
    'app_sample_posts10_stream': ('/2/tweets/sample10/stream','10% 抽样帖子流'),
    'app_sample_post_firehose': ('/2/tweets/firehose/stream','全量公开帖子流'),
    'app_sample_post_firehose_en': ('/2/tweets/firehose/stream/lang/en','英语公开帖子流'),
    'app_sample_post_firehose_ja': ('/2/tweets/firehose/stream/lang/ja','日语公开帖子流'),
    'app_sample_post_firehose_ko': ('/2/tweets/firehose/stream/lang/ko','韩语公开帖子流'),
    'app_sample_post_firehose_pt': ('/2/tweets/firehose/stream/lang/pt','葡萄牙语公开帖子流'),
}
PARTITIONED_LIKE_STREAMS = {
    'app_sample_likes10_stream': ('/2/likes/sample10/stream','10% 点赞采样流'),
    'app_sample_like_firehose': ('/2/likes/firehose/stream','全量点赞流'),
}
PARTITIONED_STREAMS = PARTITIONED_POST_STREAMS | PARTITIONED_LIKE_STREAMS
STREAM_SAMPLES = frozenset(('app_sample_posts_stream','app_sample_filtered_stream','app_sample_activity_stream',
                            'app_sample_post_label_stream',*PARTITIONED_STREAMS))
XCHAT_KEY_OPERATIONS = frozenset(('chat_user_key_versions', 'chat_users_key_versions'))
XCHAT_CALL_PERMISSION_FIELDS = ('accept_calls_from_addressbook','accept_calls_from_everyone',
                                'accept_calls_from_following','accept_calls_from_verified')
XCHAT_ADMIN_FLAGS = ('add_member','edit_group_info','send_message','start_call','edit_message_ttl','block_screen_capture')
XCHAT_AV_FLAGS = ('has_av_calls_enabled','has_enhanced_call_privacy_enabled')
CHAT_ID = r'(?:g[0-9]{1,19}|[0-9]{1,19}(?:-[0-9]{1,19})?)'
CHAT_GROUP = r'g[0-9]{1,19}'
CHAT_PEER = r'[0-9]{1,19}(?:-[0-9]{1,19})?'
DM_CONVERSATION = r'(?:[0-9]{1,19}-[0-9]{1,19}|[0-9]{15,19})'
SPACE_READ = ('space.read', *BASE_READ)
SPACE_ID = r'[A-Za-z0-9]{1,24}'


class Read(NamedTuple):
    path: str
    target: str
    kind: str
    label: str
    scopes: tuple = BASE_READ
    minimum: int = 1
    maximum: int = 100


READS = {
    'home_timeline': Read('/2/users/{owner}/timelines/reverse_chronological', '', 'post', '本号首页时间线'),
    'user_posts': Read('/2/users/{id}/tweets', 'user', 'post', '指定用户的帖子', minimum=5),
    'user_mentions': Read('/2/users/{id}/mentions', 'user', 'post', '提及该用户的帖子', minimum=5),
    'post_quotes': Read('/2/tweets/{id}/quote_tweets', 'post', 'post', '引用该帖的帖子', minimum=10),
    'post_reposts': Read('/2/tweets/{id}/retweets', 'post', 'post', '转发该帖的帖子'),
    'post_reposting_users': Read('/2/tweets/{id}/retweeted_by', 'post', 'user', '转发该帖的用户'),
    'post_liking_users': Read('/2/tweets/{id}/liking_users', 'post', 'user', '喜欢该帖的用户', LIKE),
    'my_liked_posts': Read('/2/users/{owner}/liked_tweets', '', 'post', '我喜欢的帖子', LIKE, 5),
    'my_bookmarks': Read('/2/users/{owner}/bookmarks', '', 'post', '本号收藏', BOOKMARK),
    'my_bookmark_folders': Read('/2/users/{owner}/bookmarks/folders', '', 'folder', '本号收藏文件夹',
                                ('bookmark.read', 'users.read')),
    'my_bookmark_folder': Read('/2/users/{owner}/bookmarks/folders/{id}', 'folder', 'post_id', '指定收藏文件夹',
                               BOOKMARK),
    'owned_lists': Read('/2/users/{id}/owned_lists', 'user', 'list', '该用户创建的列表', LIST),
    'followed_lists': Read('/2/users/{id}/followed_lists', 'user', 'list', '该用户关注的列表', LIST),
    'list_memberships': Read('/2/users/{id}/list_memberships', 'user', 'list', '该用户加入的列表', LIST),
    'my_pinned_lists': Read('/2/users/{owner}/pinned_lists', '', 'list', '本号置顶列表', LIST, 0),
    'list_details': Read('/2/lists/{id}', 'list', 'list', '列表详情', LIST, 0),
    'list_members': Read('/2/lists/{id}/members', 'list', 'user', '列表成员', LIST),
    'list_followers': Read('/2/lists/{id}/followers', 'list', 'user', '列表关注者', LIST),
    'list_posts': Read('/2/lists/{id}/tweets', 'list', 'post', '列表时间线', LIST),
    'posts_by_ids': Read('/2/tweets', 'post_ids', 'post', '按 ID 批量查帖', BASE_READ, 0),
    'user_by_id': Read('/2/users/{id}', 'user', 'user', '按 ID 查用户', BASE_READ, 0),
    'users_by_ids': Read('/2/users', 'user_ids', 'user', '按 ID 批量查用户', BASE_READ, 0),
    'users_by_usernames': Read('/2/users/by', 'usernames', 'user', '按用户名批量查用户', BASE_READ, 0),
    'user_search': Read('/2/users/search', 'query', 'user', '搜索用户', BASE_READ, 1, 1000),
    'media_by_key': Read('/2/media/{media_key}', 'media_key', 'media', '按媒体键查媒体', ('tweet.read',), 0),
    'media_by_keys': Read('/2/media', 'media_keys', 'media', '批量查媒体', ('tweet.read',), 0),
    'media_analytics': Read('/2/media/analytics','media_keys','media_analytics','X 视频数据',('tweet.read',),0),
    'media_library_categories': Read('/2/media/library/categories','','media_category','媒体库视频与广告分类',
                                     MEDIA_LIBRARY_READ,0,10000),
    'amplify_programs': Read('/2/media/amplify/programs','','amplify_program','本号 Amplify 计划',MEDIA_LIBRARY_READ,0,10000),
    'amplify_program': Read('/2/media/amplify/programs/{id}','program','amplify_program','原 Amplify 计划',
                            MEDIA_LIBRARY_READ,0),
    'amplify_program_posts': Read('/2/media/amplify/programs/{id}/posts','program','amplify_post','原 Amplify 计划帖子',
                                  MEDIA_LIBRARY_READ,0,10000),
    'dm_events': Read('/2/dm_events', '', 'dm', '本号私信事件', DM_READ),
    'dm_participant_events': Read('/2/dm_conversations/with/{id}/dm_events', 'user', 'dm', '与指定用户的私信事件', DM_READ),
    'dm_conversation_events': Read('/2/dm_conversations/{id}/dm_events', 'conversation', 'dm', '指定会话的私信事件', DM_READ),
    'dm_event': Read('/2/dm_events/{id}', 'dm_event', 'dm', '按 ID 查私信事件', DM_READ, 0),
    'news_search': Read('/2/news/search', 'news_query', 'news', '搜索 X 新闻'),
    'news_details': Read('/2/news/{id}', 'news', 'news', 'X 新闻详情', BASE_READ, 0),
    'trend_locations': Read('/2/trends/locations', '', 'location', 'X 趋势地区', (), 0, 10000),
    'trends_by_location': Read('/2/trends/by/woeid/{id}', 'woeid', 'trend', '指定地区的 X 趋势', (), 1, 50),
    'recent_post_counts': Read('/2/tweets/counts/recent', 'count_query', 'count', '近期帖子计数', (), 0, 10080),
    'all_post_counts': Read('/2/tweets/counts/all', 'count_query', 'count', '全历史帖子计数', (), 0, 10080),
    'developer_account': Read('/2/account', '', 'developer_account', '本号 X 开发者账户', ('developer.read',), 0),
    'notes_written': Read('/2/notes/search/notes_written', '', 'community_note', '本号已写的社群笔记', ('tweet.read',), 1, 100),
    'notes_eligible_posts': Read('/2/notes/search/posts_eligible_for_notes', '', 'post', '可写社群笔记的帖子', ('tweet.read',), 1, 100),
    'app_post_usage': Read('/2/usage/tweets', '', 'usage', '开发者项目帖子用量', (), 0),
    'app_stream_connections': Read('/2/connections', '', 'stream_connection', '应用流连接历史', (), 1, 100),
    'app_sample_posts_stream': Read('/2/tweets/sample/stream','','post_stream','短时读取 X 帖子采样流',(),0,5),
    'app_sample_filtered_stream': Read('/2/tweets/search/stream','','post_stream','短时读取 X 过滤帖子流',(),0,5),
    'app_sample_activity_stream': Read('/2/activity/stream','','activity_sample','短时读取 X 本号活动流',(),0,5),
    'app_sample_post_label_stream': Read('/2/tweets/label/stream','','post_label_sample','短时读取 X 帖子标签事件',(),0,5),
    **{operation:Read(path,'','post_stream','短时读取 X '+title,(),0,5)
       for operation,(path,title) in PARTITIONED_POST_STREAMS.items()},
    **{operation:Read(path,'','like_stream','短时读取 X '+title,(),0,5)
       for operation,(path,title) in PARTITIONED_LIKE_STREAMS.items()},
    'app_filter_rules': Read('/2/tweets/search/stream/rules', '', 'stream_rule', '应用过滤流规则', (), 1, 1000),
    'app_filter_rule_counts': Read('/2/tweets/search/stream/rules/counts', '', 'stream_rule_count', '过滤流规则计数', (), 0),
    'app_activity_subscriptions_count': Read('/2/account_activity/subscriptions/count', '', 'subscription_count',
                                            '账号活动订阅计数', (), 0),
    'my_followers_current': Read('/2/users/me/followers', '', 'user', '本号粉丝（按当前授权）',
                                 ('follows.read', *BASE_READ), 1, 1000),
    'my_reposts_by_others': Read('/2/users/reposts_of_me', '', 'post', '他人转发本号的帖子',
                                 ('timeline.read','tweet.read')),
    'my_personalized_trends': Read('/2/users/personalized_trends', '', 'personalized_trend',
                                   '本号个性化趋势', BASE_READ, 0, 500),
    'my_following_current': Read('/2/users/me/following', '', 'user', '本号关注列表', ('follows.read', *BASE_READ), 1, 1000),
    'user_affiliates': Read('/2/users/{id}/affiliates', 'user', 'user', '指定用户的关联账号', BASE_READ, 1, 1000),
    'my_muted_users': Read('/2/users/{owner}/muting', '', 'user', '本号静音列表', ('mute.read', *BASE_READ), 1, 1000),
    'my_blocked_users': Read('/2/users/{owner}/blocking', '', 'user', '本号屏蔽列表', ('block.read', *BASE_READ), 1, 1000),
    'app_activity_subscriptions': Read('/2/activity/subscriptions', '', 'activity_subscription',
                                       '项目事件订阅', (), 1, 1000),
    'account_activity_webhook_subscription': Read('/2/account_activity/webhooks/{id}/subscriptions/all',
        'webhook_id','webhook_subscription','本号账号活动订阅状态',ACCOUNT_ACTIVITY_READ,0),
    'app_account_activity_webhook_subscribers': Read('/2/account_activity/webhooks/{id}/subscriptions/all/list',
        'webhook_id','webhook_subscribers','应用 Webhook 订阅者',(),0,10000),
    'scheduled_calls': Read('/2/calls/scheduled','','scheduled_call','本号预约通话',CALLS_READ),
    'scheduled_call': Read('/2/calls/scheduled/{id}','scheduled_call','scheduled_call','指定预约通话',CALLS_READ,0),
    'chat_user_key_versions': Read('/2/users/{id}/public_keys','user','chat_key_version','用户 X Chat 公钥登记版本',DM_READ,0),
    'chat_users_key_versions': Read('/2/users/public_keys','user_ids','chat_key_version','批量查 X Chat 公钥登记版本',DM_READ,0,10000),
    'app_webhooks': Read('/2/webhooks', '', 'webhook', '项目 Webhook', (), 0, 10000),
    'app_stream_links': Read('/2/tweets/search/webhooks', '', 'stream_link', '过滤流 Webhook 关联', (), 0, 10000),
    'app_bots': Read('/2/bots', '', 'user', '项目 Bot 账号', (), 0, 10000),
    'app_compliance_jobs': Read('/2/compliance/jobs', '', 'compliance_job', '项目合规任务', (), 0, 10000),
    'app_compliance_job': Read('/2/compliance/jobs/{id}', 'compliance_job', 'compliance_job', '原合规任务详情', (), 0),
    'broadcasts': Read('/2/broadcasts', '', 'broadcast', '本号直播', BROADCAST_READ),
    'broadcast_by_id': Read('/2/broadcasts/{id}', 'broadcast', 'broadcast', '原直播详情', BROADCAST_READ, 0),
    'broadcast_categories': Read('/2/broadcasts/categories', '', 'broadcast_category', '直播分类', BROADCAST_READ, 0, 500),
    'scheduled_broadcasts': Read('/2/broadcasts/scheduled', '', 'broadcast_schedule', '本号预约直播', BROADCAST_READ),
    'scheduled_broadcast_by_id': Read('/2/broadcasts/scheduled/{id}', 'broadcast', 'broadcast_schedule',
                                      '原预约直播详情', BROADCAST_READ, 0),
    'broadcast_moderators': Read('/2/broadcasts/chat/moderators', '', 'user', '本号直播管理员',
                                 (*BROADCAST_READ, *BASE_READ), 0, 10000),
    'broadcast_muted_users': Read('/2/broadcasts/chat/mutes', '', 'broadcast_mute', '本号直播静音列表', BROADCAST_READ),
    'broadcast_chat_history': Read('/2/broadcasts/{id}/chat', 'broadcast', 'broadcast_chat',
                                  '已结束直播的聊天历史', BROADCAST_READ, 1, 200),
    'broadcast_sources': Read('/2/sources', '', 'broadcast_source', '本号推流源', BROADCAST_READ, 0, 10000),
    'broadcast_source_by_id': Read('/2/sources/{id}', 'broadcast_source', 'broadcast_source',
                                   '原推流源详情', BROADCAST_READ, 0),
    'broadcast_region': Read('/2/region', '', 'broadcast_region', '推荐推流区域', BROADCAST_READ, 0),
    'chat_conversations': Read('/2/chat/conversations', '', 'xchat_conversation', 'X Chat 会话', ('dm.read','users.read'), 1, 1000),
    'chat_conversation': Read('/2/chat/conversations/{id}', 'xchat', 'xchat_conversation', 'X Chat 原会话', DM_READ, 0),
    'chat_conversation_events': Read('/2/chat/conversations/{id}/events', 'xchat', 'xchat_event', 'X Chat 原会话事件状态', DM_READ),
    'chat_group_admin_requests': Read('/2/chat/conversations/{id}/admin_requests', 'xchat_group', 'user',
                                     'X Chat 群管理员申请', DM_READ, 0, 1000),
    'chat_message_requests': Read('/2/chat/message_requests', '', 'xchat_request', 'X Chat 消息请求', DM_READ, 1, 50),
    'chat_message_request': Read('/2/chat/message_requests/{id}', 'xchat_peer', 'xchat_request', 'X Chat 原消息请求', DM_READ, 0),
    'chat_privacy_settings': Read('/2/chat/settings', '', 'xchat_settings', 'X Chat 私信权限设置', DM_READ, 0),
    'my_post_drafts': Read('/2/posts/drafts', '', 'draft', '本号 X 帖子草稿', DRAFT),
    'post_by_id': Read('/2/tweets/{id}', 'post', 'post', '按 ID 查帖子', BASE_READ, 0),
    'post_analytics': Read('/2/tweets/analytics', 'post_ids', 'analytics', '帖子统计数据', BASE_READ, 0),
    'all_posts_search': Read('/2/tweets/search/all', 'archive_query', 'post', '全历史帖子搜索', BASE_READ, 10, 500),
    'community_search': Read('/2/communities/search', 'community_query', 'community', '搜索 X 社区', BASE_READ, 10),
    'community_by_id': Read('/2/communities/{id}', 'community', 'community', 'X 社区详情', LIST, 0),
    'space_search': Read('/2/spaces/search', 'space_query', 'space', '搜索 Spaces', SPACE_READ),
    'space_by_id': Read('/2/spaces/{id}', 'space', 'space', 'Space 详情', SPACE_READ, 0),
    'spaces_by_ids': Read('/2/spaces', 'space_ids', 'space', '按 ID 批量查 Spaces', SPACE_READ, 0),
    'spaces_by_creators': Read('/2/spaces/by/creator_ids', 'creator_ids', 'space', '查创建者的 Spaces', SPACE_READ, 0),
    'space_posts': Read('/2/spaces/{id}/tweets', 'space', 'post', 'Space 内分享的帖子', SPACE_READ),
    'space_buyers': Read('/2/spaces/{id}/buyers', 'space', 'user', '本号 Space 的购票用户', SPACE_READ),
}
APP_ONLY = STREAM_SAMPLES | frozenset(('all_post_counts', 'app_post_usage', 'app_stream_connections', 'app_filter_rules',
                      'app_filter_rule_counts', 'app_activity_subscriptions_count', 'app_activity_subscriptions',
                      'app_account_activity_webhook_subscribers', 'app_webhooks', 'app_stream_links', 'app_bots', 'app_compliance_jobs', 'app_compliance_job'))
STREAM_CONNECTION_STATES = ('active', 'inactive', 'all')
STREAM_ENDPOINTS = ('filtered_stream', 'sample_stream', 'sample10_stream', 'firehose_stream',
                    'tweets_compliance_stream', 'users_compliance_stream', 'tweet_label_stream',
                    'firehose_stream_lang_en', 'firehose_stream_lang_ja', 'firehose_stream_lang_ko',
                    'firehose_stream_lang_pt', 'likes_firehose_stream', 'likes_sample10_stream',
                    'likes_compliance_stream')
COMPLIANCE_TYPES = ('tweets', 'users')
COMPLIANCE_STATUSES = ('created', 'in_progress', 'failed', 'complete')
CURSOR_ONLY = frozenset(('chat_group_admin_requests',))
LONG_CURSOR = frozenset(('space_buyers', 'my_followers_current', 'my_following_current', 'my_blocked_users', 'app_activity_subscriptions'))
NOTE_OPERATIONS = frozenset(('notes_written','notes_eligible_posts'))
COUNT_OPERATIONS = frozenset(('recent_post_counts', 'all_post_counts'))
ID_PLACEHOLDER = {'conversation': DM_CONVERSATION, 'space': SPACE_ID, 'broadcast':SPACE_ID,
                  'broadcast_source':r'[0-9]{19}', 'program':PROGRAM_ID, 'xchat':CHAT_ID, 'xchat_group':CHAT_GROUP, 'xchat_peer':CHAT_PEER}
PATHS = tuple(re.compile(re.escape(route.path).replace(r'\{owner\}', ID_PATTERN)
                         .replace(r'\{id\}', ID_PLACEHOLDER.get(route.target, ID_PATTERN))
                         .replace(r'\{media_key\}', MEDIA_KEY))
              for route in READS.values())
FIELDS = {
    'scheduled_call': {'scheduled_call.fields': 'id,calendar,title,start_time,end_time,status,occurrence_start_time,recurrence,time_zone'},
    'chat_key_version': {'public_key.fields': 'public_key_version'},
    'community_note': {'note.fields':'id,info,status,test_result'},
    'user': {'user.fields': 'id,name,username,verified,verified_type'},
    'post': {'post.fields': 'id,text,created_at,public_metrics,note_post', 'expansions': 'author_id'},
    'list': {'list.fields': 'id,name,description,private,member_count,follower_count'},
    'media_analytics': {'media_analytics.fields': ','.join(('media_key','timestamp','timestamped_metrics',*MEDIA_METRICS))},
    'media': {'media.fields': 'media_key,type,width,height,duration_ms,alt_text'},
    'dm': {'dm_event.fields': 'id,event_type,created_at,dm_conversation_id,text',
           'expansions': 'sender_id,participant_ids'},
    'news': {'news.fields': 'id,name,summary,category,updated_at,disclaimer'},
    'location': {'trend_location.fields': 'woeid,name,country,country_code,parent_id,place_type'},
    'trend': {'trend.fields': 'trend_name,tweet_count'},
    'personalized_trend': {'personalized_trend.fields': 'category,post_count,trend_name,trending_since'},
    'stream_connection': {'connection.fields': 'id,endpoint_name,connected_at,disconnected_at,disconnect_reason'},
    'broadcast': {'broadcast.fields':'id,broadcast_id,title,state,created_at_ms,start_ms,end_ms,scheduled_start_ms,scheduled_end_ms,source_id,total_watched,total_watching,available_for_replay,chat_option,live_category_id,twitter_user_id,tweet_id'},
    'broadcast_mute': {'broadcast_chat_mute.fields':'end_at_ms','expansions':'user_id'},
    'broadcast_chat': {'broadcast_chat_message.fields':'id,broadcast_id,text,author_name,author_username,created_at_ms,reply_to','expansions':'author_id'},
    'xchat_conversation': {'chat_conversation.fields':'id,type,created_at,updated_at,is_archived,is_muted,unread,last_read_event_id,newest_event_id,message_ttl_ms,screen_capture_blocking_enabled,screen_capture_detection_enabled,admin_settings',
                           'expansions':'participant_ids,member_ids,admin_ids'},
    'xchat_event': {'chat_message_event.fields':'id,conversation_id,created_at,sender_id,previous_id,is_trusted'},
    'xchat_settings': {'chat_settings.fields':'allow_dms_from,always_allow_dms_from_subscribers,dm_quality_filter,dm_receipt_settings,av_settings'},
    'webhook': {'webhook_config.fields': 'id,created_at,valid'},
    'compliance_job': {'compliance_job.fields': 'id,created_at,name,resumable,status,type,upload_expires_at,download_expires_at'},
    'usage': {'usage.fields': 'project_id,project_cap,project_usage,cap_reset_day,daily_project_usage'},
    'analytics': {'analytics.fields': ','.join(('id','timestamp','timestamped_metrics',*ANALYTICS_METRICS))},
    'community': {'community.fields':'id,name,description,created_at,access,join_policy,member_count'},
    'space': {'space.fields':'id,title,state,lang,created_at,scheduled_start,started_at,ended_at,participant_count,is_ticketed',
              'expansions':'creator_id'},
}
SINGLE = frozenset(('amplify_program','list_details','user_by_id','media_by_key','dm_event','news_details','post_by_id',
                    'community_by_id','space_by_id','app_compliance_job',
                    'broadcast_by_id','scheduled_broadcast_by_id','broadcast_source_by_id',
                    'chat_conversation','chat_message_request','chat_privacy_settings','developer_account','scheduled_call'))
NO_CURSOR = frozenset(('news_search','trends_by_location','space_search','scheduled_calls'))
BATCH = {'post_ids':('ids',ID_PATTERN),'user_ids':('ids',ID_PATTERN),
         'usernames':('usernames',USERNAME),'media_keys':('media_keys',MEDIA_KEY),
         'space_ids':('ids',SPACE_ID),'creator_ids':('user_ids',ID_PATTERN)}
QUERY_LIMITS={'query':50,'news_query':2048,'count_query':4096,'archive_query':4096,
              'community_query':4096,'space_query':2048}
ID_INPUTS={'post_ids','user_ids','creator_ids'}


def supports(path):
    return any(pattern.fullmatch(path) for pattern in PATHS)


def _instant(value):
    if not isinstance(value, str) or not re.fullmatch(
            r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])', value):
        return None
    try:
        return datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        return None


def _nonnegative(value):
    return type(value) is int and value >= 0


def _app_record(row, kind):
    id_field = {'activity_subscription':'subscription_id', 'stream_link':'webhook_id'}.get(kind,'id')
    key = row.get(id_field)
    if not isinstance(key,str) or not re.fullmatch(ID_PATTERN,key):
        return None
    item = {'id':key}
    fields = {
        'activity_subscription':('event_type','created_at','expires_at','updated_at','tag','webhook_id'),
        'webhook':('created_at',),
        'stream_link':('application_id','business_user_id','created_at','instance_id'),
        'compliance_job':('created_at','download_expires_at','upload_expires_at','name','type','status'),
    }[kind]
    for field in fields:
        if field in row:
            value = row[field]
            if not isinstance(value,str) or len(value) > 2048:
                return None
            item[field] = value
    boolean = {'webhook':'valid', 'compliance_job':'resumable'}.get(kind)
    if boolean and boolean in row:
        if type(row[boolean]) is not bool:
            return None
        item[boolean] = row[boolean]
    if kind == 'stream_link':
        if 'fields' in row:
            if not isinstance(row['fields'],list) or not all(isinstance(v,str) for v in row['fields']):
                return None
            item['fields'] = row['fields']
        item['webhook_id'] = key
        if item.get('instance_id'):
            item['id'] += ':' + item['instance_id']
    if kind == 'activity_subscription' and 'filter' in row:
        overlay = row['filter']
        if not isinstance(overlay,dict):
            return None
        audience = overlay.get('user_id')
        if not isinstance(audience,str) or not re.fullmatch(ID_PATTERN,audience):
            return None
        item['filter'] = {'user_id':audience}
        for field in ('direction','keyword'):
            if field in overlay:
                if not isinstance(overlay[field],str) or len(overlay[field]) > 4096:
                    return None
                item['filter'][field] = overlay[field]
        if 'qualifiers' in overlay:
            qualifiers = overlay['qualifiers']
            if (not isinstance(qualifiers,dict) or len(qualifiers) > 32
                    or any(not isinstance(v,str) or len(v) > 2048 for v in qualifiers.values())):
                return None
            item['filter']['qualifiers'] = qualifiers
    return item


BROADCAST_KINDS = frozenset(('broadcast','broadcast_schedule','broadcast_category','broadcast_source',
                             'broadcast_mute','broadcast_chat'))


def _broadcast_record(row, kind):
    if kind in ('broadcast','broadcast_schedule'):
        ident = row.get('broadcast_id',row.get('id'))
        pattern = SPACE_ID
    elif kind == 'broadcast_mute':
        ident = row.get('user_id')
        pattern = ID_PATTERN
    else:
        ident = row.get('id')
        pattern = r'[0-9]{19}' if kind == 'broadcast_source' else r'[A-Za-z0-9_-]{1,128}'
    if not isinstance(ident,str) or not re.fullmatch(pattern,ident):
        return None
    item = {'id':ident}
    strings = {
        'broadcast': ('title','state','source_id','total_watched','total_watching','live_category_id',
                      'twitter_user_id','tweet_id','created_at_ms','start_ms','end_ms','scheduled_start_ms','scheduled_end_ms'),
        'broadcast_schedule': ('title','description','state','source_id','scheduled_broadcast_id','chat_option',
                               'scheduled_start_ms','scheduled_end_ms','locale','thumbnail_media_id'),
        'broadcast_category': ('name',),
        'broadcast_source': ('name','region','created_at_ms'),
        'broadcast_chat': ('text','broadcast_id','author_id','author_name','author_username','created_at_ms','reply_to'),
        'broadcast_mute': ('end_at_ms',),
    }[kind]
    for field in strings:
        if field in row:
            value=row[field]
            if (not isinstance(value,str) or len(value)>16384
                    or ((field.endswith('_ms') or field in ('total_watching','total_watched'))
                        and not re.fullmatch(r'[0-9]{1,19}',value))):
                return None
            item[field]=value
    if kind=='broadcast' and 'chat_option' in row:
        if type(row['chat_option']) is not int or not 0<=row['chat_option']<=6:
            return None
        item['chat_option']=row['chat_option']
    if kind=='broadcast_category' and not item.get('name'):
        return None
    for flag in ('available_for_replay','manual_publish','is_stream_active','is_locked'):
        if flag not in row:
            continue
        if type(row[flag]) is not bool:
            return None
        item[flag]=row[flag]
    if kind == 'broadcast_source':
        from urllib.parse import urlsplit
        for field, scheme in (('rtmps_url','rtmps'),('rtmp_url','rtmp')):
            value = row.get(field)
            if not isinstance(value,str):
                continue
            try:
                href=urlsplit(value)
                if href.scheme==scheme and href.hostname and not (href.username or href.password or href.query or href.fragment):
                    item[field]=value
            except ValueError:
                continue
    return item


def _chat_record(row, kind):
    if kind == 'xchat_settings':
        fields = ('allow_dms_from','dm_quality_filter','dm_receipt_settings')
        flags = ('always_allow_dms_from_subscribers',)
        key = 'settings'
    elif kind == 'xchat_request':
        fields = ('sender_id','participant_id','message_request_state')
        flags = ('has_more_events','sender_recently_modified_profile')
        key = row.get('conversation_id')
    elif kind == 'xchat_event':
        fields = ('conversation_id','created_at','sender_id','previous_id')
        flags = ('is_trusted',)
        key = row.get('id')
    else:
        fields = ('type','created_at','updated_at','last_read_event_id','newest_event_id')
        flags = ('is_archived','is_muted','unread','screen_capture_blocking_enabled','screen_capture_detection_enabled')
        key = row.get('id')
    if not isinstance(key,str) or (kind!='xchat_settings' and not re.fullmatch(CHAT_ID,key)):
        return None
    item = {'id':key}
    for field in fields:
        if field in row:
            value = row[field]
            if not isinstance(value,str) or len(value)>128:
                return None
            item[field] = value
    for field in flags:
        if field in row:
            if type(row[field]) is not bool:
                return None
            item[field] = row[field]
    if kind == 'xchat_conversation':
        if 'invite' in row:
            invite=row['invite']
            if not isinstance(invite,dict) or not isinstance(invite.get('invite_url'),str) or not invite['invite_url']:
                return None
            item['invite_active']=True
        for field in ('participant_ids','member_ids','admin_ids','pending_member_ids'):
            if field not in row:
                continue
            ids = row[field]
            if (not isinstance(ids,list) or any(not isinstance(v,str) or not re.fullmatch(ID_PATTERN,v) for v in ids)
                    or len(set(ids))!=len(ids)):
                return None
            item[field] = ids
        if 'admin_settings' in row:
            settings=row['admin_settings']
            if not isinstance(settings,dict):
                return None
            settings={k:settings[k] for k in XCHAT_ADMIN_FLAGS if k in settings}
            if any(v is not None and type(v) is not bool for v in settings.values()):
                return None
            item['admin_settings']=settings
        if 'message_ttl_ms' in row:
            if not _nonnegative(row['message_ttl_ms']):
                return None
            item['message_ttl_ms'] = row['message_ttl_ms']
    if kind=='xchat_settings' and 'av_settings' in row:
        av=row['av_settings']
        if not isinstance(av,dict):
            return None
        projected={k:av[k] for k in XCHAT_AV_FLAGS if k in av}
        if any(v is not None and type(v) is not bool for v in projected.values()):
            return None
        if 'av_call_permissions' in av:
            permissions=av['av_call_permissions']
            if permissions is not None:
                if not isinstance(permissions,dict):
                    return None
                permissions={k:permissions[k] for k in XCHAT_CALL_PERMISSION_FIELDS if k in permissions}
                if any(v is not None and type(v) is not bool for v in permissions.values()):
                    return None
            projected['av_call_permissions']=permissions
        item['av_settings']=projected
    if kind=='xchat_settings' and len(item)==1:
        return None
    return item


def _chat_matches(observed, selected, owner):
    if observed == selected:
        return True
    if not isinstance(observed,str) or not isinstance(selected,str) or '-' not in observed:
        return False
    pair = set(observed.split('-'))
    other = set(selected.split('-')) if '-' in selected else {selected,owner}
    return owner in other and pair==other


def _media_operating_record(row, kind):
    if kind=='media_category':
        category_id,name,kind_name=row.get('id'),row.get('description'),row.get('category_type')
        if not _nonnegative(category_id) or not isinstance(name,str) or not name:
            return None
        return {'id':f'{kind_name}:{category_id}','category_id':category_id,'name':name,'category_type':kind_name}
    if kind=='amplify_program':
        identity,name,state=row.get('id'),row.get('name'),row.get('state')
        if (not isinstance(identity,str) or not re.fullmatch(PROGRAM_ID,identity) or not isinstance(name,str)
                or state not in ('active','inactive','deleted')):
            return None
        projected={'id':identity,'name':name,'state':state}
        for field in ('advertiser_ids','publisher_ids'):
            values=row.get(field)
            if not isinstance(values,list) or any(not isinstance(v,str) or not v for v in values):
                return None
            projected[field]=values
        return projected
    if kind=='amplify_post':
        ident,added_at=row.get('post_id'),row.get('added_at')
        expiry=row.get('promotion_ends_at')
        if (not isinstance(ident,str) or not re.fullmatch(ID_PATTERN,ident) or not _instant(added_at)
                or expiry is not None and not _instant(expiry)):
            return None
        return {'id':ident,'added_at':added_at,**({'promotion_ends_at':expiry} if expiry is not None else {})}
    key=row.get('media_key')
    if not isinstance(key,str) or not re.fullmatch(MEDIA_KEY,key):
        return None
    metrics={k:row[k] for k in MEDIA_METRICS if k in row}
    if any(not _nonnegative(value) for value in metrics.values()):
        return None
    output={'id':key,'metrics':metrics}
    if 'timestamp' in row:
        if not _instant(row['timestamp']):
            return None
        output['timestamp']=row['timestamp']
    if 'timestamped_metrics' not in row:
        return output
    buckets=row['timestamped_metrics']
    if not isinstance(buckets,list) or len(buckets)>2400:
        return None
    output['timestamped_metrics']=[]
    for bucket in buckets:
        if (not isinstance(bucket,dict) or
                'timestamp' in bucket and bucket['timestamp'] is not None and not _instant(bucket['timestamp'])):
            return None
        record={k:bucket[k] for k in ('timestamp','metrics') if k in bucket}
        values=record.get('metrics')
        if values is not None:
            if not isinstance(values,dict):
                return None
            values={k:values[k] for k in MEDIA_METRICS if k in values}
            if any(v is not None and not (_nonnegative(v) or isinstance(v,str) and len(v)<=128) for v in values.values()):
                return None
            record['metrics']=values
        output['timestamped_metrics'].append(record)
    return output


def _community_note(row):
    note_id=row.get('id')
    if not isinstance(note_id,str) or not re.fullmatch(ID_PATTERN,note_id):
        return None
    item={'id':note_id}
    if 'status' in row:
        if not isinstance(row['status'],str) or len(row['status'])>128:
            return None
        item['status']=row['status']
    if 'info' in row:
        info=row['info']
        if not isinstance(info,dict):
            return None
        data={k:info[k] for k in ('classification','rating_status','post_id','text') if k in info}
        if any(v is not None and (not isinstance(v,str) or len(v)>16384) for v in data.values()):
            return None
        if data.get('post_id') is not None and not re.fullmatch(ID_PATTERN,data['post_id']):
            return None
        for flag in ('trustworthy_sources','is_media_note'):
            if flag in info:
                if info[flag] is not None and type(info[flag]) is not bool:
                    return None
                data[flag]=info[flag]
        if 'misleading_tags' in info:
            tags=info['misleading_tags']
            if tags is not None and (not isinstance(tags,list) or len(tags)>100
                                     or any(not isinstance(tag,str) or len(tag)>128 for tag in tags)):
                return None
            data['misleading_tags']=tags
        item['info']=data
    if 'test_result' in row:
        test=row['test_result']
        if not isinstance(test,dict):
            return None
        evaluations=test.get('evaluation_outcome')
        if evaluations is not None:
            fields=('evaluator_type','evaluator_score_bucket')
            if (not isinstance(evaluations,list) or len(evaluations)>100
                    or any(not isinstance(value,dict) or any(not isinstance(value.get(k),str) or
                           len(value[k])>128 for k in fields) for value in evaluations)):
                return None
            evaluations=[{k:value[k] for k in fields} for value in evaluations]
        item['test_result']={} if 'evaluation_outcome' not in test else {'evaluation_outcome':evaluations}
    return item


def _item(row, kind):
    if not isinstance(row,dict):
        return None
    if kind in ('media_analytics','media_category','amplify_program','amplify_post'):
        return _media_operating_record(row,kind)
    if kind=='personalized_trend':
        name=row.get('trend_name')
        if not isinstance(name,str) or not name.strip() or len(name)>500:
            return None
        fields={k:row[k] for k in ('category','post_count','trending_since') if k in row}
        if any(not isinstance(value,str) or len(value)>500 for value in fields.values()):
            return None
        return {'id':name,'name':name,**fields}
    if kind=='community_note':
        return _community_note(row)
    if kind=='scheduled_call':
        call_id = row.get('id')
        calendar = row.get('calendar')
        fields = {key: row[key] for key in ('id','calendar','title','start_time','end_time','status',
                  'occurrence_start_time','recurrence','time_zone') if key in row}
        if (('id' in row and (not isinstance(call_id,str) or not re.fullmatch(ID_PATTERN,call_id)))
                or (call_id is None and calendar != 'outlook')):
            return None
        start, end = _instant(row.get('start_time')), _instant(row.get('end_time'))
        if start is None or end is None or start>=end:
            return None
        if any(not isinstance(v,str) or len(v)>1024 for v in fields.values()):
            return None
        if 'occurrence_start_time' in row and _instant(row['occurrence_start_time']) is None:
            return None
        if 'organizer_id' in row:
            organizer=row['organizer_id']
            if not isinstance(organizer,str) or not re.fullmatch(ID_PATTERN,organizer):
                return None
            fields['organizer_id']=organizer
        if 'invitees' in row:
            people=row['invitees']
            if not isinstance(people,list) or len(people)>100:
                return None
            invitees={}
            for person in people:
                if not isinstance(person,dict):
                    return None
                member,reply=person.get('id'),person.get('response')
                if (not isinstance(member,str) or not re.fullmatch(ID_PATTERN,member) or member in invitees
                        or reply not in ('accepted','declined','tentative','none')):
                    return None
                invitees[member]=reply
            fields['invitees']=invitees
        return fields
    if kind=='chat_key_version':
        version, user_id = row.get('public_key_version'), row.get('user_id')
        if (not isinstance(version,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',version)
                or ('user_id' in row and (not isinstance(user_id,str) or not re.fullmatch(ID_PATTERN,user_id)))):
            return None
        return {'public_key_version':version, **({'user_id':user_id} if user_id else {})}
    if kind=='developer_account':
        account_id,name,created_at=(row.get(key) for key in ('account_id','name','created_at'))
        if (not isinstance(account_id,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',account_id)
                or not isinstance(name,str) or not name.strip() or len(name)>512 or _instant(created_at) is None):
            return None
        return {'id':account_id,'name':name,'created_at':created_at}
    if kind.startswith('xchat_'):
        return _chat_record(row, kind)
    if kind in BROADCAST_KINDS:
        return _broadcast_record(row, kind)
    if kind in ('activity_subscription', 'webhook', 'stream_link', 'compliance_job'):
        return _app_record(row, kind)
    if kind in ('stream_rule', 'stream_connection'):
        key = row.get('id')
        pattern = ID_PATTERN if kind == 'stream_rule' else r'[!-~]{1,256}'
        if not isinstance(key, str) or not re.fullmatch(pattern, key):
            return None
        fields = ('value', 'tag') if kind == 'stream_rule' else (
            'endpoint_name', 'connected_at', 'disconnected_at', 'disconnect_reason')
        item = {'id': key}
        for field in fields:
            if field not in row:
                continue
            value = row[field]
            if not isinstance(value, str) or len(value) > 8192 or field.endswith('_at') and _instant(value) is None:
                return None
            item[field] = value
        return item
    if kind == 'count':
        start, end = _instant(row.get('start')), _instant(row.get('end'))
        if start is None or end is None or start >= end or not _nonnegative(row.get('post_count')):
            return None
        return {'id': start.isoformat(), 'start': row['start'], 'end': row['end'],
                'post_count': row['post_count']}
    if kind == 'trend':
        name = row.get('trend_name')
        if not isinstance(name, str) or not name:
            return None
        return {'id': name, 'name': name,
                **({'tweet_count': row['tweet_count']} if _nonnegative(row.get('tweet_count')) else {})}
    if kind == 'location':
        woeid, name = row.get('woeid'), row.get('name')
        if type(woeid) is not int or not 1 <= woeid <= 2147483647 or not isinstance(name, str):
            return None
        return {'id': str(woeid), 'name': name,
                **{k: row[k] for k in ('country', 'country_code', 'place_type') if isinstance(row.get(k), str)},
                **({'parent_id': row['parent_id']} if _nonnegative(row.get('parent_id')) else {})}
    if kind=='space':
        name=row.get('id')
        if not isinstance(name,str) or not re.fullmatch(SPACE_ID,name):
            return None
        output={'id': name}
        for field in ('title','state','lang','created_at','scheduled_start','started_at','ended_at'):
            if isinstance(row.get(field),str):
                output[field]=row[field]
        creator=row.get('creator_id')
        if isinstance(creator,str) and re.fullmatch(ID_PATTERN,creator):
            output['creator_id']=creator
        if _nonnegative(row.get('participant_count')):
            output['participant_count']=row['participant_count']
        if type(row.get('is_ticketed')) is bool:
            output['is_ticketed']=row['is_ticketed']
        return output
    if kind=='media':
        key=row.get('media_key')
        if not isinstance(key,str) or not re.fullmatch(MEDIA_KEY,key) or not isinstance(row.get('type'),str):
            return None
        return {'id':key,'type':row['type'],**{field:row[field] for field in ('width','height','duration_ms')
            if type(row.get(field)) is int and row[field]>=0},
            **({'alt_text':row['alt_text']} if isinstance(row.get('alt_text'),str) else {})}
    if kind=='stream_activity':
        event_id,event_type=row.get('event_uuid'),row.get('event_type')
        if (not isinstance(event_id,str) or not re.fullmatch(ID_PATTERN,event_id)
                or not isinstance(event_type,str) or not re.fullmatch(r'[a-z][a-z0-9_.]{0,127}',event_type)
                or _instant(row.get('created_at')) is None):
            return None
        return {'id':event_id,'event_type':event_type,'created_at':row['created_at']}
    if kind=='stream_post_label':
        label_types=('public_tweet_notice','public_tweet_unviewable')
        variants=[key for key in label_types if key in row]
        if len(variants)!=1 or not isinstance(row[variants[0]],dict):
            return None
        label_kind=variants[0]
        event=row[label_kind]
        post=event.get('tweet')
        if not isinstance(post,dict) or any(not isinstance(post.get(key),str)
                or not re.fullmatch(ID_PATTERN,post[key]) for key in ('id','author_id')):
            return None
        action,stamp=event.get('application'),event.get('event_at')
        if action not in ('apply','remove') or _instant(stamp) is None:
            return None
        label=event.get('event_type')
        if label_kind==label_types[0] and (not isinstance(label,str) or not label.strip() or len(label)>128):
            return None
        event_id=':'.join((post['id'],stamp,label_kind,action,label if label_kind==label_types[0] else ''))
        return {'id':event_id,'post_id':post['id'],'event_at':stamp,'label_kind':label_kind,'label_action':action,
                **({'label_type':label} if label_kind==label_types[0] else {})}
    if kind=='stream_like':
        event_id,post_id=row.get('id'),row.get('liked_tweet_id')
        if (not isinstance(event_id,str) or not re.fullmatch(r'[A-Za-z0-9_]{1,40}',event_id)
                or not isinstance(post_id,str) or not re.fullmatch(ID_PATTERN,post_id)):
            return None
        output={'id':event_id,'liked_tweet_id':post_id}
        author=row.get('tweet_author_id')
        if isinstance(author,str) and re.fullmatch(ID_PATTERN,author):
            output['tweet_author_id']=author
        if _instant(row.get('created_at')) is not None:
            output['created_at']=row['created_at']
        return output
    if not isinstance(row, dict) or not isinstance(row.get('id'), str) or not re.fullmatch(ID_PATTERN, row['id']):
        return None
    output = {'id': row['id']}
    if kind=='community':
        for field in ('name','description','created_at','access','join_policy'):
            if isinstance(row.get(field),str):
                output[field]=row[field]
        if _nonnegative(row.get('member_count')):
            output['member_count']=row['member_count']
        return output
    if kind=='analytics':
        output['metrics']={key:row[key] for key in ANALYTICS_METRICS if type(row.get(key)) is int}
        if isinstance(row.get('timestamp'),str):
            output['timestamp']=row['timestamp']
        if 'timestamped_metrics' in row:
            buckets=row['timestamped_metrics']
            if not isinstance(buckets,list):
                return None
            output['buckets']=[]
            for bucket in buckets:
                if not isinstance(bucket,dict):
                    return None
                metrics=bucket.get('metrics')
                values={}
                if 'metrics' in bucket:
                    if metrics is not None and not isinstance(metrics,dict):
                        return None
                    values['metrics']=None if metrics is None else {
                        key:metrics[key] for key in ANALYTICS_METRICS if key in metrics
                        and (metrics[key] is None or type(metrics[key]) is int)}
                if 'timestamp' in bucket:
                    stamp=bucket['timestamp']
                    if stamp is not None and _instant(stamp) is None:
                        return None
                    values['timestamp']=stamp
                output['buckets'].append(values)
        return output
    if kind == 'draft':
        if not isinstance(row.get('text'),str):
            return None
        incomplete=[]
        for key in ('text','created_at','updated_at'):
            if isinstance(row.get(key),str):
                output[key]=row[key]
        if 'quote_tweet_id' in row:
            quote=row['quote_tweet_id']
            if isinstance(quote,str) and re.fullmatch(ID_PATTERN,quote):
                output['quote_tweet_id']=quote
            else:
                incomplete.append('quote_tweet_id')
        for key in ('made_with_ai','paid_partnership'):
            if type(row.get(key)) is bool:
                output[key]=row[key]
            elif key in row:
                incomplete.append(key)
        media=row.get('media')
        if 'media' in row:
            if not isinstance(media,dict) or not isinstance(media.get('media_ids'),list) or any(
                    not isinstance(v,str) or not re.fullmatch(ID_PATTERN,v) for v in media['media_ids']):
                incomplete.append('media')
            else:
                output['media_ids']=media['media_ids']
                if 'tagged_user_ids' in media:
                    tagged=media['tagged_user_ids']
                    if isinstance(tagged,list) and all(isinstance(v,str) and re.fullmatch(ID_PATTERN,v) for v in tagged):
                        output['tagged_user_ids']=tagged
                    else:
                        incomplete.append('media_tags')
        if 'reply' in row:
            reply=row['reply']
            parent=reply.get('in_reply_to_tweet_id') if isinstance(reply,dict) else None
            if isinstance(parent,str) and re.fullmatch(ID_PATTERN,parent):
                output['reply_to_post_id']=parent
            else:
                incomplete.append('reply')
        unsupported=row.get('unsupported_content')
        if isinstance(unsupported,list):
            flags={'text_formatting','inline_media','media_tags','possibly_sensitive','attachment','cashtag_attachment'}
            output['unsupported_content']=[flag for flag in unsupported if isinstance(flag,str) and flag in flags]
        if 'unsupported_content' in row and unsupported!=[]:
            incomplete.append('unsupported_content')
        if isinstance(row.get('thread'),list):
            output['thread_length']=len(row['thread'])+1
        elif 'thread' in row:
            incomplete.append('thread')
        if incomplete:
            output['incomplete_fields']=incomplete
        return output
    if kind == 'news':
        return output | {k: row[k] for k in ('name', 'summary', 'category', 'updated_at', 'disclaimer')
                         if isinstance(row.get(k), str)}
    if kind=='dm':
        event=row.get('event_type')
        if event not in ('MessageCreate','ParticipantsJoin','ParticipantsLeave'):
            return None
        output['event_type']=event
        for field in ('text','created_at'):
            if isinstance(row.get(field),str):
                output[field]=row[field]
        for field,pattern in (('sender_id',ID_PATTERN),('dm_conversation_id',ID_PLACEHOLDER['conversation'])):
            if isinstance(row.get(field),str) and re.fullmatch(pattern,row[field]):
                output[field]=row[field]
        participants=row.get('participant_ids')
        if isinstance(participants,list) and all(isinstance(i,str) and re.fullmatch(ID_PATTERN,i) for i in participants):
            output['participant_ids']=participants
        return output
    if kind in ('post', 'post_id'):
        note = row.get('note_post')
        content = note.get('text') if isinstance(note, dict) and isinstance(note.get('text'), str) else row.get('text')
        if not isinstance(content, str) and kind == 'post':
            return None
        if isinstance(content, str):
            output['text'] = content
        if isinstance(row.get('author_id'), str) and re.fullmatch(ID_PATTERN, row['author_id']):
            output['author_id'] = row['author_id']
        if isinstance(row.get('created_at'), str):
            output['created_at'] = row['created_at']
        if isinstance(row.get('public_metrics'), dict):
            output['public_metrics'] = {k: n for k, n in row['public_metrics'].items()
                                        if k in ('repost_count', 'retweet_count', 'reply_count', 'like_count', 'quote_count',
                                                 'bookmark_count', 'impression_count') and type(n) is int and n >= 0}
    else:
        if not isinstance(row.get('name'), str):
            return None
        output['name'] = row['name']
        if kind == 'user':
            if not isinstance(row.get('username'), str) or not re.fullmatch(r'[A-Za-z0-9_]{1,15}', row['username']):
                return None
            output['username'] = row['username']
            if type(row.get('verified')) is bool:
                output['verified'] = row['verified']
            if row.get('verified_type') in ('blue', 'business', 'government', 'none'):
                output['verified_type'] = row['verified_type']
        elif kind == 'list':
            if isinstance(row.get('owner_id'), str) and re.fullmatch(ID_PATTERN, row['owner_id']):
                output['owner_id'] = row['owner_id']
            if isinstance(row.get('description'), str):
                output['description'] = row['description']
            if type(row.get('private')) is bool:
                output['private'] = row['private']
            for field in ('member_count', 'follower_count'):
                if type(row.get(field)) is int and row[field] >= 0:
                    output[field] = row[field]
    return output


def _usage(value, errors):
    data = value.get('data')
    if not isinstance(data, dict) or not data:
        raise WCEError(sorted(errors)[0] if errors else 'X_READ_PAGE_INCOMPLETE')
    project = data.get('project_id')
    if 'project_id' in data and not (isinstance(project, str) and re.fullmatch(ID_PATTERN, project)):
        raise WCEError('X_READ_PAGE_INCOMPLETE')
    item = {'id': project or 'project'}
    for field in ('project_cap', 'project_usage'):
        if field in data:
            stat = data[field]
            if not isinstance(stat, str) or not re.fullmatch(r'[0-9]{1,30}', stat):
                raise WCEError('X_READ_PAGE_INCOMPLETE')
            item[field] = stat
    if 'cap_reset_day' in data:
        reset = data['cap_reset_day']
        if type(reset) is not int or not 1 <= reset <= 31:
            raise WCEError('X_READ_PAGE_INCOMPLETE')
        item['cap_reset_day'] = reset
    if 'daily_project_usage' in data:
        daily = data['daily_project_usage']
        if daily is None:
            item['daily_usage'] = None
        else:
            if not isinstance(daily, dict) or (project and daily.get('project_id') not in (None, project)):
                raise WCEError('X_READ_PAGE_INCOMPLETE')
            if 'usage' in daily and daily['usage'] is None:
                item['daily_usage'] = None
            elif 'usage' in daily:
                rows = daily['usage']
                if not isinstance(rows, list) or len(rows) > 90:
                    raise WCEError('X_READ_PAGE_INCOMPLETE')
                dates, item['daily_usage'] = set(), []
                for row in rows:
                    date = _instant(row.get('date')) if isinstance(row, dict) else None
                    if date is None or date.date() in dates:
                        raise WCEError('X_READ_PAGE_INCOMPLETE')
                    dates.add(date.date())
                    count = row.get('usage')
                    if count is not None and (not isinstance(count, str) or not re.fullmatch(r'[0-9]{1,30}', count)):
                        raise WCEError('X_READ_PAGE_INCOMPLETE')
                    item['daily_usage'].append({'date': row['date'], **({'usage': count} if 'usage' in row else {})})
    if len(item) == 1 and project is None:
        raise WCEError('X_READ_PAGE_INCOMPLETE')
    return {'state': 'PARTIAL' if errors else 'OBSERVED', 'items': [item], 'next_token': None,
            **({'diagnostics': sorted(errors)} if errors else {})}


def _application_count(value, kind, errors):
    data = value.get('data')
    if not isinstance(data, dict) or not data:
        raise WCEError(sorted(errors)[0] if errors else 'X_READ_PAGE_INCOMPLETE')
    item = {'id': kind}
    fields = (('cap_per_client_app', 'cap_per_project', 'project_rules_count') if kind == 'stream_rule_count'
              else ('provisioned_count', 'subscriptions_count_all', 'subscriptions_count_direct_messages'))
    numeric = set(fields) & data.keys()
    if kind == 'stream_rule_count' and numeric != set(fields):
        raise WCEError('X_READ_PAGE_INCOMPLETE')
    for field in fields:
        if field not in numeric:
            continue
        count = data[field]
        if not isinstance(count, str) or not re.fullmatch(r'[0-9]{1,30}', count):
            raise WCEError('X_READ_PAGE_INCOMPLETE')
        item[field] = count
    if kind == 'stream_rule_count':
        def client(row):
            if not isinstance(row, dict) or not _nonnegative(row.get('rule_count')):
                raise WCEError('X_READ_PAGE_INCOMPLETE')
            app_id = row.get('client_app_id')
            if 'client_app_id' in row and (not isinstance(app_id, str) or not re.fullmatch(ID_PATTERN, app_id)):
                raise WCEError('X_READ_PAGE_INCOMPLETE')
            return {'rule_count': row['rule_count'], **({'client_app_id':app_id} if app_id is not None else {})}
        item['client_app_rules_count'] = client(data.get('client_app_rules_count'))
        if 'all_project_client_apps' in data:
            clients = data['all_project_client_apps']
            if not isinstance(clients, list):
                raise WCEError('X_READ_PAGE_INCOMPLETE')
            item['all_project_client_apps'] = [client(row) for row in clients]
    elif 'account_name' in data:
        if not isinstance(data['account_name'], str) or len(data['account_name']) > 512:
            raise WCEError('X_READ_PAGE_INCOMPLETE')
        item['account_name'] = data['account_name']
    if len(item) == 1:
        raise WCEError('X_READ_PAGE_INCOMPLETE')
    return {'state': 'PARTIAL' if errors else 'OBSERVED', 'items': [item], 'next_token': None,
            **({'diagnostics': sorted(errors)} if errors else {})}


def _sample_page(frames, stop, *, filtered, kind, owner):
    from .x_api import read_problem_codes
    items = {}
    diagnostics = set()
    for frame in frames:
        errors=frame.get('errors')
        if errors:
            diagnostics.update(read_problem_codes(errors))
            continue
        data=frame.get('data')
        if kind=='stream_activity':
            rule=data.get('filter') if isinstance(data,dict) else None
            if not isinstance(rule,dict) or rule.get('user_id')!=owner:
                continue
        item=_item(data,kind)
        if not item:
            diagnostics.add('X_READ_PAGE_INCOMPLETE')
            continue
        if filtered and 'matching_rules' in frame:
            matches=frame['matching_rules']
            if not isinstance(matches,list) or any(not isinstance(row,dict) or
                    not isinstance(row.get('id'),str) or not re.fullmatch(ID_PATTERN,row['id'])
                    for row in matches):
                diagnostics.add('X_READ_PAGE_INCOMPLETE')
                continue
            item['matching_rule_ids']=list(dict.fromkeys(row['id'] for row in matches))
        prior=items.get(item['id'])
        if prior is not None and prior!=item:
            diagnostics.add('X_READ_PAGE_INCOMPLETE')
        else:
            items[item['id']]=item
    if stop in ('INTERRUPTED','MALFORMED','BYTE_LIMIT'):
        diagnostics.add('X_READ_PAGE_INCOMPLETE')
    if diagnostics and not items:
        raise WCEError(sorted(diagnostics)[0])
    return {'state':'OBSERVED' if items and not diagnostics else 'PARTIAL',
            'items':list(items.values()), 'result_count':len(items), 'next_token':None,
            'sample_stop':stop, 'sample_scope':'BOUNDED_SAMPLE',
            **({'diagnostics':sorted(diagnostics)} if diagnostics else {})}


def _page(value, route, operation, resource_id, requested_cursor, *, owner=None):
    from .x_api import read_problem_codes
    errors = value.get('errors', [])
    if not isinstance(errors, list):
        raise WCEError('X_READ_PAGE_INCOMPLETE')
    codes = read_problem_codes(errors) if errors else set()
    if operation == 'broadcast_region':
        region = value.get('region')
        if region not in REGIONS or codes:
            raise WCEError(sorted(codes)[0] if codes else 'X_READ_PAGE_INCOMPLETE')
        return {'state':'OBSERVED','items':[{'id':region,'name':region}],'next_token':None}
    if route.kind == 'usage':
        return _usage(value, codes)
    if route.kind in ('stream_rule_count', 'subscription_count'):
        return _application_count(value, route.kind, codes)
    meta = value.get('meta', {})
    if not isinstance(meta, dict):
        raise WCEError('X_READ_PAGE_INCOMPLETE')
    raw = value.get('data')
    if route.kind=='webhook_subscription':
        if codes or not isinstance(raw,dict) or type(raw.get('subscribed')) is not bool:
            raise WCEError(sorted(codes)[0] if codes else 'X_READ_PAGE_INCOMPLETE')
        return {'state':'OBSERVED','items':[{'id':resource_id,'subscribed':raw['subscribed']}],'next_token':None}
    if route.kind=='webhook_subscribers':
        if codes or not isinstance(raw,dict) or not isinstance(raw.get('subscriptions'),list):
            raise WCEError(sorted(codes)[0] if codes else 'X_READ_PAGE_INCOMPLETE')
        if raw.get('webhook_id') != resource_id:
            raise WCEError('X_READ_RESOURCE_MISMATCH')
        subscribers = [row.get('user_id') if isinstance(row,dict) else None for row in raw['subscriptions']]
        if len(subscribers)>route.maximum or any(not isinstance(v,str) or not re.fullmatch(ID_PATTERN,v)
                                                  for v in subscribers) or len(set(subscribers))!=len(subscribers):
            raise WCEError('X_READ_PAGE_INCOMPLETE')
        return {'state':'OBSERVED','items':[{'id':v} for v in subscribers],
                'result_count':len(subscribers),'next_token':None}
    if operation in SINGLE:
        record = _item(raw, route.kind)
        verified = record and (
            record['id']==resource_id
            or operation in ('chat_privacy_settings','developer_account')
            or (operation in ('chat_conversation','chat_message_request') and _chat_matches(record['id'],resource_id,owner)))
        if verified and not codes:
            return {'state': 'OBSERVED', 'items': [record], 'next_token': None}
        raise WCEError(sorted(codes)[0] if codes else 'X_READ_RESOURCE_MISMATCH')
    if route.kind=='media_category':
        sources=('video_categories','advertiser_categories')
        if not isinstance(raw,dict) or any(not isinstance(raw.get(k),list) for k in sources):
            raise WCEError(sorted(codes)[0] if codes else 'X_READ_PAGE_INCOMPLETE')
        raw=[(row|{'category_type':field.removesuffix('_categories')}) if isinstance(row,dict) else row
             for field in sources for row in raw[field]]
    count = meta.get('result_count')
    total = meta.get('total_post_count') if route.kind == 'count' else None
    if route.kind == 'count' and 'total_post_count' in meta and not _nonnegative(total):
        codes.add('X_READ_PAGE_INCOMPLETE')
    if 'data' not in value and (type(count) is int and count == 0 or type(total) is int and total == 0):
        raw = []
    if not isinstance(raw, list):
        raise WCEError(sorted(codes)[0] if codes else 'X_READ_PAGE_INCOMPLETE')
    count_matches = type(count) is int and count == len(raw)
    if 'result_count' in meta and not count_matches:
        codes.add('X_READ_PAGE_INCOMPLETE')
    if len(raw) > route.maximum:
        raise WCEError('X_READ_PAGE_INCOMPLETE')
    projected = {}
    duplicates = set()
    for index, row in enumerate(raw):
        record = _item(row, route.kind)
        if record is None:
            codes.add('X_READ_PAGE_INCOMPLETE')
            continue
        if route.kind=='scheduled_call':
            key = ((record['id'],record['start_time']) if 'id' in record else index)
        elif operation in XCHAT_KEY_OPERATIONS:
            user_id = record.get('user_id',resource_id)
            if user_id is None:
                codes.add('X_READ_PAGE_INCOMPLETE')
                continue
            record['user_id'] = user_id
            key = (user_id,record['public_key_version'])
        else:
            key = record['id']
        if key in projected:
            duplicates.add(key)
            codes.add('X_READ_PAGE_INCOMPLETE')
        else:
            projected[key] = record
    items = [row for key, row in projected.items() if key not in duplicates]
    cursor = meta.get('next_token')
    paginated = route.kind == 'count' or operation in CURSOR_ONLY or route.minimum and operation not in NO_CURSOR
    if cursor is not None and (not paginated or not isinstance(cursor, str)
                               or not re.fullmatch(ID_PATTERN if route.kind=='draft' else CURSOR_PATTERN, cursor)
                               or (operation in LONG_CURSOR and len(cursor) < 16)
                               or (operation == 'app_filter_rules' and len(cursor) != 16)
                               or (operation=='chat_message_requests' and not re.fullmatch(r'[0-9]{1,10}',cursor))
                               or cursor == requested_cursor):
        cursor = None
        codes.add('X_READ_PAGE_INCOMPLETE')
    if operation in ('chat_conversations','chat_conversation_events') and meta.get('has_more') is True and not cursor:
        codes.add('X_READ_PAGE_INCOMPLETE')
    if codes and not items:
        raise WCEError(sorted(codes)[0])
    return {'state': 'PARTIAL' if codes else 'OBSERVED', 'items': items, 'next_token': cursor,
            **({'result_count': count} if count_matches else {}),
            **({'max_bots':meta['max_bots']} if operation=='app_bots' and _nonnegative(meta.get('max_bots')) else {}),
            **({'pagination': 'UNREPORTED'} if paginated and 'meta' not in value else {}),
            **({'total_post_count': total} if _nonnegative(total) else {}),
            **({'diagnostics': sorted(codes)} if codes else {})}


def read(platform, connection_id, operation, *, resource_id=None, max_results=None, pagination_token=None,
         ids=None, usernames=None, media_keys=None, media_key=None, query=None, max_age_hours=None,
         start_time=None, end_time=None, granularity=None, since_id=None, until_id=None,
         sort_order=None, space_ids=None, space_state=None, days=None, rule_ids=None,
         stream_status=None, stream_endpoints=None, activity_user_id=None, compliance_type=None, compliance_status=None,
         broadcast_ids=None, oldest_start_time=None, newest_start_time=None, media_language=None,
         chat_type=None, chat_unread=None, chat_archived=None, chat_muted=None, chat_peer_ids=None,
         chat_participant_query=None, chat_start_time=None, chat_end_time=None, chat_inbox=None, note_test_mode=None,
         stream_partition=None, binding_revision=None):
    route = READS.get(operation)
    if not route:
        raise WCEError('X_READ_REQUEST_INVALID')
    options={**dict.fromkeys(ID_INPUTS,ids),'usernames':usernames,'media_keys':media_keys,'media_key':media_key,
             'space_ids':space_ids,**dict.fromkeys(QUERY_LIMITS, query)}
    uses_id=bool(route.target and route.target not in options)
    if uses_id!=(resource_id is not None) or (route.target in options and options[route.target] is None):
        raise WCEError('X_READ_REQUEST_INVALID')
    outside={k for k,v in options.items() if v is not None}
    compatible = (ID_INPUTS if route.target in ID_INPUTS else
                  QUERY_LIMITS.keys() if route.target in QUERY_LIMITS else {route.target})
    if outside - compatible:
        raise WCEError('X_READ_REQUEST_INVALID')
    if resource_id is not None and (not isinstance(resource_id, str) or not re.fullmatch(
            ID_PLACEHOLDER.get(route.target,ID_PATTERN), resource_id)):
        raise WCEError('X_READ_REQUEST_INVALID')
    if operation == 'broadcast_by_id' and resource_id in ('categories','scheduled'):
        raise WCEError('X_READ_REQUEST_INVALID')
    if route.target == 'woeid' and (not 1 <= int(resource_id) <= 2147483647 or resource_id != str(int(resource_id))):
        raise WCEError('X_READ_REQUEST_INVALID')
    params=dict(FIELDS.get(route.kind,{}))
    maximum_partition=X_STREAM_PARTITIONS.get(route.path)
    if (maximum_partition is None and stream_partition is not None or maximum_partition is not None and
            (type(stream_partition) is not int or not 1<=stream_partition<=maximum_partition)):
        raise WCEError('X_READ_REQUEST_INVALID')
    if operation in NOTE_OPERATIONS:
        if type(note_test_mode) is not bool:
            raise WCEError('X_READ_REQUEST_INVALID')
        params['test_mode']='true' if note_test_mode else 'false'
    elif note_test_mode is not None:
        raise WCEError('X_READ_REQUEST_INVALID')
    values=None
    if route.target in BATCH:
        field,pattern=BATCH[route.target]
        values=options[route.target]
        if (not isinstance(values,list) or not 1<=len(values)<=100
                or any(not isinstance(v,str) or not re.fullmatch(pattern,v) for v in values)
                or len({v.casefold() if route.target=='usernames' else v for v in values})!=len(values)):
            raise WCEError('X_READ_REQUEST_INVALID')
        params[field]=','.join(values)
    if operation=='chat_users_key_versions':
        params['public_key.fields'] += ',user_id'
    if media_key is not None and (not isinstance(media_key,str) or not re.fullmatch(MEDIA_KEY,media_key)):
        raise WCEError('X_READ_REQUEST_INVALID')
    if query is not None:
        query_limit = QUERY_LIMITS[route.target]
        if (not isinstance(query, str) or not query.strip() or len(query) > query_limit
                or any(category(char) == 'Cc' for char in query)
                or (route.target == 'query' and any(category(char)[0] not in 'LMN' and category(char) != 'Zs'
                    and char not in "_'’.@&\"-" for char in query))):
            raise WCEError('X_READ_REQUEST_INVALID')
        params['query']=query
    if media_language is not None:
        if operation!='media_library_categories' or not isinstance(media_language,str) or not re.fullmatch(MEDIA_LANG,media_language):
            raise WCEError('X_READ_REQUEST_INVALID')
        params['lang']=media_language
    if max_age_hours is not None:
        if operation != 'news_search' or type(max_age_hours) is not int or not 1 <= max_age_hours <= 720:
            raise WCEError('X_READ_REQUEST_INVALID')
        params['max_age_hours'] = max_age_hours
    if days is not None:
        if operation != 'app_post_usage' or type(days) is not int or not 1 <= days <= 90:
            raise WCEError('X_READ_REQUEST_INVALID')
        params['days'] = days
    if rule_ids is not None:
        if (operation != 'app_filter_rules' or not isinstance(rule_ids, list) or not 1 <= len(rule_ids) <= 1000
                or any(not isinstance(value, str) or not re.fullmatch(ID_PATTERN, value) for value in rule_ids)
                or len(set(rule_ids)) != len(rule_ids)):
            raise WCEError('X_READ_REQUEST_INVALID')
        params['ids'] = ','.join(rule_ids)
    if stream_status is not None:
        if operation != 'app_stream_connections' or stream_status not in STREAM_CONNECTION_STATES:
            raise WCEError('X_READ_REQUEST_INVALID')
        params['status'] = stream_status
    if stream_endpoints is not None:
        if (operation != 'app_stream_connections' or not isinstance(stream_endpoints, list)
                or not stream_endpoints or any(value not in STREAM_ENDPOINTS for value in stream_endpoints)
                or len(set(stream_endpoints)) != len(stream_endpoints)):
            raise WCEError('X_READ_REQUEST_INVALID')
        params['endpoints'] = ','.join(stream_endpoints)
    if activity_user_id is not None:
        if (operation != 'app_activity_subscriptions' or not isinstance(activity_user_id,str)
                or not re.fullmatch(ID_PATTERN, activity_user_id)):
            raise WCEError('X_READ_REQUEST_INVALID')
        params['user_id'] = activity_user_id
    if operation == 'app_compliance_jobs':
        if compliance_type not in COMPLIANCE_TYPES or compliance_status not in (None,*COMPLIANCE_STATUSES):
            raise WCEError('X_READ_REQUEST_INVALID')
        params['type'] = compliance_type
        if compliance_status is not None:
            params['status'] = compliance_status
    elif compliance_type is not None or compliance_status is not None:
        raise WCEError('X_READ_REQUEST_INVALID')
    if broadcast_ids is not None:
        if (operation != 'broadcasts' or not isinstance(broadcast_ids,list) or not 1 <= len(broadcast_ids) <= 100
                or any(not isinstance(v,str) or not re.fullmatch(SPACE_ID,v) for v in broadcast_ids)
                or len(set(broadcast_ids)) != len(broadcast_ids)):
            raise WCEError('X_READ_REQUEST_INVALID')
        params['ids']=','.join(broadcast_ids)
    if oldest_start_time is not None or newest_start_time is not None:
        window = {'oldest_start_time':oldest_start_time,'newest_start_time':newest_start_time}
        if (operation!='scheduled_broadcasts' or any(not isinstance(v,str) or not re.fullmatch(r'[0-9]{1,17}',v)
                                                      for v in window.values() if v is not None)
                or oldest_start_time is not None and newest_start_time is not None
                and int(oldest_start_time)>int(newest_start_time)):
            raise WCEError('X_READ_REQUEST_INVALID')
        params.update({field:value for field,value in window.items() if value is not None})
    chat_filters = {'type':chat_type, 'unread_only':chat_unread, 'is_archived':chat_archived,
                    'is_muted':chat_muted, 'participant_query':chat_participant_query,
                    'start_time':chat_start_time, 'end_time':chat_end_time}
    if chat_peer_ids is not None or any(v is not None for v in chat_filters.values()):
        start,end = _instant(chat_start_time),_instant(chat_end_time)
        if (operation != 'chat_conversations' or chat_type not in (None,'direct','group')
                or any(type(v) is not bool for v in (chat_unread,chat_archived,chat_muted) if v is not None)
                or (chat_start_time is not None and start is None) or (chat_end_time is not None and end is None)
                or (start is not None and end is not None and start>=end)
                or chat_participant_query is not None and (
                    not isinstance(chat_participant_query,str) or not 1<=len(chat_participant_query)<=50
                    or not chat_participant_query.strip() or any(category(v)=='Cc' for v in chat_participant_query))):
            raise WCEError('X_READ_REQUEST_INVALID')
        if chat_peer_ids is not None:
            if (not isinstance(chat_peer_ids,list) or not 1<=len(chat_peer_ids)<=10 or
                    any(not isinstance(v,str) or not re.fullmatch(ID_PATTERN,v) for v in chat_peer_ids)
                    or len(set(chat_peer_ids))!=len(chat_peer_ids)):
                raise WCEError('X_READ_REQUEST_INVALID')
            params['participant_ids']=','.join(chat_peer_ids)
        params.update({k:str(v).lower() if type(v) is bool else v for k,v in chat_filters.items() if v is not None})
    if chat_inbox is not None:
        if operation!='chat_message_requests' or chat_inbox not in ('you_may_know','low_quality'):
            raise WCEError('X_READ_REQUEST_INVALID')
        params['inbox_type']=chat_inbox
    if operation=='chat_message_requests':
        params.update({'chat_message_request.fields':'conversation_id,sender_id,has_more_events,sender_recently_modified_profile'})
    if operation=='chat_message_request':
        params.update({'chat_message_request_detail.fields':'conversation_id,participant_id,message_request_state,has_more_events'})
    count_options = {'start_time': start_time, 'end_time': end_time, 'granularity': granularity,
                     'since_id': since_id, 'until_id': until_id}
    if operation in ('post_analytics','media_analytics') and (start_time is None or end_time is None):
        raise WCEError('X_READ_REQUEST_INVALID')
    if any(value is not None for value in count_options.values()):
        if operation not in COUNT_OPERATIONS | {'post_analytics','media_analytics','all_posts_search','scheduled_calls'}:
            raise WCEError('X_READ_REQUEST_INVALID')
        if operation in ('post_analytics','media_analytics','scheduled_calls') and (since_id is not None or until_id is not None):
            raise WCEError('X_READ_REQUEST_INVALID')
        units = ((None, 'minute', 'hour', 'day') if operation in COUNT_OPERATIONS else
                 (None, 'hourly', 'daily', 'weekly', 'total') if operation=='post_analytics' else
                 (None, 'hourly', 'daily', 'total') if operation=='media_analytics' else (None,))
        if operation=='all_posts_search' and ((start_time is not None and since_id is not None)
                                              or (end_time is not None and until_id is not None)):
            raise WCEError('X_READ_REQUEST_INVALID')
        start, end = _instant(start_time), _instant(end_time)
        if ((start_time is not None and start is None) or (end_time is not None and end is None)
                or (start is not None and end is not None and (start >= end
                    or operation=='scheduled_calls' and end-start>timedelta(days=7)))
                or granularity not in units
                or any(value is not None and (not isinstance(value, str) or not re.fullmatch(ID_PATTERN, value))
                       for value in (since_id, until_id))
                or (since_id is not None and until_id is not None and int(since_id) >= int(until_id))):
            raise WCEError('X_READ_REQUEST_INVALID')
        params.update({key: value for key, value in count_options.items() if value is not None})
    if sort_order is not None:
        if operation!='all_posts_search' or sort_order not in ('recency','relevancy'):
            raise WCEError('X_READ_REQUEST_INVALID')
        params['sort_order']=sort_order
    if space_state is not None:
        if operation!='space_search' or space_state not in ('all','live','scheduled'):
            raise WCEError('X_READ_REQUEST_INVALID')
        params['state']=space_state
    if not route.minimum and max_results is not None:
        raise WCEError('X_READ_REQUEST_INVALID')
    if route.minimum:
        limit = (10 if operation in NOTE_OPERATIONS else 20) if max_results is None else max_results
        if type(limit) is not int or not route.minimum <= limit <= route.maximum:
            raise WCEError('X_READ_REQUEST_INVALID')
        params['max_trends' if operation == 'trends_by_location' else 'max_results'] = limit
    if pagination_token is not None:
        if (operation in NO_CURSOR or not (route.minimum or route.kind == 'count' or operation in CURSOR_ONLY)
                or not isinstance(pagination_token, str)
                or not re.fullmatch(ID_PATTERN if route.kind=='draft' else CURSOR_PATTERN, pagination_token)
                or ((route.kind == 'dm' or operation in LONG_CURSOR) and len(pagination_token) < 16)
                or (operation == 'app_filter_rules' and len(pagination_token) != 16)
                or (operation=='chat_message_requests' and not re.fullmatch(r'[0-9]{1,10}',pagination_token))):
            raise WCEError('X_READ_REQUEST_INVALID')
        params['next_token' if operation in COUNT_OPERATIONS | {'user_search', 'all_posts_search', 'community_search'}
               else 'pagination_token'] = pagination_token
    platform._connection(connection_id)
    with locked(platform.root / 'connection.lock'):
        state = platform._load()
        account = platform._connection(connection_id, state)
        if not set(route.scopes).issubset(account['scope']):
            raise WCEError('X_OPERATIONS_SCOPE_REQUIRED')
        owner = account['profile']['id']
        if binding_revision is not None and platform._binding_revision(account)!=binding_revision:
            raise WCEError('X_HOME_BINDING_CHANGED')
        if (route.target in ('xchat','xchat_peer') and '-' in resource_id
                and (len(set(resource_id.split('-'))) != 2 or owner not in resource_id.split('-'))):
            raise WCEError('X_READ_RESOURCE_MISMATCH')
        path = route.path.format(owner=owner, id=resource_id,media_key=media_key)
        block_nonpublication()
        token = platform.app_access.token(account) if operation in APP_ONLY else platform._access(state,connection_id)
        if operation=='space_buyers':
            source=platform.api.request('GET',f'/2/spaces/{resource_id}',token=token,
                                        query={'space.fields':'id,is_ticketed','expansions':'creator_id'},
                                        operations_read=True)
            detail=_page(source,READS['space_by_id'],'space_by_id',resource_id,None)['items'][0]
            if detail.get('creator_id')!=account['profile']['id'] or detail.get('is_ticketed') is not True:
                raise WCEError('X_SPACE_OWNER_UNVERIFIED')
        if operation in STREAM_SAMPLES:
            frames,stop=platform.api.stream_sample(path,token,stream_partition)
        else:
            value = platform.api.request('GET', path, token=token, query=params, operations_read=True)
    if operation in STREAM_SAMPLES:
        kind={'like_stream':'stream_like','activity_sample':'stream_activity',
              'post_label_sample':'stream_post_label'}.get(route.kind,'post')
        page=_sample_page(frames,stop,filtered=operation=='app_sample_filtered_stream',kind=kind,owner=owner)
        return {'connection_id':connection_id,'operation':operation,'authentication':'APPLICATION',**page}
    if route.kind == 'trend':
        meta = value.get('meta')
        location = meta.get('location') if isinstance(meta, dict) else None
        if isinstance(location, dict) and 'woeid' in location and str(location['woeid']) != resource_id:
            raise WCEError('X_READ_RESOURCE_MISMATCH')
    page=_page(value,route,operation,media_key or resource_id,pagination_token,owner=owner)
    if operation=='chat_conversation_events' and any(
            not _chat_matches(row.get('conversation_id'),resource_id,owner) for row in page['items']):
        raise WCEError('X_READ_RESOURCE_MISMATCH')
    if route.kind in ('xchat_conversation','xchat_event','xchat_request'):
        page['read_contract']='METADATA_ONLY'
    if operation in ('broadcasts','broadcast_by_id') and any(
            row.get('twitter_user_id') not in (None,account['profile']['id']) for row in page['items']):
        raise WCEError('X_READ_RESOURCE_MISMATCH')
    if route.kind=='amplify_program' and any(owner not in item['publisher_ids'] for item in page['items']):
        raise WCEError('X_READ_RESOURCE_MISMATCH')
    if broadcast_ids is not None and any(row['id'] not in broadcast_ids for row in page['items']):
        raise WCEError('X_READ_RESOURCE_MISMATCH')
    if operation=='broadcast_chat_history' and any(row.get('broadcast_id') not in (None,resource_id)
                                                   for row in page['items']):
        raise WCEError('X_READ_RESOURCE_MISMATCH')
    if activity_user_id is not None and any(row.get('filter',{}).get('user_id') != activity_user_id
                                          for row in page['items']):
        raise WCEError('X_READ_RESOURCE_MISMATCH')
    if operation == 'app_compliance_jobs' and any(
            row.get('type') not in (None,compliance_type)
            or compliance_status is not None and row.get('status') not in (None,compliance_status)
            for row in page['items']):
        raise WCEError('X_READ_RESOURCE_MISMATCH')
    if rule_ids is not None and any(row['id'] not in rule_ids for row in page['items']):
        raise WCEError('X_READ_RESOURCE_MISMATCH')
    if route.target=='creator_ids':
        if any(row.get('creator_id') not in values for row in page['items']):
            raise WCEError('X_READ_RESOURCE_MISMATCH')
    elif values is not None:
        key='username' if route.target=='usernames' else 'user_id' if operation=='chat_users_key_versions' else 'id'
        expected={v.casefold() if key=='username' else v for v in values}
        actual={row[key].casefold() if key=='username' else row[key] for row in page['items']}
        if actual-expected:
            raise WCEError('X_READ_RESOURCE_MISMATCH')
        if expected-actual:
            page.update(state='PARTIAL',missing=[v for v in values if (v.casefold() if key=='username' else v) not in actual])
    if operation=='chat_user_key_versions' and any(row['user_id']!=resource_id for row in page['items']):
        raise WCEError('X_READ_RESOURCE_MISMATCH')
    if operation in XCHAT_KEY_OPERATIONS:
        page['read_contract']='PUBLIC_KEY_METADATA_ONLY'
    if operation=='dm_conversation_events' and any(row.get('dm_conversation_id')!=resource_id for row in page['items']):
        raise WCEError('X_READ_RESOURCE_MISMATCH')
    if operation in NOTE_OPERATIONS:
        page['test_mode']=note_test_mode
    return {'connection_id': connection_id, 'operation': operation, **page,
            **({'authentication': 'APPLICATION'} if operation in APP_ONLY else {})}
