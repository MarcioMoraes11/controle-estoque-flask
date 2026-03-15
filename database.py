import sqlite3

# Cria e conecta ao arquivo do banco de dados
conn = sqlite3.connect('estoque.db')
cursor = conn.cursor()

# Cria a tabela de Usuários
cursor.execute('''
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT NOT NULL,
        login TEXT UNIQUE NOT NULL,
        senha TEXT NOT NULL,
        eh_admin BOOLEAN NOT NULL DEFAULT 0
    )
''')

# Cria a tabela de Produtos
cursor.execute('''
    CREATE TABLE IF NOT EXISTS produtos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT NOT NULL,
        descricao TEXT,
        quantidade INTEGER NOT NULL,
        quantidade_minima INTEGER NOT NULL,
        preco REAL
    )
''')

# Cria a tabela de Movimentações
cursor.execute('''
    CREATE TABLE IF NOT EXISTS movimentacoes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        produto_id INTEGER,
        tipo TEXT NOT NULL,
        quantidade INTEGER NOT NULL,
        data_movimentacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(produto_id) REFERENCES produtos(id)
    )
''')

# Cria o usuário Administrador padrão (Login: admin / Senha: 123)
cursor.execute("SELECT * FROM usuarios WHERE login = 'admin'")
if not cursor.fetchone():
    cursor.execute("INSERT INTO usuarios (nome, login, senha, eh_admin) VALUES (?, ?, ?, ?)", 
                   ('Administrador', 'admin', '123', 1))

conn.commit()
conn.close()
print("Banco de dados 'estoque.db' gerado com sucesso!")