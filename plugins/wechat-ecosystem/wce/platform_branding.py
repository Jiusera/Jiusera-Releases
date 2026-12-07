"""Current platform marks. Presentation only; no platform or account I/O."""
import base64
from html import escape
import json

from .own_branding import _PACKAGE

_ASSETS = _PACKAGE / 'assets/platforms'
_PLATFORMS = {
    'wechat_official_account': ('公众号', 'official-account.svg', 'official-account.svg'),
    'x': ('X', 'x-black.png', 'x-white.svg'),
    'xiaohongshu': ('小红书', 'xiaohongshu.ico', 'xiaohongshu.ico'),
    'douyin': ('抖音', 'douyin.ico', 'douyin.ico'),
    'tiktok': ('TikTok', 'tiktok.png', 'tiktok.png'),
    'bilibili': ('哔哩哔哩', 'bilibili.ico', 'bilibili.ico'),
    'instagram': ('Instagram', 'instagram.png', 'instagram.png'),
    'weibo': ('微博', 'weibo.svg', 'weibo.svg'),
    'kuaishou': ('快手', 'kuaishou.svg', 'kuaishou.svg'),
    'youtube': ('YouTube', 'youtube.svg', 'youtube.svg'),
    'threads': ('Threads', 'threads.svg', 'threads-dark.svg'),
    'zhihu': ('知乎', 'zhihu.svg', 'zhihu.svg'),
}


def _source(name):
    mime = 'image/svg+xml' if name.endswith('.svg') else ('image/x-icon' if name.endswith('.ico') else 'image/png')
    return 'data:' + mime + ';base64,' + base64.b64encode((_ASSETS / name).read_bytes()).decode('ascii')


def catalog():
    return {key: {'name': name, 'light': _source(light), 'dark': _source(dark)}
            for key, (name, light, dark) in _PLATFORMS.items()}


def label(platform_id, fallback, *, shared_sources=False):
    entry = _PLATFORMS.get(platform_id)
    if entry is None:
        return escape(fallback)
    name, light, dark = entry

    def image(theme, file, suffix=''):
        source = (' data-platform-source="' + theme + '"' if shared_sources else
                  ' src="' + _source(file) + '"')
        return '<img class="oa-platform-logo' + suffix + '"' + source + ' alt="">'

    images = (image('light', light) if light == dark else
              image('light', light, ' oa-platform-logo--light') +
              image('dark', dark, ' oa-platform-logo--dark'))
    return ('<span class="oa-platform-mark" data-brand="' + platform_id + '" aria-hidden="true">' + images
            + '</span><span class="oa-platform-label">' + escape(name) + '</span>')


def script():
    marks = catalog()
    board_files = {
        'tiktok': ('tiktok-wordmark-black.png', 'tiktok-wordmark-white.png'),
        'xiaohongshu': ('xiaohongshu-app-icon.png', 'xiaohongshu-app-icon.png'),
        'bilibili': ('bilibili-tv.svg', 'bilibili-tv.svg'),
    }
    dock_files = {
        'wechat_official_account': ('official-account-dock.svg', 'official-account-dock.svg'),
        'xiaohongshu': ('xiaohongshu-dock.png', 'xiaohongshu-dock.png'),
        'douyin': ('douyin-dock-light.png', 'douyin-dock-dark.png'),
        'bilibili': ('bilibili-tv.svg', 'bilibili-tv.svg'),
    }
    rail_files = dock_files | {'xiaohongshu': ('xiaohongshu-app-icon.png', 'xiaohongshu-app-icon.png')}
    presentations = ('board', 'dock', 'rail')
    for presentation, files in zip(presentations, (board_files, dock_files, rail_files)):
        for platform_id, (light_file, dark_file) in files.items():
            mark = marks[platform_id]
            light = _source(light_file)
            mark[presentation] = {'name': mark['name'], 'light': light,
                                  'dark': light if light_file == dark_file else _source(dark_file)}
    sources = {}
    for mark in marks.values():
        for variant in [mark, *(mark[role] for role in presentations if role in mark)]:
            for theme in ('light', 'dark'):
                uri = variant[theme]
                variant[theme] = sources.setdefault(uri, len(sources))
    return ('const OAPlatformBranding=(()=>{const sources=' + json.dumps(list(sources), separators=(',', ':'))
            + ';const marks=' + json.dumps(marks, separators=(',', ':')) + r''';
 function decorate(button,id,fallback,ui,presentation){
  const mark=Object.hasOwn(marks,id)?marks[id]:null;
  const value=mark?.[presentation]??mark;
  button.replaceChildren();
  if(value){const box=document.createElement('span');box.className='oa-platform-mark';box.dataset.brand=id;box.setAttribute('aria-hidden','true');
   const image=(src,variant='')=>{const img=document.createElement('img');img.className='oa-platform-logo'+(variant?' oa-platform-logo--'+variant:'');img.src=sources[src];img.alt='';return img;};
   if(value.dark!==value.light)box.append(image(value.light,'light'),image(value.dark,'dark'));else box.append(image(value.light));
   button.append(box);
  }
  if(presentation==='dock'||presentation==='rail')return;
  const text=document.createElement('span');text.className='oa-platform-label';if(ui&&(value||!fallback))ui.set(text,value?.name||'原平台当前不可用');else text.textContent=value?value.name:fallback;button.append(text);
 }
 for(const image of document.querySelectorAll('.oa-platform-mark > img[data-platform-source]')){
  const mark=marks[image.parentElement.dataset.brand];
  if(mark)image.src=sources[mark[image.dataset.platformSource]];
 }
 return {decorate};
})();
''')
