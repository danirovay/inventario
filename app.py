from flask import Flask, render_template, request, jsonify, send_from_directory, redirect, url_for
from inventario import coletar_inventario, salvar_inventario, carregar_historico
import os
from datetime import datetime

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/iniciar', methods=['POST'])
def iniciar_inventario():
    try:
        faixa_ip = request.form['computadores']
        usuario = request.form['usuario']
        senha = request.form['senha']
        nome_sistema = request.form.get('nome_sistema', '')

        print(f"🚀 Iniciando inventário: {faixa_ip} | Usuário: {usuario}")

        inventario = coletar_inventario(faixa_ip, usuario, senha, nome_sistema)

        if not inventario:
            return jsonify({"erro": "Nenhum dado coletado"}), 400

        arquivo = salvar_inventario(inventario)
        return jsonify({"mensagem": f"Inventário concluído com sucesso! Arquivo: {arquivo}"})

    except Exception as e:
        print(f"❌ Erro durante o inventário: {e}")
        return jsonify({"erro": f"Erro durante o inventário: {e}"}), 500


@app.route('/historico')
def historico():
    arquivos = carregar_historico()
    return render_template('historico.html', arquivos=arquivos)


@app.route('/baixar/<path:arquivo>')
def download(arquivo):
    pasta_inventarios = os.path.join(os.getcwd(), 'inventarios')
    return send_from_directory(pasta_inventarios, arquivo, as_attachment=True)


@app.route('/excluir/<path:arquivo>', methods=['DELETE'])
def excluir_arquivo(arquivo):
    pasta_inventarios = os.path.join(os.getcwd(), 'inventarios')
    caminho_arquivo = os.path.join(pasta_inventarios, arquivo)

    if os.path.exists(caminho_arquivo):
        os.remove(caminho_arquivo)
        return jsonify({'mensagem': 'Arquivo excluído com sucesso!'})
    else:
        return jsonify({'erro': 'Arquivo não encontrado!'}), 404


if __name__ == '__main__':
    print("🚀 Servidor iniciado em http://127.0.0.1:5000")
    app.run(debug=True)
