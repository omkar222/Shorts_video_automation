"""Upload private videos with a remote duplicate-attempt guard."""
import json
import os
import subprocess
from pathlib import Path
from typing import Any


def authenticate_youtube() -> Any:
    """Refresh a stored OAuth credential using GitHub secrets.
    Return an authenticated YouTube API service.
    """
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    credentials = Credentials.from_authorized_user_info(
        json.loads(os.environ['YOUTUBE_TOKEN_JSON']),
        ['https://www.googleapis.com/auth/youtube.upload'])
    credentials.refresh(Request())
    return build('youtube', 'v3', credentials=credentials)


def reserve_upload(day: str) -> None:
    """Reserve a date using an atomic remote Git tag creation.
    Refuse duplicate or uncertain upload attempts across workflow runs.
    """
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('Private uploads must run in GitHub Actions.')
    tag = f'refs/tags/youtube-attempt-{day}'
    existing = subprocess.run(['git', 'ls-remote', '--exit-code', 'origin', tag],
                              capture_output=True, text=True)
    if existing.returncode == 0:
        raise RuntimeError(f'Upload already attempted: {day}. Check YouTube Studio.')
    if existing.returncode != 2:
        raise RuntimeError('Could not check remote upload history.')
    subprocess.run(['git', 'push', 'origin', f'HEAD:{tag}'], check=True)


def upload_private_video(path: Path, metadata: dict[str, Any], day: str) -> None:
    """Upload a silent Short with private visibility only.
    Keep the attempt marker even if the upload outcome is uncertain.
    """
    from googleapiclient.http import MediaFileUpload
    service = authenticate_youtube()
    reserve_upload(day)
    request = service.videos().insert(
        part='snippet,status',
        body={'snippet': {**metadata, 'categoryId': '25'},
              'status': {'privacyStatus': 'private', 'selfDeclaredMadeForKids': False}},
        media_body=MediaFileUpload(str(path), mimetype='video/mp4',
                                   chunksize=4*1024*1024, resumable=True))
    result = None
    while result is None:
        _, result = request.next_chunk(num_retries=3)
    receipt = {'video_id': result['id'], 'privacy': 'private', 'date': day}
    path.with_suffix('.upload.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    print('Private upload:', result['id'])
