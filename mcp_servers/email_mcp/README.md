# Email MCP Server for AI Employee

Model Context Protocol (MCP) server for email operations.

## Setup

### 1. Install Dependencies

```bash
pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client
```

### 2. Enable Gmail API

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Enable Gmail API
4. Create OAuth 2.0 credentials (Desktop app)
5. Download credentials.json

### 3. Authenticate

```bash
# Authenticate with Gmail
python mcp_servers/email_mcp/server.py . credentials.json --authenticate
```

### 4. Configure in Claude Code

Add to your Claude Code MCP configuration:

```json
{
  "mcpServers": {
    "email": {
      "command": "python",
      "args": ["C:/path/to/mcp_servers/email_mcp/server.py", "C:/path/to/vault"],
      "env": {}
    }
  }
}
```

## Available Tools

### send_email
Send an email immediately.

**Parameters:**
- `to` (required): Recipient email address
- `subject` (required): Email subject
- `body` (required): Email body content
- `attachment_path` (optional): Path to attachment file
- `is_html` (optional): Whether body is HTML (default: false)

### draft_email
Create a draft email without sending.

**Parameters:** Same as send_email

### send_approval_request
Create an approval request file for sensitive emails.

**Parameters:**
- `to` (required): Recipient email address
- `subject` (required): Email subject
- `body` (required): Email body content
- `reason` (required): Reason for requiring approval
- `amount` (optional): Monetary amount if applicable

## Human-in-the-Loop Pattern

For sensitive emails (payments, contracts, large amounts):

1. Call `send_approval_request` instead of `send_email`
2. Approval file created in `/Pending_Approval`
3. Human reviews and moves file to `/Approved`
4. Email MCP processes approved files automatically
5. Sent emails moved to `/Done`

## Logging

All email actions are logged to `/Logs/email_YYYY-MM-DD.json`

## Security Notes

- Never send sensitive information without approval
- Credentials stored in token.json (never commit to git)
- Approval required for payments > $100
- Approval required for new recipients
