import os
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SRC_DIR = SCRIPT_DIR.parent
DATA_DIR = SRC_DIR / "data"
SCRIPTS_DIR = SRC_DIR / "scripts"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from Functions import (
    get_mom_files,
    get_details_mom,
    get_fpr_files,
    get_details_fpr,
    get_hpr_files,
    get_details_hpr
)

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# ==========================================
# CONFIGURAÇÃO DE PARÂMETROS E FROTA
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

DEFAULT_SERIAL = "B20075"
START_DATE = "2026-08-20T00:00:00.0Z"
END_DATE = "2026-08-27T23:59:59.0Z"
OUTPUT_BASE_DIR = str(DATA_DIR)


def save_xml(content: str, filepath: Path):
    """Grava conteúdo XML em disco garantindo UTF-8 e sobrescrita."""
    filepath.parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)


def download_data_for_serial(serial: str, start_date: str = START_DATE, end_date: str = END_DATE, output_base: str = OUTPUT_BASE_DIR, log_callback=None):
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

    target_dir = Path(output_base) / serial
    target_dir.mkdir(parents=True, exist_ok=True)

    log("=" * 60)
    log(f"[*] Processando Maquina: {serial}")
    log(f"[*] Periodo: {start_date} ate {end_date}")
    log(f"[*] Pasta de Destino: {target_dir.resolve()}")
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
                fpath = target_dir / fname
                log(f"    -> Baixando MOM ({idx+1}/{len(mom_list)}): {file_id} ...")
                xml_text = get_details_mom(file_id)
                if xml_text and xml_text.strip():
                    save_xml(xml_text, fpath)
                    mom_saved += 1
                    log(f"    [OK] Salvo em {fpath.name}")
                else:
                    log(f"    [AVISO] Retorno vazio para {file_id}")
        else:
            log("  [AVISO] Nenhum arquivo MOM encontrado no periodo.")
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
                fpath = target_dir / fname
                log(f"    -> Baixando HPR ({idx+1}/{len(hpr_list)}): {file_id} ...")
                xml_text = get_details_hpr(file_id)
                if xml_text and xml_text.strip():
                    save_xml(xml_text, fpath)
                    hpr_saved += 1
                    log(f"    [OK] Salvo em {fpath.name}")
                else:
                    log(f"    [AVISO] Retorno vazio para {file_id}")
        else:
            log("  [AVISO] Nenhum arquivo HPR encontrado no periodo.")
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
                fpath = target_dir / fname
                log(f"    -> Baixando FPR ({idx+1}/{len(fpr_list)}): {file_id} ...")
                xml_text = get_details_fpr(file_id)
                if xml_text and xml_text.strip():
                    save_xml(xml_text, fpath)
                    fpr_saved += 1
                    log(f"    [OK] Salvo em {fpath.name}")
                else:
                    log(f"    [AVISO] Retorno vazio para {file_id}")
        else:
            log("  [AVISO] Nenhum arquivo FPR encontrado no periodo.")
    except Exception as e:
        log(f"  [ERRO] Falha ao processar FPR: {e}")

    log("\n" + "=" * 60)
    log(f"[OK] Concluido para {serial}! Salvos: {mom_saved} MOM, {hpr_saved} HPR, {fpr_saved} FPR")
    log("=" * 60)

    return {"mom_count": mom_saved, "hpr_count": hpr_saved, "fpr_count": fpr_saved, "target_dir": str(target_dir)}


def download_all_fleet(serials_list=None, start_date=START_DATE, end_date=END_DATE, output_base=OUTPUT_BASE_DIR, log_callback=None):
    """Executa download em lote para todas as máquinas da frota buscando MOM, HPR e FPR."""
    serials = serials_list if serials_list else KNOWN_SERIALS
    results = {}
    for i, ser in enumerate(serials):
        if log_callback:
            log_callback(f"\n🚜 >>> Processando Frota ({i+1}/{len(serials)}): Máquina {ser} <<<")
        res = download_data_for_serial(ser, start_date, end_date, output_base, log_callback)
        results[ser] = res
    return results


if __name__ == "__main__":
    if len(sys.argv) > 1:
        arg = sys.argv[1].strip()
        if arg.lower() in ("all", "--all", "-a", "frota"):
            download_all_fleet()
        else:
            download_data_for_serial(arg)
    else:
        print("Opções:")
        print("1. Sincronizar máquina específica")
        print("2. Sincronizar toda a frota conhecida")
        choice = input("Escolha [1 ou 2, padrão: 2]: ").strip()
        if choice == "1":
            user_input = input(f"Digite o Serial da Máquina [Padrão: {DEFAULT_SERIAL}]: ").strip()
            target_serial = user_input if user_input else DEFAULT_SERIAL
            download_data_for_serial(target_serial)
        else:
            download_all_fleet()
