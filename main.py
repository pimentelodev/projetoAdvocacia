import tkinter as tk
from tkinter import messagebox, ttk, filedialog
import sys
import os
import json
from datetime import date, datetime
from PIL import Image, ImageTk
import mysql.connector
from tkcalendar import DateEntry
import threading
import queue

# Importar bibliotecas do ReportLab para gerar PDF
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as ReportLabImage
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus.flowables import Flowable

# Adiciona o diretório atual ao PATH para importar db_manager
sys.path.append(os.path.dirname(__file__))

# Importa as funções do db_manager
import db_manager
from db_manager import (get_db_connection, close_db_connection, initialize_database,
                        clean_old_backups, add_specialties_to_db, add_bairros_to_db,
                        load_all_users, add_new_user, delete_user_from_db,
                        update_user_in_db, add_specialty, delete_specialty,
                        add_bairro, delete_bairro, get_todays_birthdays)

CONFIG_FILE = 'config.json'


# Classe para desenhar uma linha horizontal no PDF
class HRFlowable(Flowable):
    def __init__(self, width=None, thickness=1, color=colors.black):
        Flowable.__init__(self)
        self.width = width if width is not None else 17 * cm
        self.thickness = thickness
        self.color = color

    def wrap(self, availWidth, availHeight):
        return self.width, self.thickness

    def draw(self):
        self.canv.setStrokeColor(self.color)
        self.canv.setLineWidth(self.thickness)
        self.canv.line(0, self.thickness, self.width, self.thickness)


class LoginApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Login - Sistema Advocacia")
        self.root.geometry("300x400")
        self.root.resizable(False, False)
        self.root.configure(bg="pink")
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
        self.login_frame = tk.Frame(root, bg="pink")
        self.login_frame.pack(expand=True, fill="both", padx=20, pady=20)
        self.logo_path = os.path.join(os.path.dirname(__file__), "logo.png")
        self.logo_image = None
        self.logo_label = None
        if os.path.exists(self.logo_path):
            try:
                img = Image.open(self.logo_path)
                img = img.resize((150, 150), Image.Resampling.LANCZOS)
                self.logo_image = ImageTk.PhotoImage(img)
                self.logo_label = tk.Label(self.login_frame, image=self.logo_image, bg="pink")
                self.logo_label.pack(pady=10)
                self.logo_label.image = self.logo_image
            except Exception as e:
                self.logo_label = tk.Label(self.login_frame, text=f"[LOGO AQUI]\n(Erro: {e})", font=("Arial", 10),
                                           bg="pink", fg="red")
                self.logo_label.pack(pady=10)
        else:
            self.logo_label = tk.Label(self.login_frame, text="[LOGO AQUI]\n(logo.png não encontrada)",
                                       font=("Arial", 10), bg="pink", fg="red")
            self.logo_label.pack(pady=10)
        self.username_label = tk.Label(self.login_frame, text="Usuário:", bg="pink")
        self.username_label.pack(pady=(5, 0))
        self.username_entry = ttk.Entry(self.login_frame)
        self.username_entry.pack(pady=5)
        self.password_label = tk.Label(self.login_frame, text="Senha:", bg="pink")
        self.password_label.pack(pady=(5, 0))
        self.password_entry = ttk.Entry(self.login_frame, show="*")
        self.password_entry.pack(pady=5)
        self.login_button = ttk.Button(self.login_frame, text="Entrar", command=self.login)
        self.login_button.pack(pady=10)
        self.root.bind('<Return>', lambda event=None: self.login())

    def login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor(buffered=True)
            try:
                query = "SELECT role FROM usuarios WHERE username = %s AND password = %s"
                cursor.execute(query, (username, password))
                result = cursor.fetchone()
                if result:
                    user_role = result[0]
                    messagebox.showinfo("Sucesso", f"Login bem-sucedido! Perfil: {user_role}")
                    self.root.destroy()
                    main_app_window = tk.Tk()
                    main_app = MainApplication(main_app_window, user_role)
                    main_app_window.mainloop()
                else:
                    messagebox.showerror("Erro de Login", "Usuário ou senha inválidos.")
            except Exception as e:
                messagebox.showerror("Erro", f"Ocorreu um erro ao tentar fazer login: {e}")
            finally:
                if 'cursor' in locals() and cursor:
                    cursor.close()
                close_db_connection(conn)
        else:
            messagebox.showerror("Erro de Conexão", "Não foi possível conectar ao banco de dados.")


class LogWindow(tk.Toplevel):
    def __init__(self, parent, title, determinate=False):
        super().__init__(parent)
        self.title(title)
        self.geometry("700x400")
        self.configure(bg="pink")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        main_frame = ttk.Frame(self, padding="10", style='TFrame')
        main_frame.pack(expand=True, fill="both")

        progress_mode = 'determinate' if determinate else 'indeterminate'
        self.progress = ttk.Progressbar(main_frame, mode=progress_mode, length=400)
        self.progress.pack(pady=(10, 5))

        self.progress_label = ttk.Label(main_frame, text="", style='TLabel')
        if determinate:
            self.progress_label.pack()

        text_frame = ttk.Frame(main_frame)
        text_frame.pack(expand=True, fill="both", pady=5)
        self.log_text = tk.Text(text_frame, wrap=tk.WORD, state=tk.DISABLED, height=15, bg="white")
        scrollbar = ttk.Scrollbar(text_frame, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.log_text.tag_configure('info', foreground='black')
        self.log_text.tag_configure('success', foreground='green')
        self.log_text.tag_configure('error', foreground='red')
        self.close_button = ttk.Button(main_frame, text="Fechar", state=tk.DISABLED, command=self.destroy)
        self.close_button.pack(pady=10)

    def add_log(self, message, tag='info'):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n", tag)
        self.log_text.config(state=tk.DISABLED)
        self.log_text.see(tk.END)
        self.update_idletasks()

    def update_progress(self, percentage):
        self.progress['value'] = percentage
        self.progress_label['text'] = f"{percentage}%"
        self.update_idletasks()

    def start_indeterminate(self):
        self.progress.start(10)

    def stop_progress(self):
        self.progress.stop()
        if self.progress['mode'] == 'determinate':
            self.progress['value'] = 100
            self.progress_label['text'] = "100%"
        else:
            self.progress['value'] = 0

    def operation_finished(self):
        self.stop_progress()
        self.close_button.config(state=tk.NORMAL)
        messagebox.showinfo("Concluído", "A operação foi finalizada.", parent=self)


class BirthdayWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Aniversariantes do Dia")
        self.geometry("500x400")
        self.configure(bg="pink")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        main_frame = ttk.Frame(self, padding="10", style='TFrame')
        main_frame.pack(expand=True, fill="both")

        ttk.Label(main_frame, text="Aniversariantes de Hoje", font=("Arial", 16, "bold"), style='TLabel').pack(pady=10)

        tree_frame = ttk.Frame(main_frame)
        tree_frame.pack(expand=True, fill='both')

        columns = ("Nome", "Telefone")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", style='Treeview', selectmode=tk.BROWSE)
        self.tree.heading("Nome", text="Nome Completo")
        self.tree.heading("Telefone", text="Telefone")
        self.tree.column("Nome", width=300, stretch=tk.YES)
        self.tree.column("Telefone", width=150, stretch=tk.NO)

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.tree.bind('<<TreeviewSelect>>', self.on_selection)

        button_frame = ttk.Frame(main_frame, style='TFrame')
        button_frame.pack(pady=10)

        self.copy_button = ttk.Button(button_frame, text="Copiar Telefone", command=self.copy_selected_number,
                                      state=tk.DISABLED, style='TButton')
        self.copy_button.pack(side="left", padx=10)

        close_button = ttk.Button(button_frame, text="Fechar", command=self.destroy, style='TButton')
        close_button.pack(side="left", padx=10)

        self.load_birthdays()

    def load_birthdays(self):
        birthdays = get_todays_birthdays()
        if birthdays:
            for name, phone in birthdays:
                self.tree.insert("", tk.END, values=(name, phone or 'N/A'))
        else:
            self.tree.insert("", tk.END, values=("Nenhum aniversariante hoje.", ""))

    def on_selection(self, event=None):
        selected_item = self.tree.selection()
        if selected_item:
            values = self.tree.item(selected_item, 'values')
            if values and values[0] != "Nenhum aniversariante hoje.":
                self.copy_button.config(state=tk.NORMAL)
                return

        self.copy_button.config(state=tk.DISABLED)

    def copy_selected_number(self):
        selected_item = self.tree.selection()
        if not selected_item:
            return

        values = self.tree.item(selected_item, 'values')
        phone_number = values[1] if len(values) > 1 else None

        if phone_number and phone_number != 'N/A':
            self.clipboard_clear()
            self.clipboard_append(phone_number)
            messagebox.showinfo("Copiado!", f"O número '{phone_number}' foi copiado para a área de transferência.",
                                parent=self)
        else:
            messagebox.showwarning("Aviso", "Este paciente não possui um número de telefone para copiar.", parent=self)


class MainApplication:
    def __init__(self, root, user_role):
        self.root = root
        self.user_role = user_role
        self.root.title(f"Sistema Advocacia - Usuário: {self.user_role.upper()}")
        self.root.geometry("800x600")
        self.root.state('zoomed')

        self.config = self.load_config()
        self.backup_path = self.config.get('backup_path', 'backups')
        os.makedirs(self.backup_path, exist_ok=True)
        self.auto_backup_path = self.config.get('auto_backup_path', 'backups')

        self.auto_backup_enabled = self.config.get('auto_backup_on_exit', True)
        self.auto_backup_var = tk.BooleanVar(value=self.auto_backup_enabled)

        self.root.configure(bg="pink")
        style = ttk.Style()
        style.theme_use('default')
        style.configure('TFrame', background='pink')
        style.configure('TLabel', background='pink', foreground='black')
        style.configure('TRadiobutton', background='pink', foreground='black')
        style.configure('TCheckbutton', background='pink', foreground='black')
        style.configure('TButton', background='white', foreground='black')
        style.map('TButton', background=[('active', 'lightgray')], foreground=[('active', 'black')])
        style.configure('Search.TButton', background='white', foreground='black', font=('Arial', 12, 'bold'))
        style.map('Search.TButton', background=[('active', 'lightgray')], foreground=[('active', 'black')])
        style.configure('TNotebook', background='pink')
        style.configure('TNotebook.Tab', background='lightpink', foreground='black')
        style.map('TNotebook.Tab', background=[('selected', 'pink')])
        style.configure("Treeview", background="lightgray", foreground="black", rowheight=25,
                        fieldbackground="lightgray")
        style.map('Treeview', background=[('selected', 'blue')])
        style.configure("Treeview.Heading", background="darkgray", foreground="black", font=('Arial', 10, 'bold'))

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.logo_background_image = self.load_logo_with_alpha()
        self.logo_print_path = os.path.join(os.path.dirname(__file__), "logo.png")

        top_frame = ttk.Frame(root, style='TFrame')
        top_frame.pack(fill='x', pady=5, padx=10)

        birthday_button = ttk.Button(top_frame, text="Aniversariantes do Dia", command=self.open_birthday_window,
                                     style='TButton')
        birthday_button.pack(side='left', padx=5)

        self.notebook = ttk.Notebook(root)
        self.notebook.pack(expand=True, fill="both")
        self.selected_patient_data = None
        self.edit_button = None
        self.print_button = None
        self.export_list_button = None
        self.last_search_results = []
        self.patients_tree_results = None
        self.history_patient_name = None
        self.history_patient_id = None
        self.history_appointment_ids = {}

        # Novas variáveis para as listas completas
        self.all_bairros = []
        self.all_especialidades = []

        self.menus = {
            'user': [
                ("Cadastro de Pacientes", self.create_cadastro_pacientes_tab),
                ("Pesquisa de Pacientes", self.create_pesquisa_pacientes_tab),
                ("Nova Consulta", self.create_nova_consulta_tab),
                ("Histórico de Consultas", self.create_historico_consultas_tab)
            ],
            'admin': [
                ("Cadastro de Pacientes", self.create_cadastro_pacientes_tab),
                ("Pesquisa de Pacientes", self.create_pesquisa_pacientes_tab),
                ("Nova Consulta", self.create_nova_consulta_tab),
                ("Histórico de Consultas", self.create_historico_consultas_tab),
                ("Gerenciar Usuários", self.create_gerenciar_usuarios_tab)
            ],
            'super_admin': [
                ("Cadastro de Pacientes", self.create_cadastro_pacientes_tab),
                ("Pesquisa de Pacientes", self.create_pesquisa_pacientes_tab),
                ("Nova Consulta", self.create_nova_consulta_tab),
                ("Histórico de Consultas", self.create_historico_consultas_tab),
                ("Gerenciar Usuários", self.create_gerenciar_usuarios_tab),
                ("Menu Programador", self.create_menu_programador_tab)
            ]
        }
        self.load_menus()

    def open_birthday_window(self):
        BirthdayWindow(self.root)

    def load_config(self):
        try:
            with open(CONFIG_FILE, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def save_config(self):
        with open(CONFIG_FILE, 'w') as f:
            json.dump(self.config, f, indent=4)

    def load_logo_with_alpha(self, alpha=100):
        logo_path = os.path.join(os.path.dirname(__file__), "logo.png")
        if os.path.exists(logo_path):
            try:
                img = Image.open(logo_path)
                img = img.resize((300, 300), Image.Resampling.LANCZOS)
                img = img.convert("RGBA")
                datas = img.getdata()
                newData = []
                for item in datas:
                    newData.append((item[0], item[1], item[2], alpha))
                img.putdata(newData)
                return ImageTk.PhotoImage(img)
            except Exception as e:
                print(f"Erro ao carregar a logo para o background: {e}")
                return None
        return None

    def validate_date(self, date_str):
        try:
            datetime.strptime(date_str, '%d/%m/%Y')
            return True
        except ValueError:
            return False

    def validate_cpf(self, cpf_str):
        cpf_str = cpf_str.replace('.', '').replace('-', '')
        if len(cpf_str) == 11 and cpf_str.isdigit():
            return True
        return False

    def load_menus(self):
        if self.user_role in self.menus:
            for tab_name, tab_creation_func in self.menus[self.user_role]:
                tab_frame = tk.Frame(self.notebook, bg="pink")
                self.notebook.add(tab_frame, text=tab_name)
                if self.logo_background_image:
                    background_label = tk.Label(tab_frame, image=self.logo_background_image, bg="pink")
                    background_label.place(relx=0.5, rely=0.5, anchor="center")
                tab_creation_func(tab_frame)
        else:
            messagebox.showerror("Erro de Perfil", "Perfil de usuário desconhecido.")
            self.on_close()

    def handle_backup_action(self):
        backup_path = filedialog.asksaveasfilename(
            title="Salvar arquivo de backup",
            defaultextension=".sql",
            filetypes=[("SQL Backup Files", "*.sql"), ("All Files", "*.*")]
        )
        if not backup_path:
            return
        log_window = LogWindow(self.root, "Progresso do Backup", determinate=False)
        log_window.start_indeterminate()
        log_queue = queue.Queue()
        backup_thread = threading.Thread(
            target=db_manager.create_backup_interactive,
            args=(backup_path, log_queue)
        )
        backup_thread.start()
        self.process_log_queue(log_queue, log_window, backup_thread)

    def handle_restore_action(self):
        file_path = filedialog.askopenfilename(
            title="Selecione um arquivo de backup para restaurar",
            filetypes=[("SQL files", "*.sql"), ("All files", "*.*")]
        )
        if not file_path:
            return
        if not messagebox.askyesno("Confirmar Restauração",
                                   f"Isso irá APAGAR todos os dados atuais e substituí-los pelo conteúdo do arquivo:\n\n{os.path.basename(file_path)}\n\nEsta ação não pode ser desfeita. Tem certeza que deseja continuar?",
                                   icon='warning'):
            return
        log_window = LogWindow(self.root, "Progresso da Restauração", determinate=True)
        log_queue = queue.Queue()
        restore_thread = threading.Thread(
            target=db_manager.restore_backup_interactive,
            args=(file_path, log_queue)
        )
        restore_thread.start()
        self.process_log_queue(log_queue, log_window, restore_thread)

    def process_log_queue(self, log_queue, log_window, running_thread):
        try:
            while True:
                msg_type, *data = log_queue.get_nowait()

                if msg_type == 'progress':
                    percentage = data[0]
                    log_window.update_progress(percentage)
                elif msg_type == 'log':
                    tag, message = data
                    log_window.add_log(message, tag)
                elif msg_type == 'status' and data[0] == 'finished':
                    log_window.operation_finished()
                    return
        except queue.Empty:
            pass

        if running_thread.is_alive():
            self.root.after(100, self.process_log_queue, log_queue, log_window, running_thread)
        else:
            # Garante que a finalização seja chamada caso a thread termine entre as verificações
            self.root.after(100, log_window.operation_finished)

    def create_cadastro_pacientes_tab(self, parent_frame):
        main_frame = ttk.Frame(parent_frame, padding="10", style='TFrame')
        main_frame.pack(expand=True, fill="both")
        main_frame.columnconfigure(1, weight=1)
        ttk.Label(main_frame, text="Cadastro de Novo Paciente", font=("Arial", 16, "bold"), style='TLabel').grid(row=0,
                                                                                                                 column=0,
                                                                                                                 columnspan=2,
                                                                                                                 pady=10)
        row_idx = 1
        self.patient_entries = {}
        fields_text = [
            ("Nome Completo:", "nome_completo"),
            ("Data Nascimento (DD/MM/AAAA):", "data_nascimento"),
            ("CPF (apenas números):", "cpf"),
            ("Nome da Mãe:", "nome_mae"),
            ("Telefone:", "telefone"),
            ("Rua:", "rua"),
            ("Número:", "numero"),
            ("Cartão SUS:", "cartao_sus"),
            ("Título de Eleitor:", "titulo_eleitor"),
            ("Zona:", "zona"),
            ("Seção:", "secao")
        ]
        for label_text, entry_key in fields_text:
            ttk.Label(main_frame, text=label_text, style='TLabel').grid(row=row_idx, column=0, sticky="w", pady=2)
            entry = ttk.Entry(main_frame, width=50)
            entry.grid(row=row_idx, column=1, sticky="ew", pady=2)
            self.patient_entries[entry_key] = entry
            row_idx += 1

        ttk.Label(main_frame, text="Bairro:", style='TLabel').grid(row=row_idx, column=0, sticky="w", pady=2)
        self.bairro_combobox = ttk.Combobox(main_frame, width=47)
        self.bairro_combobox.grid(row=row_idx, column=1, sticky="ew", pady=2)
        self.load_bairros(self.bairro_combobox)
        self.bairro_combobox.bind('<KeyRelease>', self._update_bairro_options)
        # ALTERAÇÃO AQUI: Linha de validação do bairro removida
        self.patient_entries["bairro"] = self.bairro_combobox
        row_idx += 1

        ttk.Label(main_frame, text="Especialidade:", style='TLabel').grid(row=row_idx, column=0, sticky="w", pady=2)
        self.especialidade_combobox = ttk.Combobox(main_frame, width=47)
        self.especialidade_combobox.grid(row=row_idx, column=1, sticky="ew", pady=2)
        self.load_especialidades(self.especialidade_combobox)
        self.especialidade_combobox.bind('<KeyRelease>', self._update_especialidade_options)
        # ALTERAÇÃO AQUI: Linha de validação da especialidade removida
        self.patient_entries["especialidade"] = self.especialidade_combobox
        row_idx += 1
        save_button = ttk.Button(main_frame, text="Salvar Paciente", command=self.save_patient, style='TButton')
        save_button.grid(row=row_idx, column=0, columnspan=2, pady=15)

    def load_bairros(self, combo_box=None, add_all_option=False):
        if combo_box is None:
            combo_box = self.bairro_combobox
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            try:
                cursor.execute("SELECT nome_bairro FROM bairros ORDER BY nome_bairro ASC")
                self.all_bairros = [row[0] for row in cursor.fetchall()]
                bairros_para_mostrar = self.all_bairros[:]
                if add_all_option:
                    bairros_para_mostrar.insert(0, "Todos")
                combo_box['values'] = bairros_para_mostrar
                if add_all_option:
                    combo_box.current(0)
            except mysql.connector.Error as e:
                messagebox.showerror("Erro de BD", f"Erro ao carregar bairros: {e}")
            except Exception as e:
                messagebox.showerror("Erro Geral", f"Ocorreu um erro inesperado: {e}")
            finally:
                if 'cursor' in locals() and cursor:
                    cursor.close()
                close_db_connection(conn)

    def load_especialidades(self, combo_box=None, add_all_option=False):
        if combo_box is None:
            combo_box = self.especialidade_combobox
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            try:
                cursor.execute("SELECT nome_especialidade FROM especialidades ORDER BY nome_especialidade ASC")
                self.all_especialidades = [row[0] for row in cursor.fetchall()]
                especialidades_para_mostrar = self.all_especialidades[:]
                if add_all_option:
                    especialidades_para_mostrar.insert(0, "Todas")
                combo_box['values'] = especialidades_para_mostrar
                if add_all_option:
                    combo_box.current(0)
            except mysql.connector.Error as e:
                messagebox.showerror("Erro de BD", f"Erro ao carregar especialidades: {e}")
            except Exception as e:
                messagebox.showerror("Erro Geral", f"Ocorreu um erro inesperado: {e}")
            finally:
                if 'cursor' in locals() and cursor:
                    cursor.close()
                close_db_connection(conn)

    def save_patient(self):
        data = {key: entry.get() for key, entry in self.patient_entries.items()}
        if not data["nome_completo"]:
            messagebox.showerror("Erro de Validação", "O campo 'Nome Completo' é obrigatório.")
            return
        data_nascimento_db = None
        if data["data_nascimento"]:
            try:
                data_nascimento_db = datetime.strptime(data["data_nascimento"], '%d/%m/%Y').strftime('%Y-%m-%d')
            except ValueError:
                messagebox.showerror("Erro de Validação", "Formato de 'Data Nascimento' inválido. Use DD/MM/AAAA.")
                return
        if data["cpf"] and not self.validate_cpf(data["cpf"]):
            messagebox.showerror("Erro de Validação",
                                 "CPF inválido. Use 11 dígitos numéricos ou formato XXX.XXX.XXX-XX.")
            return

        if data["bairro"] and data["bairro"] not in self.all_bairros:
            messagebox.showerror("Erro de Validação",
                                 f"O bairro '{data['bairro']}' não é válido. Por favor, selecione um da lista.")
            return
        if not data["bairro"]:
            messagebox.showerror("Erro de Validação", "O campo 'Bairro' é obrigatório.")
            return

        if data["especialidade"] and data["especialidade"] not in self.all_especialidades:
            messagebox.showerror("Erro de Validação",
                                 f"A especialidade '{data['especialidade']}' não é válida. Por favor, selecione uma da lista.")
            return
        if not data["especialidade"]:
            messagebox.showerror("Erro de Validação", "O campo 'Especialidade' é obrigatório.")
            return

        if data["cpf"]:
            data["cpf"] = data["cpf"].replace('.', '').replace('-', '')
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            try:
                data_cadastro = date.today().strftime('%Y-%m-%d')
                query = """
                INSERT INTO pacientes (nome_completo, data_nascimento, data_cadastro, cpf, nome_mae,
                                       telefone, rua, bairro, numero, cartao_sus,
                                       titulo_eleitor, zona, secao, especialidade)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                values = (
                    data["nome_completo"], data_nascimento_db, data_cadastro,
                    data["cpf"] if data["cpf"] else None, data["nome_mae"], data["telefone"],
                    data["rua"], data["bairro"], data["numero"], data["cartao_sus"],
                    data["titulo_eleitor"], data["zona"], data["secao"], data["especialidade"]
                )
                cursor.execute(query, values)
                conn.commit()
                messagebox.showinfo("Sucesso", "Paciente cadastrado com sucesso!")
                self.clear_cadastro_pacientes_fields()
            except mysql.connector.Error as e:
                if e.errno == 1062:
                    messagebox.showerror("Erro de Cadastro", "CPF já cadastrado para outro paciente.")
                else:
                    messagebox.showerror("Erro de BD", f"Erro ao cadastrar paciente: {e}")
            except Exception as e:
                messagebox.showerror("Erro Inesperado", f"Ocorreu um erro inesperado: {e}")
            finally:
                if 'cursor' in locals() and cursor:
                    cursor.close()
                close_db_connection(conn)
        else:
            messagebox.showerror("Erro", "Não foi possível conectar ao banco de dados para salvar.")

    def clear_cadastro_pacientes_fields(self):
        for entry_key, entry_widget in self.patient_entries.items():
            if isinstance(entry_widget, ttk.Entry):
                entry_widget.delete(0, tk.END)
            elif isinstance(entry_widget, ttk.Combobox):
                entry_widget.set("")

    def _update_bairro_options(self, event=None):
        typed_text = self.bairro_combobox.get().lower()
        if not typed_text:
            self.bairro_combobox['values'] = self.all_bairros
        else:
            filtered_list = [bairro for bairro in self.all_bairros if bairro.lower().startswith(typed_text)]
            self.bairro_combobox['values'] = filtered_list

    def _update_especialidade_options(self, event=None):
        typed_text = self.especialidade_combobox.get().lower()
        if not typed_text:
            self.especialidade_combobox['values'] = self.all_especialidades
        else:
            filtered_list = [espec for espec in self.all_especialidades if espec.lower().startswith(typed_text)]
            self.especialidade_combobox['values'] = filtered_list

    # ALTERAÇÃO AQUI: As três funções de validação que geravam o pop-up foram removidas.
    # _validate_bairro_entry
    # _validate_especialidade_entry
    # _validate_search_bairro_entry

    def _update_search_bairro_options(self, event=None):
        typed_text = self.search_bairro_combobox.get().lower()
        if not typed_text:
            self.search_bairro_combobox['values'] = self.all_bairros
        else:
            filtered_list = [bairro for bairro in self.all_bairros if bairro.lower().startswith(typed_text)]
            self.search_bairro_combobox['values'] = filtered_list

    def create_pesquisa_pacientes_tab(self, parent_frame):
        search_frame = ttk.Frame(parent_frame, padding="10", style='TFrame')
        search_frame.pack(expand=True, fill="both")
        type_selection_frame = ttk.Frame(search_frame, style='TFrame')
        type_selection_frame.pack(pady=5, fill="x", anchor="w")
        ttk.Label(type_selection_frame, text="Pesquisar por:", style='TLabel').pack(side="left", padx=5)
        self.search_type_var = tk.StringVar(value="Nome")
        self.search_type_var.trace_add("write", self.update_search_field)
        ttk.Radiobutton(type_selection_frame, text="Nome", variable=self.search_type_var, value="Nome",
                        style='TRadiobutton').pack(side="left", padx=5)
        ttk.Radiobutton(type_selection_frame, text="CPF", variable=self.search_type_var, value="CPF",
                        style='TRadiobutton').pack(side="left", padx=5)
        ttk.Radiobutton(type_selection_frame, text="Bairro", variable=self.search_type_var, value="Bairro",
                        style='TRadiobutton').pack(side="left", padx=5)
        ttk.Radiobutton(type_selection_frame, text="Período de Cadastro", variable=self.search_type_var, value="Data",
                        style='TRadiobutton').pack(side="left", padx=5)
        self.dynamic_search_field_frame = ttk.Frame(search_frame, style='TFrame')
        self.dynamic_search_field_frame.pack(pady=10, fill="x", anchor="w")
        self.simple_search_frame = ttk.Frame(self.dynamic_search_field_frame, style='TFrame')
        self.search_entry_label = ttk.Label(self.simple_search_frame, text="", style='TLabel')
        self.search_entry_label.pack(side="left", padx=5, pady=2)
        self.search_entry = ttk.Entry(self.simple_search_frame, width=50)
        self.search_entry.pack(side="left", padx=5, pady=2, fill="x", expand=True)

        self.search_bairro_combobox = ttk.Combobox(self.simple_search_frame, width=47)
        self.load_bairros(self.search_bairro_combobox)
        self.search_bairro_combobox.bind('<KeyRelease>', self._update_search_bairro_options)
        # ALTERAÇÃO AQUI: Linha de validação do bairro de pesquisa removida

        self.search_bairro_combobox.pack(side="left", padx=5, pady=2, fill="x", expand=True)
        self.date_search_frame = ttk.Frame(self.dynamic_search_field_frame, style='TFrame')
        date_line_frame = ttk.Frame(self.date_search_frame, style='TFrame')
        date_line_frame.pack(fill='x', pady=2)
        ttk.Label(date_line_frame, text="Data Inicial:", style='TLabel').pack(side="left", padx=(0, 5))
        self.search_date_start_entry = DateEntry(date_line_frame, width=12, background='darkblue', foreground='white',
                                                 borderwidth=2, locale='pt_BR', date_pattern='dd/MM/yyyy')
        self.search_date_start_entry.pack(side="left", padx=(0, 20))
        ttk.Label(date_line_frame, text="Data Final:", style='TLabel').pack(side="left", padx=(0, 5))
        self.search_date_end_entry = DateEntry(date_line_frame, width=12, background='darkblue', foreground='white',
                                               borderwidth=2, locale='pt_BR', date_pattern='dd/MM/yyyy')
        self.search_date_end_entry.pack(side="left")
        filter_line_frame = ttk.Frame(self.date_search_frame, style='TFrame')
        filter_line_frame.pack(fill='x', pady=5)
        ttk.Label(filter_line_frame, text="Bairro (Opcional):", style='TLabel').pack(side="left", padx=(0, 5))
        self.search_filter_bairro_combo = ttk.Combobox(filter_line_frame, width=25, state="readonly")
        self.load_bairros(self.search_filter_bairro_combo, add_all_option=True)
        self.search_filter_bairro_combo.pack(side="left", padx=(0, 20))
        ttk.Label(filter_line_frame, text="Especialidade (Opcional):", style='TLabel').pack(side="left", padx=(0, 5))
        self.search_filter_espec_combo = ttk.Combobox(filter_line_frame, width=25, state="readonly")
        self.load_especialidades(self.search_filter_espec_combo, add_all_option=True)
        self.search_filter_espec_combo.pack(side="left")
        search_button_frame = ttk.Frame(search_frame, style='TFrame')
        search_button_frame.pack(pady=5, fill="x")
        search_button = ttk.Button(search_button_frame, text="Pesquisar", command=self.search_patients,
                                   style='Search.TButton')
        search_button.pack(side="left", ipady=5, ipadx=10)
        results_frame = ttk.Frame(search_frame, style='TFrame')
        results_frame.pack(expand=True, fill="both", pady=(10, 0))
        count_frame = ttk.Frame(results_frame, style='TFrame')
        count_frame.pack(fill='x')
        self.search_results_count_label = ttk.Label(count_frame, text="", font=("Arial", 10, "bold"), style='TLabel')
        self.search_results_count_label.pack(side='right', padx=10)
        tree_frame = ttk.Frame(results_frame)
        tree_frame.pack(expand=True, fill='both')
        columns = ("Nome Completo", "Data Nasc.", "CPF", "Telefone", "Bairro", "Especialidade")
        self.patients_tree_results = ttk.Treeview(tree_frame, columns=columns, show="headings", style='Treeview',
                                                  selectmode=tk.BROWSE)
        self.patients_tree_results.heading("Nome Completo", text="Nome Completo", anchor=tk.W)
        self.patients_tree_results.heading("Data Nasc.", text="Data Nasc.", anchor=tk.W)
        self.patients_tree_results.heading("CPF", text="CPF", anchor=tk.W)
        self.patients_tree_results.heading("Telefone", text="Telefone", anchor=tk.W)
        self.patients_tree_results.heading("Bairro", text="Bairro", anchor=tk.W)
        self.patients_tree_results.heading("Especialidade", text="Especialidade", anchor=tk.W)
        self.patients_tree_results.column("Nome Completo", width=200, stretch=tk.YES)
        self.patients_tree_results.column("Data Nasc.", width=100, stretch=tk.NO)
        self.patients_tree_results.column("CPF", width=120, stretch=tk.NO)
        self.patients_tree_results.column("Telefone", width=100, stretch=tk.NO)
        self.patients_tree_results.column("Bairro", width=150, stretch=tk.YES)
        self.patients_tree_results.column("Especialidade", width=150, stretch=tk.YES)
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.patients_tree_results.yview)
        self.patients_tree_results.configure(yscrollcommand=scrollbar.set)
        self.patients_tree_results.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.patients_tree_results.bind('<<TreeviewSelect>>', self.on_patient_select)
        action_button_frame = ttk.Frame(search_frame, style='TFrame')
        action_button_frame.pack(pady=10)
        self.edit_button = ttk.Button(action_button_frame, text="Alterar dados", command=self.open_edit_patient_window,
                                      state=tk.DISABLED, style='TButton')
        self.edit_button.pack(side="left", padx=5)
        self.print_button = ttk.Button(action_button_frame, text="Salvar Ficha PDF",
                                       command=lambda: self.print_patient_data(self.selected_patient_data),
                                       state=tk.DISABLED, style='TButton')
        self.print_button.pack(side="left", padx=5)
        self.export_list_button = ttk.Button(action_button_frame, text="Exportar Lista para PDF",
                                             command=self.export_results_to_pdf, state=tk.DISABLED, style='TButton')
        self.export_list_button.pack(side="left", padx=5)
        self.update_search_field()

    def update_search_field(self, *args):
        self.simple_search_frame.pack_forget()
        self.date_search_frame.pack_forget()
        self.search_entry.pack_forget()
        self.search_bairro_combobox.pack_forget()
        selected_type = self.search_type_var.get()
        if selected_type in ["Nome", "CPF", "Bairro"]:
            self.simple_search_frame.pack(pady=10, fill="x", anchor="w")
            if selected_type == "Nome":
                self.search_bairro_combobox.pack_forget()
                self.search_entry.pack(side="left", padx=5, pady=2, fill="x", expand=True)
                self.search_entry_label.config(text="Nome:")
                self.search_entry.focus_set()
            elif selected_type == "CPF":
                self.search_bairro_combobox.pack_forget()
                self.search_entry.pack(side="left", padx=5, pady=2, fill="x", expand=True)
                self.search_entry_label.config(text="CPF:")
                self.search_entry.focus_set()
            elif selected_type == "Bairro":
                self.search_entry.pack_forget()
                self.search_bairro_combobox.pack(side="left", padx=5, pady=2, fill="x", expand=True)
                self.search_entry_label.config(text="Bairro:")
                self.search_bairro_combobox.focus_set()
        elif selected_type == "Data":
            self.date_search_frame.pack(pady=10, fill="x", anchor="w")

    def search_patients(self):
        search_type = self.search_type_var.get()
        conn = get_db_connection()
        if not conn:
            messagebox.showerror("Erro", "Não foi possível conectar ao banco de dados para pesquisar pacientes.")
            return
        cursor = conn.cursor()
        try:
            sql_query = "SELECT id, nome_completo, data_nascimento, cpf, telefone, bairro, especialidade, nome_mae, rua, numero, cartao_sus, titulo_eleitor, zona, secao, data_cadastro FROM pacientes WHERE 1=1"
            params = []
            if search_type == "Nome":
                search_value = self.search_entry.get().strip()
                if not search_value:
                    messagebox.showinfo("Pesquisa", "Por favor, insira um nome para pesquisar.")
                    return
                sql_query += " AND nome_completo LIKE %s"
                params.append(f"%{search_value}%")
            elif search_type == "CPF":
                search_value = self.search_entry.get().strip().replace('.', '').replace('-', '')
                if not search_value:
                    messagebox.showinfo("Pesquisa", "Por favor, insira um CPF para pesquisar.")
                    return
                sql_query += " AND cpf = %s"
                params.append(search_value)
            elif search_type == "Bairro":
                search_value = self.search_bairro_combobox.get().strip()
                if not search_value:
                    messagebox.showinfo("Pesquisa", "Por favor, selecione um bairro para pesquisar.")
                    return
                sql_query += " AND bairro LIKE %s"
                params.append(f"%{search_value}%")
            elif search_type == "Data":
                start_date = self.search_date_start_entry.get_date()
                end_date = self.search_date_end_entry.get_date()
                if start_date > end_date:
                    messagebox.showerror("Erro de Validação", "A data inicial não pode ser maior que a data final.")
                    return
                sql_query += " AND data_cadastro BETWEEN %s AND %s"
                params.extend([start_date, end_date])
                bairro_filter = self.search_filter_bairro_combo.get()
                if bairro_filter and bairro_filter != "Todos":
                    sql_query += " AND bairro = %s"
                    params.append(bairro_filter)
                espec_filter = self.search_filter_espec_combo.get()
                if espec_filter and espec_filter != "Todas":
                    sql_query += " AND especialidade = %s"
                    params.append(espec_filter)
            cursor.execute(sql_query, params)
            results = cursor.fetchall()
            self.last_search_results = results
            self.populate_results_treeview(results)
            if not results:
                messagebox.showinfo("Pesquisa", "Nenhum paciente encontrado com os critérios fornecidos.")
        except mysql.connector.Error as e:
            messagebox.showerror("Erro de BD", f"Erro ao pesquisar pacientes: {e}")
        except Exception as e:
            messagebox.showerror("Erro", f"Ocorreu um erro inesperado durante a pesquisa: {e}")
        finally:
            if 'cursor' in locals() and cursor:
                cursor.close()
            close_db_connection(conn)

    def populate_results_treeview(self, results):
        for item in self.patients_tree_results.get_children():
            self.patients_tree_results.delete(item)
        count = len(results)
        self.search_results_count_label.config(text=f"{count} paciente(s) encontrado(s)")
        if count > 0:
            self.export_list_button.config(state=tk.NORMAL)
        else:
            self.export_list_button.config(state=tk.DISABLED)
        self.patient_id_map = {}
        for row in results:
            patient_id = row[0]
            data_nascimento_str = row[2].strftime('%d/%m/%Y') if row[2] else ""
            item_id = self.patients_tree_results.insert("", tk.END,
                                                        values=(row[1], data_nascimento_str, row[3], row[4], row[5],
                                                                row[6]))
            self.patient_id_map[item_id] = patient_id
        self.disable_buttons()

    def on_patient_select(self, event):
        selected_item_id = self.patients_tree_results.selection()
        if selected_item_id:
            patient_id = self.patient_id_map.get(selected_item_id[0])
            if patient_id:
                self.fetch_full_patient_data(patient_id)
            else:
                self.selected_patient_data = None
                self.disable_buttons()
        else:
            self.selected_patient_data = None
            self.disable_buttons()

    def fetch_full_patient_data(self, patient_id):
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            try:
                for row in self.last_search_results:
                    if row[0] == patient_id:
                        self.selected_patient_data = {
                            "id": row[0], "nome_completo": row[1], "data_nascimento": row[2],
                            "cpf": row[3], "telefone": row[4], "bairro": row[5],
                            "especialidade": row[6], "nome_mae": row[7], "rua": row[8],
                            "numero": row[9], "cartao_sus": row[10], "titulo_eleitor": row[11],
                            "zona": row[12], "secao": row[13], "data_cadastro": row[14]
                        }
                        self.enable_buttons()
                        return
                self.selected_patient_data = None
                self.disable_buttons()
            except Exception as e:
                messagebox.showerror("Erro", f"Erro ao buscar dados do paciente: {e}")
            finally:
                if 'cursor' in locals() and cursor:
                    cursor.close()
                close_db_connection(conn)
        else:
            messagebox.showerror("Erro", "Não foi possível conectar ao banco de dados.")

    def enable_buttons(self):
        self.edit_button.config(state=tk.NORMAL)
        self.print_button.config(state=tk.NORMAL)

    def disable_buttons(self):
        self.edit_button.config(state=tk.DISABLED)
        self.print_button.config(state=tk.DISABLED)
        if self.export_list_button:
            if not self.last_search_results:
                self.export_list_button.config(state=tk.DISABLED)

    def open_edit_patient_window(self):
        if not self.selected_patient_data:
            messagebox.showerror("Erro de Edição", "Nenhum paciente selecionado para edição.")
            return
        edit_window = tk.Toplevel(self.root)
        edit_window.title("Alterar Dados do Paciente")
        edit_window.geometry("600x500")
        edit_window.configure(bg="pink")
        main_frame = ttk.Frame(edit_window, padding="10", style='TFrame')
        main_frame.pack(expand=True, fill="both")
        main_frame.columnconfigure(1, weight=1)
        ttk.Label(main_frame, text=f"Alterando: {self.selected_patient_data['nome_completo']}",
                  font=("Arial", 14, "bold"), style='TLabel').grid(row=0, column=0, columnspan=2, pady=10)
        self.edit_entries = {}
        fields_text = [
            ("Nome Completo:", "nome_completo"),
            ("Data Nascimento (DD/MM/AAAA):", "data_nascimento"),
            ("CPF (apenas números):", "cpf"),
            ("Nome da Mãe:", "nome_mae"),
            ("Telefone:", "telefone"),
            ("Rua:", "rua"),
            ("Número:", "numero"),
            ("Cartão SUS:", "cartao_sus"),
            ("Título de Eleitor:", "titulo_eleitor"),
            ("Zona:", "zona"),
            ("Seção:", "secao")
        ]
        row_idx = 1
        for label_text, entry_key in fields_text:
            ttk.Label(main_frame, text=label_text, style='TLabel').grid(row=row_idx, column=0, sticky="w", pady=2)
            entry = ttk.Entry(main_frame, width=50)
            entry.grid(row=row_idx, column=1, sticky="ew", pady=2)
            self.edit_entries[entry_key] = entry
            value = self.selected_patient_data.get(entry_key)
            if value:
                if entry_key == "data_nascimento" and isinstance(value, date):
                    entry.insert(0, value.strftime('%d/%m/%Y'))
                else:
                    entry.insert(0, str(value))
            row_idx += 1
        ttk.Label(main_frame, text="Bairro:", style='TLabel').grid(row=row_idx, column=0, sticky="w", pady=2)
        self.edit_bairro_combobox = ttk.Combobox(main_frame, width=47, state="readonly")
        self.edit_bairro_combobox.grid(row=row_idx, column=1, sticky="ew", pady=2)
        self.load_bairros(self.edit_bairro_combobox)
        if self.selected_patient_data.get("bairro"):
            self.edit_bairro_combobox.set(self.selected_patient_data["bairro"])
        self.edit_entries["bairro"] = self.edit_bairro_combobox
        row_idx += 1
        ttk.Label(main_frame, text="Especialidade:", style='TLabel').grid(row=row_idx, column=0, sticky="w", pady=2)
        self.edit_especialidade_combobox = ttk.Combobox(main_frame, width=47, state="readonly")
        self.edit_especialidade_combobox.grid(row=row_idx, column=1, sticky="ew", pady=2)
        self.load_especialidades(self.edit_especialidade_combobox)
        if self.selected_patient_data.get("especialidade"):
            self.edit_especialidade_combobox.set(self.selected_patient_data["especialidade"])
        self.edit_entries["especialidade"] = self.edit_especialidade_combobox
        row_idx += 1
        button_frame = ttk.Frame(main_frame, style='TFrame')
        button_frame.grid(row=row_idx, column=0, columnspan=2, pady=15)
        save_button = ttk.Button(button_frame, text="Salvar Alterações",
                                 command=lambda: self.update_patient_data(edit_window), style='TButton')
        save_button.pack(side="left", padx=5)
        cancel_button = ttk.Button(button_frame, text="Cancelar",
                                   command=edit_window.destroy, style='TButton')
        cancel_button.pack(side="left", padx=5)

    def update_patient_data(self, window):
        data = {key: entry.get() for key, entry in self.edit_entries.items()}
        data["id"] = self.selected_patient_data["id"]
        if not data["nome_completo"]:
            messagebox.showerror("Erro de Validação", "O campo 'Nome Completo' é obrigatório.")
            return
        data_nascimento_db = None
        if data["data_nascimento"]:
            try:
                data_nascimento_db = datetime.strptime(data["data_nascimento"], '%d/%m/%Y').strftime('%Y-%m-%d')
            except ValueError:
                messagebox.showerror("Erro de Validação", "Formato de 'Data Nascimento' inválido. Use DD/MM/AAAA.")
                return
        if data["cpf"] and not self.validate_cpf(data["cpf"]):
            messagebox.showerror("Erro de Validação", "CPF inválido.")
            return
        if data["cpf"]:
            data["cpf"] = data["cpf"].replace('.', '').replace('-', '')
        if not data["especialidade"]:
            messagebox.showerror("Erro de Validação", "Selecione uma 'Especialidade'.")
            return
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            try:
                query = """
                UPDATE pacientes SET
                    nome_completo = %s, data_nascimento = %s, cpf = %s, nome_mae = %s,
                    telefone = %s, rua = %s, bairro = %s, numero = %s, cartao_sus = %s,
                    titulo_eleitor = %s, zona = %s, secao = %s, especialidade = %s
                WHERE id = %s
                """
                values = (
                    data["nome_completo"], data_nascimento_db, data["cpf"], data["nome_mae"],
                    data["telefone"], data["rua"], data["bairro"], data["numero"],
                    data["cartao_sus"], data["titulo_eleitor"], data["zona"],
                    data["secao"], data["especialidade"], data["id"]
                )
                cursor.execute(query, values)
                conn.commit()
                messagebox.showinfo("Sucesso", "Dados do paciente atualizados com sucesso!")
                window.destroy()
                self.search_patients()
            except mysql.connector.Error as e:
                if e.errno == 1062:
                    messagebox.showerror("Erro de Atualização", "CPF já cadastrado para outro paciente.")
                else:
                    messagebox.showerror("Erro de BD", f"Erro ao atualizar dados: {e}")
            except Exception as e:
                messagebox.showerror("Erro Inesperado", f"Ocorreu um erro inesperado: {e}")
            finally:
                if 'cursor' in locals() and cursor:
                    cursor.close()
                close_db_connection(conn)

    def print_patient_data(self, patient_data):
        if not patient_data:
            messagebox.showwarning("Erro", "Nenhum paciente selecionado para impressão.")
            return
        file_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            title="Salvar PDF do Paciente"
        )
        if not file_path:
            return
        try:
            doc = SimpleDocTemplate(file_path, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm,
                                    bottomMargin=2 * cm)
            styles = getSampleStyleSheet()
            story = []
            if self.logo_print_path and os.path.exists(self.logo_print_path):
                img = ReportLabImage(self.logo_print_path, width=4 * cm, height=4 * cm)
                img.hAlign = 'RIGHT'
                story.append(img)
                story.append(Spacer(1, 0.5 * cm))
            story.append(Paragraph("Ficha de Cadastro do Paciente", styles['Title']))
            story.append(Spacer(1, 1 * cm))

            def add_field(label, value):
                return Paragraph(f"<b>{label}:</b> {value or ''}", styles['Normal'])

            story.append(add_field("Nome Completo", patient_data.get('nome_completo')))
            data_nasc_str = patient_data.get('data_nascimento', '')
            if isinstance(data_nasc_str, date):
                data_nasc_str = data_nasc_str.strftime('%d/%m/%Y')
            story.append(add_field("Data de Nascimento", data_nasc_str))
            data_cad_str = patient_data.get('data_cadastro', '')
            if isinstance(data_cad_str, date):
                data_cad_str = data_cad_str.strftime('%d/%m/%Y')
            story.append(add_field("Data de Cadastro", data_cad_str))
            story.append(add_field("CPF", patient_data.get('cpf')))
            story.append(add_field("Nome da Mãe", patient_data.get('nome_mae')))
            story.append(add_field("Telefone", patient_data.get('telefone')))
            story.append(add_field("Endereço", f"{patient_data.get('rua', '')}, Nº {patient_data.get('numero', '')}"))
            story.append(add_field("Bairro", patient_data.get('bairro')))
            story.append(add_field("Cartão SUS", patient_data.get('cartao_sus')))
            story.append(add_field("Título de Eleitor",
                                   f"{patient_data.get('titulo_eleitor', '')} (Zona: {patient_data.get('zona', '')}, Seção: {patient_data.get('secao', '')})"))
            story.append(add_field("Especialidade", patient_data.get('especialidade')))
            doc.build(story)
            messagebox.showinfo("Sucesso", f"Ficha do paciente salva com sucesso em:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Erro ao Gerar PDF", f"Ocorreu um erro: {e}")

    def export_results_to_pdf(self):
        if not self.last_search_results:
            messagebox.showwarning("Exportar PDF", "Não há resultados na lista para exportar.")
            return
        file_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            title="Exportar Lista de Pacientes"
        )
        if not file_path:
            return
        try:
            doc = SimpleDocTemplate(file_path, pagesize=A4, leftMargin=1.5 * cm, rightMargin=1.5 * cm, topMargin=2 * cm,
                                    bottomMargin=2 * cm)
            styles = getSampleStyleSheet()
            story = []
            if self.logo_print_path and os.path.exists(self.logo_print_path):
                img = ReportLabImage(self.logo_print_path, width=3 * cm, height=3 * cm)
                img.hAlign = 'RIGHT'
                story.append(img)
                story.append(Spacer(1, 0.2 * cm))
            story.append(Paragraph("Relatório de Pacientes Pesquisados", styles['Title']))
            story.append(Spacer(1, 0.5 * cm))
            total_count = len(self.last_search_results)
            story.append(Paragraph(f"<b>Total de pacientes no relatório:</b> {total_count}", styles['Normal']))
            story.append(Spacer(1, 1 * cm))
            sorted_results = sorted(self.last_search_results, key=lambda row: row[14] if row[14] else date.min)
            for patient_row in sorted_results:
                patient_data = {
                    "nome_completo": patient_row[1], "data_nascimento": patient_row[2], "cpf": patient_row[3],
                    "telefone": patient_row[4], "bairro": patient_row[5], "especialidade": patient_row[6],
                    "rua": patient_row[8], "numero": patient_row[9], "data_cadastro": patient_row[14]
                }

                def format_date(d):
                    if isinstance(d, date):
                        return d.strftime('%d/%m/%Y')
                    return ''

                p_text = f"""
                <b>Nome:</b> {patient_data.get('nome_completo', '')}<br/>
                <b>Data de Cadastro:</b> {format_date(patient_data.get('data_cadastro'))}<br/>
                <b>Data de Nascimento:</b> {format_date(patient_data.get('data_nascimento'))}<br/>
                <b>CPF:</b> {patient_data.get('cpf', '')}<br/>
                <b>Telefone:</b> {patient_data.get('telefone', '')}<br/>
                <b>Endereço:</b> {patient_data.get('rua', '')}, Nº {patient_data.get('numero', '')} - {patient_data.get('bairro', '')}<br/>
                <b>Especialidade:</b> {patient_data.get('especialidade', '')}
                """
                story.append(Paragraph(p_text, styles['Normal']))
                story.append(Spacer(1, 0.5 * cm))
                story.append(HRFlowable(width=18 * cm, thickness=0.5, color=colors.grey))
                story.append(Spacer(1, 0.5 * cm))
            doc.build(story)
            messagebox.showinfo("Sucesso", f"Relatório exportado com sucesso em:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Erro ao Gerar PDF", f"Ocorreu um erro ao exportar a lista: {e}")

    def create_nova_consulta_tab(self, parent_frame):
        main_frame = ttk.Frame(parent_frame, padding="10", style='TFrame')
        main_frame.pack(expand=True, fill="both")
        main_frame.columnconfigure(1, weight=1)
        ttk.Label(main_frame, text="Agendar Nova Consulta", font=("Arial", 16, "bold"), style='TLabel').grid(row=0,
                                                                                                             column=0,
                                                                                                             columnspan=2,
                                                                                                             pady=10)
        search_frame = ttk.Frame(main_frame, style='TFrame')
        search_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=5)
        ttk.Label(search_frame, text="Buscar paciente por:", style='TLabel').pack(side="left", padx=5)
        self.nova_consulta_search_type_var = tk.StringVar(value="CPF")
        ttk.Radiobutton(search_frame, text="CPF", variable=self.nova_consulta_search_type_var, value="CPF",
                        style='TRadiobutton').pack(side="left", padx=5)
        ttk.Radiobutton(search_frame, text="Nome", variable=self.nova_consulta_search_type_var, value="Nome",
                        style='TRadiobutton').pack(side="left", padx=5)
        self.nova_consulta_search_entry = ttk.Entry(search_frame, width=30)
        self.nova_consulta_search_entry.pack(side="left", padx=5, fill="x", expand=True)
        search_button = ttk.Button(search_frame, text="Buscar", command=self.search_patient_for_appointment,
                                   style='TButton')
        search_button.pack(side="left", padx=5)
        ttk.Label(main_frame, text="Selecione o paciente:", style='TLabel').grid(row=2, column=0, columnspan=2,
                                                                                 sticky="w", pady=(10, 5))
        self.nova_consulta_patients_tree = ttk.Treeview(main_frame, columns=("ID", "Nome", "CPF"), show="headings",
                                                        height=5)
        self.nova_consulta_patients_tree.heading("ID", text="ID")
        self.nova_consulta_patients_tree.heading("Nome", text="Nome Completo")
        self.nova_consulta_patients_tree.heading("CPF", text="CPF")
        self.nova_consulta_patients_tree.column("ID", width=50, stretch=tk.NO)
        self.nova_consulta_patients_tree.column("Nome", width=300, stretch=tk.YES)
        self.nova_consulta_patients_tree.column("CPF", width=150, stretch=tk.NO)
        self.nova_consulta_patients_tree.grid(row=3, column=0, columnspan=2, sticky="ew", pady=5)
        self.nova_consulta_patients_tree.bind('<<TreeviewSelect>>', self.on_patient_select_for_appointment)
        self.nova_consulta_selected_patient_label = ttk.Label(main_frame, text="Paciente Selecionado: Nenhum",
                                                              style='TLabel', foreground="blue",
                                                              font=("Arial", 12, "bold"))
        self.nova_consulta_selected_patient_label.grid(row=4, column=0, columnspan=2, sticky="w", pady=(5, 10))
        self.nova_consulta_selected_patient_id = None
        now = datetime.now()
        date_str = now.strftime('%d/%m/%Y')
        time_str = now.strftime('%H:%M')
        date_time_frame = ttk.Frame(main_frame, style='TFrame')
        date_time_frame.grid(row=5, column=0, columnspan=2, sticky="ew", pady=5)
        ttk.Label(date_time_frame, text="Data:", style='TLabel').pack(side="left", padx=(0, 5))
        self.consulta_date_entry = ttk.Entry(date_time_frame, width=15)
        self.consulta_date_entry.insert(0, date_str)
        self.consulta_date_entry.pack(side="left", padx=(0, 20))
        ttk.Label(date_time_frame, text="Hora:", style='TLabel').pack(side="left", padx=(0, 5))
        self.consulta_time_entry = ttk.Entry(date_time_frame, width=10)
        self.consulta_time_entry.insert(0, time_str)
        self.consulta_time_entry.pack(side="left")
        ttk.Label(main_frame, text="Descrição da Consulta:", style='TLabel').grid(row=6, column=0, sticky="nw", pady=2)
        self.consulta_descricao_text = tk.Text(main_frame, width=50, height=10)
        self.consulta_descricao_text.grid(row=6, column=1, sticky="ew", pady=2)
        save_button = ttk.Button(main_frame, text="Salvar Consulta", command=self.save_new_appointment, style='TButton')
        save_button.grid(row=7, column=0, columnspan=2, pady=15)

    def search_patient_for_appointment(self):
        search_type = self.nova_consulta_search_type_var.get()
        search_value = self.nova_consulta_search_entry.get().strip()
        if not search_value:
            messagebox.showwarning("Aviso", "Por favor, digite um valor para a busca.")
            return
        if search_type == "CPF":
            search_value = search_value.replace('.', '').replace('-', '')
            if not self.validate_cpf(search_value):
                messagebox.showerror("Erro de Validação", "CPF inválido.")
                return
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            try:
                self.clear_nova_consulta_tree()
                if search_type == "CPF":
                    query = "SELECT id, nome_completo, cpf FROM pacientes WHERE cpf = %s"
                    cursor.execute(query, (search_value,))
                else:
                    query = "SELECT id, nome_completo, cpf FROM pacientes WHERE nome_completo LIKE %s"
                    cursor.execute(query, (f"%{search_value}%",))
                results = cursor.fetchall()
                if results:
                    for row in results:
                        self.nova_consulta_patients_tree.insert("", "end", values=(row[0], row[1], row[2]))
                else:
                    messagebox.showwarning("Não Encontrado", "Nenhum paciente encontrado com os critérios de busca.")
            except Exception as e:
                messagebox.showerror("Erro", f"Erro ao buscar paciente: {e}")
            finally:
                if 'cursor' in locals() and cursor:
                    cursor.close()
                close_db_connection(conn)

    def on_patient_select_for_appointment(self, event):
        selected_item = self.nova_consulta_patients_tree.selection()
        if selected_item:
            values = self.nova_consulta_patients_tree.item(selected_item, 'values')
            self.nova_consulta_selected_patient_id = values[0]
            self.nova_consulta_selected_patient_label.config(
                text=f"Paciente Selecionado: {values[1]} (CPF: {values[2]})")
        else:
            self.nova_consulta_selected_patient_id = None
            self.nova_consulta_selected_patient_label.config(text="Paciente Selecionado: Nenhum")

    def clear_nova_consulta_tree(self):
        for item in self.nova_consulta_patients_tree.get_children():
            self.nova_consulta_patients_tree.delete(item)

    def save_new_appointment(self):
        if not self.nova_consulta_selected_patient_id:
            messagebox.showerror("Erro", "Selecione um paciente antes de salvar a consulta.")
            return
        date_str = self.consulta_date_entry.get().strip()
        time_str = self.consulta_time_entry.get().strip()
        descricao = self.consulta_descricao_text.get("1.0", tk.END).strip()
        if not date_str or not time_str:
            messagebox.showerror("Erro de Validação", "Por favor, preencha a data e hora da consulta.")
            return
        data_hora_str = f"{date_str} {time_str}"
        try:
            data_hora = datetime.strptime(data_hora_str, '%d/%m/%Y %H:%M')
        except ValueError:
            messagebox.showerror("Erro de Validação", "Formato de data/hora inválido. Use DD/MM/AAAA e HH:MM.")
            return
        if not descricao:
            if not messagebox.askyesno("Aviso", "A descrição da consulta está vazia. Deseja continuar?"):
                return
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            try:
                query = "INSERT INTO consultas (id_paciente, data_hora, descricao) VALUES (%s, %s, %s)"
                cursor.execute(query, (self.nova_consulta_selected_patient_id, data_hora, descricao))
                conn.commit()
                messagebox.showinfo("Sucesso", "Consulta agendada com sucesso!")
                self.nova_consulta_search_entry.delete(0, tk.END)
                self.consulta_descricao_text.delete("1.0", tk.END)
                self.nova_consulta_selected_patient_label.config(text="Paciente Selecionado: Nenhum")
                self.nova_consulta_selected_patient_id = None
                self.clear_nova_consulta_tree()
                now = datetime.now()
                self.consulta_date_entry.delete(0, tk.END)
                self.consulta_date_entry.insert(0, now.strftime('%d/%m/%Y'))
                self.consulta_time_entry.delete(0, tk.END)
                self.consulta_time_entry.insert(0, now.strftime('%H:%M'))
            except Exception as e:
                messagebox.showerror("Erro", f"Erro ao salvar consulta: {e}")
            finally:
                if 'cursor' in locals() and cursor:
                    cursor.close()
                close_db_connection(conn)

    def create_historico_consultas_tab(self, parent_frame):
        main_frame = ttk.Frame(parent_frame, padding="10", style='TFrame')
        main_frame.pack(expand=True, fill="both")
        main_frame.columnconfigure(0, weight=1)
        ttk.Label(main_frame, text="Histórico de Consultas", font=("Arial", 16, "bold"), style='TLabel').pack(pady=10)
        search_patient_frame = ttk.Frame(main_frame, style='TFrame')
        search_patient_frame.pack(pady=5, fill="x")
        ttk.Label(search_patient_frame, text="Buscar paciente por:", style='TLabel').pack(side="left", padx=5)
        self.history_search_type_var = tk.StringVar(value="CPF")
        ttk.Radiobutton(search_patient_frame, text="CPF", variable=self.history_search_type_var, value="CPF",
                        style='TRadiobutton').pack(side="left", padx=5)
        ttk.Radiobutton(search_patient_frame, text="Nome", variable=self.history_search_type_var, value="Nome",
                        style='TRadiobutton').pack(side="left", padx=5)
        self.history_search_entry = ttk.Entry(search_patient_frame, width=30)
        self.history_search_entry.pack(side="left", padx=5, fill="x", expand=True)
        search_button = ttk.Button(search_patient_frame, text="Buscar Paciente",
                                   command=self.search_patient_for_history, style='TButton')
        search_button.pack(side="left", padx=5)
        ttk.Label(main_frame, text="Selecione o paciente:", style='TLabel').pack(pady=(10, 5), anchor="w")
        patient_columns = ("ID", "Nome", "CPF")
        self.history_patient_tree = ttk.Treeview(main_frame, columns=patient_columns, show="headings", height=5)
        self.history_patient_tree.heading("ID", text="ID")
        self.history_patient_tree.heading("Nome", text="Nome Completo")
        self.history_patient_tree.heading("CPF", text="CPF")
        self.history_patient_tree.column("ID", width=50, stretch=tk.NO)
        self.history_patient_tree.column("Nome", width=300, stretch=tk.YES)
        self.history_patient_tree.column("CPF", width=150, stretch=tk.NO)
        self.history_patient_tree.pack(fill="x", pady=5)
        self.history_patient_tree.bind('<<TreeviewSelect>>', self.on_patient_select_for_history)
        self.history_selected_patient_label = ttk.Label(main_frame, text="Paciente Selecionado:", style='TLabel',
                                                        font=("Arial", 12, "bold"))
        self.history_selected_patient_label.pack(pady=(10, 5), anchor="w")
        self.history_patient_id = None
        self.history_patient_name = None
        ttk.Label(main_frame, text="Consultas do Paciente:", style='TLabel').pack(pady=(5, 5), anchor="w")
        columns = ("ID", "Data e Hora", "Descrição")
        self.history_treeview = ttk.Treeview(main_frame, columns=columns, show="headings", style='Treeview')
        self.history_treeview.heading("ID", text="ID", anchor="w")
        self.history_treeview.heading("Data e Hora", text="Data e Hora", anchor="w")
        self.history_treeview.heading("Descrição", text="Descrição", anchor="w")
        self.history_treeview.column("ID", width=50, stretch=tk.NO)
        self.history_treeview.column("Data e Hora", width=150, stretch=tk.NO)
        self.history_treeview.column("Descrição", width=500, stretch=tk.YES)
        history_scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=self.history_treeview.yview)
        self.history_treeview.configure(yscrollcommand=history_scrollbar.set)
        self.history_treeview.pack(side="left", fill="both", expand=True)
        history_scrollbar.pack(side="right", fill="y")
        action_buttons_frame = ttk.Frame(main_frame, style='TFrame')
        action_buttons_frame.pack(pady=10)
        self.view_appointment_button = ttk.Button(action_buttons_frame, text="Visualizar Consulta",
                                                  command=self.view_appointment, state=tk.DISABLED, style='TButton')
        self.view_appointment_button.pack(side="left", padx=5)
        self.print_selected_appointment_button = ttk.Button(action_buttons_frame, text="Salvar Selecionada",
                                                            command=self.save_selected_appointment_pdf,
                                                            state=tk.DISABLED, style='TButton')
        self.print_selected_appointment_button.pack(side="left", padx=5)
        self.print_all_appointments_button = ttk.Button(action_buttons_frame, text="Salvar Todas",
                                                        command=self.save_all_appointments_pdf, state=tk.DISABLED,
                                                        style='TButton')
        self.print_all_appointments_button.pack(side="left", padx=5)
        self.delete_appointment_button = ttk.Button(action_buttons_frame, text="Deletar Consulta",
                                                    command=self.delete_appointment, state=tk.DISABLED, style='TButton')
        self.delete_appointment_button.pack(side="left", padx=5)
        self.history_treeview.bind('<<TreeviewSelect>>', self.on_appointment_select)

    def search_patient_for_history(self):
        search_type = self.history_search_type_var.get()
        search_value = self.history_search_entry.get().strip()
        if not search_value:
            messagebox.showwarning("Aviso", "Por favor, digite um valor para a busca.")
            return
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            try:
                self.clear_history_patient_tree()
                self.clear_history_treeview()
                self.history_selected_patient_label.config(text="Paciente Selecionado:")
                self.history_patient_id = None
                self.history_patient_name = None
                self.on_appointment_select(None)
                self.print_all_appointments_button.config(state=tk.DISABLED)
                if search_type == "CPF":
                    search_value = search_value.replace('.', '').replace('-', '')
                    if not self.validate_cpf(search_value):
                        messagebox.showerror("Erro de Validação", "CPF inválido.")
                        return
                    query = "SELECT id, nome_completo, cpf FROM pacientes WHERE cpf = %s"
                    cursor.execute(query, (search_value,))
                else:
                    query = "SELECT id, nome_completo, cpf FROM pacientes WHERE nome_completo LIKE %s"
                    cursor.execute(query, (f"%{search_value}%",))
                results = cursor.fetchall()
                if results:
                    for row in results:
                        self.history_patient_tree.insert("", "end", values=(row[0], row[1], row[2]))
                else:
                    messagebox.showwarning("Não Encontrado", "Nenhum paciente encontrado com os critérios de busca.")
            except Exception as e:
                messagebox.showerror("Erro", f"Erro ao buscar paciente: {e}")
            finally:
                if 'cursor' in locals() and cursor:
                    cursor.close()
                close_db_connection(conn)

    def on_patient_select_for_history(self, event):
        selected_item = self.history_patient_tree.selection()
        if selected_item:
            values = self.history_patient_tree.item(selected_item, 'values')
            self.history_patient_id = values[0]
            self.history_patient_name = values[1]
            self.history_selected_patient_label.config(
                text=f"Paciente Selecionado: {self.history_patient_name} (CPF: {values[2]})")
            self.load_history_by_patient_id()
        else:
            self.history_patient_id = None
            self.history_patient_name = None
            self.history_selected_patient_label.config(text="Paciente Selecionado:")
            self.clear_history_treeview()
            self.on_appointment_select(None)
            self.print_all_appointments_button.config(state=tk.DISABLED)

    def load_history_by_patient_id(self):
        if not self.history_patient_id:
            self.clear_history_treeview()
            return
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            try:
                query_history = "SELECT id, data_hora, descricao FROM consultas WHERE id_paciente = %s ORDER BY data_hora DESC"
                cursor.execute(query_history, (self.history_patient_id,))
                history_results = cursor.fetchall()
                self.clear_history_treeview()
                if not history_results:
                    self.history_treeview.insert("", "end", values=("", "Nenhuma consulta encontrada.", ""))
                    self.print_all_appointments_button.config(state=tk.DISABLED)
                else:
                    for row in history_results:
                        consulta_id, data_hora, descricao = row
                        data_hora_str = data_hora.strftime('%d/%m/%Y %H:%M') if data_hora else ""
                        self.history_treeview.insert("", "end", values=(consulta_id, data_hora_str, descricao))
                    self.print_all_appointments_button.config(state=tk.NORMAL)
                self.on_appointment_select(None)
            except Exception as e:
                messagebox.showerror("Erro", f"Erro ao buscar histórico: {e}")
            finally:
                if 'cursor' in locals() and cursor:
                    cursor.close()
                close_db_connection(conn)

    def on_appointment_select(self, event):
        selected_item = self.history_treeview.selection()
        if selected_item:
            appointment_id = self.history_treeview.item(selected_item, 'values')[0]
            if appointment_id:
                self.view_appointment_button.config(state=tk.NORMAL)
                self.print_selected_appointment_button.config(state=tk.NORMAL)
                self.delete_appointment_button.config(state=tk.NORMAL)
            else:
                self.view_appointment_button.config(state=tk.DISABLED)
                self.print_selected_appointment_button.config(state=tk.DISABLED)
                self.delete_appointment_button.config(state=tk.DISABLED)
        else:
            self.view_appointment_button.config(state=tk.DISABLED)
            self.print_selected_appointment_button.config(state=tk.DISABLED)
            self.delete_appointment_button.config(state=tk.DISABLED)

    def clear_history_patient_tree(self):
        for item in self.history_patient_tree.get_children():
            self.history_patient_tree.delete(item)

    def clear_history_treeview(self):
        for item in self.history_treeview.get_children():
            self.history_treeview.delete(item)

    def delete_appointment(self):
        selected_item = self.history_treeview.selection()
        if not selected_item:
            messagebox.showwarning("Aviso", "Selecione uma consulta para deletar.")
            return
        appointment_id = self.history_treeview.item(selected_item, 'values')[0]
        if appointment_id == "":
            return
        if messagebox.askyesno("Confirmar Exclusão",
                               f"Tem certeza que deseja deletar a consulta de ID {appointment_id}?"):
            conn = get_db_connection()
            if conn:
                cursor = conn.cursor()
                try:
                    query = "DELETE FROM consultas WHERE id = %s"
                    cursor.execute(query, (appointment_id,))
                    conn.commit()
                    messagebox.showinfo("Sucesso", "Consulta deletada com sucesso.")
                    self.load_history_by_patient_id()
                except Exception as e:
                    messagebox.showerror("Erro", f"Erro ao deletar consulta: {e}")
                finally:
                    if 'cursor' in locals() and cursor:
                        cursor.close()
                    close_db_connection(conn)

    def view_appointment(self):
        selected_item = self.history_treeview.selection()
        if not selected_item:
            messagebox.showwarning("Aviso", "Selecione uma consulta para visualizar.")
            return
        item_values = self.history_treeview.item(selected_item, 'values')
        appointment_id = item_values[0]
        appointment_datetime_str = item_values[1]
        appointment_description = item_values[2]
        if not appointment_id:
            return
        view_window = tk.Toplevel(self.root)
        view_window.title("Visualizar Consulta")
        view_window.geometry("600x400")
        view_window.configure(bg="pink")
        main_frame = ttk.Frame(view_window, padding="10", style='TFrame')
        main_frame.pack(expand=True, fill="both")
        ttk.Label(main_frame, text="Detalhes da Consulta", font=("Arial", 16, "bold"), style='TLabel').pack(pady=10)
        ttk.Label(main_frame, text=f"Paciente: {self.history_patient_name}", style='TLabel').pack(anchor="w")
        ttk.Label(main_frame, text=f"Data e Hora: {appointment_datetime_str}", style='TLabel').pack(anchor="w")
        ttk.Label(main_frame, text="Descrição:", style='TLabel').pack(anchor="w", pady=(10, 2))
        description_text = tk.Text(main_frame, wrap=tk.WORD, height=15)
        description_text.insert(tk.END, appointment_description)
        description_text.config(state=tk.DISABLED)
        description_text.pack(expand=True, fill="both", pady=(0, 10))

    def _get_patient_data_for_pdf(self):
        if not self.history_patient_id:
            return None
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            try:
                query = "SELECT nome_completo, data_nascimento, cpf, telefone FROM pacientes WHERE id = %s"
                cursor.execute(query, (self.history_patient_id,))
                result = cursor.fetchone()
                if result:
                    nome_completo, data_nascimento, cpf, telefone = result
                    data_nascimento_str = data_nascimento.strftime('%d/%m/%Y') if isinstance(data_nascimento,
                                                                                             date) else ''
                    return {
                        "nome": nome_completo,
                        "data_nascimento": data_nascimento_str,
                        "cpf": cpf,
                        "telefone": telefone
                    }
            except Exception as e:
                messagebox.showerror("Erro ao buscar dados do paciente", f"Ocorreu um erro: {e}")
            finally:
                if 'cursor' in locals() and cursor:
                    cursor.close()
                close_db_connection(conn)
        return None

    def save_selected_appointment_pdf(self):
        selected_item = self.history_treeview.selection()
        if not selected_item:
            messagebox.showwarning("Aviso", "Selecione uma consulta para salvar.")
            return
        item_values = self.history_treeview.item(selected_item, 'values')
        appointment_id = item_values[0]
        appointment_datetime_str = item_values[1]
        appointment_description = item_values[2]
        if not appointment_id:
            return
        patient_data = self._get_patient_data_for_pdf()
        if not patient_data:
            return
        file_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            title=f"Salvar PDF da Consulta {appointment_id}"
        )
        if not file_path:
            return
        try:
            doc = SimpleDocTemplate(file_path, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=3 * cm,
                                    bottomMargin=2 * cm)
            styles = getSampleStyleSheet()
            story = []
            logo_path = self.logo_print_path
            if os.path.exists(logo_path):
                try:
                    img = ReportLabImage(logo_path, width=4 * cm, height=4 * cm)
                    img.hAlign = 'RIGHT'
                    story.append(img)
                except Exception as e:
                    print(f"Erro ao adicionar logo ao PDF: {e}")
            story.append(Spacer(1, 0.5 * cm))
            story.append(Paragraph("<font size=16><b>Relatório de Consulta</b></font>", styles['Title']))
            story.append(Spacer(1, 0.5 * cm))
            story.append(Paragraph(f"<b>Paciente:</b> {patient_data['nome']}", styles['Normal']))
            story.append(Paragraph(f"<b>CPF:</b> {patient_data['cpf']}", styles['Normal']))
            story.append(Paragraph(f"<b>Telefone:</b> {patient_data['telefone']}", styles['Normal']))
            story.append(Spacer(1, 0.5 * cm))
            desc_style = ParagraphStyle('desc_style', parent=styles['Normal'], fontSize=12, leading=15, wordWrap='CJK')
            story.append(Paragraph(f"<b>Data e Hora da Consulta:</b> {appointment_datetime_str}", styles['Normal']))
            story.append(Spacer(1, 0.5 * cm))
            story.append(Paragraph("<b>Descrição da Consulta:</b>", styles['Normal']))
            story.append(Spacer(1, 0.2 * cm))
            story.append(Paragraph(appointment_description.replace('\n', '<br/>'), desc_style))
            doc.build(story)
            messagebox.showinfo("Sucesso", f"Relatório de consulta salvo com sucesso em:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Erro ao Salvar PDF", f"Ocorreu um erro: {e}")

    def save_all_appointments_pdf(self):
        if not self.history_patient_id:
            messagebox.showwarning("Aviso", "Nenhum paciente selecionado para salvar.")
            return
        patient_data = self._get_patient_data_for_pdf()
        if not patient_data:
            return
        file_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            title=f"Salvar Histórico Completo de Consultas de {patient_data['nome']}"
        )
        if not file_path:
            return
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            try:
                query = "SELECT data_hora, descricao FROM consultas WHERE id_paciente = %s ORDER BY data_hora DESC"
                cursor.execute(query, (self.history_patient_id,))
                all_appointments = cursor.fetchall()
                if not all_appointments:
                    messagebox.showwarning("Aviso", "Não há consultas para este paciente para salvar.")
                    return
                doc = SimpleDocTemplate(file_path, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=3 * cm,
                                        bottomMargin=2 * cm)
                styles = getSampleStyleSheet()
                desc_style = ParagraphStyle('desc_style', parent=styles['Normal'], fontSize=12, leading=15,
                                            wordWrap='CJK')
                story = []
                logo_path = self.logo_print_path
                if os.path.exists(logo_path):
                    try:
                        img = ReportLabImage(logo_path, width=4 * cm, height=4 * cm)
                        img.hAlign = 'RIGHT'
                        story.append(img)
                    except Exception as e:
                        print(f"Erro ao adicionar logo ao PDF: {e}")
                story.append(Spacer(1, 0.5 * cm))
                story.append(Paragraph(f"<font size=16><b>Histórico de Consultas</b></font>", styles['Title']))
                story.append(Spacer(1, 0.5 * cm))
                story.append(Paragraph(f"<b>Paciente:</b> {patient_data['nome']}", styles['Normal']))
                story.append(Paragraph(f"<b>CPF:</b> {patient_data['cpf']}", styles['Normal']))
                story.append(Paragraph(f"<b>Telefone:</b> {patient_data['telefone']}", styles['Normal']))
                story.append(Spacer(1, 1 * cm))
                for i, (data_hora, descricao) in enumerate(all_appointments):
                    data_hora_str = data_hora.strftime('%d/%m/%Y %H:%M') if data_hora else ""
                    story.append(Paragraph(f"<font size=14><b>Consulta {len(all_appointments) - i}</b></font>",
                                           styles['Normal']))
                    story.append(Paragraph(f"<b>Data e Hora:</b> {data_hora_str}", styles['Normal']))
                    story.append(Spacer(1, 0.2 * cm))
                    story.append(Paragraph("<b>Descrição:</b>", styles['Normal']))
                    story.append(Paragraph(descricao.replace('\n', '<br/>'), desc_style))
                    if i < len(all_appointments) - 1:
                        story.append(Spacer(1, 1 * cm))
                        story.append(HRFlowable())
                        story.append(Spacer(1, 1 * cm))
                doc.build(story)
                messagebox.showinfo("Sucesso", f"Histórico de consultas salvo com sucesso em:\n{file_path}")
            except Exception as e:
                messagebox.showerror("Erro ao Salvar PDF", f"Ocorreu um erro: {e}")
            finally:
                if 'cursor' in locals() and cursor:
                    cursor.close()
                close_db_connection(conn)

    def create_gerenciar_usuarios_tab(self, parent_frame):
        main_frame = ttk.Frame(parent_frame, padding="10", style='TFrame')
        main_frame.pack(expand=True, fill="both")
        ttk.Label(main_frame, text="Gerenciar Usuários", font=("Arial", 16, "bold"), style='TLabel').pack(pady=10)
        button_frame = ttk.Frame(main_frame, style='TFrame')
        button_frame.pack(pady=10, fill="x")
        ttk.Button(button_frame, text="Adicionar Usuário", command=self.open_add_user_window, style='TButton').pack(
            side="left", padx=5)
        ttk.Button(button_frame, text="Editar Usuário", command=self.open_edit_user_window, style='TButton').pack(
            side="left", padx=5)
        ttk.Button(button_frame, text="Remover Usuário", command=self.delete_user, style='TButton').pack(side="left",
                                                                                                         padx=5)
        columns = ("ID", "Usuário", "Função")
        self.users_treeview = ttk.Treeview(main_frame, columns=columns, show="headings", style='Treeview')
        self.users_treeview.heading("ID", text="ID")
        self.users_treeview.heading("Usuário", text="Usuário")
        self.users_treeview.heading("Função", text="Função")
        self.users_treeview.column("ID", width=50, stretch=tk.NO)
        self.users_treeview.column("Usuário", width=200, stretch=tk.YES)
        self.users_treeview.column("Função", width=150, stretch=tk.NO)
        scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=self.users_treeview.yview)
        self.users_treeview.configure(yscrollcommand=scrollbar.set)
        self.users_treeview.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.load_users_to_treeview()

    def load_users_to_treeview(self):
        for item in self.users_treeview.get_children():
            self.users_treeview.delete(item)
        users_data = load_all_users()
        for user in users_data:
            self.users_treeview.insert("", tk.END, values=user)

    def open_add_user_window(self):
        add_window = tk.Toplevel(self.root)
        add_window.title("Adicionar Novo Usuário")
        add_window.geometry("400x300")
        add_window.configure(bg="pink")
        main_frame = ttk.Frame(add_window, padding="10", style='TFrame')
        main_frame.pack(expand=True, fill="both")
        main_frame.columnconfigure(1, weight=1)
        ttk.Label(main_frame, text="Nome de Usuário:", style='TLabel').grid(row=0, column=0, sticky="w", pady=5)
        username_entry = ttk.Entry(main_frame)
        username_entry.grid(row=0, column=1, sticky="ew", pady=5)
        ttk.Label(main_frame, text="Senha:", style='TLabel').grid(row=1, column=0, sticky="w", pady=5)
        password_entry = ttk.Entry(main_frame, show="*")
        password_entry.grid(row=1, column=1, sticky="ew", pady=5)
        ttk.Label(main_frame, text="Confirmar Senha:", style='TLabel').grid(row=2, column=0, sticky="w", pady=5)
        confirm_password_entry = ttk.Entry(main_frame, show="*")
        confirm_password_entry.grid(row=2, column=1, sticky="ew", pady=5)
        ttk.Label(main_frame, text="Perfil:", style='TLabel').grid(row=3, column=0, sticky="w", pady=5)
        roles = ['user']
        if self.user_role == 'super_admin':
            roles.append('admin')
            roles.append('super_admin')
        role_combobox = ttk.Combobox(main_frame, values=roles, state="readonly")
        role_combobox.grid(row=3, column=1, sticky="ew", pady=5)
        role_combobox.set('user')
        save_button = ttk.Button(main_frame, text="Salvar",
                                 command=lambda: self.save_new_user(
                                     add_window, username_entry.get(),
                                     password_entry.get(),
                                     confirm_password_entry.get(),
                                     role_combobox.get()
                                 ), style='TButton')
        save_button.grid(row=4, column=0, columnspan=2, pady=15)

    def save_new_user(self, window, username, password, confirm_password, role):
        if not username or not password or not confirm_password or not role:
            messagebox.showerror("Erro de Validação", "Todos os campos são obrigatórios.")
            return
        if password != confirm_password:
            messagebox.showerror("Erro de Validação", "As senhas não coincidem.")
            return
        success, message = add_new_user(username, password, role, self.user_role)
        if success:
            messagebox.showinfo("Sucesso", message)
            self.load_users_to_treeview()
            window.destroy()
        else:
            messagebox.showerror("Erro", message)

    def open_edit_user_window(self):
        selected_item = self.users_treeview.selection()
        if not selected_item:
            messagebox.showwarning("Aviso", "Selecione um usuário para editar.")
            return
        item_data = self.users_treeview.item(selected_item, 'values')
        user_id = item_data[0]
        username = item_data[1]
        selected_user_role = item_data[2]
        if self.user_role == 'admin' and selected_user_role == 'super_admin':
            messagebox.showerror("Permissão Negada", "Um usuário 'admin' não pode editar um 'super_admin'.")
            return
        edit_window = tk.Toplevel(self.root)
        edit_window.title(f"Editar Usuário: {username}")
        edit_window.geometry("400x300")
        edit_window.configure(bg="pink")
        main_frame = ttk.Frame(edit_window, padding="10", style='TFrame')
        main_frame.pack(expand=True, fill="both")
        main_frame.columnconfigure(1, weight=1)
        ttk.Label(main_frame, text="Nome de Usuário:", style='TLabel').grid(row=0, column=0, sticky="w", pady=5)
        username_entry = ttk.Entry(main_frame)
        username_entry.insert(0, username)
        username_entry.grid(row=0, column=1, sticky="ew", pady=5)
        ttk.Label(main_frame, text="Nova Senha:", style='TLabel').grid(row=1, column=0, sticky="w", pady=5)
        password_entry = ttk.Entry(main_frame, show="*")
        password_entry.grid(row=1, column=1, sticky="ew", pady=5)
        ttk.Label(main_frame, text="Confirmar Nova Senha:", style='TLabel').grid(row=2, column=0, sticky="w", pady=5)
        confirm_password_entry = ttk.Entry(main_frame, show="*")
        confirm_password_entry.grid(row=2, column=1, sticky="ew", pady=5)
        ttk.Label(main_frame, text="Perfil:", style='TLabel').grid(row=3, column=0, sticky="w", pady=5)
        roles = []
        if self.user_role == 'super_admin':
            roles = ['user', 'admin', 'super_admin']
        elif self.user_role == 'admin':
            roles = ['user', 'admin']
            if selected_user_role == 'super_admin':
                pass
            elif selected_user_role == 'user':
                roles = ['user']
        else:
            roles = ['user', 'admin']
        role_combobox = ttk.Combobox(main_frame, values=roles, state="readonly")
        role_combobox.grid(row=3, column=1, sticky="ew", pady=5)
        role_combobox.set(selected_user_role)
        save_button = ttk.Button(main_frame, text="Salvar Alterações",
                                 command=lambda: self.save_edited_user(
                                     edit_window, user_id,
                                     username_entry.get(),
                                     password_entry.get(),
                                     confirm_password_entry.get(),
                                     role_combobox.get()
                                 ), style='TButton')
        save_button.grid(row=4, column=0, columnspan=2, pady=15)

    def save_edited_user(self, window, user_id, new_username, new_password, confirm_password, new_role):
        if new_password and new_password != confirm_password:
            messagebox.showerror("Erro de Validação", "As novas senhas não coincidem.")
            return
        success, message = update_user_in_db(user_id, new_username, new_password, new_role, self.user_role)
        if success:
            messagebox.showinfo("Sucesso", message)
            self.load_users_to_treeview()
            window.destroy()
        else:
            messagebox.showerror("Erro", message)

    def delete_user(self):
        selected_item = self.users_treeview.selection()
        if not selected_item:
            messagebox.showwarning("Aviso", "Selecione um usuário para remover.")
            return
        item_data = self.users_treeview.item(selected_item, 'values')
        user_id = item_data[0]
        username = item_data[1]
        if messagebox.askyesno("Confirmar Exclusão", f"Tem certeza que deseja remover o usuário '{username}'?"):
            success, message = delete_user_from_db(user_id, self.user_role)
            if success:
                messagebox.showinfo("Sucesso", message)
                self.load_users_to_treeview()
            else:
                messagebox.showerror("Erro", message)

    def create_menu_programador_tab(self, parent_frame):
        main_frame = ttk.Frame(parent_frame, padding="10", style='TFrame')
        main_frame.pack(expand=True, fill="both")

        ttk.Label(main_frame, text="Menu Programador", font=("Arial", 16, "bold"), style='TLabel').pack(pady=10)
        ttk.Label(main_frame, text="Apenas para usuários 'super_admin'.", style='TLabel',
                  font=("Arial", 10, "italic")).pack(pady=(0, 10))

        action_frame = ttk.Frame(main_frame, style='TFrame')
        action_frame.pack(pady=10)

        ttk.Button(action_frame, text="Backup e Restauração Manual", command=self.open_backup_restore_window,
                   style='TButton').pack(side="left", padx=10, ipadx=10, ipady=5)
        ttk.Button(action_frame, text="Gerenciar Tabelas de Sistema", command=self.open_manage_system_data_window,
                   style='TButton').pack(side="left", padx=10, ipadx=10, ipady=5)

        ttk.Separator(main_frame, orient='horizontal').pack(fill='x', pady=15, padx=20)

        settings_frame = ttk.Frame(main_frame, style='TFrame')
        settings_frame.pack(pady=10, fill='x', padx=20)

        ttk.Label(settings_frame, text="Configurações Gerais", font=("Arial", 12, "bold"), style='TLabel').pack(pady=5)

        auto_backup_check = ttk.Checkbutton(
            settings_frame,
            text="Habilitar backup automático ao fechar o sistema",
            variable=self.auto_backup_var,
            command=self.toggle_auto_backup,
            style='TCheckbutton'
        )
        auto_backup_check.pack(pady=5, anchor='w')

        ttk.Button(settings_frame, text="Selecionar Pasta para Backup ao Sair", command=self.set_auto_backup_path,
                   style='TButton').pack(pady=5, anchor='w', ipady=2)

    def toggle_auto_backup(self):
        self.config['auto_backup_on_exit'] = self.auto_backup_var.get()
        self.save_config()
        status = "habilitado" if self.auto_backup_var.get() else "desabilitado"
        messagebox.showinfo("Configuração Salva", f"Backup automático ao sair foi {status}.")

    def set_auto_backup_path(self):
        path = filedialog.askdirectory(title="Selecione uma pasta para salvar os backups automáticos")
        if path:
            self.auto_backup_path = path
            self.config['auto_backup_path'] = path
            self.save_config()
            messagebox.showinfo("Configuração Salva", f"A pasta de backup automático foi definida como:\n{path}")

    def open_backup_restore_window(self):
        backup_restore_window = tk.Toplevel(self.root)
        backup_restore_window.title("Backup e Restauração Manual")
        backup_restore_window.geometry("500x250")
        backup_restore_window.configure(bg="pink")
        backup_restore_window.transient(self.root)
        backup_restore_window.grab_set()
        main_frame = ttk.Frame(backup_restore_window, padding="10", style='TFrame')
        main_frame.pack(expand=True, fill="both")
        ttk.Label(main_frame, text="Backup e Restauração Manual", font=("Arial", 14, "bold"), style='TLabel').pack(
            pady=10)
        ttk.Label(main_frame, text="Crie um arquivo de backup (.sql) para salvar todos os dados.",
                  style='TLabel').pack()
        ttk.Button(main_frame, text="Fazer Backup Agora", command=self.handle_backup_action, style='TButton').pack(
            pady=(5, 15),
            ipadx=10,
            ipady=5)
        ttk.Label(main_frame, text="--- Atenção: A restauração apaga todos os dados atuais! ---", style='TLabel',
                  foreground='red').pack(pady=10)
        ttk.Label(main_frame, text="Restaure os dados a partir de um arquivo .sql salvo anteriormente.",
                  style='TLabel').pack()
        ttk.Button(main_frame, text="Restaurar de um Backup", command=self.handle_restore_action, style='TButton').pack(
            pady=5,
            ipadx=10,
            ipady=5)

    def open_manage_system_data_window(self):
        manage_window = tk.Toplevel(self.root)
        manage_window.title("Gerenciar Tabelas de Sistema")
        manage_window.geometry("800x600")
        manage_window.configure(bg="pink")
        main_frame = ttk.Frame(manage_window, padding="10", style='TFrame')
        main_frame.pack(expand=True, fill="both")
        self.notebook_system_data = ttk.Notebook(main_frame)
        self.notebook_system_data.pack(expand=True, fill="both")
        especialidades_frame = ttk.Frame(self.notebook_system_data, style='TFrame')
        self.notebook_system_data.add(especialidades_frame, text="Especialidades")
        self.create_specialty_tab(especialidades_frame)
        bairros_frame = ttk.Frame(self.notebook_system_data, style='TFrame')
        self.notebook_system_data.add(bairros_frame, text="Bairros")
        self.create_bairro_tab(bairros_frame)

    def create_specialty_tab(self, parent_frame):
        main_frame = ttk.Frame(parent_frame, padding="10", style='TFrame')
        main_frame.pack(expand=True, fill="both")
        ttk.Label(main_frame, text="Gerenciar Especialidades", font=("Arial", 14, "bold"), style='TLabel').pack(pady=10)
        input_frame = ttk.Frame(main_frame, style='TFrame')
        input_frame.pack(fill="x", pady=5)
        ttk.Label(input_frame, text="Nome da Especialidade:", style='TLabel').pack(side="left", padx=5)
        self.specialty_entry = ttk.Entry(input_frame)
        self.specialty_entry.pack(side="left", padx=5, expand=True, fill="x")
        action_button_frame = ttk.Frame(main_frame, style='TFrame')
        action_button_frame.pack(pady=10)
        ttk.Button(action_button_frame, text="Adicionar", command=self.add_new_specialty, style='TButton').pack(
            side="left", padx=5)
        ttk.Button(action_button_frame, text="Remover Selecionada", command=self.delete_selected_specialty,
                   style='TButton').pack(side="left", padx=5)
        columns = ("Especialidade",)
        self.specialty_treeview = ttk.Treeview(main_frame, columns=columns, show="headings", style='Treeview')
        self.specialty_treeview.heading("Especialidade", text="Especialidade")
        self.specialty_treeview.column("Especialidade", width=400, stretch=tk.YES)
        scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=self.specialty_treeview.yview)
        self.specialty_treeview.configure(yscrollcommand=scrollbar.set)
        self.specialty_treeview.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.load_specialty_list()

    def load_specialty_list(self):
        for item in self.specialty_treeview.get_children():
            self.specialty_treeview.delete(item)
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            try:
                cursor.execute("SELECT nome_especialidade FROM especialidades ORDER BY nome_especialidade")
                for row in cursor.fetchall():
                    self.specialty_treeview.insert("", "end", values=row)
            finally:
                if 'cursor' in locals() and cursor:
                    cursor.close()
                close_db_connection(conn)

    def add_new_specialty(self):
        new_specialty = self.specialty_entry.get().strip()
        if not new_specialty:
            messagebox.showwarning("Aviso", "O nome da especialidade não pode estar vazio.")
            return
        success, message = add_specialty(new_specialty)
        if success:
            messagebox.showinfo("Sucesso", message)
            self.specialty_entry.delete(0, tk.END)
            self.load_specialty_list()
        else:
            messagebox.showerror("Erro", message)

    def delete_selected_specialty(self):
        selected_item = self.specialty_treeview.selection()
        if not selected_item:
            messagebox.showwarning("Aviso", "Selecione uma especialidade para remover.")
            return
        specialty_name = self.specialty_treeview.item(selected_item, 'values')[0]
        if messagebox.askyesno("Confirmar Exclusão",
                               f"Tem certeza que deseja remover a especialidade '{specialty_name}'?\n\nIsso falhará se a especialidade estiver em uso por algum paciente."):
            success, message = delete_specialty(specialty_name)
            if success:
                messagebox.showinfo("Sucesso", message)
                self.load_specialty_list()
            else:
                messagebox.showerror("Erro", message)

    def create_bairro_tab(self, parent_frame):
        main_frame = ttk.Frame(parent_frame, padding="10", style='TFrame')
        main_frame.pack(expand=True, fill="both")
        ttk.Label(main_frame, text="Gerenciar Bairros", font=("Arial", 14, "bold"), style='TLabel').pack(pady=10)
        input_frame = ttk.Frame(main_frame, style='TFrame')
        input_frame.pack(fill="x", pady=5)
        ttk.Label(input_frame, text="Nome do Bairro:", style='TLabel').pack(side="left", padx=5)
        self.bairro_entry = ttk.Entry(input_frame)
        self.bairro_entry.pack(side="left", padx=5, expand=True, fill="x")
        action_button_frame = ttk.Frame(main_frame, style='TFrame')
        action_button_frame.pack(pady=10)
        ttk.Button(action_button_frame, text="Adicionar", command=self.add_new_bairro, style='TButton').pack(
            side="left", padx=5)
        ttk.Button(action_button_frame, text="Remover Selecionado", command=self.delete_selected_bairro,
                   style='TButton').pack(side="left", padx=5)
        columns = ("Bairro",)
        self.bairro_treeview = ttk.Treeview(main_frame, columns=columns, show="headings", style='Treeview')
        self.bairro_treeview.heading("Bairro", text="Bairro")
        self.bairro_treeview.column("Bairro", width=400, stretch=tk.YES)
        scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=self.bairro_treeview.yview)
        self.bairro_treeview.configure(yscrollcommand=scrollbar.set)
        self.bairro_treeview.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.load_bairro_list()

    def load_bairro_list(self):
        for item in self.bairro_treeview.get_children():
            self.bairro_treeview.delete(item)
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            try:
                cursor.execute("SELECT nome_bairro FROM bairros ORDER BY nome_bairro")
                for row in cursor.fetchall():
                    self.bairro_treeview.insert("", "end", values=row)
            finally:
                if 'cursor' in locals() and cursor:
                    cursor.close()
                close_db_connection(conn)

    def add_new_bairro(self):
        new_bairro = self.bairro_entry.get().strip()
        if not new_bairro:
            messagebox.showwarning("Aviso", "O nome do bairro não pode estar vazio.")
            return
        success, message = add_bairro(new_bairro)
        if success:
            messagebox.showinfo("Sucesso", message)
            self.bairro_entry.delete(0, tk.END)
            self.load_bairro_list()
        else:
            messagebox.showerror("Erro", message)

    def delete_selected_bairro(self):
        selected_item = self.bairro_treeview.selection()
        if not selected_item:
            messagebox.showwarning("Aviso", "Selecione um bairro para remover.")
            return
        bairro_name = self.bairro_treeview.item(selected_item, 'values')[0]
        if messagebox.askyesno("Confirmar Exclusão",
                               f"Tem certeza que deseja remover o bairro '{bairro_name}'?\n\nIsso falhará se o bairro estiver em uso por algum paciente."):
            success, message = delete_bairro(bairro_name)
            if success:
                messagebox.showinfo("Sucesso", message)
                self.load_bairro_list()
            else:
                messagebox.showerror("Erro", message)

    def on_close(self):
        if self.auto_backup_var.get():
            question = "Deseja realmente sair do sistema?\nUm backup automático será gerado na pasta configurada."
        else:
            question = "Deseja realmente sair do sistema?"

        if messagebox.askyesno("Sair", question):
            if self.auto_backup_var.get():
                print("Executando backup automático e limpeza antes de sair...")
                try:
                    backup_dir = self.auto_backup_path
                    os.makedirs(backup_dir, exist_ok=True)
                    backup_file = f"backup_automatico_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.sql"
                    backup_path = os.path.join(backup_dir, backup_file)
                    log_queue = queue.Queue()
                    db_manager.create_backup_interactive(backup_path, log_queue)
                    print(f"Backup automático salvo em: {backup_path}")
                    while not log_queue.empty():
                        msg_type, *data = log_queue.get_nowait()
                        if msg_type == 'log':
                            tag, message = data
                            print(f"LOG DE BACKUP [{tag.upper()}]: {message}")
                    clean_old_backups(backup_dir)
                except Exception as e:
                    messagebox.showerror("Erro no Backup",
                                         f"Ocorreu um erro durante o backup automático: {e}\nO programa será fechado mesmo assim.")

            self.root.destroy()
            sys.exit(0)


if __name__ == "__main__":
    initialize_database()

    especialidades_para_adicionar = [
        "Alergia e Imunologia", "Anestesiologia", "Angiologia", "Cancerologia (Oncologia Clínica)", "Cardiologia",
        "Cirurgia Cardiovascular", "Cirurgia da Mão", "Cirurgia de Cabeça e Pescoço", "Cirurgia do Aparelho Digestivo",
        "Cirurgia Geral", "Cirurgia Pediátrica", "Cirurgia Plástica", "Cirurgia Torácica", "Cirurgia Vascular",
        "Clínica Médica (Medicina Interna)", "Coloproctologia", "Dermatologia", "Endocrinologia e Metabologia",
        "Endoscopia", "Gastroenterologia", "Genética Médica", "Geriatria", "Ginecologia e Obstetrícia",
        "Hematologia e Hemoterapia", "Homeopatia", "Infectologia", "Mastologia", "Medicina de Família e Comunidade",
        "Medicina do Trabalho", "Medicina de Tráfego", "Medicina Esportiva",
        "Medicina Física e Reabilitação (Fisiatria)",
        "Medicina Intensiva", "Medicina Legal e Perícia Médica", "Medicina Nuclear", "Medicina Preventiva e Social",
        "Nefrologia", "Neurocirurgia", "Neurologia", "Nutrologia", "Oftalmologia", "Ortopedia e Traumatologia",
        "Otorrinolaringologia", "Patologia", "Patologia Clínica / Medicina Laboratorial", "Pediatria", "Pneumologia",
        "Psiquiatria", "Radiologia e Diagnóstico por Imagem", "Radioterapia", "Reumatologia", "Urologia", "Acupuntura",
        "Dor (Medicina da Dor)", "Medicina de Emergência"
    ]
    add_specialties_to_db(especialidades_para_adicionar)

    bairros_para_adicionar = [
        'Acácio Figueiredo', 'Alto Branco', 'Bairro das Cidades', 'Bela Vista', 'Bodocongó', 'Castelo Branco',
        'Catolé', 'Centenário', 'Cidades vizinha', 'Colinas do Sol (Malvinas)', 'Conjunto Chico Mendes (Malvinas)',
        'Conjunto Cinza (Três Irmãs)', 'Conjunto Mariz (Malvinas)', 'Conjunto Severino Cabral (Bodocongó)',
        'Cruzeiro', 'Cuités', 'Distrito Industrial', 'Distrito de Catolé', 'Distrito dos Mecânicos',
        'Glória I (Nova Brasília)', 'Glória II (Nova Brasília)', 'Galante', 'Inácio Andrade', 'Itararé',
        'Jardim América (Nova Brasília)', 'Jardim Bellagio (Três Irmãs)', 'Jardim da Vitória (Cruzeiro)',
        'Jardim Europa (Nova Brasília)', 'Jardim Menezes (Alto Branco)', 'Jardim Paulistano',
        'Jardim Vitória (Novo Horizonte)', 'Jardim Walnyza (Velame)', 'José Pinheiro',
        'Juracy Palhano (Nações)', 'Liberdade', 'Ligeiro', 'Louzeiro', 'Major Veneziano', 'Malvinas',
        'Marinho', 'Mirante', 'Monte Castelo', 'Monte Santo', 'Nações', 'Nova Brasília', 'Novo Araxá (Araxá)',
        'Novo Cruzeiro', 'Novo Horizonte', 'Olimpico', 'Padre Zé', 'Palmeira', 'Pedregal', 'Portal Campina',
        'Prata', 'Ramadinha', 'Santa Rosa', 'Santo Antônio', 'São Januário (Bodocongó)', 'São José',
        'São José da Mata', 'Serrotão', 'Tambor', 'Três Irmãs', 'Universitário', 'Velame', 'Vila Olímpia (Cuités)',
        'Zepa'
    ]
    add_bairros_to_db(bairros_para_adicionar)

    login_root = tk.Tk()
    app = LoginApp(login_root)
    login_root.mainloop()
