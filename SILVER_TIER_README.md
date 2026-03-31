# AI Employee - Silver Tier Implementation

## Overview

This is the complete **Silver Tier** implementation of the Personal AI Employee hackathon project. The Silver Tier builds upon the Bronze Tier foundation to create a functional autonomous assistant with multi-channel monitoring, approval workflows, and automated business operations.

**Tagline:** *Your 24/7 autonomous business assistant with human oversight*

---

## Silver Tier Deliverables Checklist

✅ **All Bronze Requirements**
- [x] Obsidian vault with Dashboard.md and Company_Handbook.md
- [x] Working Watcher script (file system monitoring)
- [x] Claude Code reading from and writing to vault
- [x] Basic folder structure: /Inbox, /Needs_Action, /Done

✅ **Silver Tier Requirements**
- [x] Two or more Watcher scripts (Gmail + WhatsApp + LinkedIn)
- [x] Automatic LinkedIn posting for business lead generation
- [x] Claude reasoning loop that creates Plan.md files
- [x] One working MCP server (Email MCP)
- [x] Human-in-the-loop approval workflow
- [x] Basic scheduling via cron/Task Scheduler
- [x] All AI functionality implemented as Agent Skills

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    EXTERNAL SOURCES                             │
├─────────────────┬─────────────────┬─────────────────────────────┤
│     Gmail       │    WhatsApp     │     LinkedIn      │  Files  │
└────────┬────────┴────────┬────────┴─────────┬────────┴────┬─────┘
         │                 │                  │             │
         ▼                 ▼                  ▼             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    PERCEPTION LAYER (Watchers)                  │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐            │
│  │ Gmail Watcher│ │WhatsApp Watch│ │LinkedIn Watch│            │
│  │  (skills/)   │ │ (Playwright) │ │ (Playwright) │            │
│  └──────┬───────┘ └──────┬───────┘ └──────┬───────┘            │
└─────────┼────────────────┼────────────────┼────────────────────┘
          │                │                │
          ▼                ▼                ▼
┌─────────────────────────────────────────────────────────────────┐
│                    OBSIDIAN VAULT (Local)                       │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ /Needs_Action/  │ /Plans/  │ /Done/  │ /Logs/            │  │
│  ├──────────────────────────────────────────────────────────┤  │
│  │ Dashboard.md    │ Company_Handbook.md │ Business_Goals.md│  │
│  ├──────────────────────────────────────────────────────────┤  │
│  │ /Pending_Approval/  │  /Approved/  │  /Rejected/         │  │
│  │ /Briefings/         │  /Inbox/     │  /In_Progress/      │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────────────────────────────┬────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────┐
│                    REASONING LAYER                              │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │   Planning Agent (create_plan.py)                         │ │
│  │   Creates Plan.md with task breakdowns                    │ │
│  └───────────────────────────────────────────────────────────┘ │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │   Approval Workflow (approval_workflow.py)                │ │
│  │   Manages human-in-the-loop approvals                     │ │
│  └───────────────────────────────────────────────────────────┘ │
└────────────────────────────────┬────────────────────────────────┘
                                 │
              ┌──────────────────┴───────────────────┐
              ▼                                      ▼
┌────────────────────────────┐    ┌────────────────────────────────┐
│    HUMAN-IN-THE-LOOP       │    │         ACTION LAYER           │
│  ┌──────────────────────┐  │    │  ┌─────────────────────────┐   │
│  │ Review Approval Files│──┼───▶│  │    MCP SERVERS          │   │
│  │ Move to /Approved    │  │    │  │  ┌──────┐ ┌──────────┐  │   │
│  └──────────────────────┘  │    │  │  │Email │ │ LinkedIn │  │   │
│                            │    │  │  │ MCP  │ │   MCP    │  │   │
└────────────────────────────┘    │  │  └──┬───┘ └────┬─────┘  │   │
                                  │  └─────┼──────────┼────────┘   │
                                  └────────┼──────────┼────────────┘
                                           │          │
                                           ▼          ▼
                                  ┌────────────────────────────────┐
                                  │     EXTERNAL ACTIONS           │
                                  │  Send Email │ Post to LinkedIn │
                                  └────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                    ORCHESTRATION LAYER                          │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │              orchestrator.py (Master Process)             │ │
│  │   Coordinates all watchers, skills, and workflows         │ │
│  └───────────────────────────────────────────────────────────┘ │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │              scheduler.py (Task Scheduler)                │ │
│  │   Cron/Task Scheduler integration for scheduled tasks     │ │
│  └───────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

---

## Installation

### Prerequisites

1. **Python 3.13 or higher**
   ```bash
   python --version
   ```

2. **Node.js v24+ LTS** (for MCP servers)
   ```bash
   node --version
   ```

3. **Obsidian** (free)
   - Download from: https://obsidian.md/download

4. **Claude Code** subscription
   - Install: `npm install -g @anthropic/claude-code`

### Step 1: Install Dependencies

```bash
# Navigate to project directory
cd "C:\Users\Ahmad Irshad\Documents\GitHub\AI-Personal-dekstop"

# Install Python dependencies
pip install -r requirements.txt

# Install Playwright browsers (for WhatsApp and LinkedIn)
playwright install chromium
```

### Step 2: Configure Gmail API (Optional but Recommended)

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable Gmail API
4. Create OAuth 2.0 credentials (Desktop app)
5. Download as `credentials.json`
6. Place in project root

```bash
# Authenticate Gmail
python skills/gmail_watcher.py . credentials.json --authenticate
```

### Step 3: Configure Email MCP Server

```bash
# Authenticate Email MCP
python mcp_servers/email_mcp/server.py . credentials.json --authenticate
```

### Step 4: Configure Claude Code MCP

Create or edit `.claude/mcp.json`:

```json
{
  "mcpServers": {
    "email": {
      "command": "python",
      "args": [
        "C:/Users/Ahmad Irshad/Documents/GitHub/AI-Personal-dekstop/mcp_servers/email_mcp/server.py",
        "C:/Users/Ahmad Irshad/Documents/GitHub/AI-Personal-dekstop"
      ]
    }
  }
}
```

### Step 5: Install Scheduled Tasks

**Windows:**
```bash
python scheduler.py . --install
```

**Linux/Mac:**
```bash
python scheduler.py . --install
# Then run: crontab logs/ai_employee_crontab.txt
```

---

## Folder Structure

```
AI-Personal-dekstop/
├── skills/                     # All AI Employee skills
│   ├── gmail_watcher.py       # Gmail monitoring
│   ├── whatsapp_watcher.py    # WhatsApp monitoring
│   ├── linkedin_watcher.py    # LinkedIn monitoring & posting
│   ├── create_plan.py         # Planning Agent
│   ├── approval_workflow.py   # HITL approval manager
│   ├── generate_briefing.py   # CEO briefing generator
│   ├── monitor_files.py       # File system watcher
│   └── process_task.py        # Task processor
├── mcp_servers/                # MCP servers
│   └── email_mcp/
│       ├── server.py          # Email MCP server
│       └── README.md
├── mcp_servers/                # Additional MCP servers
├── orchestrator.py             # Main orchestration process
├── scheduler.py                # Task scheduler
├── Dashboard.md                # Main dashboard
├── Company_Handbook.md         # Rules and guidelines
├── Business_Goals.md           # Business objectives
├── SKILLS.md                   # Skills configuration
├── requirements.txt            # Python dependencies
├── Inbox/                      # New items awaiting processing
├── Needs_Action/               # Items requiring AI action
├── Plans/                      # Generated task plans
├── Pending_Approval/           # Awaiting human approval
├── Approved/                   # Approved for execution
├── Rejected/                   # Rejected items
├── Done/                       # Completed tasks
├── Logs/                       # System logs
└── Briefings/                  # CEO briefings
```

---

## Usage

### Starting the System

**Option 1: Manual Start**
```bash
# Start orchestrator
python orchestrator.py

# Start individual watchers (in separate terminals)
python skills/gmail_watcher.py .
python skills/whatsapp_watcher.py .
python skills/linkedin_watcher.py .
```

**Option 2: Scheduled Tasks**
```bash
# Install scheduled tasks (runs automatically)
python scheduler.py . --install
```

### Daily Operations

1. **Morning Briefing** (8:00 AM automatic)
   - Check `Briefings/` folder for daily briefing
   - Review pending approvals in `Pending_Approval/`

2. **Throughout the Day**
   - Watchers monitor Gmail, WhatsApp, LinkedIn
   - New items appear in `Needs_Action/`
   - Plans generated in `Plans/`
   - Approval requests in `Pending_Approval/`

3. **Human Approval Workflow**
   - Review files in `Pending_Approval/`
   - Move to `Approved/` to execute
   - Move to `Rejected/` with reason

4. **Weekly Briefing** (Sunday 8:00 PM automatic)
   - Comprehensive business audit
   - Revenue tracking
   - Bottleneck analysis
   - Proactive suggestions

---

## Skills Overview

### Perception Layer (Watchers)

| Skill | Description | Interval |
|-------|-------------|----------|
| **Gmail Watcher** | Monitors Gmail for unread/important emails | 2 minutes |
| **WhatsApp Watcher** | Monitors WhatsApp Web for priority messages | 30 seconds |
| **LinkedIn Watcher** | Monitors LinkedIn, generates business posts | 5 minutes |
| **File Monitor** | Monitors Drop_Folder for new files | Continuous |

### Reasoning Layer

| Skill | Description |
|-------|-------------|
| **Planning Agent** | Creates detailed Plan.md files with task breakdowns |
| **Approval Workflow** | Manages human-in-the-loop approval process |

### Action Layer

| MCP Server | Tools |
|------------|-------|
| **Email MCP** | send_email, draft_email, send_approval_request |
| **LinkedIn MCP** | Auto-posting (via LinkedIn Watcher) |

### Reporting

| Skill | Description |
|-------|-------------|
| **CEO Briefing Generator** | Daily and weekly business briefings |

---

## Workflows

### Email Processing Workflow

1. Gmail Watcher detects new email
2. Creates action file in `Needs_Action/`
3. Planning Agent creates `Plan.md`
4. Check if approval required (new contact, payment, etc.)
5. If approval needed → `Pending_Approval/`
6. Human reviews and moves to `Approved/`
7. Email MCP sends email
8. Move to `Done/`, update Dashboard

### WhatsApp Processing Workflow

1. WhatsApp Watcher detects priority message
2. Creates action file in `Needs_Action/`
3. Planning Agent creates `Plan.md`
4. Draft response per Company Handbook
5. Business leads require approval
6. Send response (after approval)
7. Move to `Done/`

### LinkedIn Auto-Posting Workflow

1. LinkedIn Watcher generates business post
2. Creates approval request in `Pending_Approval/`
3. Human reviews post content
4. Move to `Approved/`
5. LinkedIn MCP publishes post
6. Monitor engagement
7. Log results in `Done/`

### Payment Processing Workflow

1. Payment request detected (email/WhatsApp)
2. Creates approval request (ALWAYS requires approval)
3. Human reviews payment details
4. Verifies recipient and amount
5. Moves to `Approved/`
6. Process payment via Banking MCP (future)
7. Log transaction, move to `Done/`

---

## Configuration

### Company_Handbook.md

Define your rules of engagement:
- Communication guidelines
- Priority levels
- Approval thresholds
- Working hours
- Security protocols

### Business_Goals.md

Define your business objectives:
- Revenue targets
- Key metrics
- Active projects
- Service pricing
- Subscription audit rules

### Approval Thresholds

| Action | Auto-Approve | Require Approval |
|--------|--------------|------------------|
| Payments < $50 | ✓ (recurring only) | - |
| Payments $50-$100 | - | AI with history |
| Payments > $100 | - | ✓ Always |
| Email to existing contact | ✓ | - |
| Email to new contact | - | ✓ Always |
| LinkedIn posts | - | ✓ Always |
| Contract discussions | - | ✓ Always |

---

## Monitoring & Logging

### Dashboard

Real-time status in `Dashboard.md`:
- Active processes count
- Pending actions count
- Tasks processed today
- Last check timestamp

### Logs

Located in `Logs/` folder:
- `email_YYYY-MM-DD.json` - Email actions
- `payments_YYYY-MM-DD.json` - Payment logs
- `approval_workflow_YYYY-MM-DD.json` - Approval history
- `*_watcher.log` - Watcher logs

### Briefings

Located in `Briefings/` folder:
- Daily briefings (8:00 AM)
- Weekly briefings (Sunday 8:00 PM)

---

## Security

### Credential Management

- **NEVER** commit credentials to git
- Store in environment variables or `.env` file
- Use `token.json` for OAuth tokens (git-ignored)
- Rotate credentials monthly

### Human-in-the-Loop

Sensitive actions ALWAYS require approval:
- Payments over $100
- Emails to new contacts
- LinkedIn posts
- Contract discussions
- Any irreversible action

### Audit Trail

All actions logged with:
- Timestamp
- Action type
- Actor (which skill/MCP)
- Target/recipient
- Result (success/failure)
- Approval status

---

## Troubleshooting

### Gmail Watcher Not Working

1. Check authentication: `python skills/gmail_watcher.py . --authenticate`
2. Verify `token.json` exists
3. Check Gmail API is enabled in Google Cloud Console
4. Review logs in `Logs/`

### WhatsApp Watcher Not Working

1. Ensure Playwright installed: `playwright install chromium`
2. First run requires manual QR code scan
3. Session saved in `.whatsapp_session/`
4. Check WhatsApp Web is accessible

### LinkedIn Watcher Not Working

1. Ensure Playwright installed
2. First run requires manual login
3. Session saved in `.linkedin_session/`
4. Check for LinkedIn session changes

### Approval Files Not Processing

1. Check files are in correct folder (`Pending_Approval/`)
2. Verify file naming starts with `APPROVAL_`
3. Run orchestrator manually: `python orchestrator.py`
4. Check logs for errors

### Scheduled Tasks Not Running

**Windows:**
1. Open Task Scheduler
2. Find tasks starting with `AI_Employee_`
3. Check task status and history
4. Re-run: `python scheduler.py . --install`

**Linux/Mac:**
1. Check crontab: `crontab -l`
2. Verify cron daemon running
3. Re-install: `python scheduler.py . --install`

---

## Testing

### Test Email MCP

```bash
# Test send (requires approval)
python mcp_servers/email_mcp/server.py . --test
```

### Test Planning Agent

```bash
# Create test task
echo "---\ntype: test\npriority: low\n---\n\nTest task" > Needs_Action/TEST_TASK.md

# Run orchestrator
python orchestrator.py

# Check Plans/ folder for generated plan
```

### Test Approval Workflow

```bash
# Check approval status
python skills/approval_workflow.py .

# Process approved items
python skills/approval_workflow.py . --process
```

### Test Briefing Generator

```bash
# Generate daily briefing
python skills/generate_briefing.py . --daily

# Generate weekly briefing
python skills/generate_briefing.py . --weekly
```

---

## Next Steps (Gold Tier)

To advance to Gold Tier, add:

1. **Odoo Integration**
   - Self-hosted Odoo Community
   - Accounting system integration
   - MCP server for Odoo APIs

2. **Additional Social Platforms**
   - Facebook integration
   - Instagram integration
   - Twitter (X) integration

3. **Multiple MCP Servers**
   - Browser MCP for web automation
   - Calendar MCP for scheduling
   - Banking MCP for payments

4. **Enhanced Features**
   - Weekly business audit
   - Error recovery systems
   - Comprehensive audit logging
   - Ralph Wiggum loop for persistence

---

## Support & Resources

### Documentation
- [Hackathon Document](./Personal%20AI%20Employee%20Hackathon%200_%20Building%20Autonomous%20FTEs%20in%202026.md)
- [Company Handbook](./Company_Handbook.md)
- [Business Goals](./Business_Goals.md)
- [Skills Configuration](./SKILLS.md)

### Learning Resources
- Claude Code Docs: https://platform.claude.com/docs
- MCP Protocol: https://modelcontextprotocol.io
- Playwright: https://playwright.dev
- Gmail API: https://developers.google.com/gmail/api

### Community
- Wednesday Research Meeting: Zoom (see hackathon doc)
- YouTube: https://www.youtube.com/@panaversity

---

## Version History

### v0.2.0 (Silver Tier) - 2026-03-31
- ✅ Gmail Watcher
- ✅ WhatsApp Watcher
- ✅ LinkedIn Watcher & Auto-Poster
- ✅ Planning Agent
- ✅ Approval Workflow
- ✅ Email MCP Server
- ✅ Scheduler (cron/Task Scheduler)
- ✅ CEO Briefing Generator

### v0.1.0 (Bronze Tier) - 2026-03-31
- ✅ Basic folder structure
- ✅ Dashboard.md
- ✅ Company_Handbook.md
- ✅ File System Watcher
- ✅ Basic Orchestrator

---

*Silver Tier Implementation Complete!*

**Estimated Build Time:** 20-30 hours
**Status:** ✅ Complete
**Next Tier:** Gold Tier (40+ hours)
