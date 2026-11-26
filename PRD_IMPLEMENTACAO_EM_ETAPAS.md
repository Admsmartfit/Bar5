# PRD COMPLETO DE IMPLEMENTAÇÃO EM ETAPAS — ECOSSISTEMA BAR5 (BOTECO RAIZ)
### Odoo 17/18 Community + OWL + PostgreSQL + ESC/POS + Central de Feature Flags

> **Referência Técnica:** Este documento consolida a arquitetura, modelos de dados, fórmulas matemáticas, governança de feature flags e o cronograma interativo em etapas para a evolução do `Bar5`.

---

## 1. Sumário Executivo & Diagnóstico Estrutural

O projeto **Bar5 (Boteco Raiz)** representa uma plataforma integrada de Food Service, Produção Industrial de Congelados e Gestão B2B, desenhada para operar com altíssima eficiência e custo marginal mínimo em hardware local (Mini PC Linux / Docker / Nginx) com tablets e smartphones na rede Wi-Fi local.

### 1.1. Diagnóstico do Documento Master Analisado
O arquivo `prd_master_completo_unificado_bar5_plano_antigravity.md` realiza a fusão de 5 vertentes:
1. **Base Operacional Existente (Etapas 0 a 10):** Infraestrutura, Cardápio, PDV, Autoatendimento, KDS, Estoque/CMV, Cozinha Central, B2B, DRE e Fiscal.
2. **Motor de Quarentena e Validação $N+X$:** Mecanismo contra fraudes, pedidos acidentais e anomalias de ticket.
3. **Semântica de Utensílios e Impressão Inteligente:** 1ª cerveja, taças de vinho, cross-sell de água mineral e hold/fire de sobremesas.
4. **Cozinha Central Industrial e Alocação Bar vs. B2B:** Capacidade finita diária, volumetria de freezers (-18°C), fatores de cocção/correção e salvaguarda do salão.
5. **Inteligência de Compras e Radar de Preços:** Leitor multimodal de orçamentos (PDF/Fotos), monitor de Instagram de atacadistas e cálculo de economia no lote de congelados.
6. **Módulos Avançados de Food Service:** Balança EAN-13, fichas de balcão, portaria, KDS pacing, WhatsApp bot, Pix dinâmico e rateio de gorjeta.

### 1.2. Decisões Arquiteturais Centrais
- **Zero Alteração no Core Odoo:** 100% das extensões são módulos desacoplados no diretório `addons/boteco_*`.
- **Governança via Feature Flags (`res.company`):** Nenhuma funcionalidade nova entra em produção sem uma chave booleana correspondente no formulário da empresa. Se uma regra falhar ou não for desejada, pode ser desligada com 1 clique sem deploy ou reinício do servidor.
- **Protocolo Interativo Human-in-the-Loop:** Cada etapa exige validação do usuário com três opções:
  1. *Implementar e ativar por padrão (`default=True`).*
  2. *Implementar mas manter desativado na tela de flags (`default=False`).*
  3. *Pular o recurso (sem modificação de código).*

---

## 2. Mapa Arquitetural do Ecossistema

```mermaid
flowchart TD
    subgraph FRONTEND ["Camada de Dispositivos (Navegadores & POS)"]
        CLI["Tablet do Cliente / QR Code<br/>(boteco_autoatendimento / OWL)"]
        GAR["Smartphone Garçom / Smart POS<br/>(boteco_pos / OWL)"]
        CAI["Terminal Caixa / Balcão<br/>(boteco_pos / OWL)"]
        KDS_SCR["Telas de Cozinha e Bar<br/>(boteco_kds / OWL)"]
        POR["Validador Portaria<br/>(/boteco/portaria)"]
    end

    subgraph ENGINE ["Núcleo de Regras de Negócio (Odoo Community)"]
        FLAGS["Central de Feature Flags<br/>(boteco_base / res.company)"]
        QUAR["Motor de Quarentena N+X & Z-Score<br/>(boteco_autoatendimento)"]
        ROUT["Motor de Utensílios & Hold/Fire<br/>(boteco_kds)"]
        IND["Planejador de Produção Industrial<br/>(boteco_cozinha_central)"]
        RADAR["Radar de Preços & Compras Multimodal<br/>(boteco_estoque / boteco_painel)"]
    end

    subgraph HARDWARE ["Periféricos & Integrações Físicas"]
        PRN_BAR["Impressora Térmica Bar (ESC/POS)"]
        PRN_COZ["Impressora Térmica Cozinha (ESC/POS)"]
        BAL["Balança Serial / EAN-13"]
        BUS["WebSocket / Event Bus (bus.bus)"]
    end

    CLI -->|Envio de Pedido| QUAR
    GAR -->|Lançamento / Resolução| QUAR
    QUAR -->|Verifica Flags| FLAGS
    QUAR -->|Se Aprovado| ROUT
    QUAR -.->|Se Bloqueado| BUS
    BUS -.->|Push Alerta Quarentena| GAR
    BUS -.->|Push Alerta Quarentena| CAI
    ROUT --> PRN_BAR
    ROUT --> PRN_COZ
    ROUT --> KDS_SCR
    IND -->|Reserva Salão vs B2B| FLAGS
    RADAR -->|Cotação & Insumos| IND
    CAI --> BAL
    CAI --> POR
```

---

## 3. Matriz de Feature Flags (`res.company`)

Todas as chaves booleanas são armazenadas na tabela `res_company`, permitindo parametrização independente por filial:

| Flag ID | Nome na Interface | Módulo | Default |
| :--- | :--- | :--- | :---: |
| `boteco_flag_ocupacao_padrao_mesa` | Sugerir capacidade padrão (`seats`) ao abrir mesa | `boteco_pos` | **True** |
| `boteco_flag_tablet_neutro_anti_burst` | Tablet neutro (sem seletor pessoas) + Trava anti-burst 350ms | `boteco_autoatendimento` | **True** |
| `boteco_flag_quarentena_pedidos_anomalos` | Motor $N+X$ de quarentena contra pedidos fora do padrão | `boteco_autoatendimento` | **True** |
| `boteco_flag_validacao_zscore_ticket` | Trava por anomalia de ticket ($3\times$ média ou Z-Score > 2.5) | `boteco_autoatendimento` | **True** |
| `boteco_flag_insumo_copos_primeira_cerveja` | Alerta de $N$ copos na 1ª cerveja e delta para novos clientes | `boteco_kds` | **True** |
| `boteco_flag_correlacao_vinho_agua` | Alerta de taças/balde de vinho e cross-sell de água ao garçom | `boteco_kds`, `boteco_pos` | **True** |
| `boteco_flag_insumo_pratos_compartilhados` | Utensílios de compartilhamento ($N$ pratos) e guardanapos | `boteco_kds` | **True** |
| `boteco_flag_hold_fire_sobremesa_2_tempo` | Retenção Hold & Fire de sobremesas para o 2º tempo | `boteco_kds` | **True** |
| `boteco_flag_capacidade_finita_congelados` | Nivelamento de produção pela capacidade diária máxima (kg) | `boteco_cozinha_central` | **True** |
| `boteco_flag_controle_volume_freezer` | Bloqueio de produção por capacidade volumétrica livre (L) | `boteco_cozinha_central` | **True** |
| `boteco_flag_reserva_estoque_bar_b2b` | Proteção da cota mínima de salão contra pedidos de revenda B2B | `boteco_b2b` | **True** |
| `boteco_flag_explosao_insumos_fator_coccao` | Fator de correção/cocção e verificação prévia de insumos | `boteco_cozinha_central` | **True** |
| `boteco_flag_leitor_orcamento_pdf_imagem` | Importador multimodal de orçamentos (PDF e Fotos via OCR/Vision) | `boteco_estoque` | **True** |
| `boteco_flag_monitor_instagram_fornecedores`| Crawler de posts de ofertas no Instagram de fornecedores | `boteco_estoque` | **True** |
| `boteco_flag_radar_precos_oportunidade` | Radar de preços ($\ge 10\%$ abaixo da média) e economia em BOM | `boteco_estoque`, `boteco_painel` | **True** |
| `boteco_flag_pdv_atalhos_f1_f12` | Atalhos F1 a F12 no caixa e reclassificação de pagamento pós-venda | `boteco_pos` | *False* |
| `boteco_flag_pdv_fichas_avulsas` | Emissão de fichas avulsas destacáveis com código de barras | `boteco_pos` | *False* |
| `boteco_flag_pdv_balanca_ean13` | Leitura de balança serial/etiquetas peso variável (prefixo 2) | `boteco_pos` | *False* |
| `boteco_flag_portaria_validador_saida` | Validador visual de saída na portaria (/boteco/portaria) | `boteco_pos` | *False* |
| `boteco_flag_kds_totalizador_pacing` | Painel de grelha lateral no KDS, pacing de praças e Bump Bar | `boteco_kds` | *False* |
| `boteco_flag_crm_whatsapp_ia` | Webhook de IA no WhatsApp e régua de clientes inativos | `boteco_cardapio`, `boteco_pos` | *False* |
| `boteco_flag_financeiro_pix_rateio` | Pix dinâmico via webhook e rateio configurável de taxa de serviço | `boteco_painel`, `boteco_pos` | *False* |

---

## 4. Modelos Matemáticos e Regras de Negócio Estritas

### 4.1. Validação Inteligente de Pedidos ($N+X$) e Quarentena
Seja $N$ o número de clientes confirmados na mesa ($N = \text{boteco\_clientes\_atuais} \ge 1$).

1. **Equivalência de Pratos da Rodada ($E_{\text{prato}}$):**
   $$E_{\text{prato}} = \sum (Q_{\text{individual}} \times 1) + \sum (Q_{\text{compartilhado}} \times R_{\text{rendimento}})$$
   - *Limite Máximo por Envio:*
     $$L_{\text{rodada}} = N + \max(1, \; \lfloor N \times 0.25 \rfloor)$$
   - *Condição de Bloqueio:* Se $E_{\text{prato}} > L_{\text{rodada}}$, retém em Quarentena.

2. **Saturação Temporal Cumulativa em Janela Deslizante de 45 Minutos:**
   - Seja $E_{45\text{min}}$ a soma de equivalentes de pratos enviados e confirmados nos últimos 45 minutos.
   - *Condição de Bloqueio:* Se $E_{45\text{min}} + E_{\text{atual}} > \lceil N \times 1.5 \rceil + 1$, retém em Quarentena.

3. **Repetição Acidental de SKU Idêntico:**
   - Para pratos principais e sobremesas: se $Q_{\text{sku}} \ge 4$ para mesas com $N \le 3$, ou se $Q_{\text{sku}} > \min(N + 1, \; \text{maxPorRodadaSKU})$, retém em Quarentena.

4. **Bebidas de Giro vs. Garrafas Fechadas:**
   - *Chopes/Latas/Doses:* Limite $L_{\text{beb}} = \max(4, \; N \times 2 + 2)$.
   - *Garrafas de Vinho/Destilado:* Limite $L_{\text{garrafa}} = \lceil N / 2 \rceil$.

5. **Anomalia Financeira e Z-Score:**
   - Seja $\mu_{\text{ticket}}$ a média histórica do ticket por pessoa e $\sigma_{\text{ticket}}$ o desvio padrão (últimos 90 dias).
   - *Limite por Z-Score:* $V_{\text{max}} = N \times (\mu_{\text{ticket}} + 2.5 \times \sigma_{\text{ticket}})$.
   - *Trava Rápida de Segurança:* $V_{\text{max\_rapido}} = 3 \times N \times \mu_{\text{ticket}}$.
   - *Condição de Bloqueio:* Se Valor do Envio $> \min(V_{\text{max}}, V_{\text{max\_rapido}})$, retém em Quarentena.

### 4.2. Algoritmo de Impressão de Copos e Delta de Clientes
```text
Ao enviar cerveja (garrafa/balde):
SE comanda.copos_enviados == 0:
    imprimir_bloco_destaque(">>> 1º PEDIDO DE CERVEJA — LEVAR " + N + " COPOS <<<")
    comanda.copos_enviados = N
SENÃO SE N > comanda.copos_enviados:
    delta = N - comanda.copos_enviados
    imprimir_bloco_destaque(">>> CHEGARAM +" + delta + " CLIENTES — LEVAR +" + delta + " COPOS EXTRAS <<<")
    comanda.copos_enviados = N
SENÃO:
    não imprime bloco de copos
```

### 4.3. Restrições da Produção de Congelados
1. **Capacidade Diária Máxima do Armazém:**
   $$\sum_{i} (\text{Qtd\_Ordens\_Producao}_{i} \times \text{PesoUnitario}_{i}) \le \text{CapacidadeDiariaKg}$$
2. **Cubagem Volumétrica dos Freezers (-18°C):**
   $$\text{VolumeOcupado} = \sum_{p} (\text{EstoqueDisponivel}_{p} \times \text{VolumeLitros}_{p})$$
   $$\text{VolumeOcupado} + (\text{QtdNovasOrdens} \times \text{VolumeLitros}) \le \text{CapacidadeTotalFreezerLitros}$$
3. **Reserva do Salão vs. B2B:**
   $$\text{SaldoVendaB2B} = \text{QtdDisponivelTotal} - \text{EstoqueMinimoBar}$$
   - Se Pedido B2B solicitar quantidade maior que $\text{SaldoVendaB2B}$, bloqueia ou limita a linha da cotação.

---

## 5. Roteiro de Implementação em 7 Fases e 25 Etapas

### FASE 0: Auditoria & Verificação do Código Base
- **Etapas 0 a 10 (Verificação):** Checagem de contêineres Docker, manifests dos módulos `boteco_*` e execução inicial de `./scripts/testar.sh`.

### FASE 1: Central de Feature Flags e Taxonomia Semântica
- **ETAPA 11:** Criação da Central de Feature Flags em `boteco_base` (`res.company`, `res.config.settings` e menu de administração).
- **ETAPA 12:** Taxonomia de Consumo e Utensílios no Cardápio em `boteco_cardapio` (`boteco_tipo_consumo`, `boteco_serve_pessoas`, `boteco_regra_utensilio`).

### FASE 2: Inteligência de Salão, Quarentena e UX Anti-Erro
- **ETAPA 13:** Ocupação Padrão ($N$) e Junção Consolidada de Mesas em `boteco_pos`.
- **ETAPA 14:** Motor de Validação $N+X$, Quarentena Estrita e Z-Score em `boteco_autoatendimento`.
- **ETAPA 16:** Modal de Quarentena com Lock Concorrente (`aprovacoes.js`) e Tablet Neutro Anti-Burst (`boteco_mesa.js`).

### FASE 3: Impressão Inteligente, Utensílios e KDS
- **ETAPA 15:** Máquina de Utensílios na Impressão ESC/POS (1ª cerveja, taças/balde de vinho, pratos rasos) e Hold & Fire de sobremesa em `boteco_kds`.

### FASE 4: Cozinha Central Industrial, Freezers e Proteção Bar vs. B2B
- **ETAPA 17:** Nivelamento de capacidade diária, cubagem de freezer (-18°C), fatores de correção/cocção e reserva de salão vs. B2B (`boteco_cozinha_central` + `boteco_b2b`).

### FASE 5: Compras Multimodais e Radar de Preços
- **ETAPA 18:** Importador de orçamento PDF/Imagem (OCR/Vision), monitor de Instagram de fornecedores e radar de preços com economia em BOM (`boteco_estoque` + `boteco_painel`).

### FASE 6: Recursos Avançados Modulares do Food Service (Opcionais)
- **ETAPA 19:** PDV Avançado: Fichas com código de barras, balança EAN-13, itens meio a meio e atalhos F1-F12 (`boteco_pos`).
- **ETAPA 20:** Portaria `/boteco/portaria` (Verde/Vermelha) e Smart POS com tags rápidas (`boteco_pos`).
- **ETAPA 21:** KDS Avançado: Totalizador de grelha, pacing de praças e Bump Bar (`boteco_kds`).
- **ETAPA 22:** WhatsApp IA, CRM de clientes sumidos (21d) e roteirização/motoboys (`boteco_cardapio` + `boteco_pos`).
- **ETAPA 23:** Pix dinâmico automático por webhook, rateio de gorjeta 10% e exportação fiscal contingente (`boteco_painel` + `boteco_fiscal_export`).

### FASE 7: Validação, Carga de Dados e Testes E2E
- **ETAPA 24:** População de dados de exemplo em `scripts/dados_exemplo.py`.
- **ETAPA 25:** Suíte completa de testes de regressão e ponta-a-ponta em `./scripts/testar.sh`.

---

## 6. Protocolo de Governança e Execução Interativa (Human-in-the-Loop)

A cada etapa, o agente Antigravity apresentará o resumo das flags e solicitará a escolha:
1. **Implementar e Ativar por Padrão (`default=True`).**
2. **Implementar Desativado na Tela de Flags (`default=False`).**
3. **Pular Recurso.**

Somente após a confirmação e aprovação nos testes a próxima etapa é iniciada.
