# 🏥 Sistema de Gerenciamento de Pacientes e Consultas

Bem-vindo ao Sistema de Gerenciamento de Pacientes! Esta é uma aplicação de desktop desenvolvida em Python com Tkinter, projetada para auxiliar na administração de cadastros de pacientes, agendamento e histórico de consultas em um ambiente clínico ou de advocacia. O sistema conta com uma interface gráfica intuitiva, diferentes níveis de acesso de usuário e funcionalidades robustas para exportação de dados e backup do banco de dados.

*(Sugestão: Substitua esta linha por um screenshot real da sua aplicação em funcionamento. Você pode fazer isso diretamente no GitHub depois de salvar o arquivo.)*

---

## ✨ Funcionalidades Principais

O sistema oferece um conjunto completo de ferramentas para o gerenciamento de dados, com funcionalidades que variam de acordo com o nível de permissão do usuário.

### 👤 Para Todos os Usuários
- **Login Seguro**: Acesso ao sistema através de autenticação de usuário e senha.
- **Lembrete de Aniversariantes**: Exibe uma lista dos pacientes que fazem aniversário no dia, facilitando o contato.
- **Cadastro Completo de Pacientes**: Formulário detalhado para registrar informações dos pacientes, incluindo dados pessoais, endereço e especialidade.
- **Pesquisa Avançada**: Busque pacientes por Nome, CPF, Bairro ou por um período de data de cadastro, com filtros adicionais.
- **Agendamento de Consultas**: Crie novas consultas vinculadas a um paciente, com data, hora e descrição detalhada.
- **Histórico de Consultas**: Visualize, delete ou salve em PDF todas as consultas de um paciente específico.
- **Geração de PDF**:
    - **Ficha do Paciente**: Exporte os dados cadastrais completos de um paciente para um arquivo PDF.
    - **Lista de Pacientes**: Exporte os resultados de uma pesquisa para um relatório em PDF.
    - **Relatório de Consulta**: Salve uma consulta individual ou o histórico completo de um paciente em PDF.

### 👑 Para Usuários Admin
- **Todas as funcionalidades de `user`**.
- **Gerenciamento de Usuários**: Adicione, edite ou remova usuários do tipo `user` e `admin`.

### 🚀 Para Usuários Super Admin
- **Todas as funcionalidades de `admin`**.
- **Menu do Programador**:
    - **Backup e Restauração**: Crie backups manuais (`.sql`) de todo o banco de dados e restaure a partir de um arquivo.
    - **Backup Automático**: Configure o sistema para criar um backup automático ao ser fechado.
    - **Gerenciamento do Sistema**: Adicione ou remova "Especialidades" e "Bairros" das tabelas de suporte do sistema.

---

## 🛠️ Tecnologias Utilizadas

Este projeto foi construído utilizando as seguintes tecnologias e bibliotecas:

- **Linguagem**: `Python 3`
- **Interface Gráfica (GUI)**: `Tkinter` (biblioteca padrão do Python)
- **Banco de Dados**: `MySQL`
- **Conector do Banco de Dados**: `mysql-connector-python`
- **Geração de PDF**: `ReportLab`
- **Componentes de UI Adicionais**:
    - `Pillow (PIL)`: Para manipulação de imagens (logo).
    - `tkcalendar`: Para um widget de seleção de data amigável.

---

## ⚙️ Instalação e Configuração

Para executar este projeto em sua máquina local, siga os passos abaixo.

### Pré-requisitos
- **Python 3.8** ou superior.
- **Servidor MySQL** instalado e em execução.
- **Ferramentas de linha de comando do MySQL** (`mysqldump` e `mysql`) devem estar adicionadas ao PATH do seu sistema. Isso é essencial para a funcionalidade de backup e restauração.

### Passos

1.  **Clone o repositório:**
    ```bash
    git clone [https://github.com/seu-usuario/seu-reposititorio.git](https://github.com/seu-usuario/seu-reposititorio.git)
    cd seu-repositorio
    ```

2.  **Crie um ambiente virtual (recomendado):**
    ```bash
    python -m venv venv
    source venv/bin/activate  # No Windows: venv\Scripts\activate
    ```

3.  **Instale as dependências:**
    Crie um arquivo `requirements.txt` com o conteúdo abaixo e execute o comando `pip`.
    ```txt
    # requirements.txt
    mysql-connector-python
    Pillow
    tkcalendar
    reportlab
    ```
    ```bash
    pip install -r requirements.txt
    ```

4.  **Configure a conexão com o Banco de Dados:**
    - Abra o arquivo `db_manager.py`.
    - Edite o dicionário `DB_CONFIG` com as suas credenciais do MySQL (usuário, senha, host). O nome do banco de dados (`sistema_advocacia`) será criado automaticamente.
    ```python
    # db_manager.py
    DB_CONFIG = {
        'user': 'SEU_USUARIO_MYSQL',
        'password': 'SUA_SENHA_MYSQL',
        'host': '127.0.0.1', # ou o host do seu servidor
        'database': 'sistema_advocacia'
    }
    ```

5.  **Execute a aplicação:**
    O banco de dados e as tabelas serão criados automaticamente na primeira execução.
    ```bash
    python main.py
    ```

### 🔑 Acesso Padrão
Ao executar o sistema pela primeira vez, um usuário padrão será criado:
- **Usuário**: `admin`
- **Senha**: `admin`

---

## 🗄️ Estrutura do Banco de Dados

O sistema opera sobre um banco de dados MySQL com a seguinte estrutura de tabelas:

- `usuarios`: Armazena as credenciais de login e o nível de permissão (`user`, `admin`, `super_admin`).
- `pacientes`: Tabela principal com todos os dados cadastrais dos pacientes.
- `consultas`: Armazena o histórico de consultas, com data, hora, descrição e o ID do paciente associado.
- `especialidades`: Tabela de suporte para armazenar as diferentes especialidades médicas/jurídicas.
- `bairros`: Tabela de suporte para armazenar a lista de bairros.

As tabelas `pacientes` e `consultas` são relacionadas, e a exclusão de um paciente resulta na exclusão de todas as suas consultas associadas (ON DELETE CASCADE).

---
*Este README foi gerado para auxiliar na documentação e compreensão do projeto. Sinta-se à vontade para adaptá-lo conforme necessário.*
