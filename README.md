# Antigravity Nexus - Central Intelligence Hub

Welcome to the **Antigravity Nexus**. This directory serves as the centralized source of truth for all specialist agents, skills, and workflows.

## 🚀 How it Works
1.  **Centralization**: All knowledge and logic (Agents, Skills, Scripts) are stored here instead of being duplicated in project folders.
2.  **Global Access**: The assistant accesses these resources via the `antigravity-nexus` MCP server (filesystem protocol).
3.  **Updates**: Any improvement made to an agent or skill here is instantly available across all your projects.

## 🛠️ Components
-   `agents/`: 20+ Specialist AI personas.
-   `skills/`: 36 Domain-specific modules.
-   `workflows/`: Slash command procedures.
-   `scripts/`: Master validation and auditing scripts.
-   `rules/`: Global architectural and design rules.

## 🔄 Protocol
-   **Discovery**: If a project-local `.agent` folder is missing, the assistant automatically loads from this Nexus.
-   **Execution**: System scripts (like `checklist.py`) should be executed relative to this global path when analyzing any project.

---
*Created by Antigravity AI*
