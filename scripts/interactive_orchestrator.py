#!/usr/bin/env python3
"""Interactive Orchestrator for Prototype Factory."""

import argparse
import csv
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import openpyxl

SESSION_STATE_PATH = Path("docs/product/session-state.json")
EXCEL_PATH = Path("docs/product backlog.xlsx")
LOG_PATH = Path("docs/product/acceptance-log.csv")

REQUIRED_ROLES = {
    "story_manager",
    "ux_researcher",
    "ui_prototyper",
    "frontend_prototyper",
    "qa_acceptance",
}


def load_state() -> dict[str, Any]:
    if SESSION_STATE_PATH.exists():
        try:
            return json.loads(SESSION_STATE_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}
    return {}


def save_state(state: dict[str, Any]) -> None:
    SESSION_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    SESSION_STATE_PATH.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def normalize_header(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).lower()
    text = text.replace("ç", "c").replace("ã", "a").replace("í", "i").replace("é", "e").replace("ó", "o")
    return text.replace("\xa0", " ").strip()


def update_excel(
    story_id: str,
    decision: str = None,
    client_score: str = None,
    feedback: str = None,
    status: str = None,
) -> bool:
    if not EXCEL_PATH.exists():
        print(f"[error] Excel file not found: {EXCEL_PATH}")
        return False

    try:
        wb = openpyxl.load_workbook(EXCEL_PATH)
    except PermissionError:
        print(f"[error] Cannot write to {EXCEL_PATH}. Is it open in another program? Please close Excel and try again.")
        return False
    except Exception as e:
        print(f"[error] Failed to open {EXCEL_PATH} - {e}")
        return False
    if "Product Backlog" not in wb.sheetnames:
        print("[error] Sheet 'Product Backlog' not found in Excel.")
        return False

    ws = wb["Product Backlog"]
    header_map: dict[str, int] = {}
    for col in range(1, ws.max_column + 1):
        header_map[normalize_header(ws.cell(1, col).value)] = col

    # Procurar pelas chaves esperadas
    id_col = header_map.get("id")
    status_col = header_map.get("status")
    decision_col = header_map.get("decisao cliente (accept / revise / reject)")
    score_col = header_map.get("nota cliente (%) (0/25/50/75/100)")
    feedback_col = header_map.get("observacoes")
    dev_notes_col = header_map.get("observacoes dev")
    next_action_col = header_map.get("proxima acao")
    date_col = header_map.get("data ultimo feedback")

    if not id_col:
        print("[error] Column 'ID' not found in Excel headers.")
        return False

    updated = False
    for row_idx in range(2, ws.max_row + 1):
        cell_id = ws.cell(row_idx, id_col).value
        if cell_id and str(cell_id).strip() == story_id:
            updated = True
            today = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            if status and status_col:
                ws.cell(row_idx, status_col).value = status
            if decision and decision_col:
                ws.cell(row_idx, decision_col).value = decision
            if client_score and score_col:
                ws.cell(row_idx, score_col).value = client_score

            if feedback:
                action_text = "Corrigir conforme feedback" if decision == "revise" else "Aguardando próxima etapa"
                if decision == "accept":
                    action_text = "Nenhuma"
                
                if next_action_col:
                    ws.cell(row_idx, next_action_col).value = action_text
                if dev_notes_col:
                    ws.cell(row_idx, dev_notes_col).value = feedback
            if date_col:
                ws.cell(row_idx, date_col).value = today

            break

    if updated:
        wb.save(EXCEL_PATH)
        return True

    print(f"[error] Story ID '{story_id}' not found in Excel.")
    return False


def run_pipeline() -> bool:
    print("[info] Running proto_pipeline.py...")
    result = subprocess.run([sys.executable, ".agent/scripts/proto_pipeline.py"], capture_output=False)
    if result.returncode != 0:
        print("[error] Pipeline failed. Check logs.")
        return False
    return True


def append_log(story_id: str, decision: str, score: str, feedback: str) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    is_new = not LOG_PATH.exists()

    with LOG_PATH.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if is_new:
            writer.writerow(["timestamp", "story_id", "decision", "score", "feedback"])
        writer.writerow([datetime.now().isoformat(), story_id, decision, score, feedback])


def get_next_id(ws: Any, prefix: str) -> str:
    header_map = {normalize_header(ws.cell(1, col).value): col for col in range(1, ws.max_column + 1)}
    id_col = header_map.get("id")
    if not id_col: return f"{prefix}-001"
    
    max_num = 0
    for row_idx in range(2, ws.max_row + 1):
        cell_id = ws.cell(row_idx, id_col).value
        if cell_id and str(cell_id).startswith(prefix):
            try:
                num = int(str(cell_id).split("-")[1])
                if num > max_num: max_num = num
            except ValueError:
                pass
    return f"{prefix}-{max_num + 1:03d}"


def get_initiative_for_epic(ws: Any, epic_id: str) -> str:
    header_map = {normalize_header(ws.cell(1, col).value): col for col in range(1, ws.max_column + 1)}
    id_col, ini_col = header_map.get("id"), header_map.get("iniciativa (pai)")
    if not id_col or not ini_col: return ""
    normalized_epic_id = epic_id.replace("EPI-", "EPC-")
    for row_idx in range(2, ws.max_row + 1):
        cell_val = str(ws.cell(row_idx, id_col).value or "").strip()
        if cell_val.replace("EPI-", "EPC-") == normalized_epic_id:
            return str(ws.cell(row_idx, ini_col).value or "").strip()
    return ""


def cmd_add_item(args: argparse.Namespace) -> int:
    if not EXCEL_PATH.exists():
        print(f"[error] {EXCEL_PATH} not found.")
        return 1

    try:
        wb = openpyxl.load_workbook(EXCEL_PATH)
    except Exception as e:
        print(f"[error] Cannot write to {EXCEL_PATH} - {e}")
        return 1
        
    ws = wb["Product Backlog"]
    header_map = {normalize_header(ws.cell(1, col).value): col for col in range(1, ws.max_column + 1)}
    
    if args.type == "initiative":
        new_id = get_next_id(ws, "INI")
        type_str = "Iniciativa"
        ini_id = ""
        epic_id = ""
    elif args.type == "epic":
        new_id = get_next_id(ws, "EPC")
        type_str = "Épico"
        ini_id = args.parent_id or ""
        epic_id = ""
    else:
        new_id = get_next_id(ws, "US")
        type_str = "User Story"
        epic_id = args.parent_id or ""
        ini_id = get_initiative_for_epic(ws, epic_id) if epic_id else ""
        
    description = args.desc
    if args.type == "story" and args.persona:
        description = f"Eu, como {args.persona}, quero {args.title}.\n{description}"

    new_row_idx = ws.max_row + 1
    
    mapping = {
        "id": new_id,
        "tipo": type_str,
        "titulo": args.title,
        "descricao": description,
        "iniciativa (pai)": ini_id,
        "epico (pai)": epic_id,
        "prioridade": "Must",
        "story points": 1 if args.type == "story" else None,
        "status": "Draft",
        "criterios de aceite": args.criteria.replace("\\n", "\n") if args.criteria else ""
    }
    
    for key, val in mapping.items():
        col_idx = header_map.get(key)
        if col_idx:
            ws.cell(new_row_idx, col_idx).value = val
            
    try:
        wb.save(EXCEL_PATH)
        print(f"[ok] Item {new_id} ({type_str}) added into Excel.")
    except Exception as e:
        print(f"[error] Saving Excel: {e}")
        return 1
        
    run_pipeline()
    return 0


def cmd_start(args: argparse.Namespace) -> int:
    state = load_state()
    if state.get("story_id"):
        if state["story_id"] != args.story_id:
            print(f"[warning] Session already open for {state['story_id']}. Overwriting.")
        else:
            print(f"[info] Session already open for {args.story_id}. Resuming.")
            return 0

    state = {
        "story_id": args.story_id,
        "status": "active",
        "roles_completed": [],
        "started_at": datetime.now().isoformat(),
    }
    save_state(state)
    
    # Mark as in dev
    update_excel(args.story_id, status="Em Desenvolvimento")
    run_pipeline()
    
    print(f"[ok] Session started for {args.story_id}")
    return 0


def cmd_step(args: argparse.Namespace) -> int:
    state = load_state()
    if not state.get("story_id"):
        print("[error] No active session. Run 'start' first.")
        return 1

    story_id = state["story_id"]
    roles = set(state.get("roles_completed", []))

    if args.role not in REQUIRED_ROLES:
        print(f"[warning] Role '{args.role}' is not in the mandatory checklist, but will be recorded.")

    if args.role in roles:
        print(f"[info] Role '{args.role}' already completed for {story_id}.")
    else:
        roles.add(args.role)
        state["roles_completed"] = list(roles)
        save_state(state)
        print(f"[ok] Step '{args.role}' recorded for {story_id}.")

    missing = REQUIRED_ROLES - roles
    if not missing:
        print("[info] All mandatory roles completed! Ready for checkpoint/close.")
    else:
        print(f"[info] Remaining roles: {', '.join(missing)}")
    return 0


def cmd_checkpoint(args: argparse.Namespace) -> int:
    state = load_state()
    if not state.get("story_id"):
        print("[error] No active session. Run 'start' first.")
        return 1

    story_id = state["story_id"]

    if args.decision not in ["accept", "revise", "reject"]:
        print("[error] Decision must be 'accept', 'revise', or 'reject'.")
        return 1

    status_map = {
        "accept": "Concluído",
        "revise": "Em Revisão",
        "reject": "Bloqueado",
    }
    new_status = status_map[args.decision]

    print(f"[info] Updating Excel for {story_id}...")
    success = update_excel(
        story_id,
        decision=args.decision,
        client_score=args.client_score,
        feedback=args.feedback,
        status=new_status,
    )

    if not success:
        return 1

    print(f"[info] Appending to {LOG_PATH}...")
    append_log(story_id, args.decision, args.client_score, args.feedback)

    if not run_pipeline():
        return 1

    print(f"[ok] Checkpoint recorded for {story_id}: {args.decision}")
    return 0


def cmd_pause(args: argparse.Namespace) -> int:
    state = load_state()
    if not state.get("story_id"):
        print("[error] No active session.")
        return 1

    state["status"] = "paused"
    save_state(state)
    print(f"[ok] Session for {state['story_id']} paused.")
    return 0


def cmd_resume(args: argparse.Namespace) -> int:
    state = load_state()
    if state.get("story_id") != args.story_id:
        print(f"[error] Cannot resume {args.story_id}. Active session is for {state.get('story_id')}.")
        return 1

    state["status"] = "active"
    save_state(state)
    print(f"[ok] Session for {args.story_id} resumed.")
    return 0


def cmd_close(args: argparse.Namespace) -> int:
    state = load_state()
    if not state.get("story_id"):
        print("[error] No active session.")
        return 1
    
    if state["story_id"] != args.story_id:
        print(f"[error] Active session is for {state['story_id']}, not {args.story_id}.")
        return 1

    roles = set(state.get("roles_completed", []))
    missing = REQUIRED_ROLES - roles
    if missing:
        print(f"[error] Cannot close. Mandatory roles missing: {', '.join(missing)}")
        return 1

    print(f"[ok] Validations passed. Closing session for {args.story_id}.")
    
    # Mark as completed just in case
    update_excel(args.story_id, status="Concluído")
    run_pipeline()

    SESSION_STATE_PATH.unlink(missing_ok=True)
    print(f"[ok] Session state cleared.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Interactive Prototype Orchestrator")
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_start = subparsers.add_parser("start", help="Start a new session")
    p_start.add_argument("--story-id", required=True)

    p_add = subparsers.add_parser("add-item", help="Add a new item to the backlog")
    p_add.add_argument("--type", required=True, choices=["initiative", "epic", "story"])
    p_add.add_argument("--title", required=True)
    p_add.add_argument("--desc", required=True)
    p_add.add_argument("--parent-id", help="Epic ID for story, Initiative ID for epic")
    p_add.add_argument("--persona", help="Persona for the user story")
    p_add.add_argument("--criteria", help="Acceptance criteria")

    p_step = subparsers.add_parser("step", help="Record a role step completion")
    p_step.add_argument("--role", required=True)

    p_checkpoint = subparsers.add_parser("checkpoint", help="Record client feedback and sync")
    p_checkpoint.add_argument("--decision", required=True, choices=["accept", "revise", "reject"])
    p_checkpoint.add_argument("--client-score", required=True)
    p_checkpoint.add_argument("--feedback", required=True)

    p_pause = subparsers.add_parser("pause", help="Pause the current session")
    
    p_resume = subparsers.add_parser("resume", help="Resume a paused session")
    p_resume.add_argument("--story-id", required=True)

    p_close = subparsers.add_parser("close", help="Close the current session")
    p_close.add_argument("--story-id", required=True)

    args = parser.parse_args()

    commands = {
        "add-item": cmd_add_item,
        "start": cmd_start,
        "step": cmd_step,
        "checkpoint": cmd_checkpoint,
        "pause": cmd_pause,
        "resume": cmd_resume,
        "close": cmd_close,
    }

    try:
        return commands[args.command](args)
    except Exception as e:
        print(f"[error] Exception occurred: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
