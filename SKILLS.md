{
  "name": "ai-employee-silver-tier",
  "version": "0.2.0",
  "description": "Silver Tier Skills for the Personal AI Employee - Complete autonomous assistant with multi-channel monitoring, approval workflows, and automated posting",
  "author": "Your Name",
  "license": "MIT",
  "tier": "Silver",
  "skills": [
    {
      "id": "gmail-watcher",
      "name": "Gmail Watcher",
      "description": "Monitors Gmail for new unread/important messages and creates action files in Needs_Action folder",
      "file": "./skills/gmail_watcher.py",
      "type": "watcher",
      "triggers": ["email", "gmail", "monitor"],
      "category": "Perception",
      "dependencies": ["google-auth", "google-api-python-client"],
      "config": {
        "check_interval_seconds": 120,
        "priority_keywords": ["urgent", "asap", "invoice", "payment", "important"]
      }
    },
    {
      "id": "whatsapp-watcher",
      "name": "WhatsApp Watcher",
      "description": "Monitors WhatsApp Web for new messages containing priority keywords and business leads",
      "file": "./skills/whatsapp_watcher.py",
      "type": "watcher",
      "triggers": ["whatsapp", "message", "monitor"],
      "category": "Perception",
      "dependencies": ["playwright"],
      "config": {
        "check_interval_seconds": 30,
        "priority_keywords": ["urgent", "asap", "invoice", "payment", "help"],
        "business_keywords": ["pricing", "services", "quote", "proposal", "interested"]
      }
    },
    {
      "id": "linkedin-watcher",
      "name": "LinkedIn Watcher & Auto-Poster",
      "description": "Monitors LinkedIn for engagement and auto-generates business posts for lead generation",
      "file": "./skills/linkedin_watcher.py",
      "type": "watcher_action",
      "triggers": ["linkedin", "social", "post"],
      "category": "Perception/Action",
      "dependencies": ["playwright"],
      "config": {
        "check_interval_seconds": 300,
        "auto_generate_posts": true,
        "require_approval": true
      }
    },
    {
      "id": "create-plan",
      "name": "Planning Agent",
      "description": "Creates detailed Plan.md files with task breakdowns, checklists, and progress tracking",
      "file": "./skills/create_plan.py",
      "type": "reasoning",
      "triggers": ["plan", "strategy", "breakdown"],
      "category": "Reasoning",
      "dependencies": [],
      "config": {
        "plan_templates": ["email", "whatsapp", "file_drop", "linkedin_post", "payment", "meeting", "general"]
      }
    },
    {
      "id": "approval-workflow",
      "name": "Approval Workflow Manager",
      "description": "Manages human-in-the-loop approval workflow for sensitive actions",
      "file": "./skills/approval_workflow.py",
      "type": "workflow",
      "triggers": ["approve", "approval", "workflow"],
      "category": "Governance",
      "dependencies": [],
      "config": {
        "approval_categories": {
          "payment": {"auto_approve_threshold": 50, "require_approval_threshold": 100},
          "email": {"always_approve_new_contacts": true},
          "linkedin_post": {"always_approve": true}
        }
      }
    },
    {
      "id": "generate-briefing",
      "name": "CEO Briefing Generator",
      "description": "Generates daily and weekly CEO briefings with business metrics, tasks, and suggestions",
      "file": "./skills/generate_briefing.py",
      "type": "reporting",
      "triggers": ["briefing", "report", "summary", "audit"],
      "category": "Reporting",
      "dependencies": [],
      "config": {
        "daily_briefing_time": "08:00",
        "weekly_briefing_day": "sunday",
        "weekly_briefing_time": "20:00"
      }
    },
    {
      "id": "monitor-files",
      "name": "File Monitor",
      "description": "Monitors drop folder for new files and creates action items",
      "file": "./skills/monitor_files.py",
      "type": "watcher",
      "triggers": ["monitor", "watch", "check", "file"],
      "category": "Perception",
      "dependencies": ["watchdog"],
      "config": {
        "watch_folder": "./Drop_Folder"
      }
    },
    {
      "id": "process-task",
      "name": "Task Processor",
      "description": "Processes task files from Needs_Action folder through the workflow",
      "file": "./skills/process_task.py",
      "type": "action",
      "triggers": ["process", "task", "handle"],
      "category": "Action",
      "dependencies": [],
      "config": {}
    }
  ],
  "mcp_servers": [
    {
      "id": "email-mcp",
      "name": "Email MCP Server",
      "description": "Model Context Protocol server for sending emails via Gmail API",
      "path": "./mcp_servers/email_mcp/server.py",
      "tools": ["send_email", "draft_email", "send_approval_request"],
      "dependencies": ["google-auth", "google-api-python-client"],
      "config": {
        "require_approval_for_new_contacts": true,
        "require_approval_over_amount": 100
      }
    }
  ],
  "orchestrators": [
    {
      "id": "main-orchestrator",
      "name": "Main Orchestrator",
      "file": "./orchestrator.py",
      "description": "Coordinates all watchers, skills, and MCP servers"
    },
    {
      "id": "scheduler",
      "name": "Task Scheduler",
      "file": "./scheduler.py",
      "description": "Manages scheduled tasks via cron or Windows Task Scheduler"
    }
  ],
  "workflows": {
    "email_processing": {
      "steps": [
        "Gmail Watcher detects new email",
        "Creates action file in Needs_Action",
        "Planning Agent creates Plan.md",
        "Draft response (approval if new contact)",
        "Send via Email MCP (after approval)",
        "Move to Done, update Dashboard"
      ]
    },
    "whatsapp_processing": {
      "steps": [
        "WhatsApp Watcher detects priority message",
        "Creates action file in Needs_Action",
        "Planning Agent creates Plan.md",
        "Draft response",
        "Send via WhatsApp (approval for business)",
        "Move to Done, update Dashboard"
      ]
    },
    "linkedin_posting": {
      "steps": [
        "LinkedIn Watcher generates business post",
        "Creates approval request in Pending_Approval",
        "Human reviews and moves to Approved",
        "LinkedIn MCP publishes post",
        "Monitor engagement",
        "Move to Done"
      ]
    },
    "payment_processing": {
      "steps": [
        "Payment request detected",
        "Creates approval request (always)",
        "Human reviews payment details",
        "Moves to Approved",
        "Process payment via Banking MCP",
        "Log transaction, move to Done"
      ]
    }
  },
  "folder_structure": {
    "Inbox": "New items awaiting initial processing",
    "Needs_Action": "Items requiring AI action",
    "Plans": "Generated plans with task breakdowns",
    "Pending_Approval": "Actions awaiting human approval",
    "Approved": "Approved actions ready for execution",
    "Rejected": "Rejected actions with reasons",
    "Done": "Completed tasks archive",
    "Logs": "System and action logs",
    "Briefings": "Daily and weekly CEO briefings",
    "Drop_Folder": "Monitored folder for file drops"
  },
  "dependencies": {
    "python": ">=3.13",
    "core": [
      "watchdog>=3.0.0",
      "playwright>=1.40.0",
      "google-auth>=2.0.0",
      "google-auth-oauthlib>=1.0.0",
      "google-auth-httplib2>=0.1.0",
      "google-api-python-client>=2.0.0"
    ],
    "optional": [
      "schedule>=1.2.0",
      "python-dotenv>=1.0.0"
    ]
  },
  "hooks": {
    "on_new_email": ["create-plan", "approval-workflow"],
    "on_new_whatsapp": ["create-plan", "approval-workflow"],
    "on_new_file": ["monitor-files", "create-plan"],
    "on_approval_received": ["approval-workflow"],
    "on_scheduled_time": ["generate-briefing"]
  }
}
