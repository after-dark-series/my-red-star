"""Small, commit-safe monthly counters shared by every OpenAI command.

Only totals are persisted: never prompts, credentials, filenames or image data.
The lock is local and ignored; the JSON has one changing bucket per UTC month.
"""
from __future__ import annotations

import base64
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import tempfile
import warnings

FIELDS = ('calls', 'failed_calls', 'prompt_bytes', 'input_images', 'image_bytes',
          'input_tokens', 'output_tokens', 'calls_with_token_usage')


def utc_now():
    return datetime.now(timezone.utc)


def byte_size(value):
    """Inspect an upload without consuming or moving its stream."""
    if isinstance(value, (bytes, bytearray)):return len(value)
    if isinstance(value, Path):return value.stat().st_size
    if isinstance(value, tuple):return byte_size(value[1])
    position=value.tell()
    try:
        value.seek(0, os.SEEK_END)
        return value.tell()
    finally:value.seek(position)


def request_sizes(kwargs):
    text_bytes=sum(len(kwargs.get(key, '').encode('utf-8')) for key in ('prompt', 'instructions')
                   if isinstance(kwargs.get(key), str))
    images=0;image_bytes=0

    def content(value):
        nonlocal text_bytes, images, image_bytes
        if isinstance(value, str):text_bytes+=len(value.encode('utf-8'))
        elif isinstance(value, list):
            for item in value:content(item)
        elif isinstance(value, dict):
            if value.get('type') in ('input_image', 'image_url'):
                images+=1
                url=value.get('image_url', '')
                if isinstance(url, dict):url=url.get('url', '')
                if isinstance(url, str) and url.startswith('data:') and ';base64,' in url:
                    image_bytes+=len(base64.b64decode(url.split(',',1)[1],validate=True))
                # Remote URLs/file IDs have unknown byte length; do not fetch them.
            elif 'content' in value:content(value['content'])
            elif value.get('type') in ('input_text', 'text', 'output_text'):content(value.get('text', ''))

    content(kwargs.get('input'))
    for key in ('image', 'mask'):
        upload=kwargs.get(key)
        if upload is None:continue
        for item in upload if isinstance(upload, list) else [upload]:
            images+=1;image_bytes+=byte_size(item)
    return {'prompt_bytes':text_bytes, 'input_images':images, 'image_bytes':image_bytes}


def add(root, month, changes):
    root=Path(root)
    path=root/'orchestrator/usage.json'
    from render.cache import lock_path
    lock=lock_path(root, 'openai-usage.lock')
    lock.parent.mkdir(parents=True,exist_ok=True)
    with lock.open('a') as stream:
        fcntl.flock(stream,fcntl.LOCK_EX)
        if path.exists():
            data=json.loads(path.read_text())
            if data.get('schema_version')!=1 or not isinstance(data.get('months'),dict):
                raise ValueError('Invalid OpenAI usage log schema')
        else:
            data={'schema_version':1, 'tracking_started_utc':utc_now().isoformat(timespec='seconds'), 'months':{}}
        bucket=data['months'].setdefault(month,{key:0 for key in FIELDS})
        for key in FIELDS:
            if type(bucket.get(key)) is not int or bucket[key]<0:raise ValueError('Invalid OpenAI usage counter')
        for key, amount in changes.items():bucket[key]+=amount
        data['months']=dict(sorted(data['months'].items()))
        path.parent.mkdir(parents=True,exist_ok=True)
        fd,name=tempfile.mkstemp(prefix='.usage-',dir=path.parent)
        try:
            with os.fdopen(fd,'w') as output:
                json.dump(data,output,indent=2,ensure_ascii=False);output.write('\n')
            os.replace(name,path)
        finally:
            if os.path.exists(name):os.unlink(name)


def usage_totals(response):
    usage=response.get('usage') if isinstance(response,dict) else getattr(response,'usage',None)
    get=lambda key: usage.get(key) if isinstance(usage,dict) else getattr(usage,key,None)
    incoming,outgoing=get('input_tokens'),get('output_tokens')
    if type(incoming) is int and incoming>=0 and type(outgoing) is int and outgoing>=0:
        return {'input_tokens':incoming, 'output_tokens':outgoing, 'calls_with_token_usage':1}
    return {}


def finish(root, month, changes):
    # A completed paid request must not be repeated because a bookkeeping write failed.
    try:add(root,month,changes)
    except Exception as exc:
        warnings.warn(f'OpenAI usage completion could not be saved ({type(exc).__name__}); request was already counted',RuntimeWarning)


def request(root, call, **kwargs):
    month=utc_now().strftime('%Y-%m')
    # Validate/write before sending. A corrupt log must not silently reset totals.
    add(root,month,{'calls':1,**request_sizes(kwargs)})
    try:response=call(**kwargs)
    except BaseException:
        finish(root,month,{'failed_calls':1})
        raise
    totals=usage_totals(response)
    if totals:finish(root,month,totals)
    return response
