"""Create a local OAuth token for the GitHub private upload workflow."""
from pathlib import Path


def main() -> None:
    """Authorize the intended YouTube channel in a local browser.
    Save the token outside version control for GitHub secret setup.
    """
    from google_auth_oauthlib.flow import InstalledAppFlow
    folder = Path(__file__).resolve().parent / 'credentials'
    flow = InstalledAppFlow.from_client_secrets_file(
        str(folder / 'client_secret.json'),
        ['https://www.googleapis.com/auth/youtube.upload'])
    credentials = flow.run_local_server(port=0, access_type='offline', prompt='consent')
    (folder / 'token.json').write_text(credentials.to_json(), encoding='utf-8')
    print('Copy credentials/token.json into the YOUTUBE_TOKEN_JSON GitHub secret.')


if __name__ == '__main__':
    main()
