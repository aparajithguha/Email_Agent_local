# Email Agent 🤖

An intelligent AI-powered email agent that automatically triages, categorizes, and manages your Yahoo Mail inbox using natural language commands.

## Architecture Diagram

<img width="1536" height="1024" alt="image" src="https://github.com/user-attachments/assets/cf1935a4-ff2c-432b-9704-fa6194e00abe" />



## Architecture Flow

```mermaid
flowchart TD

    A[Yahoo Mail Inbox] --> B[Reader Node]
    B --> C[Triage Node]

    C --> D[Urgent Action]
    C --> E[Meetings]
    C --> F[Follow Ups]
    C --> G[Finance / Ops]
    C --> H[General]
    C --> I[Low Priority]

    D --> J[Action Handler]
    E --> J
    F --> J
    G --> J
    H --> J
    I --> J

    J --> K[Read Email]
    J --> L[Summarize Emails]
    J --> M[Generate Reply]
    J --> N[Delete Emails]
    J --> O[Move to Folder]
    J --> P[Unsubscribe]

    M --> Q[Reply Writer Node]

    C --> R[Ollama LLM]
    Q --> R

    R --> S[AI Analysis & Response Generation]
```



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


<img width="661" height="168" alt="Screenshot 2026-06-06 at 3 13 44 PM" src="https://github.com/user-attachments/assets/331f569a-5d81-4acb-8dcc-f3a8eeccc9f2" />

<img width="508" height="290" alt="Screenshot 2026-06-06 at 3 14 17 PM" src="https://github.com/user-attachments/assets/39d9ae2a-847f-4450-936e-335c2a03a1c1" />

<img width="681" height="281" alt="Screenshot 2026-06-06 at 3 15 21 PM" src="https://github.com/user-attachments/assets/a949285b-32d7-4f70-906e-9588de443dc7" />

<img width="679" height="314" alt="Screenshot 2026-06-06 at 3 15 39 PM" src="https://github.com/user-attachments/assets/b5db8a97-35bc-4365-8e08-b0f6dbf333fc" />

<img width="417" height="93" alt="Screenshot 2026-06-06 at 3 30 24 PM" src="https://github.com/user-attachments/assets/f476b702-98f2-4f33-ac02-1a27d30cb68d" />

**deleted items in yahoo**

**before**

<img width="999" height="233" alt="Screenshot 2026-06-06 at 3 14 49 PM" src="https://github.com/user-attachments/assets/734411a9-c733-4e02-9053-a0ef78020314" />

**after**

<img width="1013" height="318" alt="Screenshot 2026-06-06 at 3 29 28 PM" src="https://github.com/user-attachments/assets/9b8ee8b5-cb28-4745-954f-49abd2f341d1" />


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
