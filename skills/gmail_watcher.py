"""
Gmail Watcher Skill for AI Employee - Silver Tier

Monitors Gmail for new unread/important messages and creates action files
in the Needs_Action folder for Claude Code to process.

This implements the "Perception Layer" from the hackathon architecture.
"""

import os
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
import base64
from email import message_from_bytes

# Optional Gmail API imports (will be lazy-loaded)
gmail_api_available = False
try:
    from google.oauth2.credentials import Credentials
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from google.auth.transport.requests import Request
    from google_auth_oauthlib.flow import InstalledAppFlow
    gmail_api_available = True
except ImportError:
    pass

logger = logging.getLogger(__name__)

class GmailWatcher:
    """
    Gmail Watcher that monitors inbox for new messages.
    
    Follows the BaseWatcher pattern from the hackathon document.
    """
    
    # Scopes for Gmail API
    SCOPES = ['https://www.googleapis.com/auth/gmail.readonly',
              'https://www.googleapis.com/auth/gmail.modify']
    
    def __init__(self, vault_path: str, credentials_path: Optional[str] = None, 
                 check_interval: int = 120):
        """
        Initialize Gmail Watcher.
        
        Args:
            vault_path: Path to the Obsidian vault
            credentials_path: Path to Gmail API credentials JSON file
            check_interval: How often to check for new emails (seconds)
        """
        self.vault_path = Path(vault_path)
        self.needs_action = self.vault_path / 'Needs_Action'
        self.inbox = self.vault_path / 'Inbox'
        self.logs = self.vault_path / 'Logs'
        self.credentials_path = credentials_path
        self.check_interval = check_interval
        self.processed_ids = set()
        self.service = None
        
        # Ensure directories exist
        self.needs_action.mkdir(exist_ok=True)
        self.inbox.mkdir(exist_ok=True)
        self.logs.mkdir(exist_ok=True)
        
        # Priority keywords
        self.priority_keywords = [
            'urgent', 'asap', 'invoice', 'payment', 'important',
            'deadline', 'emergency', 'action required', 'immediate'
        ]
        
        # Initialize Gmail service if credentials available
        if gmail_api_available and credentials_path:
            self._initialize_service()
    
    def _initialize_service(self):
        """Initialize Gmail API service."""
        try:
            creds = None
            token_path = self.vault_path / 'token.json'
            
            # Load existing token if available
            if token_path.exists():
                creds = Credentials.from_authorized_user_file(
                    str(token_path), self.SCOPES
                )
            
            # If no valid credentials, attempt to authenticate
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    logger.warning("Gmail authentication required. Please run authentication flow.")
                    return
                
                # Save the credentials for next time
                with open(str(token_path), 'w') as token:
                    token.write(creds.to_json())
            
            self.service = build('gmail', 'v1', credentials=creds)
            logger.info("Gmail service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Gmail service: {e}")
            self.service = None
    
    def check_for_updates(self) -> List[Dict]:
        """
        Check Gmail for new unread/important messages.
        
        Returns:
            List of new message dictionaries
        """
        if not self.service:
            logger.warning("Gmail service not initialized, skipping check")
            return []
        
        try:
            # Search for unread messages
            results = self.service.users().messages().list(
                userId='me',
                q='is:unread',
                maxResults=10
            ).execute()
            
            messages = results.get('messages', [])
            
            # Filter out already processed messages
            new_messages = []
            for msg in messages:
                if msg['id'] not in self.processed_ids:
                    new_messages.append(msg)
            
            logger.info(f"Found {len(new_messages)} new unread messages")
            return new_messages
            
        except HttpError as error:
            logger.error(f"Gmail API error: {error}")
            return []
        except Exception as e:
            logger.error(f"Error checking Gmail: {e}")
            return []
    
    def _get_message_details(self, message_id: str) -> Dict:
        """
        Get full message details.
        
        Args:
            message_id: Gmail message ID
            
        Returns:
            Dictionary with message details
        """
        try:
            msg = self.service.users().messages().get(
                userId='me', 
                id=message_id,
                format='full'
            ).execute()
            
            # Extract headers
            headers = msg.get('payload', {}).get('headers', [])
            header_dict = {}
            for header in headers:
                header_dict[header['name']] = header['value']
            
            # Get message body
            body = self._get_message_body(msg)
            
            # Determine priority
            priority = self._determine_priority(header_dict, body)
            
            return {
                'id': message_id,
                'from': header_dict.get('From', 'Unknown'),
                'to': header_dict.get('To', ''),
                'subject': header_dict.get('Subject', 'No Subject'),
                'date': header_dict.get('Date', ''),
                'snippet': msg.get('snippet', ''),
                'body': body,
                'priority': priority,
                'thread_id': msg.get('threadId', '')
            }
            
        except Exception as e:
            logger.error(f"Error getting message details: {e}")
            return None
    
    def _get_message_body(self, msg: Dict) -> str:
        """Extract message body from Gmail message."""
        try:
            parts = msg.get('payload', {}).get('parts', [])
            
            # Try to find text/plain part
            for part in parts:
                if part.get('mimeType') == 'text/plain':
                    data = part.get('body', {}).get('data', '')
                    if data:
                        return base64.urlsafe_b64decode(data).decode('utf-8')
            
            # Fallback to snippet if no body found
            return msg.get('snippet', '')
            
        except Exception as e:
            logger.error(f"Error extracting message body: {e}")
            return msg.get('snippet', '')
    
    def _determine_priority(self, headers: Dict, body: str) -> str:
        """
        Determine message priority based on content.
        
        Args:
            headers: Message headers
            body: Message body
            
        Returns:
            'high', 'medium', or 'low'
        """
        # Check importance header
        importance = headers.get('Importance', '').lower()
        if importance in ['high', 'urgent']:
            return 'high'
        
        # Check priority header
        priority = headers.get('Priority', '').lower()
        if priority in ['urgent', 'high']:
            return 'high'
        
        # Check subject and body for priority keywords
        text_to_check = f"{headers.get('Subject', '')} {body}".lower()
        
        for keyword in self.priority_keywords:
            if keyword in text_to_check:
                return 'high'
        
        # Check if from important contact (could be enhanced)
        sender = headers.get('From', '').lower()
        important_domains = ['client', 'company', 'business']  # Customize as needed
        for domain in important_domains:
            if domain in sender:
                return 'medium'
        
        return 'low'
    
    def create_action_file(self, message: Dict) -> Optional[Path]:
        """
        Create an action file in Needs_Action folder for a message.
        
        Args:
            message: Message dictionary from check_for_updates
            
        Returns:
            Path to created action file, or None if failed
        """
        try:
            # Get full message details
            msg_details = self._get_message_details(message['id'])
            if not msg_details:
                return None
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_subject = "".join(c for c in msg_details['subject'] 
                                   if c.isalnum() or c in ' -_').strip()[:50]
            
            filename = f"EMAIL_{timestamp}_{safe_subject}.md"
            filepath = self.needs_action / filename
            
            # Determine suggested actions based on content
            suggested_actions = self._get_suggested_actions(msg_details)
            
            content = f"""---
type: email
from: {msg_details['from']}
to: {msg_details['to']}
subject: {msg_details['subject']}
received: {datetime.now().isoformat()}
priority: {msg_details['priority']}
status: pending
gmail_id: {msg_details['id']}
thread_id: {msg_details['thread_id']}
---

# Email Received

## Header Information
- **From**: {msg_details['from']}
- **To**: {msg_details['to']}
- **Subject**: {msg_details['subject']}
- **Date**: {msg_details['date']}
- **Priority**: {msg_details['priority'].upper()}

## Email Content
{msg_details['body']}

## Suggested Actions
{suggested_actions}

## Processing Notes
- [ ] Read and understand the email content
- [ ] Determine appropriate response based on Company Handbook
- [ ] Draft reply if needed (requires approval for new contacts)
- [ ] Archive email after processing
- [ ] Update Dashboard with action taken

---
*Created by Gmail Watcher at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            
            # Mark as processed
            self.processed_ids.add(message['id'])
            
            logger.info(f"Created action file: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Error creating action file: {e}")
            return None
    
    def _get_suggested_actions(self, msg_details: Dict) -> str:
        """Generate suggested actions based on email content."""
        actions = []
        subject = msg_details['subject'].lower()
        body = msg_details['body'].lower()
        text = f"{subject} {body}"
        
        # Check for invoice/payment requests
        if any(word in text for word in ['invoice', 'payment', 'bill', 'pay']):
            actions.append("- [ ] **URGENT**: Review payment/invoice request")
            actions.append("- [ ] Verify amount and legitimacy")
            actions.append("- [ ] Create approval request if amount > $100")
        
        # Check for meeting requests
        if any(word in text for word in ['meeting', 'schedule', 'appointment', 'call']):
            actions.append("- [ ] Check calendar availability")
            actions.append("- [ ] Respond with available time slots")
        
        # Check for questions
        if '?' in msg_details['body']:
            actions.append("- [ ] Draft response to questions")
        
        # Check for attachments (would need to check message parts)
        actions.append("- [ ] Check for attachments and process if present")
        
        # Default actions
        if not actions:
            actions.append("- [ ] Reply to sender")
            actions.append("- [ ] Archive after processing")
        
        return "\n".join(actions)
    
    def mark_as_read(self, message_id: str):
        """Mark a message as read in Gmail."""
        if not self.service:
            return
        
        try:
            self.service.users().messages().modify(
                userId='me',
                id=message_id,
                body={'removeLabelIds': ['UNREAD']}
            ).execute()
            logger.info(f"Marked message {message_id} as read")
        except Exception as e:
            logger.error(f"Error marking message as read: {e}")
    
    def run(self):
        """
        Run the Gmail watcher in a continuous loop.
        
        This is the main entry point for running as a standalone process.
        """
        logger.info(f"Starting Gmail Watcher (check interval: {self.check_interval}s)")
        
        if not self.service:
            logger.error("Gmail service not available. Please configure credentials.")
            logger.error("Watcher will continue running but won't check Gmail.")
        
        while True:
            try:
                if self.service:
                    messages = self.check_for_updates()
                    for message in messages:
                        self.create_action_file(message)
                
            except Exception as e:
                logger.error(f"Error in Gmail watcher loop: {e}")
            
            # Wait for next check
            import time
            time.sleep(self.check_interval)


def authenticate_gmail(credentials_path: str, vault_path: str):
    """
    Run the Gmail OAuth authentication flow.
    
    Args:
        credentials_path: Path to client_secret.json from Google Cloud Console
        vault_path: Path to store the token.json file
    """
    if not gmail_api_available:
        print("Gmail API libraries not installed. Install with:")
        print("pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client")
        return
    
    SCOPES = ['https://www.googleapis.com/auth/gmail.readonly',
              'https://www.googleapis.com/auth/gmail.modify']
    
    creds = None
    token_path = Path(vault_path) / 'token.json'
    
    # Show authentication URL
    print("\n=== Gmail Authentication ===")
    print(f"Credentials file: {credentials_path}")
    print(f"Token will be saved to: {token_path}")
    print("\nOpening browser for authentication...")
    
    try:
        flow = InstalledAppFlow.from_client_secrets_file(
            credentials_path, SCOPES
        )
        creds = flow.run_local_server(port=0)
        
        # Save credentials
        token_path.parent.mkdir(exist_ok=True)
        with open(str(token_path), 'w') as token:
            token.write(creds.to_json())
        
        print("\n✓ Authentication successful!")
        print(f"Token saved to: {token_path}")
        print("\nYou can now start the Gmail Watcher.")
        
    except Exception as e:
        print(f"\n✗ Authentication failed: {e}")


# Main entry point
if __name__ == "__main__":
    import sys
    
    vault_path = sys.argv[1] if len(sys.argv) > 1 else "."
    credentials_path = sys.argv[2] if len(sys.argv) > 2 else None
    
    # Check for auth flag
    if len(sys.argv) > 1 and sys.argv[1] == '--authenticate':
        creds_path = sys.argv[2] if len(sys.argv) > 2 else 'credentials.json'
        authenticate_gmail(creds_path, ".")
        sys.exit(0)
    
    # Start watcher
    watcher = GmailWatcher(
        vault_path=vault_path,
        credentials_path=credentials_path,
        check_interval=120
    )
    
    try:
        watcher.run()
    except KeyboardInterrupt:
        print("\nGmail Watcher stopped by user")
