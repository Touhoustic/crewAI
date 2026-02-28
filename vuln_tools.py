"""
tools/vuln_tools.py — Vulnerability analysis wrappers
"""
import subprocess
import shlex
from crewai.tools import tool


def _run(cmd: str, timeout: int = 300) -> str:
    try:
        result = subprocess.run(
            shlex.split(cmd),
            capture_output=True, text=True, timeout=timeout
        )
        return result.stdout.strip() or result.stderr.strip() or f"[exit {result.returncode}]"
    except subprocess.TimeoutExpired:
        return f"[TIMEOUT after {timeout}s]"
    except FileNotFoundError as e:
        return f"[Tool not found: {e}]"
    except Exception as e:
        return f"[Error: {e}]"


@tool("Nikto Web Scan")
def nikto_scan(target_url: str) -> str:
    """
    Run a Nikto web server vulnerability scan.
    Detects misconfigurations, dangerous files, outdated software.
    Input: full URL including protocol (e.g. 'http://192.168.1.10').
    """
    return _run(f"nikto -h {target_url} -Format txt -nointeractive", timeout=300)


@tool("Gobuster Directory/File Bruteforce")
def gobuster_scan(target_url: str, wordlist: str = "/usr/share/wordlists/dirb/common.txt") -> str:
    """
    Run Gobuster to brute-force web directories and files.
    Args:
      target_url: Base URL (e.g. 'http://192.168.1.10').
      wordlist:   Path to wordlist (default: dirb/common.txt).
    """
    return _run(
        f"gobuster dir -u {target_url} -w {wordlist} -t 30 --no-error -q",
        timeout=300
    )


@tool("SearchSploit CVE/Exploit Lookup")
def searchsploit_query(query: str) -> str:
    """
    Search Exploit-DB via searchsploit for public exploits.
    Input: software name + version (e.g. 'Apache 2.4.49' or 'vsftpd 2.3.4').
    """
    return _run(f"searchsploit --color {query}", timeout=30)


@tool("Nuclei Vulnerability Scanner")
def nuclei_scan(target_url: str, severity: str = "medium,high,critical") -> str:
    """
    Run Nuclei template-based vulnerability scanner.
    Args:
      target_url: URL to scan.
      severity:   Comma-separated severity levels (low/medium/high/critical).
    """
    return _run(
        f"nuclei -u {target_url} -severity {severity} -silent",
        timeout=360
    )
