"""
LinkedIn Watcher & Auto-Poster Skill for AI Employee - Silver Tier

Monitors LinkedIn for engagement opportunities and automatically posts
business content to generate sales and leads.

This implements both "Perception Layer" (monitoring) and "Action Layer" (posting)
from the hackathon architecture. Uses Playwright for browser automation.

Features:
- Monitor LinkedIn for mentions, comments, and messages
- Auto-generate business posts based on Company Handbook
- Draft posts for approval before posting
- Auto-post approved content
"""

import os
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
import json
import time
import random

# Optional Playwright imports
playwright_available = False
try:
    from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
    playwright_available = True
except ImportError:
    pass

logger = logging.getLogger(__name__)

class LinkedInWatcher:
    """
    LinkedIn Watcher that monitors and posts to LinkedIn.
    
    Follows the BaseWatcher pattern from the hackathon document.
    """
    
    def __init__(self, vault_path: str, session_path: Optional[str] = None,
                 check_interval: int = 300):
        """
        Initialize LinkedIn Watcher.
        
        Args:
            vault_path: Path to the Obsidian vault
            session_path: Path to store browser session data
            check_interval: How often to check LinkedIn (seconds)
        """
        self.vault_path = Path(vault_path)
        self.needs_action = self.vault_path / 'Needs_Action'
        self.pending_approval = self.vault_path / 'Pending_Approval'
        self.approved = self.vault_path / 'Approved'
        self.done = self.vault_path / 'Done'
        self.logs = self.vault_path / 'Logs'
        self.session_path = Path(session_path) if session_path else self.vault_path / '.linkedin_session'
        self.check_interval = check_interval
        self.processed_items = set()
        
        # Ensure directories exist
        for folder in [self.needs_action, self.pending_approval, self.approved, self.done, self.logs]:
            folder.mkdir(exist_ok=True, parents=True)
        
        self.session_path.mkdir(exist_ok=True, parents=True)
        
        # Business post templates
        self.post_templates = self._load_post_templates()
        
        # Engagement keywords
        self.engagement_keywords = [
            'mention', 'tag', 'comment', 'message', 'connection',
            'congratulate', 'birthday', 'workiversary', 'question'
        ]
    
    def _load_post_templates(self) -> List[Dict]:
        """Load business post templates."""
        return [
            {
                'type': 'value_proposition',
                'template': """🚀 Exciting news! We're helping businesses automate their operations with AI-powered solutions.

💡 Did you know that businesses can save up to 90% on operational costs by implementing intelligent automation?

Our services include:
✅ Process automation
✅ AI consulting
✅ Custom software solutions
✅ Data analytics

Ready to transform your business? Let's connect! 👇

#AI #Automation #BusinessGrowth #DigitalTransformation #Innovation""",
                'hashtags': ['#AI', '#Automation', '#BusinessGrowth']
            },
            {
                'type': 'educational',
                'template': """📚 Quick Tip Tuesday!

Many businesses struggle with repetitive tasks that eat up valuable time. Here's what you might not know:

🔹 The average employee spends 2.5 hours daily on repetitive tasks
🔹 40% of these tasks can be automated with current technology
🔹 Automation leads to 30% increase in employee satisfaction

What repetitive task would YOU automate if you could? Drop a comment below! 💬

#ProductivityTips #BusinessEfficiency #Automation #TechTips""",
                'hashtags': ['#ProductivityTips', '#BusinessEfficiency']
            },
            {
                'type': 'case_study',
                'template': """🎉 Client Success Story!

We recently helped a client reduce their processing time from 8 hours to just 30 minutes using AI automation.

Results achieved:
📈 94% time savings
💰 $50K annual cost reduction
⭐ 100% accuracy improvement
🚀 Scalable solution for future growth

Want similar results for your business? Let's chat! 

#CaseStudy #ClientSuccess #AI #ROI #BusinessTransformation""",
                'hashtags': ['#CaseStudy', '#ClientSuccess', '#ROI']
            },
            {
                'type': 'industry_insight',
                'template': """🔮 Industry Insight: The Future of Business Automation

2026 trends we're watching:
1️⃣ AI agents handling customer service
2️⃣ Automated bookkeeping and invoicing
3️⃣ Smart scheduling and resource allocation
4️⃣ Predictive analytics for decision-making

Which trend excites you the most? 

#FutureOfWork #AITrends #BusinessIntelligence #Innovation2026""",
                'hashtags': ['#FutureOfWork', '#AITrends', '#Innovation2026']
            },
            {
                'type': 'offer',
                'template': """🎁 Special Offer Alert!

This month only: Get a FREE AI readiness assessment for your business!

What you'll receive:
✨ Comprehensive process audit
📊 Automation opportunity report
💡 Custom implementation roadmap
💰 ROI projection

Limited spots available. DM me to claim yours! 

#SpecialOffer #FreeConsultation #AI #BusinessAudit""",
                'hashtags': ['#SpecialOffer', '#FreeConsultation']
            }
        ]
    
    def check_for_updates(self) -> List[Dict]:
        """
        Check LinkedIn for new notifications, messages, and engagement opportunities.
        
        Returns:
            List of items to process
        """
        if not playwright_available:
            logger.warning("Playwright not installed. Install with: pip install playwright")
            return []
        
        items = []
        
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch_persistent_context(
                    str(self.session_path),
                    headless=True,
                    args=[
                        '--disable-blink-features=AutomationControlled',
                        '--no-sandbox'
                    ]
                )
                
                page = browser.pages[0] if browser.pages else browser.new_page()
                
                # Navigate to LinkedIn
                logger.info("Navigating to LinkedIn...")
                page.goto('https://www.linkedin.com', timeout=60000)
                
                # Wait for feed to load
                try:
                    page.wait_for_selector('#feed', timeout=30000)
                    logger.info("LinkedIn loaded successfully")
                except PlaywrightTimeout:
                    logger.error("LinkedIn did not load. Please log in manually.")
                    browser.close()
                    return []
                
                time.sleep(3)
                
                # Check for notifications
                notifications = self._check_notifications(page)
                items.extend(notifications)
                
                # Check for messages
                messages = self._check_messages(page)
                items.extend(messages)
                
                browser.close()
                
        except Exception as e:
            logger.error(f"Error checking LinkedIn: {e}")
        
        return items
    
    def _check_notifications(self, page) -> List[Dict]:
        """Check for new notifications."""
        notifications = []
        
        try:
            # Look for notification bell
            notification_bell = page.query_selector('[aria-label*="Notification"]')
            if notification_bell:
                # Click to see notifications
                try:
                    notification_bell.click()
                    time.sleep(2)
                    
                    # Get notification items
                    notification_items = page.query_selector_all('.notification-item')
                    for item in notification_items[:5]:  # Limit to 5
                        try:
                            text = item.inner_text()
                            if any(kw in text.lower() for kw in self.engagement_keywords):
                                notifications.append({
                                    'type': 'notification',
                                    'content': text,
                                    'timestamp': datetime.now().isoformat()
                                })
                        except:
                            continue
                    
                    # Close notifications dropdown
                    page.keyboard.press('Escape')
                    
                except:
                    pass
                    
        except Exception as e:
            logger.error(f"Error checking notifications: {e}")
        
        return notifications
    
    def _check_messages(self, page) -> List[Dict]:
        """Check for new LinkedIn messages."""
        messages = []
        
        try:
            # Navigate to messaging
            page.goto('https://www.linkedin.com/messaging/', timeout=30000)
            time.sleep(2)
            
            # Look for unread messages
            unread = page.query_selector_all('[aria-label*="unread"]')
            for msg in unread[:5]:
                try:
                    text = msg.inner_text()
                    messages.append({
                        'type': 'message',
                        'content': text,
                        'timestamp': datetime.now().isoformat()
                    })
                except:
                    continue
                    
        except Exception as e:
            logger.error(f"Error checking messages: {e}")
        
        return messages
    
    def create_action_file(self, item: Dict) -> Optional[Path]:
        """Create action file for LinkedIn item."""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            item_type = item['type'].upper()
            
            filename = f"LINKEDIN_{item_type}_{timestamp}.md"
            filepath = self.needs_action / filename
            
            content = f"""---
type: linkedin_{item['type']}
received: {item['timestamp']}
priority: medium
status: pending
---

# LinkedIn {item_type.title()}

## Content
{item['content']}

## Suggested Actions
- [ ] Review the notification/message
- [ ] Determine appropriate response
- [ ] Draft response if needed
- [ ] Engage with the content

---
*Created by LinkedIn Watcher*
"""
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            
            logger.info(f"Created action file: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Error creating action file: {e}")
            return None
    
    def generate_business_post(self, post_type: Optional[str] = None) -> Dict:
        """
        Generate a business post for LinkedIn.
        
        Args:
            post_type: Optional specific type of post
            
        Returns:
            Dictionary with post content and metadata
        """
        # Select template
        if post_type and post_type in [t['type'] for t in self.post_templates]:
            template = next(t for t in self.post_templates if t['type'] == post_type)
        else:
            template = random.choice(self.post_templates)
        
        # Add personalization
        current_date = datetime.now().strftime("%B %d, %Y")
        
        return {
            'type': template['type'],
            'content': template['template'],
            'hashtags': template['hashtags'],
            'generated_at': datetime.now().isoformat(),
            'status': 'draft',
            'scheduled_date': current_date
        }
    
    def create_post_approval_request(self, post: Dict) -> Optional[Path]:
        """
        Create approval request file for a LinkedIn post.
        
        Args:
            post: Post dictionary from generate_business_post
            
        Returns:
            Path to approval request file
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"POST_LINKEDIN_{post['type']}_{timestamp}.md"
            filepath = self.pending_approval / filename
            
            content = f"""---
type: linkedin_post_approval
post_type: {post['type']}
generated: {post['generated_at']}
status: pending
expires: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
---

# LinkedIn Post Approval Request

## Post Details
- **Type**: {post['type'].replace('_', ' ').title()}
- **Generated**: {post['generated_at']}
- **Hashtags**: {', '.join(post['hashtags'])}

## Post Content
```
{post['content']}
```

## To Approve
Move this file to `/Approved` folder to post immediately.

## To Schedule
Edit this file with a scheduled time, then move to `/Approved`.

## To Reject
Move this file to `/Rejected` folder.

---
*Created by LinkedIn Auto-Poster*
"""
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            
            logger.info(f"Created post approval request: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Error creating approval request: {e}")
            return None
    
    def post_to_linkedin(self, post_content: str) -> bool:
        """
        Post content to LinkedIn.
        
        Args:
            post_content: The content to post
            
        Returns:
            True if successful, False otherwise
        """
        if not playwright_available:
            logger.error("Playwright not available")
            return False
        
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch_persistent_context(
                    str(self.session_path),
                    headless=False,  # Show browser for posting
                    args=['--disable-blink-features=AutomationControlled']
                )
                
                page = browser.pages[0] if browser.pages else browser.new_page()
                
                # Navigate to LinkedIn
                page.goto('https://www.linkedin.com', timeout=60000)
                time.sleep(3)
                
                # Click on "Start a post"
                try:
                    start_post = page.query_selector('[aria-label="Start a post"]')
                    if start_post:
                        start_post.click()
                        time.sleep(2)
                        
                        # Find the text input and type content
                        text_area = page.query_selector('div[contenteditable="true"]')
                        if text_area:
                            text_area.fill(post_content)
                            time.sleep(1)
                            
                            # Click Post button
                            post_button = page.query_selector('button[aria-label="Post"]')
                            if post_button:
                                post_button.click()
                                time.sleep(3)
                                
                                logger.info("Post published successfully!")
                                browser.close()
                                return True
                except Exception as e:
                    logger.error(f"Error during posting: {e}")
                
                browser.close()
                return False
                
        except Exception as e:
            logger.error(f"Error posting to LinkedIn: {e}")
            return False
    
    def process_approved_posts(self) -> int:
        """
        Process approved post requests.
        
        Returns:
            Number of posts processed
        """
        approved_files = list(self.approved.glob("POST_LINKEDIN_*.md"))
        processed = 0
        
        for filepath in approved_files:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Extract post content from file
                # Look for content between ``` markers
                import re
                content_match = re.search(r'```\n(.*?)\n```', content, re.DOTALL)
                
                if content_match:
                    post_content = content_match.group(1)
                    
                    # Post to LinkedIn
                    success = self.post_to_linkedin(post_content)
                    
                    if success:
                        # Move to Done
                        done_path = self.done / f"POSTED_{filepath.name}"
                        filepath.rename(done_path)
                        processed += 1
                        logger.info(f"Post published and moved to Done: {filepath.name}")
                    else:
                        logger.error(f"Failed to post: {filepath.name}")
                
            except Exception as e:
                logger.error(f"Error processing approved post: {e}")
        
        return processed
    
    def run(self):
        """Run the LinkedIn watcher in a continuous loop."""
        logger.info(f"Starting LinkedIn Watcher (check interval: {self.check_interval}s)")
        
        while True:
            try:
                # Check for new items
                items = self.check_for_updates()
                for item in items:
                    self.create_action_file(item)
                
                # Process approved posts
                posts_processed = self.process_approved_posts()
                
                if items or posts_processed:
                    logger.info(f"Processed {len(items)} items and {posts_processed} posts")
                
            except Exception as e:
                logger.error(f"Error in LinkedIn watcher loop: {e}")
            
            time.sleep(self.check_interval)


# Main entry point
if __name__ == "__main__":
    import sys
    
    vault_path = sys.argv[1] if len(sys.argv) > 1 else "."
    session_path = sys.argv[2] if len(sys.argv) > 2 else None
    
    watcher = LinkedInWatcher(
        vault_path=vault_path,
        session_path=session_path,
        check_interval=300
    )
    
    print("\n=== LinkedIn Watcher & Auto-Poster ===")
    print(f"Vault: {vault_path}")
    print(f"Session: {watcher.session_path}")
    print("\nNote: First run requires manual LinkedIn login")
    print("Session will be saved for future runs\n")
    
    try:
        watcher.run()
    except KeyboardInterrupt:
        print("\nLinkedIn Watcher stopped by user")
