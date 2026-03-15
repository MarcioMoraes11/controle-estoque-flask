from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3

app = Flask(__name__)
app.secret_key = 'chave_secreta_super_segura_fecaf' # Necessário para a sessão do usuário funcionar

# Função para conectar ao banco de dados
def get_db_connection():
    conn = sqlite3.connect('estoque.db')
    conn.row_factory = sqlite3.Row # Permite acessar as colunas pelo nome
    return conn

# Rota 1: Tela de Login
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        login_form = request.form['login']
        senha_form = request.form['senha']

        conn = get_db_connection()
        # Busca o usuário no banco
        user = conn.execute('SELECT * FROM usuarios WHERE login = ? AND senha = ?', (login_form, senha_form)).fetchone()
        conn.close()

        if user:
            # Cria a sessão do usuário
            session['user_id'] = user['id']
            session['nome'] = user['nome']
            session['eh_admin'] = user['eh_admin']
            return redirect(url_for('dashboard'))
        else:
            flash('Login ou senha incorretos!', 'erro')

    return render_template('login.html')

# Rota 2: Dashboard (Tela Principal)
@app.route('/dashboard')
def dashboard():
    # Verifica se o usuário está logado
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    # Pega todos os produtos para mostrar na tela
    produtos = conn.execute('SELECT * FROM produtos').fetchall()
    conn.close()

    return render_template('dashboard.html', produtos=produtos, nome_usuario=session['nome'])

# Rota 3: Sair do sistema
@app.route('/logout')
def logout():
    session.clear() # Limpa a sessão
    return redirect(url_for('login'))

 # Rota 4: Tela de Cadastro de Produto
@app.route('/cadastro_produto', methods=['GET', 'POST'])
def cadastro_produto():
    # Proteção: só acessa se estiver logado
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        nome = request.form['nome']
        descricao = request.form['descricao']
        quantidade = request.form['quantidade']
        quantidade_minima = request.form['quantidade_minima']
        preco = request.form['preco']

        conn = get_db_connection()
        conn.execute('''
            INSERT INTO produtos (nome, descricao, quantidade, quantidade_minima, preco)
            VALUES (?, ?, ?, ?, ?)
        ''', (nome, descricao, quantidade, quantidade_minima, preco))
        conn.commit()
        conn.close()

        # Volta para o dashboard após cadastrar
        return redirect(url_for('dashboard'))

    return render_template('cadastro.html')

# Rota 5: Movimentação de Estoque (Entrada/Saída)
@app.route('/movimentar/<int:id>', methods=['GET', 'POST'])
def movimentar(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    # Busca o produto específico no banco para mostrar na tela
    produto = conn.execute('SELECT * FROM produtos WHERE id = ?', (id,)).fetchone()

    if request.method == 'POST':
        tipo = request.form['tipo'] # Descobre se o usuário escolheu ENTRADA ou SAIDA no formulário
        quantidade_mov = int(request.form['quantidade'])
        nova_quantidade = produto['quantidade']

        # A matemática da movimentação
        if tipo == 'ENTRADA':
            nova_quantidade += quantidade_mov
        elif tipo == 'SAIDA':
            # Validação para não deixar o estoque ficar negativo
            if quantidade_mov > nova_quantidade:
                flash('Erro: Quantidade de saída maior que o estoque atual!', 'erro')
                return redirect(url_for('movimentar', id=id))
            nova_quantidade -= quantidade_mov

        # Salva a nova quantidade no produto e guarda o histórico na tabela de movimentações
        conn.execute('UPDATE produtos SET quantidade = ? WHERE id = ?', (nova_quantidade, id))
        conn.execute('INSERT INTO movimentacoes (produto_id, tipo, quantidade) VALUES (?, ?, ?)', (id, tipo, quantidade_mov))
        conn.commit()
        conn.close()

        return redirect(url_for('dashboard'))

    conn.close()
    return render_template('movimentar.html', produto=produto)

# Rota 6: Excluir Produto
@app.route('/excluir/<int:id>')
def excluir(id):
    # Proteção: só acessa se estiver logado
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    # 1º Passo: Apaga o histórico de movimentações do produto para evitar erro no banco
    conn.execute('DELETE FROM movimentacoes WHERE produto_id = ?', (id,))
    
    # 2º Passo: Apaga o produto
    conn.execute('DELETE FROM produtos WHERE id = ?', (id,))
    
    conn.commit()
    conn.close()

    return redirect(url_for('dashboard'))

# Rota 7: Cadastro e Listagem de Usuários (Apenas Admin)
@app.route('/cadastro_usuario', methods=['GET', 'POST'])
def cadastro_usuario():
    # Proteção 1: Tem que estar logado
    if 'user_id' not in session:
        return redirect(url_for('login'))

    # Proteção 2: Tem que ser Administrador
    if not session.get('eh_admin'):
        flash('Acesso negado: Apenas administradores podem acessar esta tela.', 'erro')
        return redirect(url_for('dashboard'))

    conn = get_db_connection()

    if request.method == 'POST':
        nome = request.form['nome']
        login_novo = request.form['login']
        senha = request.form['senha']
        eh_admin = request.form.get('eh_admin', 0)

        existe = conn.execute('SELECT id FROM usuarios WHERE login = ?', (login_novo,)).fetchone()
        if existe:
            flash('Erro: Esse login já está sendo usado por outra pessoa.', 'erro')
        else:
            conn.execute('INSERT INTO usuarios (nome, login, senha, eh_admin) VALUES (?, ?, ?, ?)', 
                         (nome, login_novo, senha, eh_admin))
            conn.commit()
            flash('Novo usuário cadastrado com sucesso!', 'sucesso')
            
        return redirect(url_for('cadastro_usuario'))

    # Busca todos os usuários cadastrados para mostrar na tabela
    usuarios_cadastrados = conn.execute('SELECT * FROM usuarios').fetchall()
    conn.close()

    return render_template('usuarios.html', usuarios=usuarios_cadastrados)

# Rota 8: Excluir Usuário (Apenas Admin)
@app.route('/excluir_usuario/<int:id>')
def excluir_usuario(id):
    if 'user_id' not in session or not session.get('eh_admin'):
        return redirect(url_for('login'))

    # Proteção de Segurança: O administrador não pode apagar o próprio usuário logado
    if id == session['user_id']:
        flash('Erro: Você não pode excluir a sua própria conta de administrador!', 'erro')
        return redirect(url_for('cadastro_usuario'))

    conn = get_db_connection()
    conn.execute('DELETE FROM usuarios WHERE id = ?', (id,))
    conn.commit()
    conn.close()

    flash('Usuário excluído com sucesso!', 'sucesso')
    return redirect(url_for('cadastro_usuario'))

if __name__ == '__main__':
    app.run(debug=True)

   