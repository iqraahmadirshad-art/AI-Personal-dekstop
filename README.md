# Personal AI Employee - Silver Tier Complete! 🎉

**A fully autonomous AI assistant that manages your personal and business affairs 24/7.**

**Tier:** ✅ **SILVER** | **Version:** 0.2.0 | **Status:** Operational

---

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium

# Start the system
python orchestrator.py

# Or install scheduled tasks for automation
python scheduler.py . --install
```

---

## Silver Tier Features

### 👁️ Multi-Channel Perception

| Watcher | Description | Interval |
|---------|-------------|----------|
| **Gmail Watcher** | Monitors Gmail for unread/important emails | 2 min |
| **WhatsApp Watcher** | Monitors WhatsApp Web for priority messages | 30 sec |
| **LinkedIn Watcher** | Monitors LinkedIn, auto-generates business posts | 5 min |
| **File Monitor** | Monitors Drop_Folder for new files | Continuous |

### 🧠 Reasoning & Planning

- **Planning Agent**: Automatically creates detailed Plan.md files for all tasks
- **Task Breakdown**: Complex tasks broken into actionable steps
- **Progress Tracking**: Checkboxes and status tracking
- **Time Estimation**: Based on task complexity

### ✋ Action Capabilities

- **Email MCP Server**: Send emails via Gmail API
- **Draft & Approve**: Review before sending
- **LinkedIn Auto-Post**: Business content for lead generation
- **Audit Logging**: All actions logged for review

### 🔒 Human-in-the-Loop Safety

- **Approval Workflow**: Sensitive actions require human approval
- **File-Based System**: Pending_Approval → Approved → Execute → Done
- **Expiry Tracking**: Automatic approval timeout
- **Rejection Support**: Reject with reasons

### ⏰ Scheduling

- **Windows Task Scheduler**: Native Windows integration
- **Cron Jobs**: Linux/Mac support
- **Pre-configured Tasks**: Daily/weekly briefings, monitoring
- **Manual Execution**: Run tasks on demand

### 📊 Reporting

- **Daily Briefings**: 8:00 AM executive summary
- **Weekly Audits**: Sunday comprehensive business review
- **Revenue Tracking**: Real-time financial monitoring
- **Bottleneck Detection**: Identify delays automatically

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│              SILVER TIER ARCHITECTURE                       │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  EXTERNAL SOURCES                                           │
│  Gmail │ WhatsApp │ LinkedIn │ Files                        │
│    ↓        ↓          ↓         ↓                          │
│                                                             │
│  PERCEPTION LAYER (Watchers)                                │
│  Gmail Watcher │ WhatsApp Watcher │ LinkedIn Watcher        │
│    ↓        ↓          ↓         ↓                          │
│                                                             │
│  OBSIDIAN VAULT                                             │
│  /Needs_Action │ /Plans │ /Pending_Approval │ /Approved     │
│                                                             │
│  REASONING LAYER                                            │
│  Planning Agent │ Approval Workflow                         │
│                                                             │
│  ACTION LAYER (MCP)                                         │
│  Email MCP │ LinkedIn MCP                                   │
│                                                             │
│  REPORTING                                                  │
│  CEO Briefings │ Logs │ Dashboard                           │
│                                                             │
│  ORCHESTRATION                                              │
│  Orchestrator │ Scheduler                                   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## Folder Structure

```
AI-Personal-dekstop/
├── skills/                          # AI Employee skills
│   ├── gmail_watcher.py            # Gmail monitoring
│   ├── whatsapp_watcher.py         # WhatsApp monitoring
│   ├── linkedin_watcher.py         # LinkedIn monitoring & posting
│   ├── create_plan.py              # Planning Agent
│   ├── approval_workflow.py        # Approval workflow
│   ├── generate_briefing.py        # CEO briefing generator
│   ├── monitor_files.py            # File monitoring
│   └── process_task.py             # Task processing
│
├── mcp_servers/                     # MCP servers
│   └── email_mcp/
│       ├── server.py               # Email MCP server
│       └── README.md               # Documentation
│
├── orchestrator.py                  # Main orchestrator
├── scheduler.py                     # Task scheduler
├── filesystem_watcher.py            # File watcher (Bronze)
│
├── Dashboard.md                     # Main dashboard
├── Company_Handbook.md              # Rules & guidelines
├── Business_Goals.md                # Business objectives
├── SKILLS.md                        # Skills configuration
├── SILVER_TIER_README.md            # Complete Silver Tier guide
├── SILVER_TIER_SUMMARY.md           # Implementation summary
├── requirements.txt                 # Dependencies
└── README.md                        # This file
```

---

## Documentation

| Document | Description |
|----------|-------------|
| [SILVER_TIER_README.md](./SILVER_TIER_README.md) | Complete Silver Tier guide with setup instructions |
| [SILVER_TIER_SUMMARY.md](./SILVER_TIER_SUMMARY.md) | Implementation summary and checklist |
| [SKILLS.md](./SKILLS.md) | All skills configuration |
| [Business_Goals.md](./Business_Goals.md) | Business objectives and targets |
| [Company_Handbook.md](./Company_Handbook.md) | Rules and guidelines |
| [Hackathon Doc](./Personal%20AI%20Employee%20Hackathon%200_%20Building%20Autonomous%20FTEs%20in%202026.md) | Original hackathon specification |

---

## Configuration

### 1. Gmail API Setup (Optional but Recommended)

```bash
# 1. Get credentials from Google Cloud Console
# 2. Save as credentials.json
# 3. Authenticate
python skills/gmail_watcher.py . credentials.json --authenticate
```

### 2. Email MCP Configuration

Create `.claude/mcp.json`:

```json
{
  "mcpServers": {
    "email": {
      "command": "python",
      "args": [
        "C:/path/to/mcp_servers/email_mcp/server.py",
        "C:/path/to/vault"
      ]
    }
  }
}
```

### 3. Install Scheduled Tasks

**Windows:**
```bash
python scheduler.py . --install
```

**Linux/Mac:**
```bash
python scheduler.py . --install
crontab logs/ai_employee_crontab.txt
```

---

## Usage

### Daily Operations

1. **Morning (8:00 AM)**: Check `Briefings/` for daily briefing
2. **Throughout Day**: Review `Pending_Approval/` folder
3. **Approve Actions**: Move files from `Pending_Approval/` to `Approved/`
4. **Evening**: Check Dashboard for daily summary

### Manual Commands

```bash
# Generate daily briefing
python skills/generate_briefing.py . --daily

# Generate weekly briefing
python skills/generate_briefing.py . --weekly

# Check approval status
python skills/approval_workflow.py .

# Check scheduler status
python scheduler.py . --status

# Run orchestrator cycle
python orchestrator.py
```

---

## Workflows

### Email Processing
1. Gmail Watcher detects email → Creates action file
2. Planning Agent creates Plan.md
3. Check if approval required
4. If yes → Pending_Approval → Human approves → Send
5. Move to Done, update Dashboard

### LinkedIn Auto-Posting
1. LinkedIn Watcher generates business post
2. Creates approval request
3. Human reviews and approves
4. LinkedIn MCP publishes post
5. Track engagement, log results

### Payment Processing
1. Payment request detected
2. ALWAYS creates approval request
3. Human reviews details
4. Approves → Processes → Logs
5. Complete audit trail

---

## Requirements

- **Python**: 3.13 or higher
- **Node.js**: v24+ LTS (for MCP)
- **Obsidian**: Free (dashboard/GUI)
- **Claude Code**: Subscription (reasoning engine)

### Python Dependencies

```bash
pip install -r requirements.txt
```

Includes:
- watchdog (file monitoring)
- playwright (browser automation)
- google-auth, google-api-python-client (Gmail API)
- schedule (task scheduling)

---

## Security

### Implemented
- ✅ Credentials in git-ignored files
- ✅ Human approval for sensitive actions
- ✅ Complete audit logging
- ✅ Approval expiry tracking

### Best Practices
- Rotate credentials monthly
- Use environment variables
- Review logs weekly
- Never commit .env or token.json

---

## Troubleshooting

### Gmail Watcher Not Working
```bash
# Re-authenticate
python skills/gmail_watcher.py . credentials.json --authenticate
```

### WhatsApp/LinkedIn Not Working
```bash
# Reinstall Playwright
playwright install chromium
```

### Scheduled Tasks Not Running
```bash
# Reinstall tasks
python scheduler.py . --uninstall
python scheduler.py . --install
```

---

## Next Tier: Gold

To advance to Gold Tier:
1. **Odoo Integration**: Self-hosted ERP with MCP
2. **More Social Platforms**: Facebook, Instagram, Twitter
3. **Additional MCP Servers**: Browser, Calendar, Banking
4. **Enhanced Features**: Ralph Wiggum loop, error recovery

**Estimated Time**: 40+ hours

---

## Success Metrics

### Silver Tier Complete ✅

All requirements met:
- ✅ 3+ working watchers
- ✅ Automated LinkedIn posting
- ✅ Planning Agent
- ✅ Working MCP server
- ✅ Approval workflow
- ✅ Scheduling system
- ✅ All as Agent Skills

---

## Resources

- **Claude Code Docs**: https://platform.claude.com/docs
- **MCP Protocol**: https://modelcontextprotocol.io
- **Playwright**: https://playwright.dev
- **Research Meetings**: Wednesdays 10:00 PM Zoom

---

## Version History

### v0.2.0 (Silver Tier) - 2026-03-31
- ✅ Gmail, WhatsApp, LinkedIn Watchers
- ✅ Planning Agent
- ✅ Approval Workflow
- ✅ Email MCP Server
- ✅ Scheduler
- ✅ CEO Briefing Generator

### v0.1.0 (Bronze Tier) - 2026-03-31
- ✅ Basic folder structure
- ✅ File System Watcher
- ✅ Dashboard & Handbook
- ✅ Basic Orchestrator

---

**🎉 Silver Tier Complete! Ready for deployment!**

*Built for the Personal AI Employee Hackathon*
