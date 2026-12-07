# SISTEMA_GBMA

Sistema para automatizar o recebimento e a conferência de documentos da GBMA
Seguros.

## Classificação e conferência

Execute `python src/main.py` para classificar os arquivos da pasta `entrada`.
O sistema tenta reconhecer documentos primeiro pelo nome e também pelo
conteúdo de arquivos TXT e PDFs. Imagens PNG e JPG/JPEG podem ser lidas por
OCR quando `pytesseract`, Pillow e o mecanismo Tesseract com o idioma português
estiverem configurados.

O tipo da empresa é identificado pelas categorias reconhecidas:

- CCMEI: MEI.
- Contrato Social: NORMAL.
- Ambos: conflito, com revisão manual necessária.
- Nenhum: tipo não identificado; a ausência de documentos não determina o tipo.

Todas as empresas precisam de CNPJ, identificação do titular/sócio, eSocial e
FGTS. Empresas MEI também precisam de CCMEI; empresas NORMAL também precisam
de Contrato Social. Arquivos não classificados são listados para revisão e
mantêm a documentação pendente.

A classificação identifica categorias pelos nomes e pelo texto extraído. Ela
não valida a autenticidade legal dos documentos.

## Testes

Execute `python -m unittest discover -s tests` para rodar os testes.
