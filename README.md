# Gerador de Controle DOCX

Este programa recebe uma planilha `.xlsx` no mesmo formato da planilha de controle e gera um `.docx` preenchido automaticamente.

## Como usar com janela

1. Abra `gerar_controle.bat`.
2. Escolha a planilha `.xlsx`.
3. Escolha onde salvar o arquivo `.docx`.

## Como usar pelo navegador

1. Abra `abrir_web.bat`.
2. No navegador, selecione a planilha `.xlsx`.
3. Clique em `Gerar DOCX`.
4. O arquivo Word preenchido sera baixado automaticamente.

Endereco local: `http://127.0.0.1:8080`

## Como hospedar gratuitamente no Render

1. Crie uma conta em `https://render.com`.
2. Crie um repositorio no GitHub e envie estes arquivos.
3. No Render, clique em `New` > `Blueprint`.
4. Selecione o repositorio do GitHub.
5. Confirme o plano gratuito.
6. Aguarde o deploy finalizar.

O Render vai usar o arquivo `render.yaml` para instalar as dependencias e iniciar o app.
No final, ele mostrara um link publico parecido com `https://gerador-controle.onrender.com`.

## Como usar por comando

```powershell
python gerar_controle.py "C:\caminho\planilha.xlsx" -o "C:\caminho\controle_preenchido.docx"
```

Se `-o` não for informado, o programa cria `controle_preenchido.docx` na mesma pasta da planilha.

## Instalação de dependências

Se o Python reclamar que falta `openpyxl` ou `docx`, rode:

```powershell
pip install -r requirements.txt
```

## Arquivos importantes

- `gerar_controle.py`: programa principal.
- `modelo_controle.docx`: modelo Word usado para gerar o arquivo final.
- `requirements.txt`: bibliotecas necessárias.
