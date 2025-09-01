import mysql.connector
import os
from datetime import datetime, timedelta
import subprocess
import shlex
import threading

# Configurações do banco de dados (ajuste conforme necessário)
DB_CONFIG = {
    'user': 'root',
    'password': '12345',
    'host': '127.0.0.1',
    'database': 'sistema_advocacia'
}


def get_db_connection():
    """Tenta estabelecer uma conexão com o banco de dados."""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except mysql.connector.Error as err:
        print(f"Erro ao conectar ao banco de dados: {err}")
        return None


def close_db_connection(conn):
    """Fecha a conexão com o banco de dados se ela estiver aberta."""
    if conn and conn.is_connected():
        conn.close()


def initialize_database():
    """Cria o banco de dados e as tabelas se não existirem."""
    conn = None
    try:
        # Tenta conectar sem especificar um banco de dados
        conn = mysql.connector.connect(
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            host=DB_CONFIG['host']
        )
        cursor = conn.cursor()

        # Cria o banco de dados se não existir
        db_name = DB_CONFIG['database']
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_name}")
        cursor.execute(f"USE {db_name}")

        # Cria a tabela de usuários
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(255) NOT NULL UNIQUE,
                password VARCHAR(255) NOT NULL,
                role ENUM('user', 'admin', 'super_admin') NOT NULL
            )
        """)

        # Tabela de especialidades médicas
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS especialidades (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nome_especialidade VARCHAR(255) NOT NULL UNIQUE
            )
        """)

        # Tabela de bairros
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bairros (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nome_bairro VARCHAR(255) NOT NULL UNIQUE
            )
        """)

        # Tabela de pacientes
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pacientes (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nome_completo VARCHAR(255) NOT NULL,
                data_nascimento DATE,
                data_cadastro DATE,
                cpf VARCHAR(14) UNIQUE,
                nome_mae VARCHAR(255),
                telefone VARCHAR(20),
                rua VARCHAR(255),
                numero VARCHAR(10),
                bairro VARCHAR(255),
                cartao_sus VARCHAR(20),
                titulo_eleitor VARCHAR(20),
                zona VARCHAR(10),
                secao VARCHAR(10),
                especialidade VARCHAR(255),
                FOREIGN KEY (especialidade) REFERENCES especialidades(nome_especialidade),
                FOREIGN KEY (bairro) REFERENCES bairros(nome_bairro)
            )
        """)

        # Tabela de consultas
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS consultas (
                id INT AUTO_INCREMENT PRIMARY KEY,
                id_paciente INT NOT NULL,
                data_hora DATETIME NOT NULL,
                descricao TEXT,
                FOREIGN KEY (id_paciente) REFERENCES pacientes(id) ON DELETE CASCADE
            )
        """)

        # Insere um usuário super_admin padrão se a tabela estiver vazia
        cursor.execute("SELECT COUNT(*) FROM usuarios")
        if cursor.fetchone()[0] == 0:
            cursor.execute("INSERT INTO usuarios (username, password, role) VALUES ('admin', 'admin', 'super_admin')")
            conn.commit()
            print("Usuário padrão 'admin' criado com sucesso.")

        print("Banco de dados e tabelas verificados/criados com sucesso.")

    except mysql.connector.Error as err:
        print(f"Erro ao inicializar o banco de dados: {err}")
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()


def create_backup_interactive(backup_path, log_queue):
    """
    Gera um arquivo de backup do banco de dados e envia logs em tempo real
    para uma fila (queue) para serem exibidos na interface.
    """
    try:
        log_queue.put(("info", f"Iniciando backup para: {backup_path}"))

        command = (
            f"mysqldump --user={DB_CONFIG['user']} "
            f"--host={DB_CONFIG['host']} "
            f"--protocol=tcp "
            f"--single-transaction "
            f"{DB_CONFIG['database']}"
        )
        if DB_CONFIG['password']:
            command = (
                f"mysqldump --user={DB_CONFIG['user']} "
                f"--password={DB_CONFIG['password']} "
                f"--host={DB_CONFIG['host']} "
                f"--protocol=tcp "
                f"--single-transaction "
                f"{DB_CONFIG['database']}"
            )

        command_args = shlex.split(command)
        log_queue.put(("info", "Executando o comando mysqldump..."))

        with open(backup_path, 'w', encoding='utf-8') as f:
            process = subprocess.Popen(
                command_args,
                stdout=f,
                stderr=subprocess.PIPE,
                text=True,
                encoding='utf-8',
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
            for line in process.stderr:
                log_queue.put(("error", f"AVISO/ERRO: {line.strip()}"))

        return_code = process.wait()

        if return_code == 0:
            log_queue.put(("success", f"\nBackup do banco de dados '{DB_CONFIG['database']}' criado com sucesso!"))
            log_queue.put(("info", f"Arquivo salvo em: {backup_path}"))
        else:
            log_queue.put(
                ("error", f"\nOcorreu um erro durante o backup. O processo terminou com o código: {return_code}"))
            log_queue.put(("error", "Verifique as mensagens de erro acima e as configurações do banco de dados."))

    except FileNotFoundError:
        log_queue.put(("error", "\nERRO CRÍTICO: Comando 'mysqldump' não encontrado."))
        log_queue.put(
            ("error", "Verifique se o MySQL está instalado corretamente e se o 'mysqldump' está no PATH do sistema."))
    except Exception as e:
        log_queue.put(("error", f"\nUma exceção crítica ocorreu: {e}"))


def restore_backup_interactive(backup_path, log_queue):
    """
    Restaura o banco de dados a partir de um arquivo de backup SQL e envia logs em tempo real.
    *** ESTA FUNÇÃO FOI CORRIGIDA PARA EVITAR CONGELAMENTO (DEADLOCK) ***
    """

    # Função auxiliar para ler o output de um processo em uma thread separada
    def stream_reader(stream, stream_type, queue):
        try:
            for line in iter(stream.readline, ''):
                tag = "error" if stream_type == "stderr" else "info"
                queue.put((tag, f"{stream_type.upper()}: {line.strip()}"))
        finally:
            stream.close()

    try:
        if not os.path.exists(backup_path):
            log_queue.put(("error", f"Erro: O arquivo de backup não foi encontrado em: {backup_path}"))
            return

        log_queue.put(("info", f"Iniciando restauração a partir de: {backup_path}"))

        command = (
            f"mysql --user={DB_CONFIG['user']} "
            f"--host={DB_CONFIG['host']} "
            f"{DB_CONFIG['database']}"
        )
        if DB_CONFIG['password']:
            command = (
                f"mysql --user={DB_CONFIG['user']} "
                f"--password={DB_CONFIG['password']} "
                f"--host={DB_CONFIG['host']} "
                f"{DB_CONFIG['database']}"
            )

        command_args = shlex.split(command)
        log_queue.put(("info", "Executando o comando mysql... Isso pode levar alguns minutos."))

        with open(backup_path, 'r', encoding='utf-8') as f:
            process = subprocess.Popen(
                command_args,
                stdin=f,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding='utf-8',
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )

            # Cria e inicia threads para ler stdout e stderr simultaneamente
            # Isso evita o deadlock que causava o congelamento
            stdout_thread = threading.Thread(target=stream_reader, args=(process.stdout, "stdout", log_queue))
            stderr_thread = threading.Thread(target=stream_reader, args=(process.stderr, "stderr", log_queue))
            stdout_thread.start()
            stderr_thread.start()

            # Espera as threads de leitura terminarem
            stdout_thread.join()
            stderr_thread.join()

            # Espera o processo principal do mysql terminar
            return_code = process.wait()

        if return_code == 0:
            log_queue.put(("success", "\nRestauração do banco de dados concluída com sucesso!"))
            log_queue.put(
                ("info", "É recomendado reiniciar o sistema para que todas as áreas reflitam os dados restaurados."))
        else:
            log_queue.put(
                ("error", f"\nOcorreu um erro durante a restauração. O processo terminou com o código: {return_code}"))
            log_queue.put(
                ("error", "O banco de dados pode estar em um estado inconsistente. Verifique os erros acima."))

    except FileNotFoundError:
        log_queue.put(("error", "\nERRO CRÍTICO: Comando 'mysql' não encontrado."))
        log_queue.put(
            ("error", "Verifique se o MySQL está instalado corretamente e se o 'mysql' está no PATH do sistema."))
    except Exception as e:
        log_queue.put(("error", f"\nUma exceção crítica ocorreu: {e}"))


def clean_old_backups(backup_dir, days_to_keep=7):
    if not os.path.exists(backup_dir):
        return

    cutoff_date = datetime.now() - timedelta(days=days_to_keep)
    for filename in os.listdir(backup_dir):
        file_path = os.path.join(backup_dir, filename)
        if os.path.isfile(file_path) and filename.endswith(".sql"):
            try:
                creation_time = datetime.fromtimestamp(os.path.getctime(file_path))
                if creation_time < cutoff_date:
                    os.remove(file_path)
                    print(f"Backup antigo removido: {filename}")
            except Exception as e:
                print(f"Erro ao remover backup {filename}: {e}")


# (O restante do arquivo db_manager.py continua o mesmo, sem alterações)
def add_specialties_to_db(specialties_list):
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        try:
            for specialty in specialties_list:
                query_check = "SELECT id FROM especialidades WHERE nome_especialidade = %s"
                cursor.execute(query_check, (specialty,))
                if cursor.fetchone() is None:
                    query_insert = "INSERT INTO especialidades (nome_especialidade) VALUES (%s)"
                    cursor.execute(query_insert, (specialty,))
            conn.commit()
        except mysql.connector.Error as err:
            print(f"Erro ao adicionar especialidades: {err}")
            conn.rollback()
        finally:
            if 'cursor' in locals() and cursor:
                cursor.close()
            close_db_connection(conn)


def add_specialty(specialty_name):
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        try:
            query = "INSERT INTO especialidades (nome_especialidade) VALUES (%s)"
            cursor.execute(query, (specialty_name,))
            conn.commit()
            return True, f"Especialidade '{specialty_name}' adicionada com sucesso."
        except mysql.connector.Error as err:
            conn.rollback()
            if err.errno == 1062:
                return False, f"Especialidade '{specialty_name}' já existe."
            return False, f"Erro ao adicionar especialidade: {err}"
        finally:
            if 'cursor' in locals() and cursor:
                cursor.close()
            close_db_connection(conn)
    return False, "Erro de conexão com o banco de dados."


def delete_specialty(specialty_name):
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        try:
            query_check_usage = "SELECT COUNT(*) FROM pacientes WHERE especialidade = %s"
            cursor.execute(query_check_usage, (specialty_name,))
            if cursor.fetchone()[0] > 0:
                return False, f"A especialidade '{specialty_name}' está em uso e não pode ser removida."

            query_delete = "DELETE FROM especialidades WHERE nome_especialidade = %s"
            cursor.execute(query_delete, (specialty_name,))
            conn.commit()

            if cursor.rowcount > 0:
                return True, f"Especialidade '{specialty_name}' removida com sucesso."
            else:
                return False, f"Especialidade '{specialty_name}' não encontrada."
        except mysql.connector.Error as err:
            conn.rollback()
            return False, f"Erro ao deletar especialidade: {err}"
        finally:
            if 'cursor' in locals() and cursor:
                cursor.close()
            close_db_connection(conn)
    return False, "Erro de conexão com o banco de dados."


def add_bairros_to_db(bairros_list):
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        try:
            for bairro in bairros_list:
                query_check = "SELECT id FROM bairros WHERE nome_bairro = %s"
                cursor.execute(query_check, (bairro,))
                if cursor.fetchone() is None:
                    query_insert = "INSERT INTO bairros (nome_bairro) VALUES (%s)"
                    cursor.execute(query_insert, (bairro,))
            conn.commit()
        except mysql.connector.Error as err:
            print(f"Erro ao adicionar bairros: {err}")
            conn.rollback()
        finally:
            if 'cursor' in locals() and cursor:
                cursor.close()
            close_db_connection(conn)


def add_bairro(bairro_name):
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        try:
            query = "INSERT INTO bairros (nome_bairro) VALUES (%s)"
            cursor.execute(query, (bairro_name,))
            conn.commit()
            return True, f"Bairro '{bairro_name}' adicionado com sucesso."
        except mysql.connector.Error as err:
            conn.rollback()
            if err.errno == 1062:
                return False, f"Bairro '{bairro_name}' já existe."
            return False, f"Erro ao adicionar bairro: {err}"
        finally:
            if 'cursor' in locals() and cursor:
                cursor.close()
            close_db_connection(conn)
    return False, "Erro de conexão com o banco de dados."


def delete_bairro(bairro_name):
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        try:
            query_check_usage = "SELECT COUNT(*) FROM pacientes WHERE bairro = %s"
            cursor.execute(query_check_usage, (bairro_name,))
            if cursor.fetchone()[0] > 0:
                return False, f"O bairro '{bairro_name}' está em uso e não pode ser removido."

            query_delete = "DELETE FROM bairros WHERE nome_bairro = %s"
            cursor.execute(query_delete, (bairro_name,))
            conn.commit()

            if cursor.rowcount > 0:
                return True, f"Bairro '{bairro_name}' removido com sucesso."
            else:
                return False, f"Bairro '{bairro_name}' não encontrado."
        except mysql.connector.Error as err:
            conn.rollback()
            return False, f"Erro ao deletar bairro: {err}"
        finally:
            if 'cursor' in locals() and cursor:
                cursor.close()
            close_db_connection(conn)
    return False, "Erro de conexão com o banco de dados."


def load_all_users():
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        try:
            query = "SELECT id, username, role FROM usuarios"
            cursor.execute(query)
            return cursor.fetchall()
        except mysql.connector.Error as err:
            print(f"Erro ao carregar usuários: {err}")
            return []
        finally:
            if 'cursor' in locals() and cursor:
                cursor.close()
            close_db_connection(conn)
    return []


def add_new_user(username, password, role, requesting_user_role):
    if requesting_user_role == 'admin' and role == 'super_admin':
        return False, "Permissão negada: um 'admin' não pode criar um 'super_admin'."

    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        try:
            query_check = "SELECT id FROM usuarios WHERE username = %s"
            cursor.execute(query_check, (username,))
            if cursor.fetchone():
                return False, "O nome de usuário já existe."

            query_insert = "INSERT INTO usuarios (username, password, role) VALUES (%s, %s, %s)"
            cursor.execute(query_insert, (username, password, role))
            conn.commit()
            return True, "Usuário adicionado com sucesso."
        except mysql.connector.Error as err:
            conn.rollback()
            return False, f"Erro ao adicionar usuário: {err}"
        finally:
            if 'cursor' in locals() and cursor:
                cursor.close()
            close_db_connection(conn)
    return False, "Não foi possível conectar ao banco de dados."


def update_user_in_db(user_id, new_username, new_password, new_role, requesting_user_role):
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        try:
            query_get_role = "SELECT role FROM usuarios WHERE id = %s"
            cursor.execute(query_get_role, (user_id,))
            user_to_edit_role = cursor.fetchone()

            if user_to_edit_role and user_to_edit_role[0] == 'super_admin' and requesting_user_role == 'admin':
                return False, "Permissão negada: um 'admin' não pode editar um 'super_admin'."

            query_parts = []
            values = []

            if new_username:
                query_parts.append("username = %s")
                values.append(new_username)

            if new_password:
                query_parts.append("password = %s")
                values.append(new_password)

            if new_role:
                query_parts.append("role = %s")
                values.append(new_role)

            if not query_parts:
                return False, "Nenhum dado para atualizar."

            query = f"UPDATE usuarios SET {', '.join(query_parts)} WHERE id = %s"
            values.append(user_id)

            cursor.execute(query, tuple(values))
            conn.commit()

            return True, "Usuário atualizado com sucesso."
        except mysql.connector.Error as err:
            conn.rollback()
            if err.errno == 1062:
                return False, "Erro: O nome de usuário já existe."
            return False, f"Erro ao atualizar usuário: {err}"
        finally:
            if 'cursor' in locals() and cursor:
                cursor.close()
            close_db_connection(conn)
    return False, "Não foi possível conectar ao banco de dados."


def delete_user_from_db(user_id, requesting_user_role):
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        try:
            query_get_role = "SELECT role FROM usuarios WHERE id = %s"
            cursor.execute(query_get_role, (user_id,))
            user_to_delete_role = cursor.fetchone()

            if user_to_delete_role and user_to_delete_role[0] == 'super_admin' and requesting_user_role == 'admin':
                return False, "Permissão negada: um 'admin' não pode remover um 'super_admin'."

            if user_id == 1 and user_to_delete_role and user_to_delete_role[0] == 'super_admin':
                return False, "Permissão negada: o usuário 'super_admin' padrão não pode ser removido."

            query = "DELETE FROM usuarios WHERE id = %s"
            cursor.execute(query, (user_id,))
            conn.commit()
            return True, "Usuário removido com sucesso."
        except mysql.connector.Error as err:
            conn.rollback()
            return False, f"Erro ao remover usuário: {err}"
        finally:
            if 'cursor' in locals() and cursor:
                cursor.close()
            close_db_connection(conn)
    return False, "Não foi possível conectar ao banco de dados."


def get_todays_birthdays():
    """Busca no banco de dados os pacientes que fazem aniversário hoje."""
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        try:
            # Compara apenas o dia e o mês da data de nascimento com a data atual
            query = """
                SELECT nome_completo, telefone 
                FROM pacientes 
                WHERE MONTH(data_nascimento) = MONTH(CURDATE()) 
                  AND DAY(data_nascimento) = DAY(CURDATE())
                ORDER BY nome_completo
            """
            cursor.execute(query)
            return cursor.fetchall()
        except mysql.connector.Error as err:
            print(f"Erro ao buscar aniversariantes: {err}")
            return []
        finally:
            if 'cursor' in locals() and cursor:
                cursor.close()
            close_db_connection(conn)
    return []