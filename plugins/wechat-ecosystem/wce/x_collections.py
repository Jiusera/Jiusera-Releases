"""Explicit X account operations with account-bound original receipts."""
from typing import NamedTuple
from math import isfinite
import re

from .x_spending import block_nonpublication
from .contracts import WCEError
from .own_account_metadata import read_metadata
from .own_connection_policy import atomic_write, locked
from .x_api import identifier
from .x_operations import BASE_READ, CHAT_ID, DRAFT, DM_CONVERSATION, ID_PATTERN, MEDIA_KEY, PROGRAM_ID, XCHAT_ADMIN_FLAGS, XCHAT_AV_FLAGS, XCHAT_CALL_PERMISSION_FIELDS, READS, FIELDS, SPACE_ID, REGIONS, STREAM_ENDPOINTS, _instant, _page
from .x_platform import fingerprint

BOOKMARK_WRITE = ('bookmark.write', *BASE_READ)
LIST_WRITE = ('list.write', *BASE_READ)
LIKE_WRITE = ('like.write', *BASE_READ)
DM_WRITE = ('dm.write', *BASE_READ)
DM_SEND = frozenset(('send_direct_message', 'send_conversation_message', 'create_dm_group'))
RELATION_FAMILIES = frozenset(('user_follow', 'mute', 'block'))
LIVE_WRITE = ('broadcast.read','broadcast.write')
LIVE_FAMILIES = frozenset(('live_source','live_schedule'))
LIVE_MODERATION = {'live_moderator':'broadcast_moderators','live_mute':'broadcast_muted_users'}
POSITIVE_ID = r'[1-9][0-9]{0,18}'
SOURCE_REGIONS = (*REGIONS, 'us-west-1','us-east-2','ca-central-1','sa-east-1','eu-west-1','eu-west-2',
                  'eu-west-3','eu-central-1','eu-north-1','ap-south-1','ap-northeast-1','ap-northeast-2',
                  'ap-southeast-1','ap-southeast-2')
LIVE_BROADCAST = 'live_broadcast'
LIVE_MESSAGES = 'live_messages'
LIVE_BROADCAST_MUTE = 'live_broadcast_mute'
MEDIA_METADATA = 'media_metadata'
MEDIA_LIBRARY = 'media_library'
MEDIA_CAPTIONS = 'media_captions'
APP_BOT_MANAGE = 'app_bot_update'
APP_STREAM_MANAGE = 'app_stream_manage'
APP_COMPLIANCE_MANAGE = 'app_compliance_manage'
APP_MANAGEMENT = frozenset((APP_BOT_MANAGE,APP_STREAM_MANAGE,APP_COMPLIANCE_MANAGE))
STREAM_CONNECTION_ID = r'[A-Za-z0-9_-]{1,128}'
BOT_UPDATE_FIELDS = ('bot_display_name','bot_handle','bot_dm_permission')
AMPLIFY_POST = 'amplify_post'
MEDIA_LIBRARY_WRITE = ('media.library.write',)
LIBRARY_FIELDS = ('library_name','library_label','library_title','library_description')
XCHAT_SESSION = 'xchat_session'
XCHAT_GROUP_ADMIN = 'xchat_group_admin'
XCHAT_ADMIN_DECISIONS = frozenset(('approve_chat_admin_request','reject_chat_admin_request'))
XCHAT_ACK_ONLY = {
    'send_chat_typing':'CHAT_TYPING_DISPLAY_UNOBSERVED',
    'mark_chat_unread':'CHAT_UNREAD_MARKER_NOT_IN_READBACK',
    'request_chat_admin':'CHAT_ADMIN_REQUEST_SELF_NOT_IN_READBACK',
}
XCHAT_PREFERENCES = 'xchat_preferences'
XCHAT_PRIVACY = {
    'allow_dms_from':('all','verified','following'),
    'dm_quality_filter':('enabled','disabled'),
    'dm_receipt_settings':('all_enabled','all_disabled')
}
XCHAT_CALL_FIELDS = frozenset((*XCHAT_AV_FLAGS,*XCHAT_CALL_PERMISSION_FIELDS))
XCHAT_PRIVACY_FIELDS=('always_allow_dms_from_subscribers',*XCHAT_PRIVACY,*XCHAT_AV_FLAGS,*XCHAT_CALL_PERMISSION_FIELDS)
XCHAT_SCREEN_FLAGS = {'blocking':'screen_capture_blocking_enabled','detection':'screen_capture_detection_enabled'}
DM_BLOCK = 'dm_block'
CALL_SCHEDULE = 'call_schedule'
DEVELOPER_ACCOUNT = 'developer_account'
NOTES_WRITE = 'community_notes'
NOTE_CLASSIFICATIONS = ('misinformed_or_potentially_misleading','not_misleading')
NOTE_TAGS = ('disputed_claim_as_fact','factual_error','manipulated_media','misinterpreted_satire',
             'missing_important_context','other','outdated_information')
CALL_WRITE = ('calls.write',)
CALL_RSVP = ('accepted','declined','tentative')
CALL_SCHEDULE_OPTIONS = ('title','call_start_time','duration_minutes','invitee_ids','notify_invitees')
XCHAT_READBACK = {
    'archive_chat':'is_archived','unarchive_chat':'is_archived',
    'mute_chat':'is_muted','unmute_chat':'is_muted',
    'mark_chat_read':'unread'
}
XCHAT_EXPECTED_OFF = frozenset(('unarchive_chat','unmute_chat','mark_chat_read'))
BODYLESS_COLLECTIONS = frozenset(('start_scheduled_live','mark_chat_unread','send_chat_typing','block_dm_user','unblock_dm_user','accept_chat_request'))
LIVE_OPTS = ('title','live_chat_option','live_category_id')
LIVE_START = frozenset(('start_live_broadcast','start_scheduled_live'))
SCHEDULE_OPTIONS = ('title','description','locale','chat_option','available_for_replay','is_locked','thumbnail_media_id')
REPLY_SETTINGS = ('following', 'mentionedUsers', 'subscribers', 'verified')


class Mutation(NamedTuple):
    method: str
    path: str
    label: str
    family: str
    scopes: tuple
    required: tuple
    optional: tuple
    acknowledgement: str
    desired: bool = True
    owned: bool = False


MUTATIONS = {
    'bookmark': Mutation('POST','/2/users/{owner}/bookmarks','添加收藏','bookmark',BOOKMARK_WRITE,
                         (),('tweet_id','tweet_ids','folder_id'),'bookmarked'),
    'remove_bookmark': Mutation('DELETE','/2/users/{owner}/bookmarks/{tweet_id}','取消收藏','bookmark',BOOKMARK_WRITE,
                                ('tweet_id',),(),'bookmarked',False),
    'create_bookmark_folder': Mutation('POST','/2/users/{owner}/bookmarks/folders','新建收藏文件夹','folder',
                                       ('bookmark.write','users.read'),('name',),(),'id'),
    'create_list': Mutation('POST','/2/lists','新建列表','list',('list.read',*LIST_WRITE),
                            ('name',),('description','private'),'id'),
    'update_list': Mutation('PUT','/2/lists/{list_id}','修改列表','list',LIST_WRITE,('list_id',),
                            ('name','description','private'),'updated',owned=True),
    'delete_list': Mutation('DELETE','/2/lists/{list_id}','删除列表','list',LIST_WRITE,('list_id',),(),'deleted',owned=True),
    'add_list_member': Mutation('POST','/2/lists/{list_id}/members','加入列表成员','list',LIST_WRITE,
                                ('list_id','user_id'),(),'is_member',owned=True),
    'remove_list_member': Mutation('DELETE','/2/lists/{list_id}/members/{user_id}','移除列表成员','list',LIST_WRITE,
                                   ('list_id','user_id'),(),'is_member',False,True),
    'follow_list': Mutation('POST','/2/users/{owner}/followed_lists','关注列表','following',LIST_WRITE,('list_id',),(),'following'),
    'unfollow_list': Mutation('DELETE','/2/users/{owner}/followed_lists/{list_id}','取消关注列表','following',LIST_WRITE,
                              ('list_id',),(),'following',False),
    'pin_list': Mutation('POST','/2/users/{owner}/pinned_lists','置顶列表','pinned',LIST_WRITE,('list_id',),(),'pinned'),
    'unpin_list': Mutation('DELETE','/2/users/{owner}/pinned_lists/{list_id}','取消置顶列表','pinned',LIST_WRITE,
                           ('list_id',),(),'pinned',False),
    'create_post_draft': Mutation('POST','/2/posts/drafts','保存 X 帖子草稿','draft_create',DRAFT,(),
        ('text','upload_attempt_ids','made_with_ai','paid_partnership','quote_tweet_id','reply_settings'),'draft_id'),
    'delete_post_draft': Mutation('DELETE','/2/posts/drafts/{draft_id}','删除 X 帖子草稿','draft',DRAFT,
                                  ('draft_id',),(),'deleted'),
    'delete_post': Mutation('DELETE','/2/tweets/{tweet_id}','删除已发帖子','post',DRAFT,('tweet_id',),(),'deleted'),
    'like_post': Mutation('POST','/2/users/{owner}/likes','点赞帖子','like',LIKE_WRITE,('tweet_id',),(),'liked'),
    'unlike_post': Mutation('DELETE','/2/users/{owner}/likes/{tweet_id}','取消点赞','like',LIKE_WRITE,('tweet_id',),(),'liked',False),
    'repost': Mutation('POST','/2/users/{owner}/retweets','转发帖子','repost',DRAFT,('tweet_id',),(),'retweeted'),
    'unrepost': Mutation('DELETE','/2/users/{owner}/retweets/{tweet_id}','取消转发','repost',DRAFT,('tweet_id',),(),'retweeted',False),
    'follow_user': Mutation('POST','/2/users/{owner}/following','关注指定用户','user_follow',
                            ('follows.write',*BASE_READ),('user_id',),(),'following'),
    'mute_user': Mutation('POST','/2/users/{owner}/muting','静音指定用户','mute',
                          ('mute.write',*BASE_READ),('user_id',),(),'muting'),
    'unmute_user': Mutation('DELETE','/2/users/{owner}/muting/{user_id}','取消静音','mute',
                            ('mute.write',*BASE_READ),('user_id',),(),'muting',False),
    'block_user': Mutation('POST','/2/users/{owner}/blocking','屏蔽指定用户','block',
                           ('block.write',*BASE_READ),('user_id',),(),'blocking'),
    'unblock_user': Mutation('DELETE','/2/users/{owner}/blocking/{user_id}','解除屏蔽','block',
                             ('block.write',*BASE_READ),('user_id',),(),'blocking',False),
    'send_direct_message': Mutation('POST','/2/dm_conversations/with/{user_id}/messages','发私信给指定用户','dm_send',
                                    DM_WRITE,('user_id','dm_text'),(),'dm_event'),
    'send_conversation_message': Mutation('POST','/2/dm_conversations/{conversation_id}/messages','发私信到原会话',
                                          'dm_send',DM_WRITE,('conversation_id','dm_text'),(),'dm_event'),
    'create_dm_group': Mutation('POST','/2/dm_conversations','新建群聊并发送首条私信','dm_send',
                               DM_WRITE,('participant_ids','dm_text'),(),'dm_event'),
    'delete_dm_event': Mutation('DELETE','/2/dm_events/{event_id}','从本号删除私信','dm_delete',
                                 ('dm.read','dm.write'),('event_id',),(),'deleted'),
    'create_live_source': Mutation('POST','/2/sources','创建 X 推流源','live_source',LIVE_WRITE,
                                   ('source_name','region'),(),'source'),
    'rename_live_source': Mutation('PUT','/2/sources/{source_id}','重命名 X 推流源','live_source',LIVE_WRITE,
                                   ('source_id','source_name'),(),'source'),
    'delete_live_source': Mutation('DELETE','/2/sources/{source_id}','删除 X 推流源','live_source',LIVE_WRITE,
                                   ('source_id',),(),'deleted'),
    'create_live_schedule': Mutation('POST','/2/broadcasts/scheduled','创建 X 直播预约','live_schedule',LIVE_WRITE,
                                     ('source_id','scheduled_start_ms','manual_publish'),
                                     ('scheduled_end_ms',*SCHEDULE_OPTIONS),'schedule'),
    'update_live_schedule': Mutation('PUT','/2/broadcasts/scheduled/{broadcast_id}','更新 X 直播预约','live_schedule',
                                     LIVE_WRITE,('broadcast_id','scheduled_broadcast_id','scheduled_start_ms','scheduled_end_ms'),
                                     ('source_id','manual_publish',*SCHEDULE_OPTIONS),'schedule'),
    'delete_live_schedule': Mutation('DELETE','/2/broadcasts/scheduled/{broadcast_id}','删除 X 直播预约','live_schedule',
                                     LIVE_WRITE,('broadcast_id',),(),'deleted'),
    'add_live_moderator': Mutation('POST','/2/broadcasts/chat/moderators','添加本号直播管理员',
                                   'live_moderator',LIVE_WRITE,('user_id',),(),'moderator_user_ids'),
    'remove_live_moderator': Mutation('DELETE','/2/broadcasts/chat/moderators/{user_id}','移除本号直播管理员',
                                      'live_moderator',LIVE_WRITE,('user_id',),(),'moderator_user_ids',False),
    'mute_live_chat_user': Mutation('POST','/2/broadcasts/chat/mutes','禁言直播聊天用户',
                                    'live_mute',LIVE_WRITE,('user_id',),('end_at_ms','broadcast_id','message_id'),'muted'),
    'unmute_live_chat_user': Mutation('DELETE','/2/broadcasts/chat/mutes/{user_id}','解除本号直播禁言',
                                      'live_mute',LIVE_WRITE,('user_id',),(),'muted',False),
    'mute_user_in_one_broadcast': Mutation('POST','/2/broadcasts/{broadcast_id}/chat/mutes',
        '仅在所选直播中禁言用户',LIVE_BROADCAST_MUTE,LIVE_WRITE,('broadcast_id','user_id'),('end_at_ms','message_id'),'muted'),
    'unmute_user_in_one_broadcast': Mutation('DELETE','/2/broadcasts/{broadcast_id}/chat/mutes/{user_id}',
        '仅在所选直播中解除禁言',LIVE_BROADCAST_MUTE,LIVE_WRITE,('broadcast_id','user_id'),(),'muted',False),
    'start_live_broadcast': Mutation('POST','/2/broadcasts','立即公开开播',
                                     LIVE_BROADCAST,LIVE_WRITE,('source_id','should_not_tweet'),(*LIVE_OPTS,'locale'),'live_broadcast'),
    'update_live_broadcast': Mutation('PUT','/2/broadcasts/{broadcast_id}','更新原直播标题、分类或聊天权限',
                                      LIVE_BROADCAST,LIVE_WRITE,('broadcast_id',),LIVE_OPTS,'live_broadcast'),
    'end_live_broadcast': Mutation('PUT','/2/broadcasts/{broadcast_id}/state','结束原直播',
                                   LIVE_BROADCAST,LIVE_WRITE,('broadcast_id',),(),'live_broadcast'),
    'delete_live_broadcast': Mutation('DELETE','/2/broadcasts/{broadcast_id}','删除原直播和回放',
                                      LIVE_BROADCAST,LIVE_WRITE,('broadcast_id',),(),'deleted'),
    'start_scheduled_live': Mutation('POST','/2/broadcasts/scheduled/{broadcast_id}/live','公开开播原手动预约',
                                    LIVE_BROADCAST,LIVE_WRITE,('broadcast_id',),(),'live_broadcast'),
    'send_live_chat_message': Mutation('POST','/2/broadcasts/{broadcast_id}/chat','发送直播聊天消息',
                                       LIVE_MESSAGES,LIVE_WRITE,('broadcast_id','live_message'),('reply_to',),'live_message'),
    'remove_live_chat_message': Mutation('DELETE','/2/broadcasts/{broadcast_id}/chat/{message_id}','移除直播聊天消息',
                                         LIVE_MESSAGES,LIVE_WRITE,('broadcast_id','message_id'),(),'deleted'),
    'set_media_metadata': Mutation('POST','/2/media/metadata','保存已上传媒体的替代文字和下载选项',
                                   MEDIA_METADATA,('media.write',),('upload_attempt_id',),
                                   ('alt_text','allow_download'),'media_metadata'),
    'add_owned_post_to_amplify': Mutation('POST','/2/media/amplify/posts','将本号原视频帖子加入 Amplify 计划',
        AMPLIFY_POST,MEDIA_LIBRARY_WRITE,('tweet_id','amplify_program_ids'),('amplify_promotion_ends_at','amplify_blocked_advertiser_ids'),'added'),
    'attach_x_media_subtitle': Mutation('POST','/2/media/subtitles','给本号原视频添加字幕',
        MEDIA_CAPTIONS,('media.write',),('video_upload_attempt_id','subtitle_upload_attempt_id','subtitle_language','subtitle_display_name'),
        (),'subtitle'),
    'remove_x_media_subtitle': Mutation('DELETE','/2/media/subtitles','移除本号原视频的字幕语言',
        MEDIA_CAPTIONS,('media.write',),('video_upload_attempt_id','subtitle_language'),(),'deleted'),
    'add_x_library_media': Mutation('POST','/2/media/library','把本号原上传加入 X 媒体库',
        MEDIA_LIBRARY,MEDIA_LIBRARY_WRITE,('upload_attempt_id',),LIBRARY_FIELDS,'library_key'),
    'update_x_library_media': Mutation('PUT','/2/media/library/{library_media_key}','修改本号原 X 媒体库项目',
        MEDIA_LIBRARY,MEDIA_LIBRARY_WRITE,('library_add_attempt',),LIBRARY_FIELDS,'updated'),
    'remove_x_library_media': Mutation('DELETE','/2/media/library/{library_media_key}','从本号 X 媒体库移除原项目',
        MEDIA_LIBRARY,MEDIA_LIBRARY_WRITE,('library_add_attempt',),(),'deleted'),
    'archive_chat': Mutation('POST','/2/chat/conversations/{chat_id}/archive','归档 X Chat 会话',
                        XCHAT_SESSION,DM_WRITE,('chat_id',),(),'archived',True),
    'unarchive_chat': Mutation('POST','/2/chat/conversations/{chat_id}/unarchive','取消归档 X Chat 会话',
                        XCHAT_SESSION,DM_WRITE,('chat_id',),(),'archived',False),
    'delete_chat_for_self': Mutation('POST','/2/chat/conversations/{chat_id}/delete','从本号删除 X Chat 会话',
                        XCHAT_SESSION,DM_WRITE,('chat_id',),(),'deleted'),
    'accept_chat_request': Mutation('POST','/2/chat/message_requests/{chat_id}/accept','接受原 X Chat 私信请求',
                        XCHAT_SESSION,DM_WRITE,('chat_id',),(),'accepted'),
    'disable_chat_invite': Mutation('POST','/2/chat/conversations/{chat_id}/invite/disable','关闭 X Chat 群邀请链接',
                        XCHAT_GROUP_ADMIN,DM_WRITE,('chat_id',),(),'disabled'),
    'mute_chat': Mutation('POST','/2/chat/conversations/{chat_id}/mute','静音 X Chat 会话',
                        XCHAT_SESSION,DM_WRITE,('chat_id',),(),'muted',True),
    'unmute_chat': Mutation('POST','/2/chat/conversations/{chat_id}/unmute','取消静音 X Chat 会话',
                        XCHAT_SESSION,DM_WRITE,('chat_id',),(),'muted',False),
    'mark_chat_read': Mutation('POST','/2/chat/conversations/{chat_id}/read','标为已读（未签名）',
                        XCHAT_SESSION,DM_WRITE,('chat_id',),(),'success',True),
    'mark_chat_unread': Mutation('POST','/2/chat/conversations/{chat_id}/unread','标为未读',
                        XCHAT_SESSION,DM_WRITE,('chat_id',),(),'success',True),
    'send_chat_typing': Mutation('POST','/2/chat/conversations/{chat_id}/typing','发送 X Chat 正在输入提示',
                        XCHAT_SESSION,DM_WRITE,('chat_id',),(),'success',True),
    'block_dm_user': Mutation('POST','/2/users/{user_id}/dm/block','屏蔽指定用户的私信',
                              DM_BLOCK,DM_WRITE,('user_id',),(),'blocked'),
    'unblock_dm_user': Mutation('POST','/2/users/{user_id}/dm/unblock','解除指定用户的私信屏蔽',
                                DM_BLOCK,DM_WRITE,('user_id',),(),'blocked',False),
    'set_chat_message_ttl': Mutation('PUT','/2/chat/conversations/{chat_id}/message_ttl','设置 X Chat 消息保留时长',
                                     XCHAT_SESSION,DM_WRITE,('chat_id','message_ttl_ms'),(),'updated'),
    'remove_chat_message_ttl': Mutation('POST','/2/chat/conversations/{chat_id}/message_ttl/remove','关闭 X Chat 消息自动消失',
                                        XCHAT_SESSION,DM_WRITE,('chat_id',),(),'deleted'),
    'set_chat_screen_capture': Mutation('PUT','/2/chat/conversations/{chat_id}/screen_capture','设置 X Chat 截屏规则',
                                        XCHAT_SESSION,DM_WRITE,('chat_id',),tuple(XCHAT_SCREEN_FLAGS),'chat_screen'),
    'set_chat_privacy': Mutation('PUT','/2/chat/settings','保存本号 X Chat 隐私设置',
                                 XCHAT_PREFERENCES,DM_WRITE,(),XCHAT_PRIVACY_FIELDS,'chat_privacy'),
    'reject_chat_join_requests': Mutation('POST','/2/chat/conversations/{chat_id}/join_requests/reject',
        '拒绝原 X Chat 入群申请',XCHAT_GROUP_ADMIN,DM_WRITE,('chat_id','user_ids'),(),'rejected'),
    'leave_chat_group': Mutation('POST','/2/chat/conversations/{chat_id}/members/remove','退出当前 X Chat 群',
        XCHAT_GROUP_ADMIN,DM_WRITE,('chat_id',),(),'removed'),
    'request_chat_admin': Mutation('POST','/2/chat/conversations/{chat_id}/admin_requests','申请成为群管理员',
                                   XCHAT_GROUP_ADMIN,DM_WRITE,('chat_id',),(),'requested'),
    'approve_chat_admin_request': Mutation('POST','/2/chat/conversations/{chat_id}/admin_requests/{user_id}/approve',
                                           '批准原群管理员申请',XCHAT_GROUP_ADMIN,DM_WRITE,('chat_id','user_id'),(),'approved'),
    'reject_chat_admin_request': Mutation('POST','/2/chat/conversations/{chat_id}/admin_requests/{user_id}/reject',
                                          '拒绝原群管理员申请',XCHAT_GROUP_ADMIN,DM_WRITE,('chat_id','user_id'),(),'rejected'),
    'add_chat_admins': Mutation('POST','/2/chat/conversations/{chat_id}/admins','添加群管理员',
                                XCHAT_GROUP_ADMIN,DM_WRITE,('chat_id','user_ids'),(),'added'),
    'remove_chat_admins': Mutation('POST','/2/chat/conversations/{chat_id}/admins/remove','移除群管理员',
                                   XCHAT_GROUP_ADMIN,DM_WRITE,('chat_id','user_ids'),(),'removed'),
    'set_chat_admin_settings': Mutation('PUT','/2/chat/conversations/{chat_id}/admin_settings','设置群成员操作权限',
                                        XCHAT_GROUP_ADMIN,DM_WRITE,('chat_id',),XCHAT_ADMIN_FLAGS,'updated'),
    'ensure_x_developer_account': Mutation('POST','/2/account','开通或取回当前 X 开发者账户',
        DEVELOPER_ACCOUNT,('developer.write',),(),(),'developer_account'),
    'terminate_x_stream_connections': Mutation('DELETE','/2/connections','终止所选 X 流连接',
        APP_STREAM_MANAGE,(),('app_binding_revision','stream_connection_ids'),(),'terminated_connections'),
    'terminate_x_stream_endpoint': Mutation('DELETE','/2/connections/{stream_endpoint}','终止 X 指定类型的流连接',
        APP_STREAM_MANAGE,(),('app_binding_revision','stream_endpoint'),(),'terminated_connections'),
    'terminate_all_x_stream_connections': Mutation('DELETE','/2/connections/all','终止应用的全部 X 流连接',
        APP_STREAM_MANAGE,(),('app_binding_revision',),(),'terminated_connections'),
    'cancel_x_compliance_job': Mutation('DELETE','/2/compliance/jobs/{compliance_job_id}',
        '撤销 X 开发者应用合规任务',APP_COMPLIANCE_MANAGE,(),
        ('app_binding_revision','compliance_job_id'),(),'job_status'),
    'update_x_project_bot': Mutation('PUT','/2/bots/{bot_id}','修改项目 Bot 资料',APP_BOT_MANAGE,
        (),('bot_id','bot_binding_revision'),BOT_UPDATE_FIELDS,'updated'),
    'delete_x_project_bot': Mutation('DELETE','/2/bots/{bot_id}','删除项目 Bot 账号',APP_BOT_MANAGE,
        (),('bot_id','bot_binding_revision'),(),'deleted'),
    'revoke_x_project_bot_token': Mutation('DELETE','/2/bots/{bot_id}/token','撤销项目 Bot 令牌',APP_BOT_MANAGE,
        (),('bot_id','bot_binding_revision'),(),'revoked'),
    'create_x_call_schedule': Mutation('POST','/2/calls/scheduled','新建 X 通话预约',CALL_SCHEDULE,CALL_WRITE,
        ('call_start_time',),tuple(k for k in CALL_SCHEDULE_OPTIONS if k!='call_start_time'),'call_schedule_id'),
    'update_x_call_schedule': Mutation('PUT','/2/calls/scheduled/{call_schedule_id}','修改 X 原通话预约',CALL_SCHEDULE,
        CALL_WRITE,('call_schedule_id',),CALL_SCHEDULE_OPTIONS,'updated'),
    'cancel_x_call_schedule': Mutation('DELETE','/2/calls/scheduled/{call_schedule_id}','取消 X 预约全部场次',CALL_SCHEDULE,
        CALL_WRITE,('call_schedule_id',),(),'cancelled'),
    'answer_x_call_schedule': Mutation('POST','/2/calls/scheduled/{call_schedule_id}/rsvp','回应 X 原通话邀请',CALL_SCHEDULE,
        CALL_WRITE,('call_schedule_id','call_rsvp'),(),'call_rsvp'),
    'create_community_note': Mutation('POST','/2/notes','提交 X 社群笔记',NOTES_WRITE,('tweet.write',),
        ('note_post_id','note_text','note_test_mode','note_classification','note_tags','note_trustworthy'),('note_media',),'note_id'),
    'evaluate_community_note': Mutation('POST','/2/notes/evaluate','评估 X 社群笔记草稿',NOTES_WRITE,('tweet.write',),
        ('note_post_id','note_text'),(),'note_score'),
    'delete_community_note': Mutation('DELETE','/2/notes/{note_id}','删除本号原 X 社群笔记',NOTES_WRITE,('tweet.write',),
        ('note_id','note_test_mode'),(),'deleted'),
    'set_reply_hidden': Mutation('PUT','/2/tweets/{tweet_id}/hidden','隐藏或恢复回复','reply_hidden',
                                 ('tweet.moderate.write',*BASE_READ),('tweet_id','hidden'),(),'hidden'),
}
def _route_pattern(route):
    path = (re.escape(route.path).replace(r'\{conversation_id\}', DM_CONVERSATION)
            .replace(r'\{chat_id\}', CHAT_ID).replace(r'\{broadcast_id\}', SPACE_ID).replace(r'\{source_id\}',r'[0-9]{19}')
            .replace(r'\{library_media_key\}',MEDIA_KEY)
            .replace(r'\{stream_endpoint\}', '(?:'+'|'.join(STREAM_ENDPOINTS)+')'))
    return re.compile(re.sub(r'\\\{[a-z_]+\\\}', ID_PATTERN, path))


PATHS = tuple((route.method, _route_pattern(route)) for route in MUTATIONS.values())
KIND = 'collection'
ID_FIELDS = frozenset(('tweet_id','folder_id','list_id','user_id','draft_id','quote_tweet_id','event_id','thumbnail_media_id','scheduled_broadcast_id','reply_to','message_id','call_schedule_id','note_id','note_post_id','compliance_job_id'))


def supports(method, path):
    return any(method == name and pattern.fullmatch(path) for name,pattern in PATHS)


def _inputs(operation, inputs):
    route = MUTATIONS[operation]
    if not set(route.required) <= inputs.keys() <= set(route.required + route.optional):
        raise WCEError('X_COLLECTION_INPUT_INVALID')
    if operation=='update_x_project_bot' and not any(k in inputs for k in BOT_UPDATE_FIELDS):
        raise WCEError('X_COLLECTION_INPUT_INVALID')
    if operation == 'update_list' and len(inputs) == 1:
        raise WCEError('X_COLLECTION_INPUT_INVALID')
    if operation == 'bookmark' and ('tweet_id' in inputs) == ('tweet_ids' in inputs):
        raise WCEError('X_COLLECTION_INPUT_INVALID')
    if operation=='create_post_draft':
        text=inputs.get('text','')
        if not isinstance(text,str) or len(text)>25000 or (not text.strip() and 'upload_attempt_ids' not in inputs):
            raise WCEError('X_COLLECTION_INPUT_INVALID')
    if route.family=='live_schedule' and 'scheduled_end_ms' in inputs:
        start,end=inputs['scheduled_start_ms'],inputs['scheduled_end_ms']
        if (not isinstance(start,str) or not isinstance(end,str) or not re.fullmatch(ID_PATTERN,start)
                or not re.fullmatch(ID_PATTERN,end)
                or (not (route.method=='PUT' and end=='0') and not 60_000<=int(end)-int(start)<=86_400_000)):
            raise WCEError('X_COLLECTION_INPUT_INVALID')
    if route.family==XCHAT_GROUP_ADMIN:
        if not isinstance(inputs['chat_id'],str) or not re.fullmatch(r'g[0-9]{1,19}',inputs['chat_id']):
            raise WCEError('X_COLLECTION_INPUT_INVALID')
        if operation=='set_chat_admin_settings' and len(inputs)==1:
            raise WCEError('X_COLLECTION_INPUT_INVALID')
    if operation=='update_x_call_schedule' and set(inputs)<= {'call_schedule_id','notify_invitees'}:
        raise WCEError('X_COLLECTION_INPUT_INVALID')
    if route.family==CALL_SCHEDULE and 'title' in inputs and (
            not isinstance(inputs['title'],str) or len(inputs['title'])>100):
        raise WCEError('X_COLLECTION_INPUT_INVALID')
    if operation=='accept_chat_request' and inputs['chat_id'].startswith('g'):
        raise WCEError('X_COLLECTION_INPUT_INVALID')
    if operation=='set_chat_screen_capture' and len(inputs)!=2:
        raise WCEError('X_COLLECTION_INPUT_INVALID')
    if route.family==XCHAT_PREFERENCES:
        selected=XCHAT_CALL_FIELDS&inputs.keys()
        if not inputs or selected and selected!=XCHAT_CALL_FIELDS:
            raise WCEError('X_CHAT_CALL_SETTINGS_INCOMPLETE')
    if operation=='update_x_library_media' and len(inputs)==1:
        raise WCEError('X_COLLECTION_INPUT_INVALID')
    if route.family==MEDIA_METADATA and len(inputs)==1:
        raise WCEError('X_COLLECTION_INPUT_INVALID')
    if operation=='update_live_broadcast' and (len(inputs)==1 or ('title' in inputs and not inputs['title'].strip())):
        raise WCEError('X_COLLECTION_INPUT_INVALID')
    if route.family in LIVE_MODERATION or route.family==LIVE_BROADCAST_MUTE:
        if (not re.fullmatch(POSITIVE_ID, inputs['user_id']) or ('message_id' in inputs and 'broadcast_id' not in inputs)
                or any(not re.fullmatch(POSITIVE_ID,inputs[key]) for key in ('end_at_ms','message_id') if key in inputs)):
            raise WCEError('X_COLLECTION_INPUT_INVALID')
    for key,value in inputs.items():
        if key in ID_FIELDS:
            identifier(value)
        elif key in ('source_id','broadcast_id','scheduled_start_ms','scheduled_end_ms','end_at_ms','message_id'):
            pattern={'source_id':r'[0-9]{19}','broadcast_id':SPACE_ID}.get(key,ID_PATTERN)
            if not isinstance(value,str) or not re.fullmatch(pattern,value):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key == 'region':
            if value not in SOURCE_REGIONS:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='live_chat_option':
            if type(value) is not int or not 0<=value<=6:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key == 'chat_option':
            if value not in tuple(map(str,range(7))):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key == 'source_name':
            if not isinstance(value,str) or not value.strip() or len(value)>256:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key == 'conversation_id':
            if not isinstance(value, str) or not re.fullmatch(DM_CONVERSATION, value):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key == 'user_ids':
            if not isinstance(value,list) or not 1<=len(value)<=100 or len(set(map(identifier,value)))!=len(value):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key == 'participant_ids':
            if (not isinstance(value, list) or not 2 <= len(value) <= 49
                    or len(set(map(identifier,value))) != len(value)):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='call_start_time':
            if _instant(value) is None:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='duration_minutes':
            if type(value) is not int or not 1<=value<=44640:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='invitee_ids':
            if not isinstance(value,list) or not 1<=len(value)<=25 or len(set(map(identifier,value)))!=len(value):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='notify_invitees':
            if type(value) is not bool:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='call_rsvp':
            if value not in CALL_RSVP:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='note_text':
            if (not isinstance(value,str) or not value.strip() or len(value)>8192
                    or operation=='create_community_note' and not re.search(r'https?://\S+',value)):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key in ('note_test_mode','note_trustworthy','note_media'):
            if type(value) is not bool:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='note_tags':
            if not isinstance(value,list) or any(v not in NOTE_TAGS for v in value) or len(set(value))!=len(value):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='note_classification':
            if value not in NOTE_CLASSIFICATIONS:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='live_message':
            if not isinstance(value,str) or not value.strip() or len(value)>140:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key == 'dm_text':
            if not isinstance(value, str) or not value.strip() or len(value) > 10000:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key == 'tweet_ids':
            if not isinstance(value,list) or not 1 <= len(value) <= 25 or len(set(map(identifier,value))) != len(value):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='chat_id':
            if not isinstance(value,str) or not re.fullmatch(CHAT_ID,value):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='message_ttl_ms':
            if not isinstance(value,str) or not re.fullmatch(POSITIVE_ID,value):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key in XCHAT_PRIVACY:
            if value not in XCHAT_PRIVACY[key]:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key in XCHAT_CALL_FIELDS or key in XCHAT_SCREEN_FLAGS or key in XCHAT_ADMIN_FLAGS or key=='always_allow_dms_from_subscribers':
            if type(value) is not bool:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='bot_id':
            identifier(value)
        elif key=='stream_connection_ids':
            if (not isinstance(value,list) or not 1<=len(value)<=100
                    or any(not isinstance(v,str) or not re.fullmatch(STREAM_CONNECTION_ID,v) for v in value)
                    or len(set(value))!=len(value)):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='stream_endpoint':
            if value not in STREAM_ENDPOINTS:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key in ('bot_binding_revision','app_binding_revision'):
            if not isinstance(value,str) or not re.fullmatch(r'[a-f0-9]{64}',value):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='bot_handle':
            if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9_]{5,15}',value):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='bot_display_name':
            if not isinstance(value,str) or not value.strip() or len(value)>50:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='bot_dm_permission':
            if value not in ('everyone','premium'):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key in LIBRARY_FIELDS:
            maximum={'library_title':70,'library_description':200}.get(key,512)
            if not isinstance(value,str) or len(value)>maximum:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='amplify_program_ids':
            if (not isinstance(value,list) or not 1<=len(value)<=100
                    or any(not isinstance(v,str) or not re.fullmatch(PROGRAM_ID,v) for v in value)
                    or len(set(value))!=len(value)):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='amplify_blocked_advertiser_ids':
            if not isinstance(value,list) or len(set(map(identifier,value)))!=len(value):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='amplify_promotion_ends_at':
            if _instant(value) is None:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='subtitle_language':
            if not isinstance(value,str) or not re.fullmatch(r'[A-Z]{2}',value):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='subtitle_display_name':
            if not isinstance(value,str) or not value.strip() or len(value)>128:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key in ('upload_attempt_id','library_add_attempt','video_upload_attempt_id','subtitle_upload_attempt_id'):
            if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',value):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key=='alt_text':
            if not isinstance(value,str) or len(value)>1000:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key == 'upload_attempt_ids':
            if (not isinstance(value,list) or not 1<=len(value)<=20
                    or any(not isinstance(v,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',v) for v in value)
                    or len(set(value))!=len(value)):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key == 'reply_settings':
            if value not in REPLY_SETTINGS:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif key in ('private','made_with_ai','paid_partnership','hidden','manual_publish','is_locked','available_for_replay','should_not_tweet','allow_download'):
            if type(value) is not bool:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        elif not isinstance(value,str) or (key=='name' and not 1<=len(value)<=25) or (key=='description' and len(value)>(4096 if route.family in LIVE_FAMILIES else 100)):
            raise WCEError('X_COLLECTION_INPUT_INVALID')
    return route


def _original_read(platform, account, access, key, target=None, cursor=None, *, extra_conversation_field=None, note_test_mode=None):
    route=READS[key]
    query=dict(FIELDS.get(route.kind,{}))
    if route.minimum:
        query['max_results']=100
    if cursor:query['pagination_token']=cursor
    if key=='list_details':
        query['expansions']='owner_id'
    if key=='scheduled_call':
        query['expansions']='organizer_id,invitees'
    if note_test_mode is not None:
        query['test_mode']='true' if note_test_mode else 'false'
    if extra_conversation_field:
        query['chat_conversation.fields']+=','+extra_conversation_field
    path=route.path.format(owner=account['profile']['id'],id=target,media_key=target)
    value=platform.api.request('GET',path,token=access,query=query,operations_read=True)
    page=_page(value,route,key,target,cursor,owner=account['profile']['id'])
    if key=='broadcast_chat_history' and any(row.get('broadcast_id') not in (None,target) for row in page['items']):
        raise WCEError('X_READ_RESOURCE_MISMATCH')
    return page


def _project_bot(platform, account, access, bot_id, *, required=True):
    page=_original_read(platform,account,access,'app_bots')
    if page['state']!='OBSERVED' or page.get('next_token'):
        raise WCEError('X_PROJECT_BOT_UNVERIFIED')
    choices=[row for row in page['items'] if row['id']==bot_id]
    if len(choices)>1 or required and not choices:
        raise WCEError('X_PROJECT_BOT_UNVERIFIED')
    return choices[0] if choices else None


def _active_app_streams(platform, account, access, endpoint):
    route=READS['app_stream_connections']
    query=FIELDS[route.kind]|{'status':'active','max_results':100}
    if endpoint:
        query['endpoints']=endpoint
    cursor=None
    seen=set()
    for _ in range(10):
        if cursor:
            query['pagination_token']=cursor
        value=platform.api.request('GET',route.path,token=access,query=query,operations_read=True)
        page=_page(value,route,'app_stream_connections',None,cursor,owner=account['profile']['id'])
        ids={row['id'] for row in page['items']}
        if (page['state']!='OBSERVED' or len(ids)!=len(page['items']) or seen & ids
                or endpoint and any(row.get('endpoint_name')!=endpoint for row in page['items'])):
            raise WCEError('X_APP_STREAM_SCOPE_UNVERIFIED')
        seen.update(ids)
        cursor=page.get('next_token')
        if not cursor:
            return seen
    raise WCEError('X_APP_STREAM_SCOPE_UNVERIFIED')


def _chat_privacy_inputs(inputs):
    payload={k:v for k,v in inputs.items() if k not in XCHAT_CALL_FIELDS}
    if XCHAT_CALL_FIELDS & inputs.keys():
        payload['av_settings']={key:inputs[key] for key in XCHAT_AV_FLAGS}
        payload['av_settings']['av_call_permissions']={key:inputs[key] for key in XCHAT_CALL_PERMISSION_FIELDS}
    return payload


def _matched_fields(observed,expected):
    missing=[]
    different=[]
    for key,value in expected.items():
        if key not in observed or observed[key] is None:
            missing.append(key)
        elif isinstance(value,dict) and isinstance(observed[key],dict):
            lacks,changes=_matched_fields(observed[key],value)
            missing.extend(f'{key}.{field}' for field in lacks)
            different.extend(f'{key}.{field}' for field in changes)
        elif type(observed[key]) is not type(value) or observed[key]!=value:
            different.append(key)
    return missing,different


def _ack(operation, inputs, route, value, owner, media=None):
    data=value.get('data')
    errors=value.get('errors',[])
    if operation=='bookmark' and 'tweet_ids' in inputs:
        if 'data' not in value:
            data=[]
        if not isinstance(data,list) or not isinstance(errors,list):
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        successes=[]
        for row in data:
            if not isinstance(row,dict) or row.get('bookmarked') is not True:
                raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
            successes.append(row.get('tweet_id'))
        if any(not isinstance(row,dict) for row in errors):
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        failures=[row.get('tweet_id') for row in errors]
        if not _bulk_matches(inputs['tweet_ids'],successes,failures):
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        return {'bookmarked_ids':successes,'failed_ids':failures}
    if not isinstance(data,dict) or errors:
        raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
    key=route.acknowledgement
    if route.family==APP_STREAM_MANAGE:
        succeeded,failed=data.get('successful_kills'),data.get('failed_kills')
        if type(succeeded) is not int or type(failed) is not int or min(succeeded,failed)<0:
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        outcome={'terminated_connections':succeeded,'failed_connections':failed}
        expected=set(inputs.get('stream_connection_ids',()))
        if expected and succeeded+failed!=len(expected):
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        if 'results' in data:
            results=data['results']
            if not isinstance(results,list):
                raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
            by_id={}
            for item in results:
                uid=item.get('uuid') if isinstance(item,dict) else None
                if (not isinstance(uid,str) or not re.fullmatch(STREAM_CONNECTION_ID,uid)
                        or uid in by_id or type(item.get('success')) is not bool):
                    raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
                by_id[uid]=item['success']
            if (sum(by_id.values())!=succeeded or len(by_id)-succeeded!=failed
                    or expected and expected!=by_id.keys()):
                raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
            if expected:
                outcome['results']=[{'id':uid,'terminated':by_id[uid]} for uid in inputs['stream_connection_ids']]
        return outcome
    if key=='job_status':
        if data.get('id')!=inputs['compliance_job_id'] or data.get('status')!='failed':
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        return {'id':data['id'],'job_status':'failed'}
    if key=='developer_account':
        target,created=data.get('account_id'),data.get('created')
        if (not isinstance(target,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',target)
                or type(created) is not bool):
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        return {'id':target,'created':created}
    if key=='note_id':
        return {'id':identifier(data.get('id'))}
    if key=='note_score':
        score=data.get('claim_opinion_score')
        if type(score) not in (int,float) or not isfinite(score):
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        return {'claim_opinion_score':score}
    if key=='subtitle':
        if (not media or data.get('id')!=media['id'] or data.get('media_category')!='TweetVideo'
                or not isinstance(data.get('associated_subtitles'),dict)):
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        return {'media_id':media['id'],'language_code':inputs['subtitle_language']}
    if key=='library_key':
        if not media or data.get('media_key')!=media['key']:
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        return {'media_key':media['key']}
    if key=='call_schedule_id':
        if data.get('organizer_id',owner)!=owner:
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        return {'id':identifier(data.get('id'))}
    if key=='call_rsvp':
        if data.get('response')!=inputs['call_rsvp']:
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        return {'response':data['response']}
    if key=='id':
        if data.get('name')!=inputs['name']:
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        return {'id':identifier(data.get('id')),'name':data['name']}
    if key in ('source','schedule'):
        provider_id = data.get('id' if key=='source' else 'broadcast_id')
        original = inputs.get('source_id' if key=='source' else 'broadcast_id')
        if (not isinstance(provider_id,str) or not re.fullmatch(r'[0-9]{19}' if key=='source' else SPACE_ID,provider_id)
                or (original is not None and original!=provider_id)
                or (operation=='create_live_source' and (not isinstance(data.get('stream_key'),str) or not data['stream_key']))):
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        result={'id':provider_id}
        if key=='schedule' and 'scheduled_broadcast_id' in data:
            scheduler=identifier(data['scheduled_broadcast_id'])
            if inputs.get('scheduled_broadcast_id',scheduler)!=scheduler:
                raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
            result['scheduled_broadcast_id']=scheduler
        return result
    if key == 'dm_event':
        event = data.get('dm_event_id')
        conversation = data.get('dm_conversation_id')
        if (not isinstance(event, str) or not re.fullmatch(ID_PATTERN, event)
                or not isinstance(conversation, str) or not re.fullmatch(DM_CONVERSATION, conversation)):
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        if ((operation == 'send_conversation_message' and conversation != inputs['conversation_id'])
                or (operation == 'send_direct_message'
                    and set(conversation.split('-')) != {owner, inputs['user_id']})
                or (operation == 'create_dm_group' and '-' in conversation)):
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        return {'dm_event_id': event, 'dm_conversation_id': conversation}
    if key=='draft_id':
        if data.get('text')!=inputs.get('text',''):
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        return {'id':identifier(data.get('id')),'text':data['text']}
    if key=='chat_screen':
        field=next(iter(XCHAT_SCREEN_FLAGS.keys()&inputs.keys()))
        if data.get(field) is not inputs[field]:
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        return {field:data[field]}
    if key=='chat_privacy':
        requested=_chat_privacy_inputs(inputs)
        missing,different=_matched_fields(data,requested)
        confirmed=sorted(key for key in requested if not any(
            field==key or field.startswith(key+'.') for field in missing))
        if different or not confirmed:
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        return {'confirmed_fields':confirmed}
    if key=='media_metadata':
        if data.get('id')!=media['id']:
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        associated=data.get('associated_metadata',{})
        if not isinstance(associated,dict):
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        requested={}
        if 'alt_text' in inputs:
            requested['alt_text']={'text':inputs['alt_text']}
        if 'allow_download' in inputs:
            requested['allow_download_status']={'allow_download':inputs['allow_download']}
        fields=[name for name in requested if name in associated]
        if any(not isinstance(associated[name],dict) or
               any(type(associated[name].get(k)) is not type(v) or associated[name][k]!=v for k,v in requested[name].items())
               for name in fields):
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        return {'id':media['id'],'media_key':media['key'],'confirmed_metadata_fields':fields}
    if key=='live_message':
        message=data.get('timestamp')
        if data.get('success') is not True or not isinstance(message,str) or not re.fullmatch(POSITIVE_ID,message):
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        return {'message_id':message,'broadcast_id':inputs['broadcast_id']}
    if key=='live_broadcast':
        ids=[data[name] for name in ('id','broadcast_id') if name in data]
        original=inputs.get('broadcast_id')
        state=data.get('state')
        expected='RUNNING' if operation in LIVE_START else 'ENDED' if operation=='end_live_broadcast' else None
        if (not ids or any(not isinstance(value,str) or not re.fullmatch(SPACE_ID,value) for value in ids)
                or len(set(ids))!=1 or original and ids[0]!=original or not isinstance(state,str)
                or expected and state.upper()!=expected):
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        result={'id':ids[0],'broadcast_state':state}
        share=data.get('share_url')
        if isinstance(share,str) and re.fullmatch(r'https://(?:www\.)?(?:x\.com|twitter\.com)/i/broadcasts/'
                                                  +re.escape(ids[0]),share):
            result['share_url']=share
        tweet=data.get('tweet_id')
        if isinstance(tweet,str) and re.fullmatch(POSITIVE_ID,tweet):
            result['announcement_post_id']=tweet
        return result
    if key=='moderator_user_ids':
        members=data.get(key)
        if (not isinstance(members,list) or len(members)>20
                or any(not isinstance(value,str) or not re.fullmatch(POSITIVE_ID,value) for value in members)
                or len(set(members))!=len(members)
                or (inputs['user_id'] in members) is not route.desired):
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        return {'is_moderator':route.desired}
    if key=='hidden':
        if data.get('hidden') is not inputs['hidden']:
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        return {'hidden':data['hidden'],'receipt_basis':'PLATFORM_ACK_ONLY'}
    if operation == 'follow_user':
        if (type(data.get('following')) is not bool or type(data.get('pending_follow')) is not bool
                or data['following'] == data['pending_follow']):
            raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
        return {k:data[k] for k in ('following','pending_follow')}
    if data.get(key) is not route.desired:
        raise WCEError('X_COLLECTION_ACK_UNVERIFIED')
    if operation=='repost':
        return {key:route.desired,'provider_post_id':identifier(data.get('rest_id'))}
    if operation in ('mute_live_chat_user','mute_user_in_one_broadcast') and 'message_id' in inputs:
        return {key:route.desired,'message_removal_readback':'UNVERIFIED'}
    return {key:route.desired}


def _bulk_matches(requested, successes, failures):
    if not isinstance(successes,list) or not isinstance(failures,list):
        return False
    combined=successes+failures
    return (len(combined)==len(requested) and all(isinstance(value,str) for value in combined)
            and set(combined)==set(requested) and successes==[value for value in requested if value in successes])


def _result_state(result):
    if result.get('pending_follow') is True:
        return 'PENDING_APPROVAL'
    if result.get('failed_ids'):
        return 'PARTIAL' if result.get('bookmarked_ids') else 'REJECTED'
    if result.get('failed_connections'):
        return 'PARTIAL' if result['terminated_connections'] else 'REJECTED'
    return 'SUCCEEDED'


def _chat_target(owner, value):
    if '-' not in value:
        if value==owner:
            raise WCEError('X_COLLECTION_OWNER_UNVERIFIED')
        return value
    a,b=value.split('-')
    if a==b or owner not in (a,b):
        raise WCEError('X_COLLECTION_OWNER_UNVERIFIED')
    return b if a==owner else a


def _lane(platform,cid,route,inputs,broadcaster=None,library_upload=None):
    # A bulk bookmark may overlap any single bookmark. Its uncertain receipt
    # must block subsequent writes in that account's bookmark collection.
    target=inputs.get('list_id') or inputs.get('draft_id') or inputs.get('call_schedule_id')
    if route.family in LIVE_FAMILIES:
        target = (None if route.method=='POST' else
                  inputs['source_id'] if route.family=='live_source' else inputs['broadcast_id'])
    if route.family == 'dm_send':
        if 'user_id' in inputs:
            target = sorted((cid.removeprefix('x-'), inputs['user_id']), key=int)
        elif 'participant_ids' in inputs:
            target = sorted(inputs['participant_ids'], key=int)
        else:
            conversation = inputs['conversation_id']
            target = sorted(conversation.split('-'), key=int) if '-' in conversation else conversation
    if route.family == 'dm_delete':
        target = inputs['event_id']
    if route.family==XCHAT_SESSION:
        effect=('typing' if route.path.endswith('/typing') else 'ttl' if '/message_ttl' in route.path
                else 'conversation_lifecycle' if route.acknowledgement in ('accepted','deleted')
                else route.acknowledgement)
        target=(_chat_target(cid.removeprefix('x-'),inputs['chat_id']),effect)
    if route.family==XCHAT_GROUP_ADMIN:
        target=(inputs['chat_id'],'invite' if route.path.endswith('/invite/disable')
                else 'settings' if 'admin_settings' in route.path else 'membership')
    if route.family==NOTES_WRITE:
        target=(inputs.get('note_post_id') or inputs.get('note_id'), inputs.get('note_test_mode'))
    if route.family==DM_BLOCK:
        target=inputs['user_id']
    if route.family==MEDIA_METADATA:
        target=inputs['upload_attempt_id']
    if route.family==MEDIA_LIBRARY:
        target=library_upload
    if route.family==MEDIA_CAPTIONS:
        target=(inputs['video_upload_attempt_id'],inputs['subtitle_language'])
    if route.family==AMPLIFY_POST:
        target=inputs['tweet_id']
    if route.family==LIVE_MESSAGES:
        target=inputs['broadcast_id']
    if route.family==LIVE_BROADCAST:
        target=inputs.get('broadcast_id') or inputs['source_id']
    if route.family in LIVE_MODERATION:
        target=(broadcaster or cid.removeprefix('x-'),inputs['user_id'])
    if route.family==LIVE_BROADCAST_MUTE:
        target=(inputs['broadcast_id'],inputs['user_id'])
    if route.family in RELATION_FAMILIES:
        target = inputs['user_id']
    if route.family in ('post','like','repost','reply_hidden'):
        target=inputs['tweet_id']
    return platform.root/(fingerprint([cid,'collection-lane',route.family,target])+'.json')


def _project(receipt):
    output={key:receipt[key] for key in ('connection_id','attempt_id','operation','state','created_at',
            'input','result','error','readback') if key in receipt}
    requested=receipt.get('input',{}).get('tweet_ids')
    if receipt.get('operation')=='delete_post_draft' and receipt.get('result',{}).get('deleted') is True:
        output['result']=receipt['result']|{'receipt_basis':'PLATFORM_ACK_ONLY'}
    if receipt.get('operation')!='bookmark' or not requested:
        return output
    result=receipt.get('result',{})
    successes=result.get('bookmarked_ids')
    failures=result.get('failed_ids')
    if _bulk_matches(requested,successes,failures):
        output['state']=_result_state(result)
    else:
        if 'result' in receipt:
            output.update(state='RESULT_UNKNOWN',error='X_COLLECTION_ACK_UNVERIFIED')
        successes,failures=[],[]
    output['result']={'bookmarked_ids':successes,'failed_ids':failures,
                      'items':[{'tweet_id':value,'state':('BOOKMARKED' if value in successes else
                               'FAILED' if value in failures else 'UNVERIFIED')} for value in requested]}
    return output


def submit(platform, cid, attempt_id, operation, inputs):
    route=_inputs(operation,inputs)
    platform._connection(cid)
    with locked(platform.root/'connection.lock'):
        state=platform._load()
        account=platform._connection(cid,state)
        path, original=platform._receipt(cid,KIND,attempt_id)
        intent=fingerprint([operation,inputs])
        if original is not None:
            if original['fingerprint']!=intent:raise WCEError('X_ATTEMPT_CONFLICT')
            return _project(original)
        block_nonpublication()
        app_scope=None
        if route.family in APP_MANAGEMENT:
            binding_key='bot_binding_revision' if route.family==APP_BOT_MANAGE else 'app_binding_revision'
            if inputs[binding_key]!=platform._binding_revision(account):
                raise WCEError('X_HOME_BINDING_CHANGED')
            app_scope=platform.app_access.scope(account)
        needed=set(route.scopes)|({'list.read'} if route.owned else set())
        if operation=='bookmark' and 'folder_id' in inputs:
            needed.add('bookmark.read')
        if route.family in (XCHAT_SESSION,XCHAT_GROUP_ADMIN):
            needed.update(READS['chat_conversation'].scopes)
        if route.family==CALL_SCHEDULE and operation!='create_x_call_schedule':
            needed.update(READS['scheduled_call'].scopes)
        if route.family==NOTES_WRITE and operation!='evaluate_community_note':
            needed.add('tweet.read')
        if route.family==AMPLIFY_POST:
            needed.update(('media.library.read',*BASE_READ))
        if not needed.issubset(account['scope']):
            raise WCEError('X_COLLECTION_SCOPE_REQUIRED')
        broadcaster=None
        access=platform._access(state,cid) if route.family in LIVE_MODERATION and 'broadcast_id' in inputs else None
        if route.family in LIVE_MODERATION:
            broadcaster=account['profile']['id']
            if access is not None:
                broadcast=_original_read(platform,account,access,'broadcast_by_id',inputs['broadcast_id'])['items'][0]
                broadcaster=broadcast.get('twitter_user_id')
                if (not broadcaster or not re.fullmatch(POSITIVE_ID,broadcaster)
                        or broadcast.get('state','').upper()!='RUNNING'):
                    raise WCEError('X_COLLECTION_LIVE_BROADCAST_UNVERIFIED')
            if broadcaster==inputs['user_id'] or ('end_at_ms' in inputs and int(inputs['end_at_ms'])<=platform.clock()*1000):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
        library_upload=None
        library_key=None
        if route.family==MEDIA_LIBRARY:
            if operation=='add_x_library_media':
                library_upload=inputs['upload_attempt_id']
                _,upload=platform._receipt(cid,'upload',library_upload)
                asset=upload.get('result',{}) if upload else {}
                expires=asset.get('expires_at')
                if (not upload or upload['state']!='SUCCEEDED'
                        or platform._receipt_scope(state,cid,upload)!=account['credential_scope']
                        or upload.get('media_category')=='subtitles'
                        or type(expires) not in (float,int) or expires<=platform.clock()):
                    raise WCEError('X_MEDIA_NOT_AVAILABLE')
                library_key=asset.get('media_key')
            else:
                _,added=platform._receipt(cid,KIND,inputs['library_add_attempt'])
                if (not added or added['operation']!='add_x_library_media' or added['state']!='SUCCEEDED'
                        or added.get('application_scope')!=account['credential_scope']):
                    raise WCEError('X_LIBRARY_SOURCE_UNVERIFIED')
                library_upload=added['input']['upload_attempt_id']
                library_key=added.get('result',{}).get('media_key')
            if not isinstance(library_key,str) or not re.fullmatch(MEDIA_KEY,library_key):
                raise WCEError('X_LIBRARY_SOURCE_UNVERIFIED')
        lane=(platform.root/(fingerprint([app_scope,route.family,inputs.get('bot_id',inputs.get('compliance_job_id'))])+'.json')
              if app_scope else _lane(platform,cid,route,inputs,broadcaster,library_upload))
        pointer=read_metadata(lane)
        if pointer is not None:
            pending_cid=pointer.get('connection_id',cid) if app_scope else cid
            _,pending=platform._receipt(pending_cid,KIND,pointer['attempt_id'])
            if pending is None:raise WCEError('X_COLLECTION_LANE_UNAVAILABLE')
            if _project(pending)['state']=='RESULT_UNKNOWN' and (
                    not app_scope or pending.get('readback',{}).get('state')!='MATCHED'):
                if pending_cid!=cid:
                    pending_error={APP_BOT_MANAGE:'X_PROJECT_BOT_OPERATION_PENDING',
                                   APP_STREAM_MANAGE:'X_APP_STREAM_OPERATION_PENDING',
                                   APP_COMPLIANCE_MANAGE:'X_APP_COMPLIANCE_OPERATION_PENDING'}
                    raise WCEError(pending_error[route.family])
                return {'state':'ORIGINAL_UNKNOWN','attempt_id':pending['attempt_id'],
                        'operation':pending['operation'],'connection_id':cid}
            if route.family==MEDIA_LIBRARY and pending['state']=='SUCCEEDED':
                removed=pending['operation']=='remove_x_library_media'
                if operation=='add_x_library_media' and not removed:
                    raise WCEError('X_LIBRARY_ALREADY_ADDED')
                if operation!='add_x_library_media' and (
                        removed or pending.get('library_add_attempt')!=inputs['library_add_attempt']):
                    raise WCEError('X_LIBRARY_SOURCE_UNVERIFIED')
        active_streams=None
        if app_scope:
            access=platform.app_access.token(account)
            if route.family==APP_BOT_MANAGE:
                _project_bot(platform,account,access,inputs['bot_id'])
            elif route.family==APP_COMPLIANCE_MANAGE:
                job=_original_read(platform,account,access,'app_compliance_job',inputs['compliance_job_id'])['items'][0]
                if job.get('status') not in ('created','in_progress'):
                    raise WCEError('X_APP_COMPLIANCE_JOB_NOT_CANCELLABLE')
            else:
                active_streams=_active_app_streams(platform,account,access,inputs.get('stream_endpoint'))
                selected=inputs.get('stream_connection_ids')
                if not active_streams or selected and not set(selected)<=active_streams:
                    raise WCEError('X_APP_STREAM_SCOPE_UNVERIFIED')
                if selected:
                    active_streams=set(selected)
        elif access is None:
            access=platform._access(state,cid)
        if route.owned:
            detail=_original_read(platform,account,access,'list_details',inputs['list_id'])['items'][0]
            if detail.get('owner_id')!=account['profile']['id']:
                raise WCEError('X_COLLECTION_OWNER_UNVERIFIED')
        if operation=='bookmark' and 'folder_id' in inputs:
            seen=_presence(platform,account,access,'my_bookmark_folders',{inputs['folder_id']})
            if seen[inputs['folder_id']] is not True:
                raise WCEError('X_COLLECTION_OWNER_UNVERIFIED')
        if operation=='delete_post':
            source=_original_read(platform,account,access,'post_by_id',inputs['tweet_id'])['items'][0]
            if source.get('author_id')!=account['profile']['id']:
                raise WCEError('X_COLLECTION_OWNER_UNVERIFIED')
        if (route.family in RELATION_FAMILIES or route.family==DM_BLOCK) and inputs['user_id']==account['profile']['id']:
            raise WCEError('X_COLLECTION_INPUT_INVALID')
        if operation in DM_SEND:
            owner = account['profile']['id']
            if (owner == inputs.get('user_id') or owner in inputs.get('participant_ids', ())
                    or ('-' in inputs.get('conversation_id','') and owner not in inputs['conversation_id'].split('-'))):
                raise WCEError('X_COLLECTION_OWNER_UNVERIFIED')
        if operation == 'delete_dm_event':
            _original_read(platform,account,access,'dm_event',inputs['event_id'])
        if operation=='set_reply_hidden':
            _owned_conversation(platform,account,access,inputs['tweet_id'])
        if operation=='delete_post_draft':
            seen=_presence(platform,account,access,'my_post_drafts',{inputs['draft_id']})
            if seen[inputs['draft_id']] is not True:
                raise WCEError('X_COLLECTION_OWNER_UNVERIFIED')
        if route.family in LIVE_FAMILIES:
            if 'scheduled_start_ms' in inputs and int(inputs['scheduled_start_ms'])<=platform.clock()*1000:
                raise WCEError('X_COLLECTION_INPUT_INVALID')
            if (route.family=='live_source' and route.method!='POST') or (route.family=='live_schedule' and 'source_id' in inputs):
                _original_read(platform,account,access,'broadcast_source_by_id',inputs['source_id'])
            if route.family=='live_schedule' and route.method!='POST':
                schedule=_original_read(platform,account,access,'scheduled_broadcast_by_id',inputs['broadcast_id'])['items'][0]
                if route.method=='PUT' and (schedule.get('scheduled_broadcast_id')!=inputs['scheduled_broadcast_id']
                                              or schedule.get('state') not in ('Created','Scheduled')):
                    raise WCEError('X_COLLECTION_LIVE_SCHEDULE_CHANGED')
        if route.family==LIVE_BROADCAST:
            if operation=='start_live_broadcast':
                _original_read(platform,account,access,'broadcast_source_by_id',inputs['source_id'])
            elif operation=='start_scheduled_live':
                scheduled=_original_read(platform,account,access,'scheduled_broadcast_by_id',inputs['broadcast_id'])['items'][0]
                source=scheduled.get('source_id','')
                if (scheduled.get('manual_publish') is not True or scheduled.get('state') not in ('Created','Scheduled')
                        or not re.fullmatch(r'[0-9]{19}',source)):
                    raise WCEError('X_COLLECTION_LIVE_SCHEDULE_CHANGED')
                active=_original_read(platform,account,access,'broadcast_source_by_id',source)['items'][0]
                if active.get('is_stream_active') is not True:
                    raise WCEError('X_COLLECTION_LIVE_SOURCE_INACTIVE')
            else:
                current=_original_read(platform,account,access,'broadcast_by_id',inputs['broadcast_id'])['items'][0]
                if current.get('twitter_user_id')!=account['profile']['id']:
                    raise WCEError('X_COLLECTION_OWNER_UNVERIFIED')
                state=current.get('state','').upper()
                if ((operation=='end_live_broadcast' and state!='RUNNING')
                        or (operation=='delete_live_broadcast' and state not in
                            ('ENDED','TIMED_OUT','SCHEDULED','CREATED','NOT_STARTED'))):
                    raise WCEError('X_COLLECTION_LIVE_STATE_CHANGED')
        if route.family in (LIVE_MESSAGES,LIVE_BROADCAST_MUTE):
            current=_original_read(platform,account,access,'broadcast_by_id',inputs['broadcast_id'])['items'][0]
            if current.get('state','').upper()!='RUNNING':
                raise WCEError('X_COLLECTION_LIVE_BROADCAST_UNVERIFIED')
            if route.family==LIVE_BROADCAST_MUTE:
                owner=account['profile']['id']
                if current.get('twitter_user_id')!=owner:
                    raise WCEError('X_COLLECTION_OWNER_UNVERIFIED')
                if (inputs['user_id']==owner or 'end_at_ms' in inputs
                        and int(inputs['end_at_ms'])<=platform.clock()*1000):
                    raise WCEError('X_COLLECTION_INPUT_INVALID')
        source=inputs
        if route.family==AMPLIFY_POST:
            owner=account['profile']['id']
            post=inputs['tweet_id']
            raw=platform.api.request('GET',f'/2/tweets/{post}',token=access,operations_read=True,
                query={'post.fields':'id,attachments','expansions':'author_id,attachments.media_keys',
                       'media.fields':'media_key,type'})
            row=raw.get('data') or {}
            attachments=row.get('attachments') if isinstance(row,dict) else None
            attached=attachments.get('media_keys',[]) if isinstance(attachments,dict) else []
            includes=raw.get('includes')
            media=includes.get('media',[]) if isinstance(includes,dict) else []
            if (raw.get('errors') or not isinstance(row,dict) or row.get('id')!=post or row.get('author_id')!=owner
                    or not isinstance(attached,list) or not isinstance(media,list)
                    or not any(isinstance(item,dict) and item.get('type')=='video' and item.get('media_key') in attached
                               for item in media)):
                raise WCEError('X_AMPLIFY_VIDEO_UNVERIFIED')
            if ('amplify_promotion_ends_at' in inputs
                    and _instant(inputs['amplify_promotion_ends_at']).timestamp()<=platform.clock()):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
            for program in inputs['amplify_program_ids']:
                known=_original_read(platform,account,access,'amplify_program',program)['items'][0]
                if known['state']!='active' or owner not in known['publisher_ids']:
                    raise WCEError('X_AMPLIFY_PROGRAM_UNVERIFIED')
        if operation in ('create_community_note','delete_community_note'):
            creating=operation=='create_community_note'
            target=inputs['note_post_id' if creating else 'note_id']
            available=_presence(platform,account,access,'notes_eligible_posts' if creating else 'notes_written',
                {target},match=lambda _:True,note_test_mode=inputs['note_test_mode'])
            if available[target] is not True:
                raise WCEError('X_NOTE_ORIGINAL_UNVERIFIED')
        if route.family==CALL_SCHEDULE:
            owner=account['profile']['id']
            if ('call_start_time' in inputs and _instant(inputs['call_start_time']).timestamp()<=platform.clock()
                    or owner in inputs.get('invitee_ids',[])):
                raise WCEError('X_COLLECTION_INPUT_INVALID')
            if operation!='create_x_call_schedule':
                event=_original_read(platform,account,access,'scheduled_call',inputs['call_schedule_id'])['items'][0]
                permitted=(owner in event.get('invitees',{}) if operation=='answer_x_call_schedule'
                           else event.get('organizer_id')==owner)
                if not permitted or event.get('calendar')!='x':
                    raise WCEError('X_COLLECTION_OWNER_UNVERIFIED')
        if route.family==XCHAT_SESSION:
            peer=_chat_target(account['profile']['id'],inputs['chat_id'])
            if operation=='accept_chat_request':
                request=_original_read(platform,account,access,'chat_message_request',peer)['items'][0]
                if request.get('participant_id')!=peer or request.get('message_request_state')!='received':
                    raise WCEError('X_CHAT_REQUEST_CHANGED')
            else:
                chat=_original_read(platform,account,access,'chat_conversation',peer)['items'][0]
            if operation=='set_chat_screen_capture' and peer.startswith('g') and account['profile']['id'] not in chat.get('admin_ids',[]):
                raise WCEError('X_CHAT_ADMIN_UNVERIFIED')
            source=inputs|{'chat_id':peer}
        if route.family==XCHAT_GROUP_ADMIN:
            group=inputs['chat_id']
            owner=account['profile']['id']
            detail_field={'disable_chat_invite':'invite','reject_chat_join_requests':'pending_member_ids'}.get(operation)
            chat=_original_read(platform,account,access,'chat_conversation',group,
                                extra_conversation_field=detail_field)['items'][0]
            members=set(chat.get('member_ids',[]))
            admins=set(chat.get('admin_ids',[]))
            if owner not in members or operation!='leave_chat_group' and 'admin_ids' not in chat:
                raise WCEError('X_CHAT_GROUP_MEMBERSHIP_UNVERIFIED')
            if operation=='request_chat_admin':
                if owner in admins:
                    raise WCEError('X_CHAT_ADMIN_TARGET_CHANGED')
            elif operation!='leave_chat_group' and owner not in admins:
                raise WCEError('X_CHAT_ADMIN_UNVERIFIED')
            if operation=='disable_chat_invite' and chat.get('invite_active') is not True:
                raise WCEError('X_CHAT_INVITE_UNVERIFIED')
            if operation in XCHAT_ADMIN_DECISIONS:
                user=inputs['user_id']
                request=_presence(platform,account,access,'chat_group_admin_requests',{user},group,match=lambda _:True)
                if user not in members or user in admins or request[user] is not True:
                    raise WCEError('X_CHAT_ADMIN_TARGET_CHANGED')
            if 'user_ids' in inputs:
                if operation=='reject_chat_join_requests':
                    permitted=set(chat.get('pending_member_ids',[]))-members
                else:
                    permitted=admins if operation=='remove_chat_admins' else members-admins
                if not set(inputs['user_ids'])<=permitted:
                    raise WCEError('X_CHAT_ADMIN_TARGET_CHANGED')
        if route.family==MEDIA_LIBRARY:
            source=source|{'library_media_key':library_key}
        endpoint=route.path.format(owner=account['profile']['id'],**source)
        body={key:value for key,value in inputs.items() if '{'+key+'}' not in route.path}
        if route.family==APP_BOT_MANAGE:
            body={key.removeprefix('bot_'):inputs[key] for key in BOT_UPDATE_FIELDS if key in inputs}
        if operation=='terminate_x_stream_connections':
            body={'uuids':inputs['stream_connection_ids']}
        if route.family==AMPLIFY_POST:
            body={'post_id':inputs['tweet_id'],
                  **{k.removeprefix('amplify_'):v for k,v in inputs.items() if k.startswith('amplify_')}}
        if route.family==MEDIA_LIBRARY:
            body={k.removeprefix('library_'):inputs[k] for k in LIBRARY_FIELDS if k in inputs}
            if operation=='add_x_library_media':
                body['media_key']=library_key
        if route.family==CALL_SCHEDULE:
            if 'call_start_time' in body:
                body['start_time']=body.pop('call_start_time')
            if 'call_rsvp' in body:
                body['response']=body.pop('call_rsvp')
        if operation=='leave_chat_group':
            body={'user_ids':[account['profile']['id']]}
        if route.family in RELATION_FAMILIES and route.method == 'POST':
            body = {'target_user_id': inputs['user_id']}
        if route.family==XCHAT_PREFERENCES:
            body=_chat_privacy_inputs(inputs)
        if 'live_chat_option' in body:
            body['chat_option']=body.pop('live_chat_option')
        if operation=='end_live_broadcast':
            body={'state':'END'}
        if 'source_name' in body:
            body['name']=body.pop('source_name')
        stored = {k:v for k,v in inputs.items() if k!=binding_key} if app_scope else inputs
        if operation in ('create_community_note','evaluate_community_note'):
            stored={k:v for k,v in inputs.items() if k!='note_text'}
            stored['note_text_sha256']=fingerprint(inputs['note_text'])
            if operation=='evaluate_community_note':
                body={'post_id':inputs['note_post_id'],'note_text':inputs['note_text']}
            else:
                info={'text':inputs['note_text'],'classification':inputs['note_classification'],
                      'misleading_tags':inputs['note_tags'],'trustworthy_sources':inputs['note_trustworthy']}
                if 'note_media' in inputs:
                    info['is_media_note']=inputs['note_media']
                body={'post_id':inputs['note_post_id'],'test_mode':inputs['note_test_mode'],'info':info}
        if operation=='send_live_chat_message':
            stored={k:v for k,v in inputs.items() if k!='live_message'}
            stored['text_sha256']=fingerprint(inputs['live_message'])
            body['text']=body.pop('live_message')
        if operation in DM_SEND:
            stored = {k:v for k,v in inputs.items() if k!='dm_text'}
            stored['text_sha256'] = fingerprint(inputs['dm_text'])
            body = {'text': inputs['dm_text']}
            if operation == 'create_dm_group':
                body = {'message': body, 'conversation_type': 'Group', 'participant_ids': inputs['participant_ids']}
        media_ids=[]
        attached={'key':library_key} if route.family==MEDIA_LIBRARY else None
        if route.family==MEDIA_CAPTIONS:
            def own_media(key,category):
                _,original=platform._receipt(cid,'upload',inputs[key])
                if (not original or original['state']!='SUCCEEDED' or original.get('media_category')!=category
                        or platform._receipt_scope(state,cid,original)!=account['credential_scope']
                        or original['result']['expires_at']<=platform.clock()):
                    raise WCEError('X_MEDIA_NOT_AVAILABLE')
                return identifier(original['result']['media_id'])
            video=own_media('video_upload_attempt_id','tweet_video')
            attached={'id':video}
            body={'id':video,'media_category':'TweetVideo'}
            if operation=='attach_x_media_subtitle':
                caption=own_media('subtitle_upload_attempt_id','subtitles')
                body['subtitles']={'id':caption,'language_code':inputs['subtitle_language'],
                                   'display_name':inputs['subtitle_display_name']}
            else:
                body['language_code']=inputs['subtitle_language']
        if route.family==MEDIA_METADATA:
            _,source=platform._receipt(cid,'upload',inputs['upload_attempt_id'])
            if (not source or source.get('state')!='SUCCEEDED' or source.get('media_category')=='subtitles'
                    or platform._receipt_scope(state,cid,source)!=account['credential_scope']):
                raise WCEError('X_MEDIA_NOT_AVAILABLE')
            asset=source.get('result',{})
            media_key=asset.get('media_key')
            deadline=asset.get('expires_at')
            if (not isinstance(media_key,str) or not re.fullmatch(MEDIA_KEY,media_key)
                    or type(deadline) not in (float,int) or not deadline>platform.clock()):
                raise WCEError('X_MEDIA_NOT_AVAILABLE')
            attached={'id':identifier(asset.get('media_id')),'key':media_key}
            metadata={}
            if 'alt_text' in inputs:
                metadata['alt_text']={'text':inputs['alt_text']}
            if 'allow_download' in inputs:
                metadata['allow_download_status']={'allow_download':inputs['allow_download']}
            body={'id':attached['id'],'metadata':metadata}
        if operation=='create_post_draft' and 'upload_attempt_ids' in body:
            uploads=[platform._receipt(cid,'upload',key)[1] for key in body.pop('upload_attempt_ids')]
            if any(not row or row['state']!='SUCCEEDED' or row.get('media_category')=='subtitles'
                   or platform._receipt_scope(state,cid,row)!=account['credential_scope']
                   or row['result']['expires_at']<=platform.clock() for row in uploads):
                raise WCEError('X_MEDIA_NOT_AVAILABLE')
            media_ids=[identifier(row['result']['media_id']) for row in uploads]
            if len(set(media_ids))!=len(media_ids):
                raise WCEError('X_MEDIA_COMBINATION_INVALID')
            body['media']={'media_ids':media_ids}
        receipt={'connection_id':cid,'attempt_id':attempt_id,'kind':KIND,'operation':operation,
                 'state':'RESULT_UNKNOWN','fingerprint':intent,'input':stored,'created_at':platform.clock(),
                 'application_scope':account['credential_scope']}
        if route.family==APP_COMPLIANCE_MANAGE:
            receipt['project_scope']=app_scope
        if active_streams is not None:
            receipt['original_stream_ids']=sorted(active_streams)
        if broadcaster is not None:
            receipt['broadcaster_id']=broadcaster
        if attached is not None:
            receipt['media_ref']=attached
        if route.family==MEDIA_LIBRARY:
            receipt['library_add_attempt']=inputs.get('library_add_attempt',attempt_id)
        atomic_write(path,receipt,maximum=None)
        atomic_write(lane,{'attempt_id':attempt_id,**({'connection_id':cid} if app_scope else {})})
        def send(token):
            send_body=(body if route.method!='DELETE' and operation not in BODYLESS_COLLECTIONS
                       or operation in ('remove_x_library_media','remove_x_media_subtitle','terminate_x_stream_connections') else None)
            value=platform.api.request(route.method,endpoint,token=token,body=send_body,collection_write=True)
            result=_ack(operation,inputs,route,value,account['profile']['id'],attached)
            return result|{'media_ids':media_ids} if media_ids else result
        receipt=platform._send_receipt(path,receipt,send,access,result_state=_result_state)
        return _project(receipt)


def _presence(platform,account,access,key,targets,resource=None,match=None,*,note_test_mode=None):
    observed={target:None for target in targets}
    seen=set()
    cursor=None
    scanned=set()
    complete=True
    for _ in range(5):
        page=_original_read(platform,account,access,key,resource,cursor,note_test_mode=note_test_mode)
        for row in page['items']:
            if row['id'] in observed:
                seen.add(row['id'])
                value=match(row) if match is not None else True
                observed[row['id']]=None if match is not None and value is True and page['state']!='OBSERVED' else value
        if seen==targets:
            break
        cursor=page['next_token']
        complete=complete and page['state']=='OBSERVED' and page.get('pagination')!='UNREPORTED'
        if not cursor:
            if complete:
                for target in targets-seen:
                    observed[target]=False
            break
        if cursor in scanned:
            break
        scanned.add(cursor)
    return observed


def _draft_matches(row, inputs, result):
    incomplete=set(row.get('incomplete_fields',[]))
    if (row['text']!=inputs.get('text','') or row.get('reply_to_post_id') or row.get('thread_length',1)>1
            or row.get('tagged_user_ids')):
        return False
    expected_media=result.get('media_ids',[])
    if 'media_ids' in row and row['media_ids']!=expected_media:
        return False
    if expected_media and 'media_ids' not in row:
        incomplete.add('media')
    quote=inputs.get('quote_tweet_id')
    if 'quote_tweet_id' in row and row['quote_tweet_id']!=quote:
        return False
    if quote is not None and 'quote_tweet_id' not in row:
        incomplete.add('quote_tweet_id')
    for field in ('paid_partnership','made_with_ai'):
        if field in row and row[field]!=inputs.get(field,False):
            return False
        if field in inputs and field not in row:
            incomplete.add(field)
    return None if incomplete or 'reply_settings' in inputs else True


def _owned_conversation(platform, account, access, reply_id):
    value=platform.api.request('GET',f'/2/tweets/{reply_id}',token=access,
                               query={'post.fields':'id,text,conversation_id','expansions':'referenced_posts'},
                               operations_read=True)
    _page(value,READS['post_by_id'],'post_by_id',reply_id,None)
    reply=value['data']
    refs=reply.get('referenced_posts')
    root=reply.get('conversation_id')
    if (not isinstance(root,str) or not re.fullmatch(ID_PATTERN,root) or root==reply_id
            or not isinstance(refs,list) or not any(isinstance(ref,dict) and ref.get('type')=='replied_to'
                                                     and isinstance(ref.get('id'),str)
                                                     and re.fullmatch(ID_PATTERN,ref['id'])
                                                     for ref in refs)):
        raise WCEError('X_COLLECTION_OWNER_UNVERIFIED')
    original=_original_read(platform,account,access,'post_by_id',root)['items'][0]
    if original.get('author_id')!=account['profile']['id']:
        raise WCEError('X_COLLECTION_OWNER_UNVERIFIED')


def _verify_live(platform, account, access, operation, inputs, result, route):
    source=route.family=='live_source'
    key='broadcast_source_by_id' if source else 'scheduled_broadcast_by_id'
    target=inputs.get('source_id' if source else 'broadcast_id') if route.method!='POST' else result.get('id')
    if not target:
        return {'state':'NO_PROVIDER_ID'}
    try:
        item=_original_read(platform,account,access,key,target)['items'][0]
    except WCEError as error:
        if error.code=='X_READ_RESOURCE_UNAVAILABLE':
            return {'state':'NOT_VISIBLE','item_id':target}
        raise
    if route.method=='DELETE':
        return {'state':'DIFFERENT','item_id':target}
    if source:
        expected={'name':inputs['source_name']}
        if 'region' in inputs:
            expected['region']='us-west-2' if inputs['region'].startswith('us-west') else 'us-east-1'
    else:
        expected={k:v for k,v in inputs.items() if k!='broadcast_id'}
        # A missing end is also the documented open-ended response shape.
        if expected.get('scheduled_end_ms')=='0' and 'scheduled_end_ms' not in item:
            expected.pop('scheduled_end_ms')
        if result.get('scheduled_broadcast_id'):
            expected['scheduled_broadcast_id']=result['scheduled_broadcast_id']
    if any(key in item and item[key]!=value for key,value in expected.items()):
        state='DIFFERENT'
    elif not expected.keys()<=item.keys():
        state='UNVERIFIED'
    else:
        state='MATCHED'
    return {'state':state,'item_id':target}


def _verify(platform, account, access, receipt):
    operation=receipt['operation']
    route=MUTATIONS[operation]
    inputs=receipt['input']
    result=receipt.get('result',{})
    if route.family in LIVE_FAMILIES:
        return _verify_live(platform,account,access,operation,inputs,result,route)
    if route.family==AMPLIFY_POST:
        target=inputs['tweet_id']
        def match(row):
            until=inputs.get('amplify_promotion_ends_at')
            if until is None:
                return True
            expiry=row.get('promotion_ends_at')
            return None if expiry is None else _instant(expiry)==_instant(until)
        seen={program:_presence(platform,account,access,'amplify_program_posts',{target},program,match=match)[target]
              for program in inputs['amplify_program_ids']}
        state='DIFFERENT' if False in seen.values() else 'UNVERIFIED' if None in seen.values() else 'MATCHED'
        # The posts endpoint does not expose blocked advertiser settings.
        if state=='MATCHED' and 'amplify_blocked_advertiser_ids' in inputs:
            state='UNVERIFIED'
        return {'state':state,'item_id':target,'programs':seen}
    if route.family==DEVELOPER_ACCOUNT:
        observed=_original_read(platform,account,access,'developer_account')['items'][0]['id']
        if not result.get('id'):
            return {'state':'UNVERIFIED','observed_account_id':observed,'reason':'X_DEVELOPER_ORIGINAL_ACK_UNKNOWN'}
        return {'state':'MATCHED' if observed==result['id'] else 'DIFFERENT','item_id':observed}
    if route.family==NOTES_WRITE:
        if operation=='evaluate_community_note':
            return {'state':'UNVERIFIED','reason':'X_NOTE_SCORE_RESPONSE_ONLY'}
        creating=operation=='create_community_note'
        target=result.get('id') if creating else inputs['note_id']
        if not target:
            return {'state':'NO_PROVIDER_ID'}
        def matches(row):
            info=row.get('info',{})
            required={'text','post_id','classification','misleading_tags','trustworthy_sources'}
            if not required<=info.keys() or any(info[k] is None for k in required):
                return None
            if 'note_media' in inputs and 'is_media_note' not in info:
                return None
            return (fingerprint(info['text'])==inputs['note_text_sha256'] and info['post_id']==inputs['note_post_id']
                    and info['classification']==inputs['note_classification']
                    and sorted(info['misleading_tags'])==sorted(inputs['note_tags'])
                    and info['trustworthy_sources'] is inputs['note_trustworthy']
                    and ('note_media' not in inputs or info['is_media_note'] is inputs['note_media']))
        found=_presence(platform,account,access,'notes_written',{target},match=matches if creating else None,
                        note_test_mode=inputs['note_test_mode'])[target]
        matched='MATCHED' if creating else 'NOT_VISIBLE'
        state='UNVERIFIED' if found is None else matched if found is creating else 'DIFFERENT'
        return {'state':state,'item_id':target}
    if route.family==CALL_SCHEDULE:
        target=inputs.get('call_schedule_id',result.get('id'))
        if not target:
            return {'state':'NO_PROVIDER_ID'}
        try:
            row=_original_read(platform,account,access,'scheduled_call',target)['items'][0]
        except WCEError as error:
            if operation=='cancel_x_call_schedule' and str(error)=='X_READ_RESOURCE_UNAVAILABLE':
                return {'state':'NOT_VISIBLE','item_id':target}
            raise
        owner=account['profile']['id']
        if operation=='answer_x_call_schedule':
            seen=row.get('invitees',{}).get(owner)
            state='UNVERIFIED' if seen is None else 'MATCHED' if seen==inputs['call_rsvp'] else 'DIFFERENT'
            return {'state':state,'item_id':target}
        if row.get('organizer_id')!=owner or row.get('calendar')!='x':
            return {'state':'UNVERIFIED','item_id':target}
        if operation=='cancel_x_call_schedule':
            state='MATCHED' if row.get('status')=='cancelled' else 'DIFFERENT' if row.get('status')=='scheduled' else 'UNVERIFIED'
            return {'state':state,'item_id':target}
        expected={k:inputs[k] for k in ('title','duration_minutes','invitee_ids','call_start_time') if k in inputs}
        actual={**row,'duration_minutes':(_instant(row['end_time'])-_instant(row['start_time'])).total_seconds()/60,
                'call_start_time':_instant(row['start_time'])}
        if 'call_start_time' in expected:
            expected['call_start_time']=_instant(expected['call_start_time'])
        if 'invitees' in row:
            actual['invitee_ids']=sorted(row['invitees'])
        if 'invitee_ids' in expected:
            expected['invitee_ids']=sorted(expected['invitee_ids'])
        missing=expected.keys()-actual.keys()
        different=any(expected[k]!=actual[k] for k in expected.keys()&actual.keys())
        return {'state':'DIFFERENT' if different else 'UNVERIFIED' if missing else 'MATCHED','item_id':target}
    if route.family==DM_BLOCK:
        return {'state':'UNVERIFIED','reason':'DM_BLOCK_NO_INDEPENDENT_READBACK'}
    if route.family==XCHAT_PREFERENCES:
        expected=_chat_privacy_inputs(inputs)
        observed=_original_read(platform,account,access,'chat_privacy_settings')['items'][0]
        missing,different=_matched_fields(observed,expected)
        state='DIFFERENT' if different else 'UNVERIFIED' if missing else 'MATCHED'
        return {'state':state,'missing_fields':missing,'different_fields':different}
    if operation in XCHAT_ACK_ONLY:
        return {'state':'UNVERIFIED','reason':XCHAT_ACK_ONLY[operation]}
    if route.family==XCHAT_GROUP_ADMIN:
        target=inputs['chat_id']
        detail_field={'disable_chat_invite':'invite','reject_chat_join_requests':'pending_member_ids'}.get(operation)
        try:
            row=_original_read(platform,account,access,'chat_conversation',target,
                               extra_conversation_field=detail_field)['items'][0]
        except WCEError as error:
            if operation=='leave_chat_group' and str(error)=='X_READ_RESOURCE_UNAVAILABLE':
                return {'state':'NOT_VISIBLE','item_id':target}
            raise
        if operation=='leave_chat_group':
            members=row.get('member_ids')
            return {'state':'UNVERIFIED' if members is None else
                    'DIFFERENT' if account['profile']['id'] in members else 'MATCHED','item_id':target}
        if operation=='reject_chat_join_requests':
            pending,members=row.get('pending_member_ids'),row.get('member_ids')
            if pending is None or members is None:
                return {'state':'UNVERIFIED','item_id':target}
            absent=set(inputs['user_ids']).isdisjoint(pending) and set(inputs['user_ids']).isdisjoint(members)
            return {'state':'MATCHED' if absent else 'DIFFERENT','item_id':target}
        if operation=='disable_chat_invite':
            return {'state':'DIFFERENT' if row.get('invite_active') is True else 'UNVERIFIED',
                    'item_id':target,'reason':'X_CHAT_INVITE_ABSENCE_NOT_EXPLICIT'}
        if operation=='set_chat_admin_settings':
            expected={k:v for k,v in inputs.items() if k!='chat_id'}
            missing,different=_matched_fields(row.get('admin_settings',{}),expected)
            return {'state':'DIFFERENT' if different else 'UNVERIFIED' if missing else 'MATCHED',
                    'item_id':target,'missing_fields':missing,'different_fields':different}
        admins=row.get('admin_ids')
        if admins is None:
            return {'state':'UNVERIFIED','item_id':target}
        if operation in XCHAT_ADMIN_DECISIONS:
            user=inputs['user_id']
            pending=_presence(platform,account,access,'chat_group_admin_requests',{user},target,match=lambda _:True)[user]
            expected=operation=='approve_chat_admin_request'
            matched=(user in admins)==expected and pending is False
            state='UNVERIFIED' if pending is None else 'MATCHED' if matched else 'DIFFERENT'
        else:
            expected=operation=='add_chat_admins'
            state='MATCHED' if all((user in admins)==expected for user in inputs['user_ids']) else 'DIFFERENT'
        return {'state':state,'item_id':target}
    if route.family==XCHAT_SESSION:
        target=_chat_target(account['profile']['id'],inputs['chat_id'])
        if operation in ('delete_chat_for_self','accept_chat_request'):
            try:
                row=_original_read(platform,account,access,
                    'chat_conversation' if operation=='delete_chat_for_self' else 'chat_message_request',target)['items'][0]
            except WCEError as error:
                if str(error)!='X_READ_RESOURCE_UNAVAILABLE':
                    raise
                return {'state':'NOT_VISIBLE','item_id':target}
            if operation=='delete_chat_for_self':
                return {'state':'DIFFERENT','item_id':target}
            if row.get('participant_id')!=target:
                raise WCEError('X_READ_RESOURCE_MISMATCH')
            state=row.get('message_request_state')
            return {'state':'MATCHED' if state=='none' else 'DIFFERENT' if state=='received' else 'UNVERIFIED',
                    'item_id':target}
        row=_original_read(platform,account,access,'chat_conversation',target)['items'][0]
        if operation=='set_chat_screen_capture':
            field=next(iter(XCHAT_SCREEN_FLAGS.keys()&inputs.keys()))
            expected,observed=inputs[field],row.get(XCHAT_SCREEN_FLAGS[field])
        elif operation in ('set_chat_message_ttl','remove_chat_message_ttl'):
            expected,observed=int(inputs.get('message_ttl_ms','0')),row.get('message_ttl_ms')
        else:
            observed=row.get(XCHAT_READBACK[operation])
            expected=operation not in XCHAT_EXPECTED_OFF
        return {'state':'MATCHED' if type(observed) is type(expected) and observed==expected else 'UNVERIFIED' if observed is None else 'DIFFERENT',
                'item_id':row['id']}
    if route.family==MEDIA_LIBRARY:
        return {'state':'UNVERIFIED','reason':'X_MEDIA_LIBRARY_NO_INDEPENDENT_READBACK'}
    if route.family==MEDIA_CAPTIONS:
        return {'state':'UNVERIFIED','reason':'X_MEDIA_CAPTIONS_NO_INDEPENDENT_READBACK'}
    if route.family==MEDIA_METADATA:
        target=receipt['media_ref']['key']
        if 'alt_text' not in inputs:
            return {'state':'UNVERIFIED','item_id':target,'reason':'MEDIA_DOWNLOAD_POLICY_NOT_IN_READBACK'}
        row=_original_read(platform,account,access,'media_by_key',target)['items'][0]
        if 'alt_text' not in row:
            return {'state':'UNVERIFIED','item_id':target}
        matched=row['alt_text']==inputs['alt_text']
        if matched and 'allow_download' in inputs:
            return {'state':'UNVERIFIED','item_id':target,'alt_text_match':True,
                    'reason':'MEDIA_DOWNLOAD_POLICY_NOT_IN_READBACK'}
        return {'state':'MATCHED' if matched else 'DIFFERENT','item_id':target}
    if route.family==LIVE_BROADCAST_MUTE:
        return {'state':'UNVERIFIED','reason':'X_BROADCAST_SCOPED_MUTE_NO_READBACK'}
    if route.family==LIVE_MESSAGES:
        broadcast=inputs['broadcast_id']
        msg=inputs.get('message_id') or result.get('message_id')
        if not msg:
            return {'state':'NO_PROVIDER_ID'}
        current=_original_read(platform,account,access,'broadcast_by_id',broadcast)['items'][0]
        if current.get('state','').upper()=='RUNNING':
            return {'state':'UNVERIFIED','reason':'LIVE_CHAT_REPLAY_NOT_READY'}
        if current.get('available_for_replay') is not True:
            return {'state':'UNVERIFIED','reason':'LIVE_CHAT_REPLAY_NOT_AVAILABLE'}
        def matches(row):
            if not {'author_id','text'}<=row.keys() or ('reply_to' in inputs and 'reply_to' not in row):
                return None
            return (row['author_id']==account['profile']['id'] and fingerprint(row['text'])==inputs['text_sha256']
                    and row.get('reply_to')==inputs.get('reply_to'))
        found=_presence(platform,account,access,'broadcast_chat_history',{msg},broadcast,
                        match=matches if route.desired and operation=='send_live_chat_message' else None)[msg]
        expected=operation=='send_live_chat_message'
        state='MATCHED' if found is expected else 'UNVERIFIED' if found is None else 'DIFFERENT'
        return {'state':state,'item_id':msg}
    if route.family==LIVE_BROADCAST:
        target=inputs.get('broadcast_id') or result.get('id')
        if not target:
            return {'state':'NO_PROVIDER_ID'}
        try:
            row=_original_read(platform,account,access,'broadcast_by_id',target)['items'][0]
        except WCEError as error:
            if error.code=='X_READ_RESOURCE_UNAVAILABLE':
                return {'state':'NOT_VISIBLE','item_id':target}
            raise
        if row.get('twitter_user_id')!=account['profile']['id']:
            raise WCEError('X_COLLECTION_OWNER_UNVERIFIED')
        expected={}
        if operation in LIVE_START:
            expected['state']='RUNNING'
        if operation=='end_live_broadcast':
            expected['state']='ENDED'
        if operation in ('start_live_broadcast','update_live_broadcast'):
            expected.update({k:v for k,v in inputs.items() if k in ('title','source_id','live_category_id')})
            if 'live_chat_option' in inputs:
                expected['chat_option']=inputs['live_chat_option']
        if expected.get('live_category_id')=='' and 'live_category_id' not in row:
            expected.pop('live_category_id')
        different=(operation=='delete_live_broadcast' or
                   any(k in row and row[k]!=v for k,v in expected.items()))
        state='DIFFERENT' if different else 'MATCHED' if expected.keys()<=row.keys() else 'UNVERIFIED'
        return {'state':state,'item_id':target}
    if route.family in LIVE_MODERATION:
        if receipt['broadcaster_id']!=account['profile']['id']:
            return {'state':'UNVERIFIED','reason':'DELEGATED_BROADCAST_READBACK_UNAVAILABLE'}
        target=inputs['user_id']
        timeout=inputs.get('end_at_ms')
        check=_presence(platform,account,access,LIVE_MODERATION[route.family],{target},
                        match=(lambda row:row.get('end_at_ms')==timeout) if route.family=='live_mute' and route.desired else None)
        result=check[target]
        if route.family=='live_mute' and route.desired:
            # A missing user and a changed timeout both differ from the requested mute.
            state='MATCHED' if result is True else 'UNVERIFIED' if result is None else 'DIFFERENT'
        else:
            state='MATCHED' if result is route.desired else 'UNVERIFIED' if result is None else 'DIFFERENT'
        return {'state':state,'item_id':target}
    if operation in DM_SEND:
        event = result.get('dm_event_id')
        if not event:
            return {'state':'NO_PROVIDER_ID'}
        target = _original_read(platform,account,access,'dm_event',event)['items'][0]
        if target.get('sender_id') not in (None, account['profile']['id']):
            raise WCEError('X_READ_RESOURCE_MISMATCH')
        fields = ('sender_id','dm_conversation_id','text')
        match = (target.get('event_type') == 'MessageCreate'
                 and target.get('dm_conversation_id') == result['dm_conversation_id']
                 and fingerprint(target.get('text')) == inputs['text_sha256'])
        state = 'UNVERIFIED' if any(key not in target for key in fields) else 'MATCHED' if match else 'DIFFERENT'
        answer = {'state':state,'item_id':event}
        if operation != 'create_dm_group' or state != 'MATCHED':
            return answer
        participants = target.get('participant_ids')
        if not participants or len(set(participants)) != len(participants):
            return answer | {'state':'UNVERIFIED','reason':'DM_GROUP_PARTICIPANTS_UNVERIFIED'}
        members = set(participants) - {account['profile']['id']}
        if members != set(inputs['participant_ids']):
            return answer | {'state':'DIFFERENT','reason':'DM_GROUP_PARTICIPANTS_DIFFERENT'}
        return answer
    if operation == 'delete_dm_event':
        try:
            _original_read(platform,account,access,'dm_event',inputs['event_id'])
        except WCEError as error:
            if error.code=='X_READ_RESOURCE_UNAVAILABLE':
                return {'state':'NOT_VISIBLE','item_id':inputs['event_id']}
            raise
        return {'state':'DIFFERENT','item_id':inputs['event_id']}
    if operation=='set_reply_hidden':
        return {'state':'UNVERIFIED','reason':'NO_OFFICIAL_HIDDEN_READBACK'}
    if operation=='create_post_draft':
        original=result.get('id')
        if not original:
            return {'state':'NO_PROVIDER_ID'}
        checked=_presence(platform,account,access,'my_post_drafts',{original},
                          match=lambda row:_draft_matches(row,inputs,result))[original]
        return {'state':'MATCHED' if checked is True else 'UNVERIFIED' if checked is None else 'DIFFERENT',
                'item_id':original}
    if operation=='delete_post':
        try:
            _original_read(platform,account,access,'post_by_id',inputs['tweet_id'])
        except WCEError as error:
            if error.code=='X_READ_RESOURCE_UNAVAILABLE':
                return {'state':'NOT_VISIBLE'}
            raise
        return {'state':'DIFFERENT'}
    if operation=='delete_post_draft':
        checked=_presence(platform,account,access,'my_post_drafts',{inputs['draft_id']})
        return {'state':{True:'DIFFERENT',False:'NOT_VISIBLE',None:'UNVERIFIED'}[checked[inputs['draft_id']]],
                'items':checked}
    if route.acknowledgement=='id':
        original=result.get('id')
        if not original:return {'state':'NO_PROVIDER_ID'}
        if operation=='create_bookmark_folder':
            actual=_presence(platform,account,access,'my_bookmark_folders',{original})
            return {'state':'MATCHED' if actual[original] is True else 'UNVERIFIED','items':actual}
        detail=_original_read(platform,account,access,'list_details',original)['items'][0]
        expected={k: v for k,v in inputs.items() if k in ('name','description','private')}
        same=detail.get('owner_id')==account['profile']['id'] and all(detail.get(k)==v for k,v in expected.items())
        return {'state':'MATCHED' if same else 'DIFFERENT','item':detail}
    if operation in ('update_list','delete_list'):
        try:
            detail=_original_read(platform,account,access,'list_details',inputs['list_id'])['items'][0]
        except WCEError as error:
            if operation=='delete_list' and error.code=='X_READ_RESOURCE_UNAVAILABLE':
                return {'state':'NOT_VISIBLE'}
            raise
        expected={k:v for k,v in inputs.items() if k!='list_id'}
        same=operation=='update_list' and detail.get('owner_id')==account['profile']['id'] and all(
            detail.get(k)==v for k,v in expected.items())
        return {'state':'MATCHED' if same else 'DIFFERENT','item':detail}
    if route.family in RELATION_FAMILIES:
        ids={inputs['user_id']}
        resource=None
        key={'user_follow':'my_following_current','mute':'my_muted_users','block':'my_blocked_users'}[route.family]
    elif route.family=='like':
        ids={inputs['tweet_id']}
        resource=None
        key='my_liked_posts'
    elif route.family=='repost':
        ids={account['profile']['id']}
        resource=inputs['tweet_id']
        key='post_reposting_users'
    elif route.family=='bookmark':
        ids=set(inputs.get('tweet_ids') or [inputs['tweet_id']])
        resource=inputs.get('folder_id')
        key='my_bookmark_folder' if resource else 'my_bookmarks'
    elif route.family=='list':
        ids={inputs['user_id']}
        resource=inputs['list_id']
        key='list_members'
    else:
        ids={inputs['list_id']}
        resource=account['profile']['id'] if route.family=='following' else None
        key='followed_lists' if route.family=='following' else 'my_pinned_lists'
    checked=_presence(platform,account,access,key,ids,resource)
    values=checked.values()
    state='MATCHED' if all(v is route.desired for v in values) else 'UNVERIFIED' if None in values else 'DIFFERENT'
    if receipt['state']=='PENDING_APPROVAL' and state != 'MATCHED':
        return {'state':'UNVERIFIED','reason':'FOLLOW_APPROVAL_NOT_OBSERVED','items':checked}
    return {'state':state,'items':checked}


def status(platform,cid,attempt_id,verify=False):
    platform._connection(cid)
    with locked(platform.root/'connection.lock'):
        state=platform._load()
        account=platform._connection(cid,state)
        _,receipt=platform._receipt(cid,KIND,attempt_id)
        if receipt is None:
            return {'state':'NOT_FOUND','connection_id':cid,'attempt_id':attempt_id}
        projected=_project(receipt)
        if not verify or projected['state']=='REJECTED':
            return projected
        block_nonpublication()
        if account['credential_scope']!=receipt['application_scope']:
            raise WCEError('X_ORIGINAL_APPLICATION_UNAVAILABLE')
        operation=receipt['operation']
        route=MUTATIONS[operation]
        needed=({'bookmark.read'} if route.family in ('bookmark','folder') else
                {'like.read'} if route.family=='like' else set(DRAFT) if route.family in ('draft','draft_create') else
                set(BASE_READ) if route.family in ('repost','post','reply_hidden') else {'list.read'})
        if route.family in LIVE_FAMILIES or route.family in (LIVE_BROADCAST,LIVE_MESSAGES):
            needed = {'broadcast.read'}
        if route.family in LIVE_MODERATION:
            needed = set(READS[LIVE_MODERATION[route.family]].scopes)
        if route.family==CALL_SCHEDULE:
            needed=set(READS['scheduled_call'].scopes)
        if route.family==APP_COMPLIANCE_MANAGE:
            if receipt.get('project_scope')!=platform.app_access.scope(account):
                raise WCEError('X_ORIGINAL_APPLICATION_UNAVAILABLE')
            job_id=receipt['input']['compliance_job_id']
            job=_original_read(platform,account,platform.app_access.token(account),'app_compliance_job',job_id)['items'][0]
            status=job.get('status')
            readback={'state':'MATCHED' if status=='failed' else 'DIFFERENT' if status in (
                      'created','in_progress','complete') else 'UNVERIFIED',
                      'id':job_id,'basis':'OFFICIAL_JOB_STATUS_ONLY'}
            if readback['state']!='UNVERIFIED':
                readback['job_status']=status
            if receipt['state']=='RESULT_UNKNOWN' and status=='failed':
                path,_=platform._receipt(cid,KIND,attempt_id)
                atomic_write(path,receipt|{'readback':readback},maximum=None)
            return projected|{'readback':readback}
        if route.family==APP_STREAM_MANAGE:
            inputs=receipt['input']
            active=_active_app_streams(platform,account,platform.app_access.token(account),inputs.get('stream_endpoint'))
            original=set(receipt['original_stream_ids'])
            remaining=original & active
            readback={'state':'DIFFERENT' if remaining else 'MATCHED','recent_active_original_count':len(remaining),
                      'original_count':len(original),'basis':'ACTIVE_STREAM_LIST_ONLY'}
            if receipt['state']=='RESULT_UNKNOWN' and not remaining:
                path,_=platform._receipt(cid,KIND,attempt_id)
                atomic_write(path,receipt|{'readback':readback},maximum=None)
            return projected|{'readback':readback}
        if route.family==APP_BOT_MANAGE:
            inputs=receipt['input']
            bot_id=inputs['bot_id']
            if operation=='revoke_x_project_bot_token':
                return projected|{'readback':{'state':'UNVERIFIED','bot_id':bot_id,
                    'reason':'BOT_TOKEN_STATUS_NOT_OBSERVED'}}
            bot=_project_bot(platform,account,platform.app_access.token(account),bot_id,
                             required=operation!='delete_x_project_bot')
            if operation=='delete_x_project_bot':
                readback={'state':'MATCHED' if bot is None else 'DIFFERENT','bot_id':bot_id,
                          'project_listing':'ABSENT' if bot is None else 'PRESENT'}
            else:
                fields={source:target for source,target in (('bot_display_name','name'),('bot_handle','username'))
                        if source in inputs}
                observed={target:bot[target] for target in fields.values() if target in bot}
                unavailable='bot_dm_permission' in inputs or len(observed)!=len(fields)
                different=any(bot[target]!=inputs[source] for source,target in fields.items() if target in observed)
                readback={'state':'DIFFERENT' if different else 'UNVERIFIED' if unavailable else 'MATCHED',
                          'bot_id':bot_id,'fields':observed}
                if unavailable:
                    readback['reason']='BOT_DM_POLICY_OR_FIELD_NOT_OBSERVED'
            if receipt['state']=='RESULT_UNKNOWN' and readback['state']=='MATCHED':
                path,_=platform._receipt(cid,KIND,attempt_id)
                atomic_write(path,receipt|{'readback':readback},maximum=None)
            return projected|{'readback':readback}
        if route.family==DEVELOPER_ACCOUNT:
            needed=set(READS['developer_account'].scopes)
        if route.family==AMPLIFY_POST:
            needed=set(READS['amplify_program_posts'].scopes)
        if route.family==NOTES_WRITE:
            needed=set() if operation=='evaluate_community_note' else {'tweet.read'}
        if route.family in (XCHAT_SESSION,XCHAT_GROUP_ADMIN,DM_BLOCK):
            needed=set(READS['chat_conversation'].scopes) if route.family!=DM_BLOCK and operation not in XCHAT_ACK_ONLY else set()
        if route.family==XCHAT_PREFERENCES:
            needed=set(READS['chat_privacy_settings'].scopes)
        if route.family==MEDIA_METADATA:
            needed=set(READS['media_by_key'].scopes) if 'alt_text' in projected['input'] else set()
        if route.family in (MEDIA_LIBRARY,MEDIA_CAPTIONS,LIVE_BROADCAST_MUTE):
            needed=set()
        if route.family in ('dm_send','dm_delete'):
            needed = set(READS['dm_event'].scopes)
        if route.family in RELATION_FAMILIES:
            read={'user_follow':'my_following_current','mute':'my_muted_users','block':'my_blocked_users'}[route.family]
            needed = set(READS[read].scopes)
        if not needed.issubset(account['scope']):raise WCEError('X_COLLECTION_READBACK_SCOPE_REQUIRED')
        if route.acknowledgement in ('id','draft_id') and 'result' not in receipt:
            return _project(receipt)|{'readback':{'state':'NO_PROVIDER_ID'}}
        if route.family=='dm_send' and 'result' not in receipt:
            return projected|{'readback':{'state':'NO_PROVIDER_ID'}}
        access=None if (operation in ('set_reply_hidden','evaluate_community_note') or operation in XCHAT_ACK_ONLY or route.family==DM_BLOCK
                        or route.family in (MEDIA_LIBRARY,MEDIA_CAPTIONS,LIVE_BROADCAST_MUTE) or route.family==MEDIA_METADATA and 'alt_text' not in projected['input']) else platform._access(state,cid)
        readback=_verify(platform,account,access,receipt)
        return projected|{'readback':readback}
