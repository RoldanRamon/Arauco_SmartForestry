# 🌲 Arauco SmartForestry — Project Roadmap & Board Planning

Este documento consolida o planejamento de projetos, milestones, backlog estruturado e arquitetura operacional para o ecossistema **SmartForestry (Arauco & Komatsu Forest)**.

---

## 🎯 Visão Geral do Projeto

Plataforma unificada para ingestão, decodificação e análise de telemetria florestal padrão **StanForD 2010** via **Komatsu MaxiFleet REST API**, provendo dashboards operacionais em Streamlit e exportações analíticas.

```
MaxiFleet Cloud (REST API v1.0)
       │
       ▼ (X-Api-Key)
SmartForestry Connector (Functions.py)
       │
       ├── XML Parser (MOM, FPR, HPR, PIN)
       │
       ├── Streamlit Operations Hub (app.py)
       │
       └── Power BI / Data Analytics Integration
```

---

## 🗺️ Milestones & Roadmap

### 🏁 [Milestone 1: v1.0.0 — Fundação & Ingestão Core](https://github.com/RoldanRamon/Arauco_SmartForestry/releases/tag/v1.0.0) *(Concluído)*
- [x] Conexão com endpoints MaxiFleet (`/MOM`, `/FPR`, `/HPR`, `/PIN`).
- [x] Parser StanForD 2010 robusto para `.mom`, `.fpr`, `.hpr`.
- [x] Dashboard Streamlit com cartões de métricas, gráficos Plotly e inspeção de XML bruto.
- [x] Layout corporativo Arauco & Komatsu Forest.

---

### 🚀 [Milestone 2: v1.1.0 — MaxiFleet Real-Time Sync & Automação](https://github.com/RoldanRamon/Arauco_SmartForestry/milestone/1)
- [ ] **Sync Daemon / Background Polling**: Serviço de sincronização contínua para download automático de novos arquivos sem necessidade de requisição manual.
- [ ] **Cache Inteligente**: Armazenamento local indexado em SQLite ou DuckDB para evitar reprocessamento de XMLs já parseados.
- [ ] **PIN Dispatch Automático**: Interface de envio em lote de arquivos de prescrição/traçamento (`.pin`) para múltiplas máquinas online simultaneamente.
- [ ] **Alertas de Parada de Máquina**: Destaque automático de paradas críticas superiores a $N$ minutos diretamente no dashboard.

---

### 📊 [Milestone 3: v1.2.0 — Analytics Avançado & Integração Power BI](https://github.com/RoldanRamon/Arauco_SmartForestry/milestone/2)
- [ ] **Exportação Semântica Power BI**: Geração direta de datasets relacionais e modelos Tabular/PBIR.
- [ ] **Mapeamento Geoespacial**: Visualização de trilhas de colheita e baldeio com base em coordenadas GPS dos stems e partial loads.
- [ ] **Análise Preditiva de Manutenção**: Identificação de padrões de códigos de falha e desgaste de componentes (sabres, correntes, bombas).
- [ ] **Relatórios PDF/Excel Automatizados**: Geração de relatórios de turno formatados para líderes de frente florestal.

---

## 📋 Backlog & Labels de Classificação

| Label | Descrição |
| :--- | :--- |
| `api:maxifleet` | Integração, endpoints e autenticação com a API MaxiFleet REST |
| `parser:mom` | Lógica de parsing de Monitoramento Operacional (tempos, paradas, horímetro) |
| `parser:fpr` | Lógica de parsing de Produção de Forwarder (cargas, viagens, peso verde, $m^3$) |
| `parser:hpr` | Lógica de parsing de Produção de Harvester (árvores, diâmetro DAP, sortimentos) |
| `parser:pin` | Geração, validação e envio de instruções de produto (.pin) |
| `ui:streamlit` | Componentes de interface visual, métricas, temas e gráficos |
| `bi:powerbi` | Integração de dados, exportação analítica e modelos Power BI |
