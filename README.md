# Haiti Daily News Brief

An automated news aggregator that collects Haiti-related news from 23+ sources, translates French/Creole content to English, summarizes articles using AI, and delivers a curated daily digest via email.

## What It Does

Every day, this tool:

1. **Fetches headlines** from Haitian news sites, radio stations, and international sources
2. **Removes duplicates** using URL matching and content similarity analysis
3. **Filters** articles by freshness (last 2 days) and relevance to Haiti
4. **Translates** French and Haitian Creole articles to English
5. **Summarizes** each article (full summary + short summary)
6. **Ranks** stories by importance using AI
7. **Sends** a formatted HTML email with the top 10 stories plus additional headlines

### News Sources

- **Haitian News** (12 sources): Le Nouvelliste, Haiti 24, AyiboPost, Juno 7, and more
- **Radio Stations** (5 sources): Radio Metropole, Radio Kiskeya, Signal FM, and more
- **International** (6 sources): AP News, Reuters, Miami Herald, NYT, Washington Post, CNN
- **Google News**: Aggregated Haiti-related results

---

## Prerequisites

Before you begin, you'll need:

- **Python 3.9 or higher** - The programming language this tool is written in
- **Anthropic API key** - For AI-powered translation, summarization, and ranking
- **Gmail account with App Password** - For sending the daily email

---

## Setup Instructions

### Step 1: Install Python

**macOS:**
```bash
# Check if Python is installed
python3 --version

# If not installed, install via Homebrew
brew install python
```

**Ubuntu/Debian Linux:**
```bash
sudo apt update
sudo apt install python3 python3-pip python3-venv
```

**Windows:**
Download and install from [python.org](https://www.python.org/downloads/). Check "Add Python to PATH" during installation.

### Step 2: Get an Anthropic API Key

1. Go to [console.anthropic.com](https://console.anthropic.com/)
2. Create an account or sign in
3. Navigate to **API Keys** in the sidebar
4. Click **Create Key**
5. Copy and save the key (starts with `sk-ant-`)

### Step 3: Create a Gmail App Password

Gmail requires an "App Password" instead of your regular password for third-party apps.

1. Go to [myaccount.google.com](https://myaccount.google.com/)
2. Click **Security** in the left sidebar
3. Under "Signing in to Google," enable **2-Step Verification** if not already enabled
4. Go to [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
5. Select **Mail** and **Mac** (or your device type)
6. Click **Generate**
7. Copy the 16-character password (format: `xxxx xxxx xxxx xxxx`)

### Step 4: Clone and Set Up the Project

```bash
# Navigate to where you want the project
cd ~

# Clone the repository (or download it)
git clone <repository-url> haiti-news-brief
cd haiti-news-brief

# Create a Python virtual environment
python3 -m venv venv

# Activate the virtual environment
# On macOS/Linux:
source venv/bin/activate

# On Windows:
# venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Step 5: Configure Environment Variables

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your credentials
nano .env  # or use any text editor
```

Fill in your values:
```
ANTHROPIC_API_KEY=sk-ant-your-actual-key-here
GMAIL_ADDRESS=your-email@gmail.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
RECIPIENT_EMAIL=recipient@example.com
```

### Step 6: Test Your Setup

```bash
# Make sure the virtual environment is activated
source venv/bin/activate

# Send a test email to verify Gmail is configured correctly
python main.py --test
```

If successful, you'll receive a test email.

---

## Running the News Brief

### Manual Execution

```bash
# Activate the virtual environment first
cd ~/haiti-news-brief
source venv/bin/activate

# Run the full pipeline and send email
python main.py

# Run without sending email (preview only)
python main.py --dry-run

# Fetch headlines only (no processing or email)
python main.py --fetch-only

# Send test email
python main.py --test
```

### Output Files

After running, you'll find:
- `preview.html` - Email preview (useful with `--dry-run`)
- `prefilter_articles.txt` - List of all fetched articles before filtering
- `sent_history.json` - Tracks sent articles to avoid duplicates
- `news_brief.log` - Application logs

---

## Scheduling Automatic Runs

### macOS (LaunchD)

A LaunchD plist file is included for scheduling on macOS.

```bash
# Edit the plist to verify paths are correct
nano com.haitinews.brief.plist

# Copy to LaunchAgents
cp com.haitinews.brief.plist ~/Library/LaunchAgents/

# Load the schedule
launchctl load ~/Library/LaunchAgents/com.haitinews.brief.plist

# Verify it's loaded
launchctl list | grep haitinews
```

The default schedule runs daily at 11:00 AM PST.

**To change the schedule**, edit the `StartCalendarInterval` in the plist:
```xml
<key>StartCalendarInterval</key>
<dict>
    <key>Hour</key>
    <integer>11</integer>  <!-- Hour in 24-hour format -->
    <key>Minute</key>
    <integer>0</integer>
</dict>
```

**To unload/disable:**
```bash
launchctl unload ~/Library/LaunchAgents/com.haitinews.brief.plist
```

**To run manually via LaunchD:**
```bash
launchctl start com.haitinews.brief
```

### Linux (Cron)

Use cron for scheduling on Linux systems.

```bash
# Open crontab editor
crontab -e

# Add this line to run daily at 11:00 AM
0 11 * * * cd /home/username/haiti-news-brief && /home/username/haiti-news-brief/venv/bin/python main.py >> /home/username/haiti-news-brief/cron.log 2>&1
```

**Cron schedule format:**
```
┌───────────── minute (0-59)
│ ┌───────────── hour (0-23)
│ │ ┌───────────── day of month (1-31)
│ │ │ ┌───────────── month (1-12)
│ │ │ │ ┌───────────── day of week (0-6, Sunday=0)
│ │ │ │ │
0 11 * * *
```

**Common schedules:**
```bash
# Every day at 7:00 AM
0 7 * * *

# Every day at 6:00 PM
0 18 * * *

# Twice daily at 8 AM and 6 PM
0 8,18 * * *

# Weekdays only at 9 AM
0 9 * * 1-5
```

---

## Estimated API Costs

This project uses **Claude Sonnet** for translation, summarization, and ranking.

### Typical Daily Usage

| Operation | API Calls | Input Tokens | Output Tokens |
|-----------|-----------|--------------|---------------|
| Translation/Summarization | ~25 | ~37,500 | ~5,000 |
| Story Ranking | 1 | ~3,000 | ~100 |
| **Daily Total** | ~26 | ~40,500 | ~5,100 |

### Cost Estimate

Based on Claude Sonnet pricing ($3/M input, $15/M output):

| Period | Estimated Cost |
|--------|----------------|
| Per day | ~$0.15 - $0.25 |
| Per month | ~$5 - $8 |
| Per year | ~$55 - $90 |

Actual costs depend on the number of articles processed each day. Days with more Haiti news will cost slightly more.

---

## Troubleshooting

### "ANTHROPIC_API_KEY not set"
Make sure your `.env` file exists and contains a valid API key. Run `source venv/bin/activate` before running the script.

### "Authentication failed" (Gmail)
- Verify you're using an App Password, not your regular Gmail password
- Make sure 2-Factor Authentication is enabled on your Google account
- Check that the App Password has no extra spaces

### "No articles found"
- Some news sources may be temporarily unavailable
- Check `news_brief.log` for specific errors
- Try running with `--fetch-only` to see what's being retrieved

### LaunchD not running
```bash
# Check for errors
cat ~/Library/LaunchAgents/com.haitinews.brief.plist
launchctl list | grep haitinews

# Check logs
cat ~/haiti-news-brief/launchd_stdout.log
cat ~/haiti-news-brief/launchd_stderr.log
```

### Virtual environment issues
```bash
# Recreate the virtual environment
rm -rf venv
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

---

## Project Structure

```
haiti-news-brief/
├── main.py                 # Entry point and pipeline orchestrator
├── config.py               # Configuration and news source definitions
├── requirements.txt        # Python dependencies
├── .env                    # Your credentials (not in git)
├── .env.example            # Template for credentials
├── .gitignore              # Git ignore rules
│
├── fetchers/               # News source fetchers
│   ├── base.py             # Article dataclass and base fetcher
│   ├── haitian_sources.py  # Haitian news sites
│   ├── radio_stations.py   # Radio station news
│   ├── international.py    # International sources
│   └── google_news.py      # Google News aggregation
│
├── processors/             # Content processing
│   ├── translator.py       # AI translation and summarization
│   ├── deduplicator.py     # Similarity-based deduplication
│   ├── ranker.py           # AI story ranking
│   └── history.py          # Sent article tracking
│
└── email_builder/          # Email generation
    ├── formatter.py        # HTML/text email templates
    └── sender.py           # Gmail SMTP sender
```

---

## License

[Add your license here]
