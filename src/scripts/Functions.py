from dotenv import load_dotenv, find_dotenv
import requests
import os
import pprint
import xml.etree.ElementTree as ET

# Carregar as variáveis de ambiente do arquivo .env (busca recursiva em diretórios pais)
load_dotenv(find_dotenv())
api_key = os.getenv("API_KEY")


# Listando os endpoints disponíveis
url_file_list = "https://maxifleet.komatsuforest.com:6001/Stanford/File/V1.0"

# Configurando headers para a requisição
headers = {"X-Api-Key": api_key}

def get_file_list():
    """
    Obtém a lista de arquivos disponíveis para download.
    Parametros: Nenhum
    """
    # Fazendo requisição GET para obter a lista de arquivos
    response = requests.get(url_file_list, headers=headers)

    # converter XML para árvore
    root = ET.fromstring(response.text)
    kind_files = {i: child.text for i, child in enumerate(root)}
    
    return kind_files

def get_hpr_files(start_date, end_date, BaseMachineManufacturerID):
    """
    Obtém a lista de arquivos HPR disponíveis para download.
    Parâmetros:
    - start_date: Data de início no formato YYYY-MM-DD (ex: 2023-06-13T00:00:00.0Z)
    - end_date: Data de término no formato YYYY-MM-DD (ex: 2023-06-14T00:00:00.0Z)
    - BaseMachineManufacturerID: ID do fabricante da máquina (ex: 9013050433)
    """
    url_hpr_list = f"https://maxifleet.komatsuforest.com:6001/Stanford/File/V1.0/HPR?BaseMachineManufacturerID={BaseMachineManufacturerID}&EndDate={end_date}&StartDate={start_date}"
    response = requests.get(url_hpr_list, headers=headers)
    if response.status_code != 200 or not response.text.strip():
        return {}
    try:
        root = ET.fromstring(response.text)
        return {i: child.text for i, child in enumerate(root)}
    except Exception:
        return {}

def get_details_hpr(file_id):
    """
    Obtém os detalhes de um arquivo HPR específico. 
    É necessário usar a função get_hpr_files para obter a lista de arquivos disponíveis e seus respectivos IDs.
    """
    url = f"https://maxifleet.komatsuforest.com:6001/Stanford/File/V1.0/HPR/{file_id}"
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        return response.text
    return ""

def get_mom_files(start_date, end_date, BaseMachineManufacturerID):
    """
    Obtém a lista de arquivos MOM disponíveis para download.
    Parâmetros:
    - start_date: Data de início no formato YYYY-MM-DD (ex: 2023-06-13T00:00:00.0Z)
    - end_date: Data de término no formato YYYY-MM-DD (ex: 2023-06-14T00:00:00.0Z)
    - BaseMachineManufacturerID: ID do fabricante da máquina (ex: 9013050433)
    """
    url_mom_list = f"https://maxifleet.komatsuforest.com:6001/Stanford/File/V1.0/MOM?BaseMachineManufacturerID={BaseMachineManufacturerID}&EndDate={end_date}&StartDate={start_date}"
    response = requests.get(url_mom_list, headers=headers)
    if response.status_code != 200 or not response.text.strip():
        return {}
    try:
        root = ET.fromstring(response.text)
        return {i: child.text for i, child in enumerate(root)}
    except Exception:
        return {}

def get_details_mom(file_id):
    """
    Obtém os detalhes de um arquivo MOM específico. 
    É necessário usar a função get_mom_files para obter a lista de arquivos disponíveis e seus respectivos IDs.
    """
    url = f"https://maxifleet.komatsuforest.com:6001/Stanford/File/V1.0/MOM/{file_id}"
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        return response.text
    return ""

def get_fpr_files(start_date, end_date, BaseMachineManufacturerID):
    """
    Obtém a lista de arquivos FPR disponíveis para download.
    Parâmetros:
    - start_date: Data de início no formato YYYY-MM-DD (ex: 2023-06-13T00:00:00.0Z)
    - end_date: Data de término no formato YYYY-MM-DD (ex: 2023-06-14T00:00:00.0Z)
    - BaseMachineManufacturerID: ID do fabricante da máquina (ex: 8550033810)
    """
    url_fpr_list = f"https://maxifleet.komatsuforest.com:6001/Stanford/File/V1.0/FPR?BaseMachineManufacturerID={BaseMachineManufacturerID}&EndDate={end_date}&StartDate={start_date}"
    response = requests.get(url_fpr_list, headers=headers)
    if response.status_code != 200 or not response.text.strip():
        return {}
    try:
        root = ET.fromstring(response.text)
        return {i: child.text for i, child in enumerate(root)}
    except Exception:
        return {}

def get_details_fpr(file_id):
    """
    Obtém os detalhes de um arquivo FPR específico. 
    É necessário usar a função get_fpr_files para obter a lista de arquivos disponíveis e seus respectivos IDs.
    """
    url = f"https://maxifleet.komatsuforest.com:6001/Stanford/File/V1.0/FPR/{file_id}"
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        return response.text
    return ""

def get_machines_communicating():

    """
    Obtém a lista de máquinas que estão se comunicando com o servidor.
    Parâmetros: Nenhum
    """

    url_machines = "https://maxifleet.komatsuforest.com:6001/Stanford/File/V1.0/PIN"

    # Fazendo requisição GET para obter a lista de máquinas comunicando
    response = requests.get(url_machines, headers=headers)

    # converter XML para árvore
    root = ET.fromstring(response.text)
    kind_files = {i: child.text for i, child in enumerate(root)}

    return kind_files

def send_pin_to_machine(BaseMachineManufacturerID, arq):

    """
    Envia um PIN para uma máquina específica.
    Parâmetros:
    - BaseMachineManufacturerID: ID da máquina para a qual o PIN será enviado (ex: 9013050433)
    - arq: Caminho para o arquivo PIN a ser enviado
    """

    url_send_pin = f"https://maxifleet.komatsuforest.com:6001/Stanford/File/V1.0/PIN/{BaseMachineManufacturerID}"

    files = {
        "file": open(arq, "rb")
    }


    # Fazendo requisição POST para enviar o PIN
    response = requests.post(url_send_pin, headers=headers, files=files)

    print(response.status_code)
    print(response.text)

    return response

def get_latest_date(ChassisNumber):
    
    """
    Obtém a data mais recente disponível para download.
    Parâmetros:
    - ChassisNumber: Número do chassi da máquina (ex: 9013050433)
    """

    url_latest_date = f"https://maxifleet.komatsuforest.com:6001/Stanford/File/V1.0/status/syncronization/{ChassisNumber}"

    # Fazendo requisição GET para obter a data mais recente
    response = requests.get(url_latest_date, headers=headers)

    # converter XML para árvore
    root = ET.fromstring(response.text)
    kind_files = {i: child.text for i, child in enumerate(root)}
    
    return kind_files


# ==========================================
# CONSTANTES DE FROTA E CONFIGURAÇÃO
# ==========================================
KNOWN_SERIALS = [
    "B20068",     # Bocaina (Harvester)
    "B20075",     # Bocaina (Harvester)
    "B20074",     # Bocaina (Harvester)
    "B20067",     # Bocaina (Harvester)
    "B20073",     # Bocaina (Harvester)
    "B20077",     # Bocaina (Harvester)
    "B20016",     # Urutu (Harvester)
    "8950033503", # Exemplo
    "8950033647", # Urutu (Forwarder)
    "8950033696", # Bocaina (Forwarder)
]

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "data"))


def save_xml(content: str, filepath):
    """Grava conteúdo XML em disco garantindo UTF-8 e criação de diretórios."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)


def download_data_for_serial(serial: str, start_date: str, end_date: str, output_base: str = DEFAULT_DATA_DIR, log_callback=None):
    """
    Baixa arquivos StanForD 2010 (MOM, HPR e FPR) para o serial informado.
    Garante busca completa de todos os tipos disponíveis na API.
    """
    def log(msg: str):
        if log_callback:
            log_callback(msg)
        else:
            print(msg)

    serial = str(serial).strip()
    if not serial:
        log("[ERRO] Serial inválido.")
        return {"mom_count": 0, "hpr_count": 0, "fpr_count": 0, "status": "invalid_serial"}

    target_dir = os.path.join(output_base, serial)
    os.makedirs(target_dir, exist_ok=True)

    log("=" * 60)
    log(f"[*] Processando Máquina: {serial}")
    log(f"[*] Período: {start_date} até {end_date}")
    log(f"[*] Pasta de Destino: {target_dir}")
    log("=" * 60)

    mom_saved = 0
    hpr_saved = 0
    fpr_saved = 0

    # 1. Download MOM (Monitoramento Operacional)
    log("\n[1/3] Buscando arquivos MOM...")
    try:
        mom_list = get_mom_files(start_date, end_date, serial)
        if isinstance(mom_list, dict) and mom_list:
            log(f"  Encontrados {len(mom_list)} arquivo(s) MOM:")
            for idx, file_id in mom_list.items():
                if not file_id:
                    continue
                fname = f"{file_id}.xml" if not str(file_id).endswith(".xml") else str(file_id)
                fpath = os.path.join(target_dir, fname)
                log(f"    -> Baixando MOM ({idx+1}/{len(mom_list)}): {file_id} ...")
                xml_text = get_details_mom(file_id)
                if xml_text and xml_text.strip():
                    save_xml(xml_text, fpath)
                    mom_saved += 1
                    log(f"    [OK] Salvo em {fname}")
        else:
            log("  [AVISO] Nenhum arquivo MOM encontrado no período.")
    except Exception as e:
        log(f"  [ERRO] Falha ao processar MOM: {e}")

    # 2. Download HPR (Produção Harvester)
    log("\n[2/3] Buscando arquivos HPR (Produção Harvester)...")
    try:
        hpr_list = get_hpr_files(start_date, end_date, serial)
        if isinstance(hpr_list, dict) and hpr_list:
            log(f"  Encontrados {len(hpr_list)} arquivo(s) HPR:")
            for idx, file_id in hpr_list.items():
                if not file_id:
                    continue
                fname = f"{file_id}.xml" if not str(file_id).endswith(".xml") else str(file_id)
                fpath = os.path.join(target_dir, fname)
                log(f"    -> Baixando HPR ({idx+1}/{len(hpr_list)}): {file_id} ...")
                xml_text = get_details_hpr(file_id)
                if xml_text and xml_text.strip():
                    save_xml(xml_text, fpath)
                    hpr_saved += 1
                    log(f"    [OK] Salvo em {fname}")
        else:
            log("  [AVISO] Nenhum arquivo HPR encontrado no período.")
    except Exception as e:
        log(f"  [ERRO] Falha ao processar HPR: {e}")

    # 3. Download FPR (Produção Forwarder)
    log("\n[3/3] Buscando arquivos FPR (Produção Forwarder)...")
    try:
        fpr_list = get_fpr_files(start_date, end_date, serial)
        if isinstance(fpr_list, dict) and fpr_list:
            log(f"  Encontrados {len(fpr_list)} arquivo(s) FPR:")
            for idx, file_id in fpr_list.items():
                if not file_id:
                    continue
                fname = f"{file_id}.xml" if not str(file_id).endswith(".xml") else str(file_id)
                fpath = os.path.join(target_dir, fname)
                log(f"    -> Baixando FPR ({idx+1}/{len(fpr_list)}): {file_id} ...")
                xml_text = get_details_fpr(file_id)
                if xml_text and xml_text.strip():
                    save_xml(xml_text, fpath)
                    fpr_saved += 1
                    log(f"    [OK] Salvo em {fname}")
        else:
            log("  [AVISO] Nenhum arquivo FPR encontrado no período.")
    except Exception as e:
        log(f"  [ERRO] Falha ao processar FPR: {e}")

    log("\n" + "=" * 60)
    log(f"[OK] Concluído para {serial}! Salvos: {mom_saved} MOM, {hpr_saved} HPR, {fpr_saved} FPR")
    log("=" * 60)

    return {"mom_count": mom_saved, "hpr_count": hpr_saved, "fpr_count": fpr_saved, "target_dir": target_dir}


def download_all_fleet(serials_list=None, start_date=None, end_date=None, output_base: str = DEFAULT_DATA_DIR, log_callback=None):
    """Executa download em lote para todas as máquinas da frota buscando MOM, HPR e FPR."""
    serials = serials_list if serials_list else KNOWN_SERIALS
    results = {}
    for i, ser in enumerate(serials):
        if log_callback:
            log_callback(f"\n🚜 >>> Processando Frota ({i+1}/{len(serials)}): Máquina {ser} <<<")
        res = download_data_for_serial(ser, start_date=start_date, end_date=end_date, output_base=output_base, log_callback=log_callback)
        results[ser] = res
    return results


if __name__ == "__main__":
    result = get_mom_files("2023-06-13T00:00:00.0Z", "2026-06-14T00:00:00.0Z", 8950033503)
    import pprint as pp
    pp.pprint(result)