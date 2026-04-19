#!/usr/bin/env python3
"""Import docs/product backlog.xlsx into backlog artifacts."""

from __future__ import annotations

import argparse
import json
import re
import unicodedata
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import openpyxl


@dataclass
class InitiativeRow:
    initiative_id: str
    title: str
    description: str
    priority: str
    status: str
    notes: str


@dataclass
class EpicRow:
    epic_id: str
    initiative_id: str
    title: str
    description: str
    priority: str
    status: str
    notes: str


@dataclass
class StoryRow:
    story_id: str
    initiative_id: str
    epic_id: str
    title: str
    description: str
    acceptance_criteria: list[str]
    priority: str
    story_points: int
    sprint: str
    status: str
    notes: str
    completion_percent: float
    dev_notes: str
    decision_client: str
    client_score: float
    next_action: str
    feedback_date: str


STATUS_OVERRIDES = {
    "US-001": "review",
    "US-002": "in_dev",
    "US-003": "draft",
    "US-004": "review",
    "US-005": "review",
    "US-006": "review",
    "US-007": "review",
    "US-008": "in_dev",
    "US-009": "review",
    "US-010": "in_dev",
    "US-011": "in_dev",
    "US-012": "review",
    "US-013": "review",
    "US-014": "review",
    "US-015": "in_dev",
    "US-016": "review",
    "US-017": "draft",
    "US-018": "draft",
}


IMPLEMENTATION_HINTS = {
    "US-001": ["src/pages/broker/BrokerEnterprisesPage.tsx"],
    "US-002": [
        "src/pages/broker/BrokerEnterprisesPage.tsx",
        "src/pages/broker/BrokerSimulatorPage.tsx",
    ],
    "US-003": [],
    "US-004": ["src/pages/broker/BrokerSimulatorPage.tsx", "src/store/useBrokerStore.ts"],
    "US-005": ["src/pages/broker/BrokerSimulatorPage.tsx", "src/store/useBrokerStore.ts"],
    "US-006": ["src/pages/broker/BrokerSimulatorPage.tsx", "src/store/useBrokerStore.ts"],
    "US-007": ["src/pages/broker/BrokerSimulatorPage.tsx", "src/pages/broker/BrokerProposalPage.tsx"],
    "US-008": ["src/pages/manager/ManagerProposalsPage.tsx", "src/store/useProposalStore.ts"],
    "US-009": ["src/pages/manager/ManagerProposalsPage.tsx", "src/store/useProposalStore.ts"],
    "US-010": [
        "src/pages/manager/ManagerProposalsPage.tsx",
        "src/store/useEnterpriseStore.ts",
        "src/store/useProposalStore.ts",
    ],
    "US-011": ["src/store/useProposalStore.ts"],
    "US-012": ["src/pages/broker/BrokerQualificationPage.tsx", "src/store/useSecvenStore.ts"],
    "US-013": ["src/pages/secven/SecvenAuditPage.tsx", "src/store/useSecvenStore.ts"],
    "US-014": ["src/pages/secven/SecvenAuditPage.tsx", "src/store/useSecvenStore.ts"],
    "US-015": [
        "src/pages/secven/SecvenContractsPage.tsx",
        "src/pages/broker/BrokerContractsPage.tsx",
        "src/store/useContractStore.ts",
    ],
    "US-016": ["src/pages/broker/BrokerContractsPage.tsx", "src/pages/secven/SecvenContractsPage.tsx"],
    "US-017": [],
    "US-018": [],
}


ROUTE_HINTS = {
    "US-001": ["/broker/empreendimentos"],
    "US-002": ["/broker/empreendimentos", "/broker/simulador/:unitId"],
    "US-004": ["/broker/simulador/:unitId", "/broker/simulador/empreendimento/:enterpriseId"],
    "US-005": ["/broker/simulador/:unitId", "/broker/simulador/empreendimento/:enterpriseId"],
    "US-006": ["/broker/simulador/:unitId", "/broker/simulador/empreendimento/:enterpriseId"],
    "US-007": ["/broker/propostas/:draftId"],
    "US-008": ["/gerencia/propostas"],
    "US-009": ["/gerencia/propostas"],
    "US-010": ["/gerencia/propostas"],
    "US-011": ["/gerencia/propostas"],
    "US-012": ["/broker/propostas/:proposalId/qualificacao"],
    "US-013": ["/secven/auditoria"],
    "US-014": ["/secven/auditoria"],
    "US-015": ["/secven/contratos", "/broker/contratos"],
    "US-016": ["/secven/contratos", "/broker/contratos"],
}


def normalize(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def normalize_header(value: Any) -> str:
    text = normalize(value).lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.replace("\xa0", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def get_by_alias(record: dict[str, Any], aliases: list[str], default: Any = "") -> Any:
    for alias in aliases:
        key = normalize_header(alias)
        if key in record:
            return record[key]
    return default


def parse_int(value: Any, default: int = 0) -> int:
    text = normalize(value)
    if not text:
        return default
    try:
        return int(float(text))
    except ValueError:
        return default


def parse_float(value: Any, default: float = 0.0) -> float:
    text = normalize(value).replace("%", "").replace(",", ".")
    if not text:
        return default
    try:
        return float(text)
    except ValueError:
        return default


def parse_criteria(text: str) -> list[str]:
    if not text:
        return []
    lines = [line.strip() for line in str(text).splitlines() if line.strip()]
    criteria: list[str] = []
    for line in lines:
        cleaned = re.sub(r"^\d+\s*[\.\-\)]\s*", "", line).strip()
        criteria.append(cleaned)
    return criteria


def parse_user_story_sentence(description: str, title: str) -> tuple[str, str, str]:
    desc = description.strip()
    regex = re.compile(
        r"^Eu,\s*como\s+(?P<persona>.+?),\s*quero\s+(?P<want>.+?)(?:\s+para\s+(?P<value>.+?))?\.?$",
        re.IGNORECASE,
    )
    match = regex.match(desc)
    if match:
        persona = f"Como {match.group('persona').strip()}"
        i_want = f"Quero {match.group('want').strip()}"
        value = (match.group("value") or "").strip()
        so_that = (
            f"Para {value}"
            if value
            else "Para que o fluxo avance com consistencia"
        )
        return persona, i_want, so_that

    persona = "Como stakeholder do VendaCity"
    i_want = f"Quero {title.lower()}"
    so_that = "Para que a operacao de vendas seja mais rapida e segura"
    return persona, i_want, so_that


def map_story_status(story_id: str, excel_status: str, apply_project_mapping: bool) -> str:
    if apply_project_mapping and story_id in STATUS_OVERRIDES:
        return STATUS_OVERRIDES[story_id]
    status = excel_status.lower()
    if "conclu" in status:
        return "accepted"
    if "sprint backlog" in status or "refinad" in status or "pronto" in status:
        return "ready"
    if "desenvol" in status:
        return "in_dev"
    if "review" in status or "teste" in status:
        return "review"
    return "draft"


def status_to_percent(status: str) -> float:
    if status == "accepted":
        return 100.0
    if status == "review":
        return 70.0
    if status == "in_dev":
        return 40.0
    return 0.0


def clear_markdown_files(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for path in folder.glob("*.md"):
        path.unlink()


def import_sheet(path: Path) -> tuple[list[InitiativeRow], list[EpicRow], list[StoryRow]]:
    wb = openpyxl.load_workbook(path, data_only=True)
    if "Product Backlog" not in wb.sheetnames:
        raise ValueError("Sheet 'Product Backlog' not found")
    ws = wb["Product Backlog"]

    header_map: dict[int, str] = {}
    for col in range(1, ws.max_column + 1):
        header_map[col] = normalize_header(ws.cell(1, col).value)

    required_headers = {"id", "tipo", "titulo", "descricao", "prioridade", "status"}
    missing_required = [header for header in sorted(required_headers) if header not in header_map.values()]
    if missing_required:
        raise ValueError(
            "Missing required columns in xlsx: " + ", ".join(missing_required)
        )

    initiatives: list[InitiativeRow] = []
    epics: list[EpicRow] = []
    stories: list[StoryRow] = []

    for row_idx in range(2, ws.max_row + 1):
        record: dict[str, Any] = {}
        for col in range(1, ws.max_column + 1):
            record[header_map[col]] = ws.cell(row_idx, col).value

        item_id = normalize(get_by_alias(record, ["ID"]))
        item_type = normalize(get_by_alias(record, ["Tipo"])).lower()
        title = normalize(get_by_alias(record, ["Titulo", "Título"]))
        description = normalize(get_by_alias(record, ["Descricao", "Descrição"]))
        criteria = normalize(get_by_alias(record, ["Criterios de Aceite", "Critérios de Aceite"]))
        initiative_parent = normalize(get_by_alias(record, ["Iniciativa (Pai)"]))
        epic_parent = normalize(get_by_alias(record, ["Epico (Pai)", "Épico (Pai)"]))
        priority = normalize(get_by_alias(record, ["Prioridade"]))
        story_points_raw = get_by_alias(record, ["Story Points"], "")
        story_points = parse_int(story_points_raw, 1)
        sprint = normalize(get_by_alias(record, ["Sprint"], ""))
        status = normalize(get_by_alias(record, ["Status"]))
        notes = normalize(get_by_alias(record, ["Observacoes", "Observações"], ""))
        completion_percent = parse_float(get_by_alias(record, ["% Conclusao", "% Conclusão"], ""), 0.0)
        dev_notes = normalize(get_by_alias(record, ["Observacoes Dev", "Observações Dev"], ""))
        decision_client = normalize(
            get_by_alias(record, ["Decisao Cliente (accept / revise / reject)", "Decisão Cliente (accept / revise / reject)"], "")
        ).lower()
        client_score = parse_float(
            get_by_alias(record, ["Nota Cliente (%) (0/25/50/75/100)"], ""), 0.0
        )
        next_action = normalize(get_by_alias(record, ["Proxima Acao", "Próxima Ação"], ""))
        feedback_date = normalize(get_by_alias(record, ["Data Ultimo Feedback", "Data Último Feedback"], ""))

        if not item_id or not title:
            continue

        if "iniciativa" in item_type:
            initiatives.append(
                InitiativeRow(
                    initiative_id=item_id,
                    title=title,
                    description=description,
                    priority=priority,
                    status=status,
                    notes=notes,
                )
            )
        elif "pico" in item_type or "épico" in item_type or "epico" in item_type:
            epics.append(
                EpicRow(
                    epic_id=item_id.replace("EPI-", "EPC-"),
                    initiative_id=initiative_parent,
                    title=title,
                    description=description,
                    priority=priority,
                    status=status,
                    notes=notes,
                )
            )
        elif "user story" in item_type:
            stories.append(
                StoryRow(
                    story_id=item_id,
                    initiative_id=initiative_parent,
                    epic_id=epic_parent.replace("EPI-", "EPC-"),
                    title=title,
                    description=description,
                    acceptance_criteria=parse_criteria(criteria),
                    priority=priority.lower() or "must",
                    story_points=story_points,
                    sprint=sprint,
                    status=status,
                    notes=notes,
                    completion_percent=completion_percent,
                    dev_notes=dev_notes,
                    decision_client=decision_client,
                    client_score=client_score,
                    next_action=next_action,
                    feedback_date=feedback_date,
                )
            )

    return initiatives, epics, stories


def write_initiative_files(base: Path, initiatives: list[InitiativeRow], epics: list[EpicRow]) -> None:
    folder = base / "docs" / "product" / "initiatives"
    clear_markdown_files(folder)
    for ini in initiatives:
        ini_epics = sorted(
            [epic.epic_id for epic in epics if epic.initiative_id == ini.initiative_id]
        )
        status = "in_progress" if ini_epics else "draft"
        content = [
            "---",
            f"initiative_id: {ini.initiative_id}",
            f"title: {ini.title}",
            f"objective: {ini.description}",
            f"status: {status}",
            "owner: client",
            "---",
            "",
            "## Epics",
            "",
        ]
        content.extend([f"- {epic_id}" for epic_id in ini_epics] or ["-"])
        content.extend(["", "## Notes", "", ini.notes or "-"])
        (folder / f"{ini.initiative_id}.md").write_text(
            "\n".join(content) + "\n", encoding="utf-8"
        )


def write_epic_files(base: Path, epics: list[EpicRow], stories: list[StoryRow]) -> None:
    folder = base / "docs" / "product" / "epics"
    clear_markdown_files(folder)
    for epic in epics:
        epic_stories = sorted(
            [story.story_id for story in stories if story.epic_id == epic.epic_id]
        )
        status = "in_progress" if epic_stories else "draft"
        content = [
            "---",
            f"epic_id: {epic.epic_id}",
            f"initiative_id: {epic.initiative_id}",
            f"title: {epic.title}",
            f"objective: {epic.description}",
            f"status: {status}",
            "---",
            "",
            "## Stories",
            "",
        ]
        content.extend([f"- {story_id}" for story_id in epic_stories] or ["-"])
        content.extend(["", "## Notes", "", epic.notes or "-"])
        (folder / f"{epic.epic_id}.md").write_text(
            "\n".join(content) + "\n", encoding="utf-8"
        )


def normalize_priority(priority: str) -> str:
    p = priority.lower()
    if "crit" in p or "alta" in p:
        return "must"
    if "media" in p or "média" in p:
        return "should"
    if "baixa" in p:
        return "could"
    return "must"


def build_backlog_json(
    initiatives: list[InitiativeRow],
    epics: list[EpicRow],
    stories: list[StoryRow],
    apply_project_mapping: bool,
) -> dict[str, Any]:
    initiative_out: list[dict[str, Any]] = []

    for ini in initiatives:
        epics_for_ini = [epic for epic in epics if epic.initiative_id == ini.initiative_id]
        epic_out: list[dict[str, Any]] = []
        for epic in epics_for_ini:
            stories_for_epic = [story for story in stories if story.epic_id == epic.epic_id]
            story_out: list[dict[str, Any]] = []
            for story in stories_for_epic:
                mapped_status = map_story_status(
                    story.story_id, story.status, apply_project_mapping=apply_project_mapping
                )
                acceptance_percent = (
                    story.completion_percent
                    if story.completion_percent > 0
                    else status_to_percent(mapped_status)
                )
                persona, i_want, so_that = parse_user_story_sentence(story.description, story.title)
                criteria_lines = story.acceptance_criteria or [
                    "Definir criterios de aceite com produto e cliente."
                ]
                criteria = [
                    {"id": f"AC-{idx:03d}", "text": line, "status": "pending"}
                    for idx, line in enumerate(criteria_lines, start=1)
                ]
                story_out.append(
                    {
                        "story_id": story.story_id,
                        "initiative_id": story.initiative_id,
                        "epic_id": story.epic_id,
                        "title": story.title,
                        "persona": persona,
                        "i_want": i_want,
                        "so_that": so_that,
                        "priority": normalize_priority(story.priority),
                        "story_points": story.story_points,
                        "status": mapped_status,
                        "acceptance_percent": round(acceptance_percent, 2),
                        "last_client_score": story.client_score,
                        "last_decision": story.decision_client,
                        "last_feedback": story.dev_notes,
                        "next_action": story.next_action,
                        "acceptance_criteria": criteria,
                        "implementation_refs": IMPLEMENTATION_HINTS.get(story.story_id, []),
                        "notes": (
                            f"Fonte xlsx: {story.description}\n"
                            f"Sprint planejada: {story.sprint or '-'}\n"
                            f"Observacoes: {story.notes or '-'}\n"
                            f"Ultimo feedback em: {story.feedback_date or '-'}"
                        ),
                    }
                )

            epic_out.append(
                {
                    "epic_id": epic.epic_id,
                    "initiative_id": epic.initiative_id,
                    "title": epic.title,
                    "objective": epic.description,
                    "status": "in_progress" if stories_for_epic else "draft",
                    "stories": story_out,
                }
            )

        initiative_out.append(
            {
                "initiative_id": ini.initiative_id,
                "title": ini.title,
                "objective": ini.description,
                "status": "in_progress" if epics_for_ini else "draft",
                "owner": "client",
                "epics": epic_out,
            }
        )

    return {
        "project": "VendaCity",
        "updated_at": date.today().isoformat(),
        "initiatives": initiative_out,
    }


def generate_workboard(backlog: dict[str, Any]) -> str:
    lines = [
        "# Quadro de Trabalho",
        "",
        "| Story | Epic | Iniciativa | Status | Prioridade | Aceite | Proxima acao | Titulo |",
        "|---|---|---|---|---|---|---|---|",
    ]
    rows: list[dict[str, str]] = []
    for initiative in backlog.get("initiatives", []):
        iid = str(initiative.get("initiative_id", ""))
        for epic in initiative.get("epics", []):
            eid = str(epic.get("epic_id", ""))
            for story in epic.get("stories", []):
                rows.append(
                    {
                        "story_id": str(story.get("story_id", "")),
                        "epic_id": eid,
                        "initiative_id": iid,
                        "status": str(story.get("status", "")),
                        "priority": str(story.get("priority", "")),
                        "acceptance": f"{story.get('acceptance_percent', 0)}%",
                        "next_action": str(story.get("next_action", "")) or "-",
                        "title": str(story.get("title", "")),
                    }
                )
    for row in sorted(rows, key=lambda x: x["story_id"]):
        lines.append(
            f"| {row['story_id']} | {row['epic_id']} | {row['initiative_id']} | "
            f"{row['status']} | {row['priority']} | {row['acceptance']} | "
            f"{row['next_action']} | {row['title']} |"
        )
    lines.extend(
        [
            "",
            "## Como trabalhar",
            "",
            "1. Escolha a story no Excel.",
            "2. Atualize status, criterios e observacoes no Excel.",
            "3. Rode o pipeline para atualizar os artefatos automaticamente.",
        ]
    )
    return "\n".join(lines) + "\n"


def write_backlog_and_workboard(base: Path, backlog: dict[str, Any]) -> None:
    backlog_path = base / "docs" / "product" / "backlog.json"
    workboard_path = base / "docs" / "product" / "workboard.md"
    backlog_path.write_text(json.dumps(backlog, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    workboard_path.write_text(generate_workboard(backlog), encoding="utf-8")


def write_story_files(
    base: Path, stories: list[StoryRow], apply_project_mapping: bool
) -> list[dict[str, Any]]:
    folder = base / "docs" / "product" / "stories"
    clear_markdown_files(folder)
    trace_links: list[dict[str, Any]] = []

    for story in stories:
        mapped_status = map_story_status(
            story.story_id, story.status, apply_project_mapping=apply_project_mapping
        )
        acceptance_percent = (
            story.completion_percent if story.completion_percent > 0 else status_to_percent(mapped_status)
        )
        persona, i_want, so_that = parse_user_story_sentence(story.description, story.title)
        impl_refs = IMPLEMENTATION_HINTS.get(story.story_id, [])
        routes = ROUTE_HINTS.get(story.story_id, [])

        criteria_lines = story.acceptance_criteria or [
            "Definir criterios de aceite com produto e cliente."
        ]
        criteria_md = [
            f"- [ ] AC-{idx:03d}: {line}" for idx, line in enumerate(criteria_lines, start=1)
        ]

        notes_lines = [
            f"Fonte original (xlsx): {story.description}",
            f"Sprint planejada: {story.sprint or '-'}",
            f"Observacoes da planilha: {story.notes or '-'}",
            f"Observacoes de desenvolvimento: {story.dev_notes or '-'}",
            f"Data ultimo feedback: {story.feedback_date or '-'}",
        ]
        if impl_refs:
            notes_lines.append(
                "Evidencia no projeto: provavelmente implementacao parcial nos arquivos mapeados."
            )
        else:
            notes_lines.append("Evidencia no projeto: sem arquivo de implementacao mapeado ate agora.")

        refs_lines = [f"- {ref}" for ref in impl_refs]
        content = [
            "---",
            f"story_id: {story.story_id}",
            f"initiative_id: {story.initiative_id}",
            f"epic_id: {story.epic_id}",
            f"title: {story.title}",
            f"priority: {normalize_priority(story.priority)}",
            f"story_points: {story.story_points}",
            f"status: {mapped_status}",
            f"acceptance_percent: {acceptance_percent}",
            f"last_client_score: {story.client_score}",
            f"last_decision: {story.decision_client}",
            "last_feedback:",
            f"next_action: {story.next_action}",
            "---",
            "",
            "## User Story",
            "",
            f"Persona: {persona}",
            f"I want: {i_want}",
            f"So that: {so_that}",
            "",
            "## Acceptance Criteria",
            "",
            *criteria_md,
            "",
            "## Notes",
            "",
            *notes_lines,
            "",
            "## Implementation Refs",
            "",
            *(refs_lines or ["-"]),
            "",
        ]
        (folder / f"{story.story_id}.md").write_text(
            "\n".join(content), encoding="utf-8"
        )

        if impl_refs:
            trace_links.append(
                {
                    "story_id": story.story_id,
                    "initiative_id": story.initiative_id,
                    "epic_id": story.epic_id,
                    "screen_id": f"SCR-{story.story_id}",
                    "screen_name": story.title,
                    "components": [],
                    "routes": routes,
                    "files": impl_refs,
                    "mocks": [ref for ref in impl_refs if "/store/" in ref.replace("\\", "/")],
                    "status": mapped_status,
                    "notes": "Generated from xlsx + current project mapping",
                }
            )

    return trace_links


def write_traceability(base: Path, links: list[dict[str, Any]]) -> None:
    trace_path = base / "docs" / "product" / "traceability.json"
    trace_path.write_text(
        json.dumps({"updated_at": date.today().isoformat(), "links": links}, indent=2, ensure_ascii=True)
        + "\n",
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Import Product Backlog xlsx into project backlog artifacts")
    parser.add_argument("--xlsx", default="docs/product backlog.xlsx")
    parser.add_argument("--project-root", default=".")
    parser.add_argument(
        "--skip-markdown",
        action="store_true",
        help="Do not generate initiative/epic/story markdown files",
    )
    parser.add_argument(
        "--apply-project-mapping",
        action="store_true",
        help="Apply hardcoded status mapping inferred from current codebase",
    )
    args = parser.parse_args()

    root = Path(args.project_root).resolve()
    xlsx_path = root / args.xlsx
    initiatives, epics, stories = import_sheet(xlsx_path)
    backlog = build_backlog_json(
        initiatives=initiatives,
        epics=epics,
        stories=stories,
        apply_project_mapping=args.apply_project_mapping,
    )
    write_backlog_and_workboard(root, backlog)

    if not args.skip_markdown:
        write_initiative_files(root, initiatives, epics)
        write_epic_files(root, epics, stories)
        trace_links = write_story_files(
            root, stories, apply_project_mapping=args.apply_project_mapping
        )
    else:
        trace_links = []
        for story in stories:
            mapped_status = map_story_status(
                story.story_id, story.status, apply_project_mapping=args.apply_project_mapping
            )
            impl_refs = IMPLEMENTATION_HINTS.get(story.story_id, [])
            if impl_refs:
                trace_links.append(
                    {
                        "story_id": story.story_id,
                        "initiative_id": story.initiative_id,
                        "epic_id": story.epic_id,
                        "screen_id": f"SCR-{story.story_id}",
                        "screen_name": story.title,
                        "components": [],
                        "routes": ROUTE_HINTS.get(story.story_id, []),
                        "files": impl_refs,
                        "mocks": [
                            ref for ref in impl_refs if "/store/" in ref.replace("\\", "/")
                        ],
                        "status": mapped_status,
                        "notes": "Generated from xlsx + current project mapping",
                    }
                )

    write_traceability(root, trace_links)

    print(f"[ok] imported xlsx -> backlog (initiatives={len(initiatives)}, epics={len(epics)}, stories={len(stories)})")
    print(f"[ok] wrote docs/product/backlog.json and docs/product/workboard.md")
    if not args.skip_markdown:
        print("[ok] markdown files regenerated")
    print(f"[ok] updated traceability links={len(trace_links)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
