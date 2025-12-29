import wmi
import socket
import subprocess
import concurrent.futures
import os
from datetime import datetime
import openpyxl
from openpyxl.styles import Font
from netaddr import IPNetwork


def ping_host(ip):
    """Testa se o host responde ao ping antes de tentar o WMI."""
    try:
        result = subprocess.run(
            ["ping", "-n", "1", "-w", "500", ip],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return result.returncode == 0
    except Exception:
        return False


def coletar_dados(ip, usuario, senha, nome_sistema):
    """Coleta informações de um host via WMI."""
    dados = {"IP": ip}

    if not ping_host(ip):
        dados["Erro"] = "Host offline ou não responde ao ping"
        return dados

    try:
        conexao = wmi.WMI(
            computer=ip,
            user=usuario,
            password=senha,
            namespace="root\\cimv2"
        )

        sistema = conexao.Win32_OperatingSystem()[0]
        computador = conexao.Win32_ComputerSystem()[0]
        bios = conexao.Win32_BIOS()[0]
        adaptadores = conexao.Win32_NetworkAdapterConfiguration(IPEnabled=True)

        macs = [a.MACAddress for a in adaptadores if a.MACAddress]
        endereco_mac = ", ".join(macs) if macs else "N/D"

        dados.update({
            "Nome do Sistema": nome_sistema or computador.Name,
            "Usuário Logado": computador.UserName or "N/D",
            "Sistema Operacional": sistema.Caption,
            "Número de Série": bios.SerialNumber.strip(),
            "Endereço MAC": endereco_mac,
        })

    except wmi.x_wmi as e:
        msg = str(e)
        if "RPC" in msg:
            dados["Erro"] = "Servidor RPC não disponível (firewall ou permissão)"
        elif "acesso" in msg.lower():
            dados["Erro"] = "Acesso negado (usuário/senha incorretos)"
        else:
            dados["Erro"] = f"Falha de WMI: {msg}"
    except socket.error:
        dados["Erro"] = "Host inacessível (erro de rede)"
    except Exception as e:
        dados["Erro"] = f"Erro inesperado: {e}"

    return dados


def coletar_inventario(faixa_ip, usuario, senha, nome_sistema=""):
    """Executa coleta paralela usando ThreadPoolExecutor."""
    hosts = [str(ip) for ip in IPNetwork(faixa_ip)]
    resultados = []

    total = len(hosts)
    print(f"🔍 Iniciando inventário de {total} hosts...")

    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
        futuros = {
            executor.submit(coletar_dados, ip, usuario, senha, nome_sistema): ip
            for ip in hosts
        }

        for i, futuro in enumerate(concurrent.futures.as_completed(futuros), 1):
            ip = futuros[futuro]
            try:
                dados = futuro.result()
                resultados.append(dados)
                print(f"✅ [{i}/{total}] {ip} coletado")
            except Exception as e:
                print(f"❌ Erro ao processar {ip}: {e}")

    print("📦 Coleta concluída!")
    return resultados


def salvar_inventario(dados):
    """Gera o arquivo Excel com o inventário."""
    if not dados:
        print("⚠️ Nenhum dado para salvar.")
        return None

    os.makedirs("inventarios", exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    nome_arquivo = f"inventario_{timestamp}.xlsx"
    caminho = os.path.join("inventarios", nome_arquivo)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Inventário"

    # Cabeçalhos dinâmicos
    cabecalhos = list(dados[0].keys())
    ws.append(cabecalhos)
    for cell in ws[1]:
        cell.font = Font(bold=True)

    for item in dados:
        ws.append([item.get(c, "") for c in cabecalhos])

    wb.save(caminho)
    print(f"💾 Arquivo salvo: {caminho}")
    return nome_arquivo


def carregar_historico():
    """Lista os inventários existentes na pasta."""
    os.makedirs("inventarios", exist_ok=True)
    arquivos = sorted(os.listdir("inventarios"), reverse=True)
    return [a for a in arquivos if a.endswith(".xlsx")]
