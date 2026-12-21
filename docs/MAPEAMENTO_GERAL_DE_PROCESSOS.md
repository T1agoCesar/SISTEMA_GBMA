# MAPEAMENTO GERAL DE PROCESSOS — GBMA SEGUROS

Documento central do projeto. Deve ser atualizado a cada nova etapa.
Última atualização: 21/12/2026.

## 01. Empresa

GBMA Seguros: corretora que recebe documentos de empresas clientes e de seus
beneficiários para implantação de planos. Estrutura, porte e objetivos
estratégicos: **a levantar**.

## 02. Departamentos

Ordem de mapeamento combinada: Comercial → Implantação/Movimentação →
Cobrança e Financeiro → Marketing → Diretoria → integração entre setores.

| Departamento | Responsabilidades conhecidas | Situação |
|---|---|---|
| Comercial | Recebe a oportunidade e encaminha para o próximo setor | A mapear |
| Implantação / Movimentação | Confere documentos da empresa e das vidas | Em mapeamento (ver 03) |
| Cobrança e Financeiro | — | A mapear |
| Marketing | — | A mapear |
| Diretoria | — | A mapear |

## 03. Processos mapeados

### 3.1 Conferência de documentos para implantação (Implantação)

**Entrada:** documentos de uma empresa e dos beneficiários (PDF, fotos).

**Fluxo AS-IS apoiado pelo sistema:**
1. Usuário recebe os documentos e os coloca no aplicativo.
2. Identificação dos documentos da empresa: cartão CNPJ, CCMEI ou Contrato
   Social, RG/CNH do proprietário, eSocial e FGTS.
3. Identificação das vidas pelas regras de titular e dependente (tabela abaixo).
4. Sugestão do sindicato pelo CNAE principal do cartão CNPJ.
5. Cálculo da vigência pela data de entrada.
6. Conferência e correção humana.
7. Geração da pasta da empresa (EMPRESA, BENEFICIARIOS, REVISAR) com o Word
   "DADOS DA EMPRESA" (nome, CNPJ, vigência, vidas, sindicato).

**Regras validadas pelo usuário (21/12/2026):**

| Item | Regra |
|---|---|
| Vigência | Entrada até o dia 15: mesmo mês. Após o dia 15: mês seguinte. |
| Titular dono | Nome no CCMEI ou Contrato Social. Não pode ser dependente. |
| Titular funcionário | Nome na carteira de trabalho e no FGTS (e não no CCMEI/Contrato). |
| Dependente filho | RG, CNH ou certidão de nascimento com o nome do titular; até 23 anos e 11 meses na data de entrada. |
| Dependente cônjuge | Certidão de casamento ou de união estável com os nomes dos dois. |
| eSocial e FGTS | Exigidos somente quando há titular funcionário. |

**Saída:** pasta organizada + .zip para o próximo passo (destino a levantar).

## 04. Processos pendentes

- Comercial: da chegada da oportunidade ao encaminhamento.
- Implantação: o que acontece depois que a pasta é gerada (envio à operadora?
  prazos? responsáveis?).
- Movimentação (inclusão/exclusão de vidas após a implantação).
- Cobrança e Financeiro, Marketing, Diretoria.

## 05. Sistemas

| Sistema | Uso |
|---|---|
| Aplicativo GBMA Seguros (este repositório) | Conferência e organização dos documentos de implantação |
| Listas de CNAE por sindicato (`config/cnaes`) | SENALBA-PE, SETCEPE-PE, SINTRAH-PE, SINTTEL-PE |
| Tesseract OCR | Leitura de fotos e PDFs escaneados |
| Outros sistemas, planilhas e portais das operadoras | A levantar |

## 06. Problemas

- Documentos chegam em formatos variados (fotos, PDFs escaneados, nomes de
  arquivo sem padrão), o que exige conferência manual.
- Lista oficial de documentos obrigatórios ainda não confirmada formalmente
  com a equipe de Implantação.

## 07. Melhorias

| Melhoria | Situação |
|---|---|
| Aplicativo de conferência com pasta padronizada e Word de dados da empresa | Implementado (v2.0), em validação |

## 08. Automações

| Automação | Requisitos | Testes | Situação |
|---|---|---|---|
| Leitura e classificação de documentos | PDF digital, OCR em português | 25 testes automáticos com dados fictícios | Implementada |
| Regras de titular/dependente e vigência | Seção 3.1 | Cobertas nos testes | Implementada |
| Sugestão de sindicato pelo CNAE principal | Listas em `config/cnaes` | Coberta nos testes | Implementada |
| Teste com documentos reais da GBMA | — | — | **Pendente** |

## 09. Indicadores

A definir. Sugestões para validar: tempo de conferência por empresa,
percentual de documentos identificados automaticamente, quantidade de itens
enviados para REVISAR.

## 10. Histórico de decisões

| Data | Decisão | Justificativa |
|---|---|---|
| — | Sindicato sugerido só pelo CNAE principal; sempre sugestão | Evitar enquadramento errado; CNAEs secundários não definem o sindicato |
| 21/12/2026 | Sistema será aplicativo de computador, não site | Uso interno da empresa, documentos ficam na máquina |
| 21/12/2026 | Interface azul e preta com tela de conferência antes de gerar | Aprovado pelo usuário no esboço |
| 21/12/2026 | Pasta final: EMPRESA (com Word de dados) e BENEFICIARIOS | Definido pelo usuário |
| 21/12/2026 | Papéis definidos automaticamente e corrigidos na tela, sem planilha | Menos digitação e menos erro |
| 21/12/2026 | Regras de vigência, titular e dependente (seção 3.1) | Definidas pelo usuário |
| 21/12/2026 | Casos não enquadrados vão para REVISAR, nunca são decididos sozinhos | Segurança da conferência |
