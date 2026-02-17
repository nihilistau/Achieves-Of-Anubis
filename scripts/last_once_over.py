#!/usr/bin/env python3
"""
last_once_over.py

A comprehensive pre-commit scanner for the AgentScope Game Framework.
This tool acts as a "Gatekeeper" ensuring code quality, security, and architectural integrity.

Checks performed:
1.  **Security Scan**: Greps for known API key patterns (sk-..., gh-..., etc.) and PII.
2.  **Syntax Verification**: Parses Python files via AST to catch missing brackets/syntax errors.
3.  **Architectural Linting**: Ensures 'Hard' (Engine) and 'Soft' (Agents) layers don't import incorrectly.
4.  **Spelling/Typos**: Checks for common typos in docstrings and comments.

Usage:
    python scripts/last_once_over.py [directory]
"""

import os
import re
import sys
import ast
import argparse
from typing import List, Tuple

# --- Configuration ---

# Patterns to flag as potential secrets
SECRET_PATTERNS = [
    (r"sk-[a-zA-Z0-9]{32,}", "Potential OpenAI/LLM Key"),
    (r"gh[pousr]-[a-zA-Z0-9]{36}", "GitHub Token"),
    (r"xox[baprs]-([0-9a-zA-Z]{10,48})?", "Slack Token"),
    (r"-----BEGIN PRIVATE KEY-----", "Private Key"),
    (r"Nihil", "User PII (Name detected)"), # Specific to user request
    (r"C:\\Users\\[^\\]+", "Absolute Windows Path (PII risk)")
]

# Common typos mapping (simple rulebase)
TYPOS = {
    "teh": "the",
    "recieve": "receive",
    "seperate": "separate",
    "occured": "occurred",
    "dont": "don't",
    "cant": "can't",
    "thourough": "thorough",
    "corigraph": "choreograph"
}

# Architectural Rules
# Key: File pattern, Value: List of forbidden import strings
ARCH_RULES = {
    "src/game/scarab_engine.py": ["agentscope", "langchain"], # Engine should not depend heavily on AI frameworks directly (except Council interface)
    "src/agents/": ["tkinter", "pygame"], # Agents shouldn't touch UI directly
    "src/framework/": ["tkinter", "pygame"] # Framework is headless
}

class ConsoleColors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'

def scan_secrets(content: str, filename: str) -> List[str]:
    issues = []
    for pattern, label in SECRET_PATTERNS:
        if re.search(pattern, content):
            # Exclude this script itself from scanning positive hits
            if "last_once_over.py" in filename: continue
            issues.append(f"SECURITY: Found {label}")
    return issues

def check_syntax(content: str, filename: str) -> List[str]:
    if not filename.endswith(".py"): return []
    try:
        ast.parse(content)
        return []
    except SyntaxError as e:
        return [f"SYNTAX: {e.msg} at line {e.lineno}"]

def check_typos(content: str) -> List[str]:
    issues = []
    # Simple whitespace tokenizer
    words = re.split(r'\s+', content)
    for word in words:
        clean_word = word.strip(".,;:\"'()[]{}").lower()
        if clean_word in TYPOS:
            issues.append(f"SPELLING: Found '{clean_word}' -> Should be '{TYPOS[clean_word]}'")
    return list(set(issues)) # Dedupe

def check_architecture(content: str, filename: str) -> List[str]:
    issues = []
    # Normalize path separators
    normalized_path = filename.replace("\\", "/")
    
    for path_pattern, forbidden_imports in ARCH_RULES.items():
        if path_pattern in normalized_path:
            for bad_imp in forbidden_imports:
                if f"import {bad_imp}" in content or f"from {bad_imp}" in content:
                    issues.append(f"ARCHITECTURE: Forbidden import '{bad_imp}' in {filename}. Separation violation.")
    return issues

def scan_file(filepath: str) -> bool:
    passed = True
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            
        # 1. Syntax (Fail fast)
        syntax_errors = check_syntax(content, filepath)
        if syntax_errors:
            print(f"{ConsoleColors.FAIL}FAIL: {filepath}{ConsoleColors.ENDC}")
            for err in syntax_errors: print(f"  - {err}")
            return False

        # 2. Secrets
        secrets = scan_secrets(content, filepath)
        
        # 3. Typos
        typos = check_typos(content)
        
        # 4. Architecture
        arch_issues = check_architecture(content, filepath)
        
        all_issues = secrets + typos + arch_issues
        
        if all_issues:
            print(f"{ConsoleColors.WARNING}WARN: {filepath}{ConsoleColors.ENDC}")
            for issue in all_issues:
                print(f"  - {issue}")
                if "SECURITY" in issue: passed = False # Secrets are hard fails
                
    except Exception as e:
        print(f"{ConsoleColors.FAIL}ERROR: Could not scan {filepath}: {e}{ConsoleColors.ENDC}")
        passed = False
        
    return passed

def main():
    root_dir = sys.argv[1] if len(sys.argv) > 1 else "."
    print(f"{ConsoleColors.HEADER}=== AgentScope Framework: Last Once-Over Scan ==={ConsoleColors.ENDC}")
    print(f"Scanning directory: {os.path.abspath(root_dir)}\n")
    
    files_scanned = 0
    files_failed = 0
    
    for root, dirs, files in os.walk(root_dir):
        # Skip venv and git
        if "venv" in dirs: dirs.remove("venv")
        if ".git" in dirs: dirs.remove(".git")
        if "__pycache__" in dirs: dirs.remove("__pycache__")
        
        for file in files:
            # Only check text-based source files
            if file.endswith(('.py', '.md', '.json', '.yml', '.txt', '.sh', '.ps1')):
                files_scanned += 1
                if not scan_file(os.path.join(root, file)):
                    files_failed += 1

    print(f"\n{ConsoleColors.HEADER}=== Scan Complete ==={ConsoleColors.ENDC}")
    print(f"Scanned: {files_scanned} files")
    if files_failed > 0:
        print(f"{ConsoleColors.FAIL}Failed:  {files_failed} files (See above){ConsoleColors.ENDC}")
        sys.exit(1)
    else:
        print(f"{ConsoleColors.OKGREEN}All checks passed. Ready for deployment.{ConsoleColors.ENDC}")
        sys.exit(0)

if __name__ == "__main__":
    main()
