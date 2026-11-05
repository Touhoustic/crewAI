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
│      (manager_agent — Process.hierarchical, not in agents=[])   │
│         Plans phases, coordinates agents, manages flow          │
└─────┬──────────┬──────────┬──────────┬──────────┬──────────────┘
      │          │          │          │          │
  ┌───▼──┐  ┌───▼──┐  ┌────▼─┐  ┌────▼──┐  ┌───▼────┐
  │RECON │  │SCAN  │  │VULN  │  │EXPLOIT│  │REPORTER│
  │Agent │  │Agent │  │Agent │  │Agent  │  │Agent   │
  └──┬───┘  └──┬───┘  └──┬───┘  └───┬───┘  └────────┘
     │         │          │          │
  whois     nmap -sS   nikto      msf-rpc
  dnsenum   nmap -sV   gobuster   (human-gated)
  harvest   nmap-vuln  nuclei
                       searchsploit
                                  │
                             ┌────▼──────────────────────────┐
                             │    DECISION TRACER            │
                             │  JSON log + rich console      │
                             │  reports/trace_<session>.json │
                             └───────────────────────────────┘
```

---

## File Structure

```
redteam-crew/
├── main.py             # Entry point — CLI args, banner, crew kickoff
├── crew.py             # RedTeamCrew class — hierarchical CrewAI setup
├── agents.py           # All 6 agents (orchestrator + 5 specialists)
├── tasks.py            # 5 task chain with context= chaining + human gate
├── tracer.py           # DecisionTracer — JSON audit log + rich console
├── config.py           # LLM config (Groq or Ollama, loaded from .env)
├── recon_tools.py      # whois_lookup, dns_enum, passive_recon
├── scan_tools.py       # nmap_scan, nmap_version_scan, nmap_vuln_scan
├── vuln_tools.py       # nikto_scan, gobuster_scan, searchsploit_query, nuclei_scan
├── exploit_tools.py    # generate_payload_info, run_msfconsole_command
├── requirements.txt    # Python dependencies
├── env.example         # Config template — copy to .env and fill in values
├── msfinstall          # Metasploit installer script (optional, for non-Kali systems)
└── reports/            # Output directory (auto-created)
    ├── pentest_report.md
    └── trace_<session>.json
```

---

## Quick Start

### 1. Clone & install

```bash
git clone https://github.com/Touhoustic/redteam-crew
cd redteam-crew
pip install -r requirements.txt
```

### 2. Configure LLM

```bash
cp env.example .env
# Edit .env with your preferred LLM settings
```

#### Option A — Groq (free, cloud, recommended)
1. Get a free API key: https://console.groq.com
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
# Install any missing tools:
sudo apt install nmap nikto gobuster nuclei exploitdb
pip install theHarvester
```

> **Non-Kali systems**: A Metasploit installer script (`msfinstall`) is included in the repo for convenience. Run it as root if `msfconsole` is not available.

### 4. Run

```bash
# Basic run — prompts interactively for depth
python main.py --target 192.168.1.100

# With explicit authorized scope
python main.py --target 192.168.1.100 --scope "192.168.1.0/24"

# Custom output directory
python main.py --target 10.10.10.5 --output ./pentest_client_A
```

---

## Human Interaction Points

The framework pauses and asks for your input at these moments:

| Point | What you decide |
|-------|----------------|
| **Authorization confirm** | Confirm you have written permission to test the target |
| **Test depth** | Recon-only / Vuln-analysis / Full pentest |
| **Exploitation gate** | `human_input=True` on the exploit task — CrewAI natively pauses for approval before any Metasploit command runs |
| **Mid-scan questions** | Agents may ask for context (credentials, ports, etc.) |

---

## Output Files

```
reports/
├── trace_<YYYYMMDD_HHMMSS>.json   # Full decision trace (JSON)
└── pentest_report.md              # Final pentest report (Markdown)
```

The JSON trace captures every:
- Agent decision + reasoning
- Tool call + raw output
- Human interaction + answer
- Finding with severity (auto-detected from CRITICAL/HIGH/MEDIUM/LOW keywords)
- Phase start/end timestamp

---

## Agents & Tools

| Agent | Role | Tools |
|-------|------|-------|
| **Orchestrator** | Manager — delegates to all others | delegation (built-in) |
| **Recon Specialist** | Passive OSINT footprinting | `whois_lookup`, `dns_enum`, `passive_recon` |
| **Network Scanner** | Port mapping + service enumeration | `nmap_scan`, `nmap_version_scan`, `nmap_vuln_scan` |
| **Vuln Analyst** | CVE hunting + exploit research | `nikto_scan`, `gobuster_scan`, `searchsploit_query`, `nuclei_scan` |
| **Exploitation Specialist** | Controlled exploitation via Metasploit | `generate_payload_info`, `run_msfconsole_command` |
| **Security Reporter** | Synthesizes all findings into a report | (LLM only) |

---

## Model Recommendations

| Scenario | Recommended Model |
|----------|-------------------|
| Cloud, best quality | `groq: llama-3.3-70b-versatile` |
| Cloud, fastest | `groq: llama-3.1-8b-instant` |
| Local, 8GB VRAM | `ollama: mistral:instruct` |
| Local, 16GB VRAM | `ollama: llama3.1:8b-instruct-q8_0` |
| Local, 40GB+ VRAM | `ollama: llama3.1:70b-instruct-q4_K_M` |
| Airgapped + reasoning | `ollama: deepseek-r1:7b` |

---

## Customizing Agents

Edit `agents.py` to:
- Add new specialized agents (e.g. AD/Kerberos agent, cloud agent)
- Change tool lists per agent
- Adjust LLM temperature (lower = more deterministic)

Edit `tasks.py` to:
- Modify task prompts
- Add new phases
- Change `context=[]` chaining between tasks

---

## Adding New Tools

```python
# In your_tools.py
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
