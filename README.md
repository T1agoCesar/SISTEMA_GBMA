# SISTEMA GBMA

Aplicativo de computador (Windows) da GBMA Seguros para receber, conferir e
organizar os documentos de uma empresa e dos seus beneficiários (vidas).

## Como funciona

1. **Nova conferência**: arraste os documentos (PDF, foto ou uma pasta inteira)
   de **uma empresa por vez**.
2. O sistema lê cada arquivo (PDF digital, e por OCR as fotos e os PDFs
   escaneados), identifica o tipo do documento e separa empresa e pessoas.
3. **Conferência**: a tela mostra empresa, CNPJ, tipo (MEI/NORMAL), sindicato
   sugerido, data de entrada e vigência, quantidade de vidas e a prévia da
   pasta. O usuário corrige o que precisar: dados, papel de cada pessoa,
   titular de cada dependente, data de nascimento, tipo de cada arquivo.
4. **Confirmar e gerar pasta**: o sistema copia os arquivos (os originais não
   são alterados) e gera a pasta e um `.zip`:

```
<NOME DA EMPRESA> - <CNPJ>/
    EMPRESA/
        DADOS DA EMPRESA.docx   nome, CNPJ, vigência, vidas e sindicato
        CARTAO CNPJ, CCMEI ou CONTRATO SOCIAL, RG/CNH do proprietário,
        eSocial, FGTS
    BENEFICIARIOS/
        01 - NOME - TITULAR DONO/
        02 - NOME - DEPENDENTE CONJUGE/
        03 - NOME - DEPENDENTE FILHO/
        04 - NOME - TITULAR FUNCIONARIO/
    REVISAR/                    o que não foi identificado ou não se encaixa
```

O resultado é sempre uma sugestão automática para conferência humana. O
sistema não valida a autenticidade legal dos documentos.

## Regras

**Vigência:** se a empresa entrou no sistema até o dia 15, a vigência é no
mesmo mês; depois do dia 15, no mês seguinte (sempre no dia 01). A data de
entrada é o dia da conferência e pode ser alterada na tela.

**Tipo da empresa:** CCMEI = MEI; Contrato Social = NORMAL; os dois juntos =
conflito (revisão manual).

**Sindicato:** sugerido somente pelo CNAE principal do cartão CNPJ, comparado
com as listas em `config/cnaes`. CNAE em mais de uma lista, ou em nenhuma:
revisão manual.

**Vidas** = titulares + dependentes:

| Papel | Regra |
|---|---|
| Titular dono | O nome está no CCMEI ou no Contrato Social. Nunca pode ser dependente. |
| Titular funcionário | O nome não está no CCMEI/Contrato Social, mas está na carteira de trabalho **e** no FGTS. |
| Dependente filho | O RG, a CNH ou a certidão de nascimento dele contém o nome do titular, e ele tem no máximo 23 anos e 11 meses na data de entrada. |
| Dependente cônjuge | Uma certidão de casamento ou de união estável contém o nome dele **e** o do titular. Sem limite de idade. |
| A definir | Não se encaixa em nenhuma regra: vai para REVISAR com o motivo. |

**Documentos obrigatórios:** cartão CNPJ; CCMEI (MEI) ou Contrato Social
(NORMAL); RG ou CNH do proprietário; eSocial e FGTS somente quando houver
titular funcionário.

## Instalação no Windows

**Forma mais simples (sem instalar nada):** a cada atualização, o GitHub gera
o aplicativo pronto, já com o OCR em português. No GitHub, abra **Actions →
Aplicativo Windows**, clique na execução mais recente (com o ✔ verde) e baixe
**GBMA-Seguros-Windows** em *Artifacts*. Extraia o `.zip` e abra
`GBMA Seguros.exe`. Para usar em outros computadores, copie a pasta inteira.

**Gerando no próprio computador:**

1. Instale o Python 3.11 ou mais novo (python.org), marcando *Add Python to PATH*.
2. Instale o **Tesseract OCR** com o idioma **Portuguese** (instalador do
   UB Mannheim). Sem ele, fotos e PDFs escaneados são identificados só pelo
   nome do arquivo. Se instalado em outro local, informe o caminho do
   `tesseract.exe` em *Configurações*.
3. Dê dois cliques em `gerar_exe_windows.bat`. O aplicativo fica em
   `dist\GBMA Seguros\GBMA Seguros.exe`. Essa pasta pode ser copiada para os
   outros computadores (que também precisam do Tesseract para o OCR).

Para rodar sem gerar o `.exe`: `pip install -r requirements.txt` e
`python iniciar.py`.

Configurações e histórico ficam só no computador, em `%APPDATA%\GBMA Seguros`.

## Linha de comando (opcional)

`python src/main.py` lê cada subpasta de `entrada` como uma empresa e gera um
relatório em `relatorios/`. Não gera a pasta final.

## Testes

`python -m unittest discover -s tests` (usa apenas documentos fictícios).
