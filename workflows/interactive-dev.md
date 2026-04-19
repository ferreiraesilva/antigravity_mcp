---
description: Interactive Prototype Factory Orchestration
---

# Interactive Prototype Factory Workflow

Este workflow orienta a IA na condução do processo de desenvolvimento iterativo de forma guiada por papéis simulados, utilizando o script `interactive_orchestrator.py`. As execuções iterativas garantem logs transacionais e rastreabilidade total no arquivo Excel.

## Quando usar
Sempre que o usuário pedir para atuar colaborativamente (ou sozinho) no desenvolvimento de uma User Story no modelo fábrica de protótipos, ou caso o usuário ative este fluxo pedindo "iniciar desenvolvimento da historia X na fabrica multiagente".

## Regras
1. **Source of Truth**: Todo o log de progresso reflete imediatamente no Excel e JSON via orquestrador.
2. **Sessão Ativa**: Nenhuma US pode ser fechada sem concluir as 5 etapas mandatórias: `story_manager`, `ux_researcher`, `ui_prototyper`, `frontend_prototyper`, `qa_acceptance`.

## Passos (Executáveis via Terminal)

### 1. Criar novas User Stories no Backlog (Add-Item)
Caso o usuário sugira uma melhoria ou uma nova feature em linguagem natural, a IA pode propor a criação de histórias (ou épicos/iniciativas) e adicioná-las automaticamente:
```bash
# Para adicionar uma nova User Story
python .agent/scripts/interactive_orchestrator.py add-item \
  --type story \
  --title "Ajustar valores da proposta antes de envio" \
  --desc "Permitir que o corretor edite os valores totais da proposta no simulador antes de despachar." \
  --persona "Corretor" \
  --parent-id "EPC-003" \
  --criteria "1. Valores totais devem ser editáveis\n2. Sistema deve recalcular parcelas."
```
*Isso auto-gerará um novo ID (ex: US-020), salvará no final do Excel e sincronizará automaticamente o `.json` e o `traceability`.*

### 2. Iniciar a Sessão
```bash
python .agent/scripts/interactive_orchestrator.py start --story-id US-020
```
*Isto irá atualizar o status para "Em Desenvolvimento" e sincronizar o backlog.*

### 3. Simular Papéis do Step
Após cada fase do desenvolvimento de uma feature, execute os respectivos steps:
```bash
python .agent/scripts/interactive_orchestrator.py step --role story_manager
python .agent/scripts/interactive_orchestrator.py step --role ux_researcher
python .agent/scripts/interactive_orchestrator.py step --role ui_prototyper
python .agent/scripts/interactive_orchestrator.py step --role frontend_prototyper
python .agent/scripts/interactive_orchestrator.py step --role qa_acceptance
```
*Se você, atuando como único agente, já englobou todas as responsabilidades, pode registrar as etapas cronologicamente sem pausar. Se for pareado com o usuário, avance após sua aprovação.*

### 4. Loop Interativo & Feedback de Cliente
Quando pronto para apresentar ou se receber feedback do usuário via chat (simulando cliente):
```bash
python .agent/scripts/interactive_orchestrator.py checkpoint --decision revise --client-score 75 --feedback "Botão deve ser laranja e o texto com maior contraste"
```
*Isso fará o sync com o Excel e atualizará a pontuação geral da Story.*

### 5. Pausar e Retomar (se necessário)
Para parar o trabalho momentaneamente:
```bash
python .agent/scripts/interactive_orchestrator.py pause
```
Ao voltar ao contexto em outra janela/turno:
```bash
python .agent/scripts/interactive_orchestrator.py resume --story-id US-019
```

### 6. Finalizar (Close Gate)
Uma vez que todos os papéis deram seus passos e a "decision" foi "accept" nos checkpoints:
```bash
python .agent/scripts/interactive_orchestrator.py close --story-id US-019
```
*Atenção: Irá falhar se pular etapas do step!*
