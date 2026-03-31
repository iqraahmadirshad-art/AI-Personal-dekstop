# Gmail & LinkedIn Watcher Setup Guide

## Silver Tier Focus Implementation

This guide provides complete setup instructions for the **Gmail Watcher** and **LinkedIn Watcher** - the two critical components for Silver Tier completion.

---

## Overview

### Gmail Watcher
- **Purpose**: Monitors Gmail for new unread/important emails
- **Check Interval**: Every 2 minutes (120 seconds)
- **Output**: Creates action files in `Needs_Action/` folder
- **Features**: Priority detection, keyword filtering, action suggestions

### LinkedIn Watcher
- **Purpose**: Monitors LinkedIn and auto-generates business posts
- **Check Interval**: Every 5 minutes (300 seconds)
- **Output**: Creates action files + post approval requests
- **Features**: 5 business post templates, auto-posting with approval

---

## Part 1: Gmail Watcher Setup

### Step 1: Install Dependencies

```bash
pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client
```

### Step 2: Enable Gmail API

1. **Go to Google Cloud Console**
   - Visit: https://console.cloud.google.com/
   
2. **Create New Project**
   - Click "Select Project" → "New Project"
   - Name: "AI Employee Gmail"
   - Click "Create"

3. **Enable Gmail API**
   - In Dashboard, click "Enable APIs and Services"
   - Search for "Gmail API"
   - Click "Enable"

4. **Create OAuth Credentials**
   - Go to "Credentials" → "Create Credentials" → "OAuth client ID"
   - Application type: **Desktop app**
   - Name: "AI Employee Gmail"
   - Click "Create"
   - Download the credentials JSON file
   - Save as `credentials.json` in project root

### Step 3: Authenticate Gmail

```bash
# Run authentication
python skills/gmail_watcher.py . credentials.json --authenticate
```

This will:
1. Open browser for OAuth consent
2. Sign in with your Google account
3. Grant Gmail permissions
4. Save `token.json` in vault (auto-authenticates future runs)

### Step 4: Test Gmail Watcher

```bash
# Start Gmail Watcher
python skills/gmail_watcher.py .

# In another terminal, send yourself an email with subject "Test"
# Check Needs_Action/ folder for created action file
```

### Step 5: Verify Action File Creation

After sending a test email, check for files like:
```
Needs_Action/EMAIL_20260331_120000_Test_Email.md
```

The action file will contain:
- Email metadata (from, subject, date)
- Email content
- Priority level (high/medium/low)
- Suggested actions

### Gmail Watcher Configuration

Edit `skills/gmail_watcher.py` to customize:

```python
# Check interval (default: 120 seconds)
check_interval=120

# Priority keywords
self.priority_keywords = [
    'urgent', 'asap', 'invoice', 'payment', 'important',
    'deadline', 'emergency', 'action required', 'immediate'
]
```

---

## Part 2: LinkedIn Watcher Setup

### Step 1: Install Playwright

```bash
# Install Playwright
pip install playwright

# Install Chromium browser
playwright install chromium
```

### Step 2: First Run - Manual Login

```bash
# Start LinkedIn Watcher (first run)
python skills/linkedin_watcher.py .
```

**First Run Process:**
1. Watcher will attempt to open LinkedIn
2. You'll need to manually log in to LinkedIn
3. Session will be saved for future runs
4. Subsequent runs will use saved session

### Step 3: Test LinkedIn Post Generation

```bash
# Test post generation (without posting)
python -c "
from skills.linkedin_watcher import LinkedInWatcher
watcher = LinkedInWatcher('.')
post = watcher.generate_business_post('value_proposition')
print('Generated Post:')
print(post['content'])
"
```

### Step 4: Create Test Post Approval Request

```bash
# Create a test post approval request
python -c "
from skills.linkedin_watcher import LinkedInWatcher
watcher = LinkedInWatcher('.')
post = watcher.generate_business_post('educational')
watcher.create_post_approval_request(post)
print('Approval request created in Pending_Approval/')
"
```

Check `Pending_Approval/` for the post approval file.

### LinkedIn Post Templates

The LinkedIn Watcher includes 5 business post templates:

1. **Value Proposition** - Promotes your AI automation services
2. **Educational** - Tips Tuesday style educational content
3. **Case Study** - Client success stories
4. **Industry Insight** - Trends and future predictions
5. **Special Offer** - Promotional offers and CTAs

### Customize Post Templates

Edit `skills/linkedin_watcher.py` → `_load_post_templates()` method:

```python
def _load_post_templates(self) -> List[Dict]:
    return [
        {
            'type': 'your_custom_type',
            'template': """Your custom post content here""",
            'hashtags': ['#Your', '#Hashtags']
        },
        # Add more templates
    ]
```

---

## Part 3: Integration with Orchestrator

### How Watchers Work with Orchestrator

```
┌─────────────────┐
│ Gmail Watcher   │──┐
└─────────────────┘  │
                     │    ┌─────────────────┐
┌─────────────────┐  │    │   Orchestrator  │
│ LinkedIn Watcher│──┼───▶│                 │
└─────────────────┘  │    │  - Creates plans│
                     │    │  - Checks approval
┌─────────────────┐  │    │  - Updates dashboard
│ File Watcher    │──┘    └─────────────────┘
└─────────────────┘           │
                              ▼
                     ┌─────────────────┐
                     │ Needs_Action/   │
                     │ Plans/          │
                     │ Pending_Approval│
                     └─────────────────┘
```

### Running Complete System

```bash
# Terminal 1: Orchestrator
python orchestrator.py

# Terminal 2: Gmail Watcher
python skills/gmail_watcher.py .

# Terminal 3: LinkedIn Watcher
python skills/linkedin_watcher.py .

# Terminal 4: (Optional) File Watcher
python skills/monitor_files.py
```

---

## Part 4: Testing & Verification

### Gmail Watcher Test Checklist

- [ ] Dependencies installed
- [ ] Gmail API enabled in Google Cloud
- [ ] credentials.json downloaded
- [ ] Authentication successful (token.json created)
- [ ] Watcher starts without errors
- [ ] Send test email → Action file created in Needs_Action/
- [ ] Action file contains correct metadata
- [ ] Priority detection working (send email with "urgent" in subject)

### LinkedIn Watcher Test Checklist

- [ ] Playwright installed
- [ ] Chromium browser installed
- [ ] First run login successful
- [ ] Session saved in .linkedin_session/
- [ ] Watcher starts without errors
- [ ] Post generation working
- [ ] Approval request created in Pending_Approval/
- [ ] Can manually approve and post (move to Approved/)

### Verification Commands

```bash
# Check Gmail Watcher status
python -c "
from skills.gmail_watcher import GmailWatcher
watcher = GmailWatcher('.')
print(f'Gmail Service: {\"Connected\" if watcher.service else \"Not Connected\"}')
print(f'Check Interval: {watcher.check_interval}s')
"

# Check LinkedIn Watcher status
python -c "
from skills.linkedin_watcher import LinkedInWatcher
watcher = LinkedInWatcher('.')
print(f'Playwright: {\"Available\" if watcher.playwright_available else \"Not Available\"}')
print(f'Post Templates: {len(watcher.post_templates)}')
print(f'Check Interval: {watcher.check_interval}s')
"
```

---

## Part 5: Troubleshooting

### Gmail Watcher Issues

**Problem**: "Gmail API libraries not installed"
```bash
# Solution
pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client
```

**Problem**: "Authentication failed"
```bash
# Solution:
# 1. Ensure credentials.json is in project root
# 2. Delete token.json if exists
# 3. Re-run authentication
python skills/gmail_watcher.py . credentials.json --authenticate
```

**Problem**: "No messages found"
```bash
# Solution:
# 1. Send yourself an unread email
# 2. Wait for next check cycle (2 minutes)
# 3. Check Logs/ folder for watcher logs
```

**Problem**: "Gmail API quota exceeded"
```bash
# Solution:
# 1. Go to Google Cloud Console
# 2. Increase Gmail API quota
# 3. Or increase check_interval to reduce API calls
```

### LinkedIn Watcher Issues

**Problem**: "Playwright not installed"
```bash
# Solution
pip install playwright
playwright install chromium
```

**Problem**: "LinkedIn did not load"
```bash
# Solution:
# 1. Delete .linkedin_session/ folder
# 2. Re-run watcher
# 3. Manually log in when browser opens
# 4. Wait for session to save
```

**Problem**: "Session expired"
```bash
# Solution:
# 1. Delete .linkedin_session/ folder
# 2. Re-authenticate
python skills/linkedin_watcher.py .
```

**Problem**: "Cannot find chat list"
```bash
# Solution:
# 1. Ensure you're logged into LinkedIn
# 2. Check internet connection
# 3. Increase timeout in code
```

---

## Part 6: Production Configuration

### Gmail Watcher - Production Settings

```python
# For production, increase check interval to reduce API calls
check_interval=300  # 5 minutes instead of 2

# Use specific label filtering instead of all unread
q='is:unread label:important'

# Add rate limiting
max_messages_per_check=5
```

### LinkedIn Watcher - Production Settings

```python
# For production, increase check interval
check_interval=600  # 10 minutes

# Limit post generation
max_posts_per_day=3

# Schedule posting times
post_schedule=['09:00', '13:00', '17:00']  # 9 AM, 1 PM, 5 PM
```

### Logging Configuration

Add to both watchers for better production logging:

```python
# Add rotating file handler
from logging.handlers import RotatingFileHandler

handler = RotatingFileHandler(
    'Logs/gmail_watcher.log',
    maxBytes=10*1024*1024,  # 10 MB
    backupCount=5
)
```

---

## Part 7: Silver Tier Completion Checklist

### Gmail Watcher ✅

- [x] Gmail Watcher skill created (`skills/gmail_watcher.py`)
- [x] Follows BaseWatcher pattern from hackathon doc
- [x] Check interval: 120 seconds
- [x] Priority keyword detection
- [x] Creates action files in Needs_Action/
- [x] Extracts email metadata (from, subject, body)
- [x] Generates suggested actions
- [x] Authentication flow implemented
- [x] Token persistence (token.json)
- [x] Error handling and logging

### LinkedIn Watcher ✅

- [x] LinkedIn Watcher skill created (`skills/linkedin_watcher.py`)
- [x] Follows BaseWatcher pattern from hackathon doc
- [x] Check interval: 300 seconds
- [x] 5 business post templates
- [x] Auto-generates posts for lead generation
- [x] Creates approval requests in Pending_Approval/
- [x] Processes approved posts
- [x] Posts to LinkedIn via Playwright
- [x] Session persistence
- [x] Error handling and logging

### Integration ✅

- [x] Orchestrator processes watcher output
- [x] Planning Agent creates plans for watcher tasks
- [x] Approval workflow handles LinkedIn posts
- [x] Dashboard shows watcher status
- [x] Logging to Logs/ folder

---

## Quick Reference

### Gmail Watcher Commands

```bash
# Authenticate
python skills/gmail_watcher.py . credentials.json --authenticate

# Run watcher
python skills/gmail_watcher.py .

# Run with custom interval
python skills/gmail_watcher.py . credentials.json --interval 300
```

### LinkedIn Watcher Commands

```bash
# Run watcher
python skills/linkedin_watcher.py .

# Run with custom interval
python skills/linkedin_watcher.py . .linkedin_session --interval 600

# Test post generation
python -c "from skills.linkedin_watcher import LinkedInWatcher; w = LinkedInWatcher('.'); print(w.generate_business_post()['content'])"
```

### Check Output

```bash
# List action files
ls Needs_Action/

# List approval requests
ls Pending_Approval/

# Check logs
tail -f Logs/gmail_watcher.log
tail -f Logs/linkedin_watcher.log
```

---

## Next Steps

After Gmail and LinkedIn watchers are working:

1. **Configure Scheduling**
   ```bash
   python scheduler.py . --install
   ```

2. **Set Up Email MCP** (for sending replies)
   ```bash
   python mcp_servers/email_mcp/server.py . credentials.json --authenticate
   ```

3. **Test Complete Workflow**
   - Send email → Gmail Watcher detects → Orchestrator processes
   - Generate LinkedIn post → Approval → Post published

4. **Monitor Dashboard**
   - Check `Dashboard.md` for status updates
   - Review `Briefings/` for daily/weekly reports

---

## Support

- **Documentation**: See `SILVER_TIER_README.md`
- **Hackathon Doc**: `Personal AI Employee Hackathon 0_...md`
- **Issues**: Check Logs/ folder for error details

---

*Gmail & LinkedIn Watcher Setup Complete!* 🎉

*Silver Tier Focus Implementation - Ready for Production*
