# Import necessary libraries and load environment variables
import os
import datetime
import base64
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import openai
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# OpenAI API Key
openai.api_key = os.getenv("OPENAI_API_KEY")
# Define Gmail API scopes and authentication function
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

def get_gmail_service():
    """Shows basic usage of the Gmail API.
    Lists the user's Gmail labels.
    """
    creds = None
    # The file token.json stores the user's access and refresh tokens, and is
    # created automatically when the authorization flow completes for the first
    # time.
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    # If there are no (valid) credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists('gamil api'):
                print("Error: 'gamil api' file not found.")
                print("Please enable the Gmail API in your Google Cloud Platform project,")
                print("download the credentials, and save the JSON content in a file named 'gamil api'.")
                return None
            flow = InstalledAppFlow.from_client_secrets_file(
                'gamil api', SCOPES)
            creds = flow.run_local_server(port=0)
        # Save the credentials for the next run
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    
    try:
        service = build('gmail', 'v1', credentials=creds)
        return service
    except HttpError as error:
        print(f'An error occurred: {error}')
        return None
# Function to fetch emails from the last 24 hours
def get_emails(service):
    """Fetches emails from the last 24 hours."""
    if not service:
        return []

    # Calculate the time 24 hours ago
    yesterday = datetime.datetime.now() - datetime.timedelta(days=1)
    query = f'after:{int(yesterday.timestamp())}'

    try:
        # pylint: disable=E1101
        results = service.users().messages().list(userId='me', q=query).execute()
        messages = results.get('messages', [])
        return messages
    except HttpError as error:
        print(f'An error occurred: {error}')
        return []
# Function to get the content of a specific email
def get_email_content(service, msg_id):
    """Gets the content of a specific email."""
    try:
        # pylint: disable=E1101
        message = service.users().messages().get(userId='me', id=msg_id, format='full').execute()
        payload = message.get('payload', {})
        headers = payload.get('headers', [])
        subject = "No Subject"
        sender = "Unknown Sender"

        for header in headers:
            if header['name'] == 'Subject':
                subject = header['value']
            if header['name'] == 'From':
                sender = header['value']

        parts = payload.get('parts', [])
        body = ""

        if parts:
            for part in parts:
                if part['mimeType'] == 'text/plain':
                    data = part['body'].get('data')
                    if data:
                        body += base64.urlsafe_b64decode(data).decode('utf-8')
        else:
            data = payload.get('body', {}).get('data')
            if data:
                body = base64.urlsafe_b64decode(data).decode('utf-8')
        
        return {
            "subject": subject,
            "from": sender,
            "body": body.strip()
        }

    except HttpError as error:
        print(f'An error occurred while fetching email content: {error}')
        return None
# Function to summarize email content using OpenAI
def summarize_email(content):
    """Summarizes the email content using OpenAI."""
    if not openai.api_key:
        return "Error: OPENAI_API_KEY not set. Please create a .env file with your key."

    if not content or not content.get("body"):
        return "Email has no content to summarize."

    prompt = f"Please summarize the following email in a few sentences:\n\nFrom: {content['from']}\nSubject: {content['subject']}\n\n{content['body']}"
    
    try:
        response = openai.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a helpful assistant that summarizes emails."},
                {"role": "user", "content": prompt}
            ]
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"An error occurred with OpenAI API: {e}"
# Main function to fetch and summarize emails
def main():
    """Main function to fetch and summarize emails."""
    print("Fetching Gmail service...")
    service = get_gmail_service()
    
    if not service:
        print("Could not connect to Gmail. Exiting.")
        return

    print("Fetching emails from the last 24 hours...")
    messages = get_emails(service)

    if not messages:
        print("No new emails in the last 24 hours.")
        return

    print(f"Found {len(messages)} new emails. Summarizing...\n")

    for msg in messages:
        msg_id = msg['id']
        email_content = get_email_content(service, msg_id)
        
        if email_content:
            print("-" * 50)
            print(f"From: {email_content['from']}")
            print(f"Subject: {email_content['subject']}")
            
            summary = summarize_email(email_content)
            print("\nSummary:")
            print(summary)
            print("-" * 50 + "\n")

# Run the main function
if __name__ == '__main__':
    main()