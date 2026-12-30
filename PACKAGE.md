# Kwark

⚠️ DISCLAIMER: This is a hobby/personal project. Not a commercial product. Not for production use.

## Tap into AI brilliance from a simple shell command

Kwark provides AI-powered assistance through the Anthropic Claude API. The tool has two main commands for interacting with AI:

- **`chat`**: Interactive chat interface with conversation history
- **`activate`**: Execute custom AI prompts with tool support

And several convenience commands:
- `doc`: Summarize discussions for technical documentation
- `branch`: Generate git branch names
- `commit`: Generate git commit messages
- `extract`: Extract structured data from text as YAML, using a JSON Schema
- `models`: List available Anthropic AI models
- `journal`: AI-assisted personal journal

All commands use the Anthropic API and require an API key.

Name the command every time: running `kwark` with no command starts [protocol mode](#protocol-mode) rather than a default command. If you are upgrading from Kwark 4, see [Migrating to Kwark 5 (WizLib 5)](#migrating-to-kwark-5-wizlib-5).

## Main Commands

### Chat Command

The `chat` command provides an interactive interface to have conversations with AI. It maintains conversation history and allows for back-and-forth dialogue.

**Input Format:** YAML with optional `prompt:` and `mcp:` entries

```bash
# Start chat with an initial message
cat << EOF | kwark chat
prompt: What is the capital of France?
EOF
# Output: The capital of France is Paris.
# 
# You: What's the population?
# Assistant: Paris has a population of approximately 2.1 million...

# Start chat without initial message
kwark chat
# You: Hello, how are you?
# Assistant: I'm doing well, thank you! How can I help you today?

# Start chat with MCP servers
cat << EOF | kwark chat
prompt: What time is it?
mcp:
  - python /path/to/time_server.py
EOF
```

In chat mode, type your messages and the AI will respond while maintaining conversation context. The conversation continues until you type `quit`, `exit`, or `bye` to end the session, or use Ctrl+C to interrupt.

`chat` is interactive, so it needs a person at a terminal and is not available in [protocol mode](#protocol-mode).

### Activate Command

The `activate` command executes custom AI prompts with tool support. Unlike other commands that use predefined prompt templates, activate allows for flexible, ad-hoc AI queries.

**Input Format:** YAML with required `prompt:` and optional `file:` and `mcp:` entries

```bash
# Simple query
cat << EOF | kwark activate
prompt: Tell a story about angels in the style of Mark Twain
EOF

# Question answering
cat << EOF | kwark activate
prompt: What is the capital of France?
EOF

# Code generation
cat << EOF | kwark activate
prompt: Write a Python function to calculate fibonacci numbers
EOF

# Attach a file for the AI to process
cat << EOF | kwark activate
prompt: Summarise the key figures in this document.
file: /path/to/statement.pdf
EOF

# Using MCP servers for tool access
cat << EOF | kwark activate
prompt: What time is it right now?
mcp:
  - python /path/to/time_server.py
EOF

# Complex multi-line prompts
cat << EOF | kwark activate
prompt: |
  Analyze the following code and suggest improvements:
  def calc(x, y):
      return x + y
EOF
```

**Note:** The activate command requires a `prompt:` entry. If no prompt is provided, it will return an error.

#### File Uploads

The optional `file:` entry specifies a path to a local file to attach to the prompt. The file is uploaded to the Anthropic API, included as a document in the message, and automatically deleted from Anthropic's servers after the query completes. This is useful for asking questions about PDFs, text files, and other documents.

## MCP Server Configuration

Both the `chat` and `activate` commands support MCP (Model Context Protocol) servers, which provide additional tools that the AI can use to answer queries. This is how you give the AI access to real-time information, APIs, databases, and other external resources.

MCP support is an optional extra. Install Kwark with `pipx install 'kwark[mcp]'` (or `pip install 'kwark[mcp]'`) to use it. If MCP servers are configured but the extra is not installed, `chat` and `activate` exit with an error explaining how to install it.

### Configuration Methods

MCP servers can be configured in two ways, and servers from both sources are merged together:

**1. Configuration File** (applies to all commands):

Create or edit `~/.kwark.yml`:

```yaml
kwark:
  api:
    anthropic:
      key: $(op read "op://Private/Anthropic/api-key")
  mcp:
    - python /path/to/time_server.py
    - node /path/to/weather_server.js --api-key YOUR_KEY
    - /usr/local/bin/custom-tool-server
```

**2. Input YAML** (per-command, merged with config file servers):

```bash
# For activate command
cat << EOF | kwark activate
prompt: What time is it in Tokyo?
mcp:
  - python /path/to/timezone_server.py
EOF

# For chat command
cat << EOF | kwark chat
prompt: Hello, what can you help me with?
mcp:
  - python /path/to/custom_tools.py
EOF
```

### How It Works

1. MCP servers are stdio-based processes that provide tools to the AI
2. Each server entry is a command line (command + arguments)
3. Servers from the config file and input YAML are combined
4. The AI automatically discovers and uses available tools as needed
5. Tool calls are made transparently during conversation or prompt execution

### Example: Time Server

```bash
# In ~/.kwark.yml
kwark:
  mcp:
    - python /usr/local/bin/time_server.py

# Then use it
cat << EOF | kwark activate
prompt: What time is it right now?
EOF
# The AI will automatically call the time server tool to get the current time
```

## Convenience Commands

### Doc Command

The `doc` command processes text from standard input and returns a concise summary suitable for technical documentation.

```bash
pbpaste | kwark doc | pbcopy
```

### Branch Command

The `branch` command generates git branch names from input text.

```bash
echo "Add ability for users to export their transaction history to PDF" | kwark branch
# Output: 20250113-export-transaction-history

# Create a branch directly
git checkout -b $(echo "Implement role-based access controls" | kwark branch)
```

### Commit Command

The `commit` command generates commit messages from git diff output.

```bash
git diff --staged | kwark commit
# Output: Fix validation bug in user registration

# Commit directly with AI-generated message
git add .
git commit -m "$(git diff --staged | kwark commit)"
```

### Extract Command

The `extract` command reads text from standard input, extracts structured data from it according to a JSON Schema, and writes the result to standard output as YAML. It is designed for shell pipelines and Dyngle operations.

```bash
cat note.md | kwark extract -S schema.yaml -i 'Extract the sender and the amount due'
```

Options:

- `--schema` (`-S`, required): path to a file containing the JSON Schema, written in YAML or JSON. The top-level schema must be a mapping with `type: object`. If it is left out and you are at a terminal, Kwark asks for it (`Schema file:`). Without a terminal (in a script or pipeline), Kwark writes `missing schema: Schema file` to standard error and exits with status 2.
- `--instructions` (`-i`): optional instructions describing the task, added to the system prompt.
- `--model` (`-m`): the model to use (see below).

For example, with this `schema.yaml`:

```yaml
type: object
properties:
  sender:
    type: string
  amount:
    type: number
required: [sender, amount]
```

the output looks like:

```yaml
sender: Acme Utilities
amount: 82.5
```

If the schema file is missing, unreadable, not valid YAML/JSON or not a mapping, the input is empty, or the extraction or API call fails, the error is written to standard error, nothing is written to standard output and the command exits with a non-zero status.

The `extract` command uses Claude Haiku 4.5 (`claude-haiku-4-5`) by default. To change it, use `--model` (`-m`) or set `kwark-extract-model` in your configuration file. The general `kwark-model` setting does not apply to `extract` (see [Model selection](#model-selection)).

### Journal Command

The `journal` command helps you maintain a personal journal with
AI-generated monthly summaries. Journal files are organized by month
and stored in a directory you configure.

**Configuration:** Two entries are required in your config file:

```yaml
kwark:
  journal:
    dir: ~/path/to/your/journal
  editor: /usr/bin/vi
```

**File layout:**

- Monthly journal: `<journal-dir>/<YYYY>/<YYYY><MM>-journal.md`
- Monthly summary: `<journal-dir>/<YYYY>/<YYYY><MM>-summary.md`

`journal` is interactive: it opens your editor and asks whether to continue, so it needs a person at a terminal and is not available in [protocol mode](#protocol-mode).

**Optional customisation file:**

Place a `feedback-prompt.md` file inside your journal directory to
provide personal guidelines that shape the AI's feedback style and
focus. If the file is absent the AI will still respond, using its
default behaviour.

**What the command does:**

Each time you run `kwark journal`:

1. It ensures a summary exists for the previous month. If no summary
   file is found, it reads all monthly journal files from January of
   the previous year through the end of last month, sends them to the
   AI, and writes a summary file.
2. It opens your configured editor with a temporary file so you can
   write a new journal entry.
3. If you wrote anything, the entry is appended to the monthly journal
   file for the current month. Each day gets a `# YYYY-MM-DD` heading;
   multiple entries on the same day are separated by `---`.
4. If you wrote anything, the AI analyses your entry alongside the
   previous-month summary, any earlier entries for the current month,
   and the guidelines in `feedback-prompt.md` (if present), then
   prints its response together with your entry text.
5. After each entry you are asked whether to add another entry or stop,
   so you can write multiple entries in a single session.

```bash
kwark journal
```

### Models Command

The `models` command lists available Anthropic AI models.

```bash
kwark models
# Output:
# - created_at: '2025-10-01'
#   display_name: Claude Haiku 4.5
#   id: claude-haiku-4-5-20251001
```

**Note:** Kwark uses Claude Sonnet 5 by default. You can select a different model with `--model` (see below).

## Protocol mode

Kwark is built on [WizLib](https://wizlib.steamwiz.io/) 5, which lets other programs run its commands through the WizLib app protocol instead of the command line. Running `kwark` with no command (optionally with app-level options such as `--config`) starts protocol mode: Kwark reads JSON-RPC requests, one per line, on standard input and writes the responses to standard output until the input ends.

```bash
echo '{"jsonrpc": "2.0", "id": 1, "method": "describe"}' | kwark
```

`describe` lists the commands and their inputs. A `run` request names a command, its inputs (by their long option names, such as `schema` or `api-key`) and the text it reads (`stream`, which replaces standard input). A command that is missing a required input, such as `extract` without `schema`, answers with a `needs` outcome naming what is missing instead of prompting. The interactive commands `chat` and `journal` are refused. See WizLib's protocol documentation for the details.

## Migrating to Kwark 5 (WizLib 5)

Kwark 5 moves to WizLib 5. The commands, their options and their output are unchanged, apart from these differences:

- **Plain `kwark` starts protocol mode.** Kwark 4 ran a do-nothing default command when no command was given; Kwark 5 waits for protocol requests on standard input (see [Protocol mode](#protocol-mode)). Scripts and aliases must name a command.
- **A missing `--schema` for `extract` prompts or exits 2.** At a terminal, Kwark asks for the schema file. Without one, it writes `missing schema: Schema file` to standard error and exits with status 2 (Kwark 4 printed `--schema/-S is required` and exited with status 1). Scripts that check for a non-zero status are unaffected.
- **Command-line usage errors exit 2.** An unknown command or a leftover argument prints one line to standard error and exits with status 2, and nothing runs.
- **`--help` shows descriptions.** `kwark --help` summarises each command, and each command's `--help` describes it and its options.

The `kwark.ai` library API is unchanged.

## Library usage (`kwark.ai`)

Other Python applications can import Kwark's library layer directly. It takes all settings as arguments (no Kwark config is read), prints nothing, and raises `kwark.ai.KwarkAIError` subclasses on failure.

### Transcribe a file to Markdown

```python
from kwark.ai import transcribe, TRANSCRIBE_DISCLAIMER, KwarkAIError

try:
    markdown = transcribe('invoice.pdf')  # api_key=None uses ANTHROPIC_API_KEY
except KwarkAIError as error:
    print(error)
else:
    print(f"{TRANSCRIBE_DISCLAIMER}\n\n{markdown}")
```

Supported file types are `.pdf`, `.png`, `.jpg`, `.jpeg`, `.gif`, `.webp`, `.txt`, `.md` and `.csv`. Optional keyword arguments are `model` (default `claude-opus-4-6`), `api_key`, `prompt` (default `TRANSCRIBE_PROMPT`) and `max_tokens` (default 32000). If the output would be truncated at `max_tokens`, `TruncatedResponseError` is raised. The disclaimer is not added to the result, so callers can add it if they want it.

Kwark no longer has a `kwark transcribe` command. To transcribe from the command line, use `filez4eva transcribe` from [Filez4Eva](https://github.com/SteamWiz/Filez4Eva), which is built on this function.

### Extract structured data

```python
from kwark.ai import extract

schema = {
    'type': 'object',
    'properties': {
        'category': {'type': 'string'},
        'date': {'type': 'string'},
    },
    'required': ['category'],
}
record = extract(markdown, schema,
                 instructions='Classify this document for filing.')
```

`extract()` returns a dict matching the JSON Schema (which must have `type: object`), using forced tool use for most models (see below for the exceptions). Optional keyword arguments are `instructions` (added to the system prompt), `model` (default `claude-sonnet-5`), `api_key` and `max_tokens` (default 4096, including any thinking). If a `required` property is missing from the result, `SchemaValidationError` is raised; if the model doesn't call the tool, `MissingToolUseError`; if the output is truncated, `TruncatedResponseError`.

Claude Opus 5.5, Sonnet 5.5, Fable 5.1 and Mythos 5.1 reject forced tool use. For these models `extract()` lets the model choose (`tool_choice: auto`) and marks the tool `strict`, so the API constrains the tool input to the schema. Strict mode requires `additionalProperties: false` on every object, so `extract()` adds it to a copy of the schema wherever it isn't set. Nothing else is changed: keywords such as `enum`, `const` and `pattern` reach the API and are enforced. Strict mode supports only a subset of JSON Schema; a schema that uses an unsupported keyword (such as `minimum`) gets an API error, raised as `APIError`. If the model doesn't call the tool, `MissingToolUseError` is raised.

## Quick installation (MacOS)

If you don't already have `pipx`:

```bash
brew install pipx
```

Then install with `pipx`:

```bash
pipx install kwark
```

To use MCP servers with `chat` and `activate`, install the `mcp` extra instead:

```bash
pipx install 'kwark[mcp]'
```

If you already installed Kwark without the extra, reinstall it with `pipx install --force 'kwark[mcp]'`.

Kwark can also be used as a Python library (`pip install kwark`); the `mcp` package and its dependencies are only installed with the extra.

## Authentication and configuration

Kwark uses Claude Sonnet 5 by default through the Anthropic API, and requires an API key.

There are three options for providing the API key to Kwark, in order of precedence:

1. **Command line option** (highest precedence): Provide the API key as a `--api-key` option to any kwark command (e.g., `kwark doc --api-key YOUR_KEY` or `kwark chat --api-key YOUR_KEY`)
2. **Configuration file**: Provide the API key in a configuration file using the [WizLib ConfigHandler](https://wizlib.steamwiz.io/api/config-handler) protocol
3. **Environment variable** (lowest precedence): Set the default `ANTHROPIC_API_KEY` environment variable before running the `kwark` command

The command line option takes precedence over both the configuration file and environment variable. If no command line option is provided, the configuration file is checked. If neither is available, the environment variable is used as a fallback.

We recommend storing the key in a password manager such as 1Password, then using a config file to retrieve the key at runtime instead of storing the key itself in a file. For example, create a file at `~/.kwark.yml` with the following contents:

```yaml
kwark:
  api:
    anthropic:
      key: $(op read "op://Private/Anthropic/api-key")
```

### Model selection

All AI commands (`chat`, `activate`, `doc`, `branch`, `commit`, `journal`, `extract`) accept a `--model` (`-m`) option to designate the Anthropic model to use:

```bash
git diff --staged | kwark commit --model claude-opus-4-5
echo "add login page" | kwark branch -m claude-haiku-4-5-20251001
```

You can also set a default model in your configuration file:

```yaml
kwark:
  model: claude-opus-4-5
```

The `--model` command line option takes precedence over the configuration file. If neither is specified, Kwark uses Claude Sonnet 5 (`claude-sonnet-5`). Use `kwark models` to list available model IDs.

The `extract` command works the same way with its own setting and default: `--model` first, then `extract: model:` (`kwark-extract-model`) from the configuration file, then Claude Haiku 4.5 (`claude-haiku-4-5`). It also ignores the general `model` setting.

```yaml
kwark:
  extract:
    model: claude-sonnet-5
```

### Tool Use Limit

The `activate` command supports a configurable limit on the number of tool calls that can be made in succession. This prevents infinite loops or excessive API usage. The default limit is 20 tool calls.

You can configure this limit in your configuration file:

```yaml
kwark:
  tooluselimit: 25
```

If the limit is exceeded, the activate command will return an error message.

<br/>

---

<br/>

<a href="https://www.flaticon.com/free-icons/particles">Particles icon by Freepik-Flaticon</a>
