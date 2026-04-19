---
description: Fluxo padrão de desenvolvimento do VendaCity
---

// turbo-all

## Comandos de Desenvolvimento

1. Instalar dependências:
```bash
npm install
```

2. Iniciar o servidor de desenvolvimento:
```bash
Get-Process -Name node -ErrorAction SilentlyContinue | Stop-Process -Force; npm run dev
```

3. Rodar o build de produção:
```bash
npm run build
```

4. Verificar erros de TypeScript:
```bash
npx tsc --noEmit
```
