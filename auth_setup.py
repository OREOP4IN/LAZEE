from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    'https://www.googleapis.com/auth/calendar',
    'https://www.googleapis.com/auth/documents.readonly',
    'https://www.googleapis.com/auth/presentations'
]

def main():
    flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
    creds = flow.run_local_server(port=0)
    
    # Save the resulting token to be used by your Hermes bot
    with open('token.json', 'w') as token_file:
        token_file.write(creds.to_json())
    print("Authentication successful! token.json has been created.")

if __name__ == '__main__':
    main()