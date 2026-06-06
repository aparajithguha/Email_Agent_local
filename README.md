# Email Agent 🤖

An intelligent AI-powered email agent that automatically triages, categorizes, and manages your Yahoo Mail inbox using natural language commands.

## Features

- **Smart Email Triage**: Automatically categorizes emails into 6 priority groups:
  - 🔴 **Urgent Action** - Emails requiring immediate response
  - 📅 **Meetings** - Calendar and scheduling-related emails
  - ⏰ **Follow Ups** - Reminder and follow-up threads
  - 💰 **Finance/Ops** - Invoices, payments, and operational emails
  - 📋 **General** - General correspondence
  - 📧 **Low Priority** - Newsletters, promos, and non-urgent updates

- **AI-Powered Analysis**: Uses Ollama LLM for intelligent email understanding
- **Natural Language Interface**: Control via intuitive text commands
- **Email Actions**: Read, reply, delete, summarize, and unsubscribe
- **Folder Management**: Create folders and organize emails automatically
- **Context Preparation**: Prepare email context for downstream processing

## Technology Stack

- **LangGraph**: Agentic workflow orchestration
- **Ollama**: Local LLM for email analysis
- **LangChain**: LLM and document processing framework
- **ChromaDB**: Vector database for embeddings
- **Yahoo Mail**: Email provider (IMAP/SMTP)

## Prerequisites

- Python 3.10+
- Ollama running locally (default model: `gemma4:e2b`)
- Yahoo Mail account with app-specific password
- Virtual environment

## Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/aparajithguha/Email_Agent_local.git
   cd outlook_agent
   ```

2. **Create virtual environment**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` with your configuration:
   ```env
   YAHOO_EMAIL=your-email@yahoo.com
   YAHOO_APP_PASSWORD=your-app-specific-password
   OLLAMA_MODEL=gemma4:e2b
   INBOX_FETCH_LIMIT=12
   ```

5. **Ensure Ollama is running**
   ```bash
   ollama serve
   ```

## Usage

### Basic Commands

Run the agent with:
```bash
python app.py
```

Then interact using natural language commands:

- **Refresh inbox**: "refresh the inbox"
- **Browse emails**: "show me the low priority emails"
- **Group emails**: "group the emails by meetings"
- **Summarize**: "summarize the urgent emails"
- **Organize**: "create a folder called Mynthra and move matching emails into it"
- **Read email**: "read email 12345"
- **Reply**: "reply to email 12345"
- **Unsubscribe**: "unsubscribe from the newsletter emails" or "unsubscribe email 12345"
- **Delete**: "delete the follow up emails" or "delete the low priority group"
- **Prepare context**: "prepare context for the finance emails"

### Example Workflow

```
$ python app.py

RECENT EMAILS
============================================================
1001 | UNREAD | boss@company.com | Urgent: Q3 Budget Review
  Category: urgent_action | Score: 95
  
1002 | READ | newsletter@service.com | Weekly Update
  Category: low_priority | Score: 30

> summarize the urgent emails
ACTION RESULT
============================================================
[AI-generated summary of urgent emails...]

> create a folder called Archive and move matching emails into it
[Folders created and emails moved...]
```

## Project Structure

```
├── app.py                 # Main entry point
├── graph.py              # LangGraph workflow definition
├── state.py              # State management (TypedDict definitions)
├── config.py             # Configuration and environment variables
├── nodes/
│   ├── reader.py         # Email reading node
│   ├── triage.py         # Email categorization node
│   ├── action_handler.py # Action execution node
│   ├── reply_writer.py   # Email reply generation
│   └── summarizer.py     # Email summarization
├── services/
│   ├── email_service.py  # Yahoo Mail IMAP/SMTP operations
│   └── ollama_service.py # Ollama LLM integration
├── tests/
│   └── test_email.txt    # Test email data
└── requirements.txt      # Python dependencies
```

## Architecture

The agent uses a **LangGraph state machine** with three main nodes:

1. **Reader Node**: Fetches emails from Yahoo Mail inbox
2. **Triage Node**: Analyzes and categorizes emails using Ollama LLM
3. **Action Handler Node**: Executes user-requested actions

### Email State
Each email is enriched with:
- Importance score (0-100)
- Category (urgent_action, meetings, follow_ups, finance_ops, general, low_priority)
- Unsubscribe capability detection
- Email body and snippet

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `YAHOO_EMAIL` | - | Your Yahoo Mail address |
| `YAHOO_APP_PASSWORD` | - | App-specific password for Yahoo |
| `OLLAMA_MODEL` | `gemma4:e2b` | Ollama model to use |
| `INBOX_FETCH_LIMIT` | `12` | Number of recent emails to fetch |

### Ollama Models

Install different models with:
```bash
ollama pull llama2        # Alternative model
ollama pull mistral       # Alternative model
ollama pull neural-chat   # Alternative model
```

Then update your `.env`:
```env
OLLAMA_MODEL=llama2
```

## Development

### Running Tests

```bash
python -m pytest tests/
```

### Debug Mode

Check the `nodes/` directory for detailed logging:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Extension Points

Add new action types in `state.py`:
```python
ActionName = Literal[
    "triage",
    "read",
    "summarize",
    "reply",
    "delete",
    "prep",
    "unsubscribe",
    "your_new_action",  # Add here
]
```

Then implement handling in `nodes/action_handler.py`.

## Troubleshooting

**Issue**: "Connection refused" to Ollama
- **Solution**: Ensure Ollama is running: `ollama serve`

**Issue**: Authentication error with Yahoo Mail
- **Solution**: Verify app-specific password is correct (not regular password)
- Generate new password at https://login.yahoo.com/

**Issue**: Model not found
- **Solution**: Pull the model: `ollama pull gemma4:e2b`

**Issue**: Out of memory with Ollama
- **Solution**: Use a smaller model: `ollama pull mistral`

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Submit a pull request

## License

MIT License - see LICENSE file for details

## Support

For issues and questions:
- Open an issue on GitHub
- Check existing issues first
- Include environment details and command examples

## Roadmap

- [ ] Gmail support
- [ ] Outlook/Exchange support
- [ ] Email attachment processing
- [ ] Custom categorization rules
- [ ] Web UI dashboard
- [ ] Scheduled email processing
- [ ] Webhook integrations

---

**Author**: [Aparajith Guha](https://github.com/aparajithguha)

**Repository**: [Email_Agent_local](https://github.com/aparajithguha/Email_Agent_local)
