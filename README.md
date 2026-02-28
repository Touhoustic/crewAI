# 🔴 Red Team Crew — AI-Powered Penetration Testing Framework

> **Legal notice**: This tool is for authorized security testing only.  
> Only use on systems you own or have explicit written permission to test.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      HUMAN PENTESTER                            │
│    (approves phases, provides context, reviews findings)        │
└────────────────────────┬────────────────────────────────────────┘
                         │ gates / approvals
┌────────────────────────▼────────────────────────────────────────┐
│                   ORCHESTRATOR AGENT                            │
│         Plans phases, coordinates agents, manages flow          │
└─────┬──────────┬──────────┬──────────┬──────────┬──────────────┘
      │          │          │          │          │
  ┌───▼──┐  ┌───▼──┐  ┌────▼─┐  ┌────▼──┐  ┌───▼────┐
  │RECON │  │SCAN  │  │VULN  │  │EXPLOIT│  │REPORTER│
  │Agent │  │Agent │  │Agent │  │Agent  │  │Agent   │
  └──┬───┘  └──┬───┘  └──┬───┘  └───┬───┘  └────────┘
     │         │          │          │
  whois     nmap-sS    nikto      msf-rpc
  dnsenum   nmap-sV    gobuster   (gated)
  harvest   nmap-vuln  nuclei
                       searchspl.
                                  │
                             ┌────▼─────────────────────────┐
                             │    DECISION TRACER           │
                             │  JSON log + rich console     │
                             │  trace_<session>.json        │
                             └──────────────────────────────┘
```

---

## Quick Start

### 1. Clone & install

```bash
# On your Kali VM
git clone <this-repo>
cd redteam_crew
pip install -r requirements.txt
```

### 2. Configure LLM

```bash
cp .env.example .env
```

#### Option A — Groq (free, cloud, recommended)
1. Get free API key: https://console.groq.com  
2. Edit `.env`:
   ```
   LLM_PROVIDER=groq
   GROQ_API_KEY=gsk_your_key_here
   GROQ_MODEL=llama-3.3-70b-versatile
   ```

#### Option B — Ollama (local GPU, fully offline)
```bash
# Install ollama
curl https://ollama.ai/install.sh | sh

# Pull a model (pick based on your VRAM)
ollama pull mistral:instruct          # 7B — 8GB VRAM
ollama pull llama3.2:3b               # 3B — 4GB VRAM
ollama pull deepseek-r1:7b            # 7B — good reasoning
ollama pull llama3.1:70b-instruct-q4  # 70B — needs 40GB+

# Edit .env
LLM_PROVIDER=ollama
OLLAMA_MODEL=mistral:instruct
```

### 3. Verify Kali tools are installed

```bash
which nmap nikto gobuster nuclei searchsploit theHarvester dnsenum msfconsole
# Install missing tools:
sudo apt install nmap nikto gobuster nuclei exploitdb
pip install theHarvester
```

### 4. Run

```bash
# Basic run (interactive mode — prompts for depth)
python main.py --target 192.168.1.100

# With explicit scope
python main.py --target 192.168.1.100 --scope "192.168.1.0/24"

# Custom output directory
python main.py --target 10.10.10.5 --output ./pentest_client_A
```

---

## Human Interaction Points

The framework pauses and asks for your input at these moments:

| Point | What you decide |
|-------|----------------|
| **Scope confirmation** | Confirm target + written authorization |
| **Test depth** | Recon-only / Vuln-analysis / Full pentest |
| **Exploitation gate** | Approve each individual exploit before it runs |
| **Mid-scan questions** | Agents may ask for context (credentials, ports, etc.) |

---

## Output Files

```
reports/
├── trace_20250228_143022.json     # Full decision trace (JSON)
└── pentest_report.md              # Final pentest report (Markdown)
```

The JSON trace contains every:
- Agent decision + reasoning
- Tool call + raw output
- Human interaction + answer
- Finding with severity
- Phase start/end timestamp

---

## Customizing Agents

Edit `agents.py` to:
- Add new specialized agents (e.g., AD/Kerberos agent, cloud agent)
- Change tool lists per agent
- Adjust LLM temperature (lower = more deterministic)

Edit `tasks.py` to:
- Modify task prompts
- Add new phases
- Change context flow between tasks

---

## Adding New Tools

```python
# In tools/your_tools.py
from crewai.tools import tool

@tool("Your Tool Name")
def your_tool(argument: str) -> str:
    """
    Docstring becomes the tool description seen by the LLM.
    Be specific about what it does and what inputs it expects.
    """
    import subprocess
    result = subprocess.run(["your-kali-tool", argument], capture_output=True, text=True)
    return result.stdout
```

Then add to an agent's `tools=[]` list in `agents.py`.

---

## Model Recommendations by Use Case

| Scenario | Recommended Model |
|----------|-------------------|
| Cloud, best quality | `groq: llama-3.3-70b-versatile` |
| Cloud, fastest | `groq: llama-3.1-8b-instant` |
| Local, 8GB VRAM | `ollama: mistral:instruct` |
| Local, 16GB VRAM | `ollama: llama3.1:8b-instruct-q8_0` |
| Local, 40GB+ VRAM | `ollama: llama3.1:70b-instruct-q4_K_M` |
| Airgapped + reasoning | `ollama: deepseek-r1:7b` |
