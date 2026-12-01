# SGEPI WEB — Sistema de Gestão e Rastreabilidade de EPIs

Aplicação acadêmica demonstrativa desenvolvida com Python/Flask, SQLite, HTML, CSS e JavaScript.

## Funcionalidades
- Login de acesso.
- Painel com indicadores.
- Cadastro e inativação de funcionários.
- Cadastro e inativação de EPIs.
- Registro de entrega com validação obrigatória da validade do CA.
- Bloqueio de entrega com CA vencido ou inválido.
- Controle demonstrativo de quantidade em estoque.
- Registro de devolução e atualização do estoque.
- Histórico pesquisável de movimentações.

## Requisitos
- Python 3.10 ou superior.

## Instalação
1. Extraia o projeto.
2. Abra o terminal na pasta `SGEPI_WEB`.
3. (Opcional, recomendado) crie um ambiente virtual:
   - Windows: `py -m venv .venv` e `.venv\\Scripts\\activate`
   - Linux/macOS: `python3 -m venv .venv` e `source .venv/bin/activate`
4. Instale as dependências: `pip install -r requirements.txt`
5. Inicie: `python app.py`
6. Acesse `http://127.0.0.1:5000`.

## Acesso inicial demonstrativo
- Usuário: `admin`
- Senha: `admin123`

Altere a senha e a chave secreta antes de qualquer uso real. O acesso inicial serve apenas para demonstração acadêmica.

## Observações importantes
- O banco `sgepi.db` é criado automaticamente na primeira execução.
- A aplicação é um protótipo acadêmico, não um sistema homologado para uso operacional.
- A validação de CA compara a data cadastrada com a data atual do servidor. Ela não consulta automaticamente a base oficial do Ministério do Trabalho; o cadastro e a conferência do número/validade continuam dependendo do responsável.
- Para produção, implementar proteção CSRF, política robusta de senhas, perfis/permissões, trilha de auditoria imutável, backups, HTTPS, testes automatizados e revisão de segurança.
- A movimentação de estoque foi incluída como apoio demonstrativo e não substitui um módulo completo de almoxarifado.
