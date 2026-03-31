"""
Email MCP Server for AI Employee - Silver Tier

Model Context Protocol (MCP) server for sending emails via Gmail API.
This server exposes email capabilities to Claude Code.

Implements the "Action Layer" from the hackathon architecture.
"""

import os
import sys
import json
import logging
import base64
from pathlib import Path
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import Optional, Dict, List
from datetime import datetime

# Gmail API imports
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
    print("Warning: Gmail API libraries not installed. Install with:")
    print("pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client")

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class EmailMCPServer:
    """
    Email MCP Server that provides email sending capabilities.
    
    Exposes tools via MCP protocol:
    - send_email: Send an email
    - draft_email: Create a draft email
    - send_approval_request: Request approval for sensitive emails
    """
    
    SCOPES = [
        'https://www.googleapis.com/auth/gmail.send',
        'https://www.googleapis.com/auth/gmail.compose',
        'https://www.googleapis.com/auth/gmail.modify'
    ]
    
    def __init__(self, vault_path: str, credentials_path: Optional[str] = None):
        """
        Initialize Email MCP Server.
        
        Args:
            vault_path: Path to the Obsidian vault
            credentials_path: Path to Gmail API credentials
        """
        self.vault_path = Path(vault_path)
        self.credentials_path = credentials_path
        self.token_path = self.vault_path / 'token.json'
        self.logs = self.vault_path / 'Logs'
        self.pending_approval = self.vault_path / 'Pending_Approval'
        self.approved = self.vault_path / 'Approved'
        
        # Ensure directories exist
        self.logs.mkdir(exist_ok=True, parents=True)
        self.pending_approval.mkdir(exist_ok=True, parents=True)
        self.approved.mkdir(exist_ok=True, parents=True)
        
        self.service = None
        
        # Initialize if credentials available
        if gmail_api_available and credentials_path:
            self._initialize_service()
    
    def _initialize_service(self):
        """Initialize Gmail API service."""
        try:
            creds = None
            
            # Load existing token
            if self.token_path.exists():
                creds = Credentials.from_authorized_user_file(
                    str(self.token_path), self.SCOPES
                )
            
            # If no valid credentials, try to refresh or authenticate
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                    # Save refreshed credentials
                    with open(str(self.token_path), 'w') as token:
                        token.write(creds.to_json())
                else:
                    logger.warning("Gmail authentication required")
                    return
            
            self.service = build('gmail', 'v1', credentials=creds)
            logger.info("Email MCP service initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize email service: {e}")
            self.service = None
    
    def send_email(self, to: str, subject: str, body: str, 
                   attachment_path: Optional[str] = None,
                   is_html: bool = False) -> Dict:
        """
        Send an email.
        
        Args:
            to: Recipient email address
            subject: Email subject
            body: Email body content
            attachment_path: Optional path to attachment file
            is_html: Whether body is HTML content
            
        Returns:
            Dictionary with send status and message ID
        """
        if not self.service:
            return {
                'success': False,
                'error': 'Email service not initialized',
                'message_id': None
            }
        
        try:
            # Create message
            message = MIMEMultipart()
            message['to'] = to
            message['subject'] = subject
            
            # Add body
            mime_type = 'html' if is_html else 'plain'
            message.attach(MIMEText(body, mime_type))
            
            # Add attachment if provided
            if attachment_path:
                self._attach_file(message, attachment_path)
            
            # Encode message
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
            
            # Send email
            sent_message = self.service.users().messages().send(
                userId='me',
                body={'raw': raw_message}
            ).execute()
            
            # Log the action
            self._log_action('email_send', {
                'to': to,
                'subject': subject,
                'message_id': sent_message['id']
            })
            
            logger.info(f"Email sent successfully to {to}, message ID: {sent_message['id']}")
            
            return {
                'success': True,
                'message_id': sent_message['id'],
                'thread_id': sent_message.get('threadId', '')
            }
            
        except HttpError as error:
            logger.error(f"Gmail API error: {error}")
            self._log_action('email_send_failed', {
                'to': to,
                'subject': subject,
                'error': str(error)
            })
            return {
                'success': False,
                'error': str(error),
                'message_id': None
            }
        except Exception as e:
            logger.error(f"Error sending email: {e}")
            return {
                'success': False,
                'error': str(e),
                'message_id': None
            }
    
    def _attach_file(self, message: MIMEMultipart, file_path: str):
        """Attach a file to the message."""
        try:
            with open(file_path, "rb") as attachment:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(attachment.read())
            
            encoders.encode_base64(part)
            
            # Get filename from path
            filename = Path(file_path).name
            part.add_header(
                'Content-Disposition',
                f'attachment; filename={filename}'
            )
            
            message.attach(part)
            logger.info(f"Attached file: {filename}")
            
        except Exception as e:
            logger.error(f"Error attaching file: {e}")
            raise
    
    def draft_email(self, to: str, subject: str, body: str,
                    attachment_path: Optional[str] = None,
                    is_html: bool = False) -> Dict:
        """
        Create a draft email (doesn't send).
        
        Args:
            to: Recipient email address
            subject: Email subject
            body: Email body content
            attachment_path: Optional attachment path
            is_html: Whether body is HTML content
            
        Returns:
            Dictionary with draft status and ID
        """
        if not self.service:
            return {
                'success': False,
                'error': 'Email service not initialized',
                'draft_id': None
            }
        
        try:
            # Create message
            message = MIMEMultipart()
            message['to'] = to
            message['subject'] = subject
            
            # Add body
            mime_type = 'html' if is_html else 'plain'
            message.attach(MIMEText(body, mime_type))
            
            # Add attachment if provided
            if attachment_path:
                self._attach_file(message, attachment_path)
            
            # Encode message
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
            
            # Create draft
            draft = self.service.users().drafts().create(
                userId='me',
                body={'message': {'raw': raw_message}}
            ).execute()
            
            # Log the action
            self._log_action('email_draft', {
                'to': to,
                'subject': subject,
                'draft_id': draft['id']
            })
            
            logger.info(f"Email draft created, draft ID: {draft['id']}")
            
            return {
                'success': True,
                'draft_id': draft['id'],
                'message': 'Draft created in Gmail'
            }
            
        except Exception as e:
            logger.error(f"Error creating draft: {e}")
            return {
                'success': False,
                'error': str(e),
                'draft_id': None
            }
    
    def send_approval_request(self, to: str, subject: str, body: str,
                             reason: str, amount: Optional[float] = None) -> Dict:
        """
        Create an approval request file for sensitive email actions.
        
        Args:
            to: Recipient email address
            subject: Email subject
            body: Email body content
            reason: Reason for requiring approval
            amount: Optional monetary amount (for payment-related emails)
            
        Returns:
            Dictionary with approval request status
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_subject = "".join(c for c in subject if c.isalnum() or c in ' -_').strip()[:30]
            
            filename = f"APPROVAL_EMAIL_{timestamp}_{safe_subject}.md"
            filepath = self.pending_approval / filename
            
            content = f"""---
type: email_approval_request
created: {datetime.now().isoformat()}
status: pending
recipient: {to}
subject: {subject}
reason: {reason}
{f'amount: {amount}' if amount else ''}
---

# Email Approval Request

## Email Details
- **To**: {to}
- **Subject**: {subject}
- **Reason for Approval**: {reason}
{f'- **Amount**: ${amount}' if amount else ''}

## Email Content
```
{body}
```

## To Approve
Move this file to `/Approved` folder to send this email.

## To Reject
Move this file to `/Rejected` folder.

## To Modify
Edit this file with changes, then move to `/Approved`.

---
*Created by Email MCP Server at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            
            logger.info(f"Created approval request: {filepath}")
            
            return {
                'success': True,
                'approval_file': str(filepath),
                'message': 'Approval request created. Move to /Approved to send.'
            }
            
        except Exception as e:
            logger.error(f"Error creating approval request: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _log_action(self, action_type: str, details: Dict):
        """Log an action to the logs folder."""
        try:
            log_date = datetime.now().strftime('%Y-%m-%d')
            log_file = self.logs / f'email_{log_date}.json'
            
            # Load existing logs or create new
            if log_file.exists():
                with open(log_file, 'r', encoding='utf-8') as f:
                    logs = json.load(f)
            else:
                logs = []
            
            # Add new log entry
            log_entry = {
                'timestamp': datetime.now().isoformat(),
                'action_type': action_type,
                'actor': 'email_mcp',
                'details': details
            }
            logs.append(log_entry)
            
            # Save logs
            with open(log_file, 'w', encoding='utf-8') as f:
                json.dump(logs, f, indent=2)
                
        except Exception as e:
            logger.error(f"Error logging action: {e}")
    
    def process_approved_emails(self) -> int:
        """
        Process approved email requests from /Approved folder.
        
        Returns:
            Number of emails processed
        """
        approved_files = list(self.approved.glob("APPROVAL_EMAIL_*.md"))
        processed = 0
        
        for filepath in approved_files:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Extract email details from frontmatter
                import re
                frontmatter_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
                
                if frontmatter_match:
                    frontmatter = frontmatter_match.group(1)
                    metadata = {}
                    for line in frontmatter.split('\n'):
                        if ':' in line:
                            key, value = line.split(':', 1)
                            metadata[key.strip()] = value.strip()
                    
                    # Extract email content from code block
                    content_match = re.search(r'```\n(.*?)\n```', content, re.DOTALL)
                    body = content_match.group(1) if content_match else ""
                    
                    # Send email
                    result = self.send_email(
                        to=metadata.get('recipient', ''),
                        subject=metadata.get('subject', ''),
                        body=body
                    )
                    
                    if result['success']:
                        # Move to Done
                        done_path = self.vault_path / 'Done' / f"SENT_{filepath.name}"
                        filepath.rename(done_path)
                        processed += 1
                        logger.info(f"Email sent and file moved to Done: {filepath.name}")
                    else:
                        logger.error(f"Failed to send email: {filepath.name}")
                
            except Exception as e:
                logger.error(f"Error processing approved email: {e}")
        
        return processed
    
    # MCP Tool Definitions
    def get_tools(self) -> List[Dict]:
        """Get MCP tool definitions."""
        return [
            {
                'name': 'send_email',
                'description': 'Send an email to a recipient',
                'inputSchema': {
                    'type': 'object',
                    'properties': {
                        'to': {'type': 'string', 'description': 'Recipient email address'},
                        'subject': {'type': 'string', 'description': 'Email subject'},
                        'body': {'type': 'string', 'description': 'Email body content'},
                        'attachment_path': {'type': 'string', 'description': 'Optional attachment file path'},
                        'is_html': {'type': 'boolean', 'description': 'Whether body is HTML'}
                    },
                    'required': ['to', 'subject', 'body']
                }
            },
            {
                'name': 'draft_email',
                'description': 'Create a draft email without sending',
                'inputSchema': {
                    'type': 'object',
                    'properties': {
                        'to': {'type': 'string', 'description': 'Recipient email address'},
                        'subject': {'type': 'string', 'description': 'Email subject'},
                        'body': {'type': 'string', 'description': 'Email body content'},
                        'attachment_path': {'type': 'string', 'description': 'Optional attachment file path'},
                        'is_html': {'type': 'boolean', 'description': 'Whether body is HTML'}
                    },
                    'required': ['to', 'subject', 'body']
                }
            },
            {
                'name': 'send_approval_request',
                'description': 'Create an approval request for sensitive email actions',
                'inputSchema': {
                    'type': 'object',
                    'properties': {
                        'to': {'type': 'string', 'description': 'Recipient email address'},
                        'subject': {'type': 'string', 'description': 'Email subject'},
                        'body': {'type': 'string', 'description': 'Email body content'},
                        'reason': {'type': 'string', 'description': 'Reason for requiring approval'},
                        'amount': {'type': 'number', 'description': 'Monetary amount if applicable'}
                    },
                    'required': ['to', 'subject', 'body', 'reason']
                }
            }
        ]
    
    def handle_tool_call(self, tool_name: str, arguments: Dict) -> Dict:
        """Handle MCP tool call."""
        if tool_name == 'send_email':
            return self.send_email(**arguments)
        elif tool_name == 'draft_email':
            return self.draft_email(**arguments)
        elif tool_name == 'send_approval_request':
            return self.send_approval_request(**arguments)
        else:
            return {
                'success': False,
                'error': f'Unknown tool: {tool_name}'
            }


# MCP Server Protocol Implementation
def run_mcp_server(vault_path: str, credentials_path: Optional[str] = None):
    """Run the Email MCP server with MCP protocol."""
    server = EmailMCPServer(vault_path, credentials_path)
    
    logger.info("Email MCP Server starting...")
    logger.info(f"Vault path: {vault_path}")
    logger.info(f"Credentials: {credentials_path}")
    
    # Read requests from stdin (MCP protocol)
    for line in sys.stdin:
        try:
            request = json.loads(line.strip())
            
            # Handle different request types
            if request.get('method') == 'initialize':
                response = {
                    'jsonrpc': '2.0',
                    'id': request.get('id'),
                    'result': {
                        'protocolVersion': '2024-11-05',
                        'capabilities': {
                            'tools': {}
                        },
                        'serverInfo': {
                            'name': 'email-mcp',
                            'version': '0.1.0'
                        }
                    }
                }
            
            elif request.get('method') == 'tools/list':
                response = {
                    'jsonrpc': '2.0',
                    'id': request.get('id'),
                    'result': {
                        'tools': server.get_tools()
                    }
                }
            
            elif request.get('method') == 'tools/call':
                tool_name = request.get('params', {}).get('name')
                arguments = request.get('params', {}).get('arguments', {})
                
                result = server.handle_tool_call(tool_name, arguments)
                
                response = {
                    'jsonrpc': '2.0',
                    'id': request.get('id'),
                    'result': {
                        'content': [
                            {
                                'type': 'text',
                                'text': json.dumps(result, indent=2)
                            }
                        ]
                    }
                }
            
            elif request.get('method') == 'notifications/initialized':
                # No response needed for notification
                continue
            
            else:
                response = {
                    'jsonrpc': '2.0',
                    'id': request.get('id'),
                    'error': {
                        'code': -32601,
                        'message': f'Method not found: {request.get("method")}'
                    }
                }
            
            # Send response
            print(json.dumps(response), flush=True)
            
        except json.JSONDecodeError:
            logger.error("Invalid JSON received")
        except Exception as e:
            logger.error(f"Error handling request: {e}")
            response = {
                'jsonrpc': '2.0',
                'id': request.get('id', 0),
                'error': {
                    'code': -32603,
                    'message': str(e)
                }
            }
            print(json.dumps(response), flush=True)


# Main entry point
if __name__ == "__main__":
    vault_path = sys.argv[1] if len(sys.argv) > 1 else "."
    credentials_path = sys.argv[2] if len(sys.argv) > 2 else None
    
    # Check for --authenticate flag
    if len(sys.argv) > 1 and sys.argv[1] == '--authenticate':
        # Run authentication flow
        if not gmail_api_available:
            print("Gmail API libraries not installed")
            sys.exit(1)
        
        creds_path = sys.argv[2] if len(sys.argv) > 2 else 'credentials.json'
        token_path = Path('.') / 'token.json'
        
        print("\n=== Gmail Authentication for Email MCP ===")
        print(f"Credentials file: {creds_path}")
        print(f"Token will be saved to: {token_path}\n")
        
        try:
            flow = InstalledAppFlow.from_client_secrets_file(creds_path, EmailMCPServer.SCOPES)
            creds = flow.run_local_server(port=0)
            
            token_path.parent.mkdir(exist_ok=True)
            with open(str(token_path), 'w') as token:
                token.write(creds.to_json())
            
            print("\n✓ Authentication successful!")
            print(f"Token saved to: {token_path}")
            
        except Exception as e:
            print(f"\n✗ Authentication failed: {e}")
            sys.exit(1)
    else:
        # Run MCP server
        run_mcp_server(vault_path, credentials_path)
