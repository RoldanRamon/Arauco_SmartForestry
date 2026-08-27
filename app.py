import streamlit as st
import pandas as pd
import xml.etree.ElementTree as ET
import glob
import os
import sys
import re
from datetime import datetime, date, timedelta
import plotly.express as px

# ---------------------------------------------------------
# Path Configuration (Root Streamlit Entrypoint)
# ---------------------------------------------------------
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(ROOT_DIR, "src")
SCRIPTS_DIR = os.path.join(SRC_DIR, "scripts")
DATA_DIR = os.path.join(SRC_DIR, "data")
ASSETS_DIR = os.path.join(SRC_DIR, "assets")

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(ASSETS_DIR, exist_ok=True)

if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from Functions import (
    get_file_list,
    get_hpr_files,
    get_details_hpr,
    get_mom_files,
    get_details_mom,
    get_fpr_files,
    get_details_fpr,
    get_machines_communicating,
    get_latest_date
)

# ---------------------------------------------------------
# Page Configuration & Styling
# ---------------------------------------------------------
st.set_page_config(
    page_title="SmartForestry - Visualizador MOM / HPR / FPR",
    page_icon="🌲",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .main-header {
        font-size: 1.8rem;
        font-weight: 700;
        color: #1e3a8a;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 0.95rem;
        color: #475569;
        margin-bottom: 1.2rem;
    }
    .metric-card {
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 14px 18px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    .metric-card h4 {
        margin: 0;
        font-size: 0.8rem;
        text-transform: uppercase;
        color: #64748b;
        font-weight: 600;
    }
    .metric-card p {
        margin: 4px 0 0 0;
        font-size: 1.3rem;
        font-weight: 700;
        color: #0f172a;
    }
    .badge-mom {
        background-color: #0284c7;
        color: white;
        padding: 4px 12px;
        border-radius: 12px;
        font-size: 0.85rem;
        font-weight: 600;
    }
    .badge-hpr {
        background-color: #16a34a;
        color: white;
        padding: 4px 12px;
        border-radius: 12px;
        font-size: 0.85rem;
        font-weight: 600;
    }
    .badge-fpr {
        background-color: #d97706;
        color: white;
        padding: 4px 12px;
        border-radius: 12px;
        font-size: 0.85rem;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------
# File Metadata Extractor
# ---------------------------------------------------------
def extract_file_metadata(fpath: str):
    """Extrai tipo do arquivo e data/hora contida no nome do arquivo."""
    fname = os.path.basename(fpath)
    ftype = "OUTRO"
    fl_lower = fname.lower()
    if ".mom" in fl_lower:
        ftype = "MOM"
    elif ".hpr" in fl_lower:
        ftype = "HPR"
    elif ".fpr" in fl_lower:
        ftype = "FPR"

    # Regex para capturar YYYYMMDD_HHMMSS no nome do arquivo
    match = re.search(r'(20\d{2}[01]\d[0-3]\d)_([0-2]\d[0-5]\d[0-5]\d)', fname)
    file_dt = None
    if match:
        d_str, t_str = match.groups()
        try:
            file_dt = datetime.strptime(d_str + t_str, "%Y%m%d%H%M%S")
        except Exception:
            pass

    if file_dt is None:
        try:
            file_dt = datetime.fromtimestamp(os.path.getmtime(fpath))
        except Exception:
            file_dt = datetime.now()

    return {
        "path": fpath,
        "filename": fname,
        "type": ftype,
        "datetime": file_dt,
        "date": file_dt.date() if file_dt else None
    }


# ---------------------------------------------------------
# StanForD 2010 XML Parser
# ---------------------------------------------------------
def parse_stanford_xml(xml_content: str):
    """
    Realiza o parse estruturado de arquivos StanForD 2010 (MOM, HPR, FPR).
    Retorna dicionário contendo metadados, cabeçalho, máquina, operadores, espécies, tempos e paradas.
    """
    try:
        root = ET.fromstring(xml_content.encode("utf-8") if isinstance(xml_content, str) else xml_content)
    except Exception as e:
        return {"error": f"Erro ao decodificar XML: {str(e)}"}

    ns = ""
    if "}" in root.tag:
        ns = root.tag.split("}")[0] + "}"

    clean_tag = root.tag.replace(ns, "")
    msg_type = root.attrib.get("messageType", clean_tag.lower())

    data = {
        "root_tag": clean_tag,
        "message_type": msg_type,
        "attributes": root.attrib,
        "header": {},
        "machine": {},
        "owner": {},
        "contractor": {},
        "operators": [],
        "species": [],
        "objects": [],
        "work_times": [],
        "operator_work_times": [],
        "downtimes": [],
        "products": [],
        "stems": [],
        "deliveries": [],
        "locations": [],
        "loads": [],
        "partial_loads": [],
        "machine_downtimes": [],
        "raw_text": xml_content
    }

    # 1. Header
    for child in root:
        tag = child.tag.replace(ns, "")
        if "Header" in tag:
            for sub in child:
                data["header"][sub.tag.replace(ns, "")] = sub.text.strip() if sub.text else ""

    # 2. Machine
    machine = root.find(f"{ns}Machine")
    if machine is not None:
        for m_child in machine:
            m_tag = m_child.tag.replace(ns, "")

            # Escalares de Machine
            if len(m_child) == 0:
                data["machine"][m_tag] = m_child.text.strip() if m_child.text else ""

            # MachineOwner
            elif m_tag == "MachineOwner":
                for sub in m_child:
                    data["owner"][sub.tag.replace(ns, "")] = sub.text.strip() if sub.text else ""

            # LoggingContractor
            elif m_tag == "LoggingContractor":
                for sub in m_child:
                    data["contractor"][sub.tag.replace(ns, "")] = sub.text.strip() if sub.text else ""

            # OperatorDefinition
            elif m_tag == "OperatorDefinition":
                op = {
                    "OperatorKey": m_child.findtext(f"{ns}OperatorKey", default=""),
                    "OperatorUserID": m_child.findtext(f"{ns}OperatorUserID", default=""),
                }
                contact = m_child.find(f"{ns}ContactInformation")
                if contact is not None:
                    op["FirstName"] = contact.findtext(f"{ns}FirstName", default="")
                    op["LastName"] = contact.findtext(f"{ns}LastName", default="")
                data["operators"].append(op)

            # SpeciesGroupDefinition
            elif m_tag == "SpeciesGroupDefinition":
                sp = {
                    "SpeciesGroupKey": m_child.findtext(f"{ns}SpeciesGroupKey", default=""),
                    "SpeciesGroupName": m_child.findtext(f"{ns}SpeciesGroupName", default=""),
                    "SpeciesGroupUserID": m_child.findtext(f"{ns}SpeciesGroupUserID", default=""),
                    "DBHHeight": m_child.findtext(f"{ns}DBHHeight", default=""),
                    "ModificationDate": m_child.findtext(f"{ns}SpeciesGroupModificationDate", default=""),
                }
                grades = m_child.find(f"{ns}Grades")
                if grades is not None:
                    sp["TotalGrades"] = len(grades.findall(f"{ns}Grade"))
                else:
                    sp["TotalGrades"] = 0
                data["species"].append(sp)

            # ObjectDefinition
            elif m_tag == "ObjectDefinition":
                obj = {
                    "ObjectKey": m_child.findtext(f"{ns}ObjectKey", default=""),
                    "ObjectUserID": m_child.findtext(f"{ns}ObjectUserID", default=""),
                    "ObjectName": m_child.findtext(f"{ns}ObjectName", default=""),
                    "ForestOwner": m_child.findtext(f"{ns}ForestOwner", default=""),
                    "ContractNumber": m_child.findtext(f"{ns}ContractNumber", default=""),
                    "StartDate": m_child.findtext(f"{ns}StartDate", default=""),
                    "LoggingForm": m_child.findtext(f"{ns}LoggingForm", default=""),
                    "LoggingOrganisation": m_child.findtext(f"{ns}LoggingOrganisation", default=""),
                }
                data["objects"].append(obj)

            # DeliveryDefinition (FPR)
            elif m_tag == "DeliveryDefinition":
                estimation = m_child.find(f"{ns}DeliveryEstimation")
                est_method = estimation.findtext(f"{ns}DeliveryEstimationMethod", default="") if estimation is not None else ""
                est_unit = estimation.findtext(f"{ns}DeliveryEstimationUnit", default="") if estimation is not None else ""
                deliv = {
                    "DeliveryKey": m_child.findtext(f"{ns}DeliveryKey", default="") or m_child.attrib.get("deliveryKey", ""),
                    "DeliveryName": m_child.findtext(f"{ns}DeliveryName", default=""),
                    "DeliveryUserID": m_child.findtext(f"{ns}DeliveryUserID", default=""),
                    "Density": float(m_child.findtext(f"{ns}Density", default="0") or 0),
                    "PresentationOrder": m_child.findtext(f"{ns}DeliveryPresentationOrder", default=""),
                    "EstimationMethod": est_method,
                    "EstimationUnit": est_unit,
                }
                data["deliveries"].append(deliv)

            # LocationDefinition (FPR)
            elif m_tag == "LocationDefinition":
                coords = m_child.find(f"{ns}LocationCoordinates")
                lat, lon, alt = 0.0, 0.0, 0.0
                if coords is not None:
                    lat_elem = coords.find(f"{ns}Latitude")
                    lon_elem = coords.find(f"{ns}Longitude")
                    alt_elem = coords.find(f"{ns}Altitude")
                    if lat_elem is not None and lat_elem.text:
                        try:
                            lat = float(lat_elem.text.strip())
                            if lat_elem.attrib.get("latitudeCategory") == "South":
                                lat = -abs(lat)
                        except Exception:
                            pass
                    if lon_elem is not None and lon_elem.text:
                        try:
                            lon = float(lon_elem.text.strip())
                            if lon_elem.attrib.get("longitudeCategory") == "West":
                                lon = -abs(lon)
                        except Exception:
                            pass
                    if alt_elem is not None and alt_elem.text:
                        try:
                            alt = float(alt_elem.text.strip())
                        except Exception:
                            pass

                loc = {
                    "LocationKey": m_child.findtext(f"{ns}LocationKey", default="") or m_child.attrib.get("locationKey", ""),
                    "LocationName": m_child.findtext(f"{ns}LocationName", default=""),
                    "LocationUserID": m_child.findtext(f"{ns}LocationUserID", default=""),
                    "ObjectKey": m_child.findtext(f"{ns}ObjectKey", default=""),
                    "Latitude": lat,
                    "Longitude": lon,
                    "Altitude": alt
                }
                data["locations"].append(loc)

            # Load (FPR)
            elif m_tag == "Load":
                load_key = m_child.findtext(f"{ns}LoadKey", default="")
                op_key = m_child.findtext(f"{ns}OperatorKey", default="")
                load_num = m_child.findtext(f"{ns}LoadNumber", default="")
                unloading_time = m_child.findtext(f"{ns}UnloadingTime", default="")
                dist_last = float(m_child.findtext(f"{ns}DistanceFromLastUnloading", default="0") or 0)
                session_id = ""
                ext = m_child.find(f"{ns}Extension")
                if ext is not None:
                    session_id = ext.findtext(f"{ns}SessionId", default="")

                load_obj = {
                    "LoadKey": load_key,
                    "OperatorKey": op_key,
                    "LoadNumber": load_num,
                    "UnloadingTime": unloading_time,
                    "DistanceFromLastUnloading_m": dist_last,
                    "SessionId": session_id,
                    "PartialLoadsCount": 0,
                    "TotalVolume_m3": 0.0,
                    "TotalGreenMass_kg": 0.0,
                }

                partial_elems = m_child.findall(f"{ns}PartialLoad")
                for pl in partial_elems:
                    pl_key = pl.findtext(f"{ns}PartialLoadKey", default="")
                    deliv_key = pl.findtext(f"{ns}DeliveryKey", default="")
                    loc_key = pl.findtext(f"{ns}LocationKey", default="")
                    
                    vol_elem = pl.find(f"{ns}LoadVolume")
                    vol_val = 0.0
                    vol_cat = "Volume, m3sob"
                    if vol_elem is not None:
                        vol_cat = vol_elem.attrib.get("loadVolumeCategory", "Volume, m3sob")
                        if vol_elem.text:
                            try:
                                vol_val = float(vol_elem.text.strip())
                            except Exception:
                                pass

                    mass_elem = pl.find(f"{ns}LoadGreenMass")
                    mass_val = 0.0
                    mass_method = "Unloading"
                    if mass_elem is not None:
                        mass_method = mass_elem.attrib.get("loadGreenMassMethod", "Unloading")
                        if mass_elem.text:
                            try:
                                mass_val = float(mass_elem.text.strip())
                            except Exception:
                                pass

                    load_obj["TotalVolume_m3"] += vol_val
                    load_obj["TotalGreenMass_kg"] += mass_val
                    load_obj["PartialLoadsCount"] += 1

                    data["partial_loads"].append({
                        "LoadKey": load_key,
                        "LoadNumber": load_num,
                        "OperatorKey": op_key,
                        "UnloadingTime": unloading_time,
                        "SessionId": session_id,
                        "PartialLoadKey": pl_key,
                        "DeliveryKey": deliv_key,
                        "LocationKey": loc_key,
                        "Volume_m3": vol_val,
                        "VolumeCategory": vol_cat,
                        "GreenMass_kg": mass_val,
                        "GreenMassMethod": mass_method,
                    })

                data["loads"].append(load_obj)

            # CombinedMachineWorkTime (MOM)
            elif m_tag == "CombinedMachineWorkTime":
                wt = {
                    "OperatorKey": m_child.findtext(f"{ns}OperatorKey", default=""),
                    "ObjectKey": m_child.findtext(f"{ns}ObjectKey", default=""),
                    "SubObjectKey": m_child.findtext(f"{ns}SubObjectKey", default=""),
                    "StartTime": m_child.findtext(f"{ns}StartTime", default=""),
                    "EndTime": m_child.findtext(f"{ns}CombinedEndTime", default=""),
                    "Category": "Outro",
                    "Duration_s": 0.0,
                    "TimeType": "Outro",
                    "DowntimeType": "",
                    "StandardReason": "",
                    "ManufacturerCode": "",
                    "CodeDescription": "",
                    "SparePartIdentity": "",
                    "SparePartDescription": "",
                    "SparePartsQuantity": 0,
                    "EngineMinutes": 0.0,
                    "DownTimeId": ""
                }

                # Extension da Sessão
                ext = m_child.find(f"{ns}Extension")
                if ext is not None:
                    wt["SessionId"] = ext.findtext(f"{ns}SessionId", default="")
                    wt["BreakReason"] = ext.findtext(f"{ns}SessionBreakReason", default="")
                    wt["MachineMode"] = ext.findtext(f"{ns}MachineMode", default="")

                # Outros Dados da Máquina
                other = m_child.find(f"{ns}OtherMachineData")
                if other is not None:
                    wt["EngineTime_s"] = float(other.findtext(f"{ns}EngineTime", default="0") or 0)
                    wt["DrivenDistance_m"] = float(other.findtext(f"{ns}DrivenDistance", default="0") or 0)
                    wt["FuelConsumption_l"] = float(other.findtext(f"{ns}FuelConsumption", default="0") or 0)

                # 1. Caso RunTime (Tempo Produtivo)
                run_time = m_child.find(f"{ns}CombinedMachineRunTime")
                if run_time is not None:
                    wt["Category"] = run_time.findtext(f"{ns}MachineRunTimeCategory", default="Outro")
                    wt["Duration_s"] = float(run_time.findtext(f"{ns}TimeLength", default="0") or 0)
                    wt["TimeType"] = "Operacional (RunTime)"

                # 2. Caso DownTime (Paradas / Manutenção / Espera / Perturbações)
                down_time = m_child.find(f"{ns}CombinedMachineDownTime")
                if down_time is not None:
                    dtype = "Parada"
                    std_reason = ""
                    mfr_code = ""
                    mfr_desc = ""

                    # Disturbance
                    dist = down_time.find(f"{ns}Disturbance")
                    if dist is not None:
                        dtype = "Perturbação"
                        std_reason = dist.findtext(f"{ns}DisturbanceStandardCode", default="")
                        mfr = dist.find(f"{ns}DisturbanceManufacturerCode")
                        if mfr is not None:
                            mfr_code = mfr.findtext(f"{ns}Code", default="")
                            mfr_desc = mfr.findtext(f"{ns}CodeDescription", default="")

                    # Repair
                    repair = down_time.find(f"{ns}Repair")
                    if repair is not None:
                        dtype = "Reparação"
                        std_reason = repair.findtext(f"{ns}OtherRepairReason", default="") or repair.findtext(f"{ns}RepairStandardCode", default="")
                        mfr = repair.find(f"{ns}RepairManufacturerCode")
                        if mfr is not None:
                            mfr_code = mfr.findtext(f"{ns}Code", default="")
                            mfr_desc = mfr.findtext(f"{ns}CodeDescription", default="")

                    # Maintenance
                    maint = down_time.find(f"{ns}Maintenance")
                    if maint is not None:
                        dtype = "Manutenção"
                        std_reason = maint.findtext(f"{ns}MaintenanceStandardCode", default="")
                        mfr = maint.find(f"{ns}MaintenanceManufacturerCode")
                        if mfr is not None:
                            mfr_code = mfr.findtext(f"{ns}Code", default="")
                            mfr_desc = mfr.findtext(f"{ns}CodeDescription", default="")

                    # OtherMachineDownTimeCategory
                    other_dt = down_time.find(f"{ns}OtherMachineDownTimeCategory")
                    if other_dt is not None:
                        dtype = "Outros / Espera"
                        std_reason = other_dt.findtext(f"{ns}OtherMachineDownTimeStandardCode", default="")
                        mfr = other_dt.find(f"{ns}OtherMachineDownTimeManufacturerCode")
                        if mfr is not None:
                            mfr_code = mfr.findtext(f"{ns}Code", default="")
                            mfr_desc = mfr.findtext(f"{ns}CodeDescription", default="")

                    # SpareParts
                    sp = down_time.find(f"{ns}SpareParts")
                    sp_ident = ""
                    sp_desc = ""
                    sp_qty = 0
                    if sp is not None:
                        sp_ident = sp.findtext(f"{ns}SparePartIdentity", default="").strip()
                        sp_desc = sp.findtext(f"{ns}SparePartDescription", default="").strip()
                        sp_qty = int(float(sp.findtext(f"{ns}SparePartsNoOfItems", default="0") or 0))

                    dt_start = down_time.findtext(f"{ns}StartTime", default=wt["StartTime"])
                    dt_duration = float(down_time.findtext(f"{ns}TimeLength", default="0") or 0)

                    # DownTime Extension
                    dt_ext = down_time.find(f"{ns}Extension")
                    engine_minutes = 0.0
                    downtime_id = ""
                    if dt_ext is not None:
                        engine_minutes = float(dt_ext.findtext(f"{ns}EngineMinutes", default="0") or 0)
                        downtime_id = dt_ext.findtext(f"{ns}DownTimeId", default="")

                    category_label = f"Parada: {mfr_desc}" if mfr_desc else (f"Parada: {std_reason}" if std_reason else f"Parada: {dtype}")

                    wt["Category"] = category_label
                    wt["Duration_s"] = dt_duration
                    wt["TimeType"] = f"Parada ({dtype})"
                    wt["DowntimeType"] = dtype
                    wt["StandardReason"] = std_reason
                    wt["ManufacturerCode"] = mfr_code
                    wt["CodeDescription"] = mfr_desc
                    wt["SparePartIdentity"] = sp_ident
                    wt["SparePartDescription"] = sp_desc
                    wt["SparePartsQuantity"] = sp_qty
                    wt["EngineMinutes"] = engine_minutes
                    wt["DownTimeId"] = downtime_id

                    # Salvar registro detalhado em machine_downtimes
                    data["machine_downtimes"].append({
                        "OperatorKey": wt["OperatorKey"],
                        "ObjectKey": wt["ObjectKey"],
                        "SubObjectKey": wt["SubObjectKey"],
                        "StartTime": dt_start,
                        "EndTime": wt["EndTime"],
                        "Duration_s": dt_duration,
                        "Duration_min": dt_duration / 60.0,
                        "Duration_h": dt_duration / 3600.0,
                        "DowntimeType": dtype,
                        "StandardReason": std_reason,
                        "ManufacturerCode": mfr_code,
                        "CodeDescription": mfr_desc or std_reason or dtype,
                        "SparePartIdentity": sp_ident,
                        "SparePartDescription": sp_desc,
                        "SparePartsQuantity": sp_qty,
                        "EngineMinutes": engine_minutes,
                        "DownTimeId": downtime_id,
                        "SessionId": wt.get("SessionId", ""),
                        "BreakReason": wt.get("BreakReason", ""),
                        "MachineMode": wt.get("MachineMode", "")
                    })

                data["work_times"].append(wt)

            # OperatorWorkTime (MOM)
            elif m_tag == "OperatorWorkTime":
                owt = {
                    "OperatorKey": m_child.findtext(f"{ns}OperatorKey", default=""),
                    "ObjectKey": m_child.findtext(f"{ns}ObjectKey", default=""),
                    "StartTime": m_child.findtext(f"{ns}MonitoringStartTime", default=""),
                    "Duration_s": float(m_child.findtext(f"{ns}MonitoringTimeLength", default="0") or 0),
                    "ShiftKey": m_child.findtext(f"{ns}ShifKey", default=""),
                }
                data["operator_work_times"].append(owt)

            # FrequencyShortDownTimes (MOM)
            elif m_tag == "FrequencyShortDownTimes":
                dt = {
                    "OperatorKey": m_child.findtext(f"{ns}OperatorKey", default=""),
                    "StartTime": m_child.findtext(f"{ns}StartTime", default=""),
                    "EndTime": m_child.findtext(f"{ns}CombinedEndTime", default=""),
                    "FaixaTempo": f"{m_child.findtext(f'{ns}LowerTimeLimit', default='0')}s - {m_child.findtext(f'{ns}UpperTimeLimit', default='0')}s",
                    "LowerLimit_s": int(m_child.findtext(f"{ns}LowerTimeLimit", default="0") or 0),
                    "UpperLimit_s": int(m_child.findtext(f"{ns}UpperTimeLimit", default="0") or 0),
                    "Quantidade": int(m_child.findtext(f"{ns}NoOfShortDownTimes", default="0") or 0),
                }
                ext = m_child.find(f"{ns}Extension")
                if ext is not None:
                    dt["SessionId"] = ext.findtext(f"{ns}SessionId", default="")
                data["downtimes"].append(dt)

            # ProductDefinition (HPR)
            elif m_tag == "ProductDefinition":
                prod = {
                    "ProductKey": m_child.findtext(f"{ns}ProductKey", default=""),
                    "ProductName": m_child.findtext(f"{ns}ProductName", default=""),
                    "ProductUserID": m_child.findtext(f"{ns}ProductUserID", default=""),
                    "ProductInfo": m_child.findtext(f"{ns}ProductInfo", default=""),
                }
                data["products"].append(prod)

            # Stems / Logs (HPR)
            elif m_tag in ("Stem", "SingleTreeProcessedStem"):
                stem = {
                    "StemKey": m_child.findtext(f"{ns}StemKey", default=""),
                    "StemNumber": m_child.findtext(f"{ns}StemNumber", default=""),
                    "OperatorKey": m_child.findtext(f"{ns}OperatorKey", default=""),
                    "SpeciesGroupKey": m_child.findtext(f"{ns}SpeciesGroupKey", default=""),
                    "ObjectKey": m_child.findtext(f"{ns}ObjectKey", default=""),
                    "DBH_mm": float(m_child.findtext(f"{ns}DiameterAtBreastHeight", default="0") or 0),
                    "Volume_m3": float(m_child.findtext(f"{ns}StemVolume", default="0") or 0),
                    "Length_cm": float(m_child.findtext(f"{ns}StemLength", default="0") or 0),
                }
                data["stems"].append(stem)

    # 3. Engine Minutes / Horímetro Motor
    engine_minutes_list = []
    for em_elem in root.findall(f".//{ns}EngineMinutes"):
        if em_elem.text and em_elem.text.strip():
            try:
                val = float(em_elem.text.strip())
                engine_minutes_list.append(val)
            except Exception:
                pass

    max_engine_min = max(engine_minutes_list) if engine_minutes_list else None
    data["engine_minutes"] = max_engine_min
    data["engine_hours"] = (max_engine_min / 60.0) if max_engine_min is not None else None

    return data


# ---------------------------------------------------------
# Sidebar: Seleção de Origem e Filtros
# ---------------------------------------------------------
with st.sidebar:
    logo_file = os.path.join(ASSETS_DIR, "logo_arauco.png")
    logo_path = logo_file if os.path.exists(logo_file) else "https://imgs.search.brave.com/1Rq1CHwofyufxAWCsOl73AKbpL_88Dyzo_UpIW77rSI/rs:fit:500:0:1:0/g:ce/aHR0cHM6Ly9hcmF1/Y28uY29tL2NoaWxl/L3dwLWNvbnRlbnQv/dXBsb2Fkcy9zaXRl/cy8xNC8yMDE5LzA0/L2xvZ28tYXJhdWNv/LnBuZw"
    st.image(logo_path, width=170)
    st.title("SmartForestry")
    st.caption("StanForD 2010 XML Explorer • Arauco")

    source_type = st.radio(
        "Origem dos Dados:",
        ["🌐 API MaxiFleet (Online)", "📁 Arquivos Locais / Upload"],
        index=0
    )

    if source_type == "🌐 API MaxiFleet (Online)":
        st.subheader("Parâmetros da API")

        serial_number = st.text_input("Número de Série / Máquina", value="B20075")
        
        col_d1, col_d2 = st.columns(2)
        with col_d1:
            d_start = st.date_input("Data Início", value=date.today() - timedelta(days=5))
        with col_d2:
            d_end = st.date_input("Data Fim", value=date.today() + timedelta(days=1))

        start_date_iso = f"{d_start.strftime('%Y-%m-%d')}T00:00:00.0Z"
        end_date_iso = f"{d_end.strftime('%Y-%m-%d')}T23:59:59.0Z"

        file_type_api = st.selectbox(
            "Tipo de Arquivo",
            ["Todos os Tipos (MOM, FPR, HPR)", "MOM (Operacional)", "HPR (Produção Harvester)", "FPR (Produção Forwarder)"]
        )

        if "api_file_list" not in st.session_state:
            st.session_state.api_file_list = {}

        if st.button("🔍 Buscar Arquivos na API", use_container_width=True):
            with st.spinner("Consultando MaxiFleet API..."):
                try:
                    if "Todos os Tipos" in file_type_api:
                        moms = get_mom_files(start_date_iso, end_date_iso, serial_number)
                        fprs = get_fpr_files(start_date_iso, end_date_iso, serial_number)
                        hprs = get_hpr_files(start_date_iso, end_date_iso, serial_number)
                        combined = []
                        if isinstance(moms, dict): combined.extend(list(moms.values()))
                        if isinstance(fprs, dict): combined.extend(list(fprs.values()))
                        if isinstance(hprs, dict): combined.extend(list(hprs.values()))
                        files = {i: f for i, f in enumerate(combined)}
                    elif "MOM" in file_type_api:
                        files = get_mom_files(start_date_iso, end_date_iso, serial_number)
                    elif "HPR" in file_type_api:
                        files = get_hpr_files(start_date_iso, end_date_iso, serial_number)
                    else:
                        files = get_fpr_files(start_date_iso, end_date_iso, serial_number)
                    
                    st.session_state.api_file_list = files if isinstance(files, dict) else {}
                    st.session_state.current_api_type = file_type_api
                    if not st.session_state.api_file_list:
                        st.warning("Nenhum arquivo encontrado para os filtros.")
                    else:
                        st.success(f"{len(st.session_state.api_file_list)} arquivos encontrados!")
                except Exception as e:
                    st.error(f"Erro na requisição: {str(e)}")

        if st.session_state.get("api_file_list"):
            file_options = list(st.session_state.api_file_list.values())

            def fetch_api_content(fid):
                fl = str(fid).lower()
                if ".mom" in fl:
                    return get_details_mom(fid)
                elif ".fpr" in fl:
                    return get_details_fpr(fid)
                elif ".hpr" in fl:
                    return get_details_hpr(fid)
                else:
                    if "MOM" in st.session_state.get("current_api_type", "MOM"):
                        return get_details_mom(fid)
                    elif "HPR" in st.session_state.get("current_api_type", "HPR"):
                        return get_details_hpr(fid)
                    else:
                        return get_details_fpr(fid)

            st.caption(f"Total encontrado: **{len(file_options)}** arquivos")

            # Botão de download em lote
            if st.button(f"📥 Baixar Todos em Lote ({len(file_options)} arquivos)", type="secondary", use_container_width=True):
                target_dir = os.path.join(DATA_DIR, str(serial_number))
                os.makedirs(target_dir, exist_ok=True)
                
                progress_bar = st.progress(0)
                status_text = st.empty()
                saved_count = 0
                total_files = len(file_options)
                
                for i, fid in enumerate(file_options):
                    status_text.caption(f"Baixando ({i+1}/{total_files}): `{fid}`...")
                    try:
                        content = fetch_api_content(fid)
                        if content and content.strip():
                            fname = f"{fid}.xml" if not str(fid).endswith(".xml") else str(fid)
                            fpath = os.path.join(target_dir, fname)
                            with open(fpath, "w", encoding="utf-8") as f:
                                f.write(content)
                            saved_count += 1
                    except Exception as e:
                        pass
                    progress_bar.progress((i + 1) / total_files)
                
                status_text.empty()
                progress_bar.empty()
                st.success(f"✅ {saved_count} de {total_files} arquivos salvos em `{target_dir}`!")

            st.divider()

            selected_file_id = st.selectbox("Ou selecione um para visualizar:", file_options)
            save_local = st.checkbox("Salvar cópia local no disco ao abrir", value=True)

            if st.button("⬇️ Baixar e Carregar Detalhes", type="primary", use_container_width=True):
                with st.spinner("Baixando XML da API..."):
                    try:
                        xml_res = fetch_api_content(selected_file_id)
                        if xml_res:
                            st.session_state.loaded_xml = xml_res
                            st.session_state.loaded_filename = str(selected_file_id)

                            if save_local:
                                target_dir = os.path.join(DATA_DIR, str(serial_number))
                                os.makedirs(target_dir, exist_ok=True)
                                fname = f"{selected_file_id}.xml" if not str(selected_file_id).endswith(".xml") else str(selected_file_id)
                                full_fpath = os.path.join(target_dir, fname)
                                with open(full_fpath, "w", encoding="utf-8") as f:
                                    f.write(xml_res)
                                st.info(f"Salvo localmente em: `{full_fpath}`")
                    except Exception as e:
                        st.error(f"Erro ao baixar detalhes: {str(e)}")

    else:
        st.subheader("📁 Arquivos Locais")
        
        # 1. Verificar subpastas em data/
        dados_dir = DATA_DIR
        os.makedirs(dados_dir, exist_ok=True)
        serial_folders = [f for f in os.listdir(dados_dir) if os.path.isdir(os.path.join(dados_dir, f))]

        folder_options = ["Todos os Arquivos", "Pasta de Dados (Raiz)"] + [f"Máquina: {s}" for s in sorted(serial_folders)]
        selected_folder = st.selectbox("Filtrar por Pasta / Serial:", folder_options)

        def scan_local_files(dir_path: str, recursive: bool = False):
            valid_exts = {".xml", ".mom", ".hpr", ".fpr"}
            found = set()
            if recursive:
                for root_dir, _, files in os.walk(dir_path):
                    for f in files:
                        f_lower = f.lower()
                        ext = os.path.splitext(f_lower)[1]
                        if ext in valid_exts or any(tag in f_lower for tag in [".mom", ".hpr", ".fpr"]):
                            found.add(os.path.normpath(os.path.join(root_dir, f)))
            else:
                if os.path.exists(dir_path):
                    for f in os.listdir(dir_path):
                        full_p = os.path.join(dir_path, f)
                        if os.path.isfile(full_p):
                            f_lower = f.lower()
                            ext = os.path.splitext(f_lower)[1]
                            if ext in valid_exts or any(tag in f_lower for tag in [".mom", ".hpr", ".fpr"]):
                                found.add(os.path.normpath(full_p))
            return sorted(list(found))

        raw_files = []
        if selected_folder == "Pasta de Dados (Raiz)":
            raw_files = scan_local_files(dados_dir, recursive=False)
        elif selected_folder.startswith("Máquina: "):
            ser = selected_folder.replace("Máquina: ", "").strip()
            folder_path = os.path.join(dados_dir, ser)
            raw_files = scan_local_files(folder_path, recursive=False)
        else: # Todos os Arquivos
            raw_files = scan_local_files(dados_dir, recursive=True)

        # 2. Extrair metadados dos arquivos
        meta_list = [extract_file_metadata(f) for f in raw_files]

        # 3. Filtro por Tipo de Arquivo
        type_filter = st.selectbox(
            "Filtrar por Tipo:",
            ["Todos", "MOM (Operacional)", "HPR (Produção Harvester)", "FPR (Produção Forwarder)"]
        )

        # 4. Filtro por Período
        all_dates = [m["date"] for m in meta_list if m["date"]]
        min_date = min(all_dates) if all_dates else (date.today() - timedelta(days=30))
        max_date = max(all_dates) if all_dates else (date.today() + timedelta(days=1))

        st.caption("Filtrar por Período do Arquivo:")
        col_df1, col_df2 = st.columns(2)
        with col_df1:
            filter_start = st.date_input("De:", value=min_date, key="local_filter_start")
        with col_df2:
            filter_end = st.date_input("Até:", value=max_date, key="local_filter_end")

        # 5. Filtrar lista
        filtered_files = []
        for m in meta_list:
            # Filtro Tipo
            if "MOM" in type_filter and m["type"] != "MOM":
                continue
            if "HPR" in type_filter and m["type"] != "HPR":
                continue
            if "FPR" in type_filter and m["type"] != "FPR":
                continue
            # Filtro Data
            if m["date"] and (m["date"] < filter_start or m["date"] > filter_end):
                continue
            filtered_files.append(m)

        # Ordenar decrescente (mais recente primeiro)
        filtered_files.sort(key=lambda x: x["datetime"] or datetime.min, reverse=True)

        if not filtered_files:
            st.warning("Nenhum arquivo encontrado para os filtros selecionados.")
            selected_local = "-- Selecione --"
        else:
            options_paths = [m["path"] for m in filtered_files]

            def format_option(p):
                if p == "-- Selecione --":
                    return p
                m = next((item for item in filtered_files if item["path"] == p), None)
                if m and m["datetime"]:
                    dt_str = m["datetime"].strftime("%d/%m/%Y %H:%M:%S")
                    return f"[{m['type']}] {dt_str} - {m['filename']}"
                return os.path.basename(p)

            selected_local = st.selectbox(
                f"Selecione o arquivo ({len(filtered_files)} encontrados):",
                ["-- Selecione --"] + options_paths,
                format_func=format_option
            )

        uploaded_file = st.file_uploader("Ou faça upload de arquivo XML / MOM / HPR / FPR:", type=["xml", "mom", "hpr", "fpr"])

        if uploaded_file is not None:
            st.session_state.loaded_xml = uploaded_file.read().decode("utf-8", errors="ignore")
            st.session_state.loaded_filename = uploaded_file.name
        elif selected_local and selected_local != "-- Selecione --":
            with open(selected_local, "r", encoding="utf-8", errors="ignore") as f:
                st.session_state.loaded_xml = f.read()
                st.session_state.loaded_filename = os.path.basename(selected_local)

    # Status das Máquinas
    with st.expander("📡 Status de Conexão das Máquinas"):
        if st.button("Verificar Máquinas Ativas"):
            try:
                machines = get_machines_communicating()
                st.write(machines)
            except Exception as e:
                st.error(f"Erro: {e}")


# ---------------------------------------------------------
# Conteúdo Principal
# ---------------------------------------------------------
st.markdown('<div class="main-header">🌲 Dashboard StanForD 2010 (MOM / HPR / FPR)</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Monitoramento Operacional, Tempos de Máquina e Relatórios de Produção Harvester/Forwarder</div>', unsafe_allow_html=True)

if "loaded_xml" not in st.session_state or not st.session_state.loaded_xml:
    st.info("👈 Selecione um arquivo na barra lateral (via API ou Arquivo Local) para iniciar a visualização.")
    st.stop()

parsed = parse_stanford_xml(st.session_state.loaded_xml)

if "error" in parsed:
    st.error(parsed["error"])
    st.stop()

# ---------------------------------------------------------
# Header & Badges
# ---------------------------------------------------------
msg_type = parsed.get("message_type", "xml").lower()
badge_class = f"badge-{msg_type}" if msg_type in ("mom", "hpr", "fpr") else "badge-mom"
badge_text = f"TIPO: {msg_type.upper()}"

st.markdown(f"""
<div style="display: flex; align-items: center; gap: 12px; margin-bottom: 1rem;">
    <span class="{badge_class}">{badge_text}</span>
    <span style="font-weight: 600; font-size: 1.1rem; color: #1e293b;">Arquivo: {st.session_state.get('loaded_filename', 'Documento XML')}</span>
    <span style="color: #64748b; font-size: 0.9rem;">| Versão StanForD: {parsed.get('attributes', {}).get('version', '3.x')}</span>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# Cards de Métricas Principais (KPIs)
# ---------------------------------------------------------
machine_id = parsed["machine"].get("BaseMachineManufacturerID") or parsed["machine"].get("MachineUserID") or "N/A"
head_model = parsed["machine"].get("MachineHeadModel") or "N/A"
base_model = parsed["machine"].get("MachineBaseModel") or "N/A"
creation_date = parsed["header"].get("CreationDate", "N/A")
if len(creation_date) > 19:
    creation_date = creation_date[:19].replace("T", " ")

total_work_seconds = sum(w.get("Duration_s", 0) for w in parsed["work_times"])
total_work_hours = total_work_seconds / 3600.0

total_downtimes = sum(dt.get("Quantidade", 0) for dt in parsed["downtimes"])
species_count = len(parsed["species"])
stems_count = len(parsed["stems"])

total_loads = len(parsed["loads"])
total_forwarded_vol = sum(pl.get("Volume_m3", 0.0) for pl in parsed["partial_loads"])
total_forwarded_mass_kg = sum(pl.get("GreenMass_kg", 0.0) for pl in parsed["partial_loads"])
total_forwarded_mass_ton = total_forwarded_mass_kg / 1000.0

engine_hours = parsed.get("engine_hours")
engine_minutes = parsed.get("engine_minutes")

c1, c2, c3, c4, c5, c6 = st.columns(6)
with c1:
    st.markdown(f'<div class="metric-card"><h4>Máquina / Chassis</h4><p>{machine_id}</p></div>', unsafe_allow_html=True)
with c2:
    if msg_type == "fpr":
        st.markdown(f'<div class="metric-card"><h4>Modelo Máquina</h4><p>{base_model}</p></div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="metric-card"><h4>Cabeçote</h4><p>{head_model}</p></div>', unsafe_allow_html=True)
with c3:
    st.markdown(f'<div class="metric-card"><h4>Data do Arquivo</h4><p>{creation_date}</p></div>', unsafe_allow_html=True)
with c4:
    if engine_hours is not None:
        st.markdown(f'<div class="metric-card"><h4>Horímetro Motor</h4><p>{engine_hours:.2f} h <span style="font-size:0.8rem;color:#64748b;">({engine_minutes:.0f} min)</span></p></div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="metric-card"><h4>Horímetro Motor</h4><p>N/A</p></div>', unsafe_allow_html=True)
with c5:
    if msg_type == "mom":
        st.markdown(f'<div class="metric-card"><h4>Horas Operacionais</h4><p>{total_work_hours:.2f} h</p></div>', unsafe_allow_html=True)
    elif msg_type == "fpr":
        st.markdown(f'<div class="metric-card"><h4>Total Viagens / Cargas</h4><p>{total_loads} viagens</p></div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="metric-card"><h4>Árvores / Toras</h4><p>{stems_count}</p></div>', unsafe_allow_html=True)
with c6:
    if msg_type == "mom":
        st.markdown(f'<div class="metric-card"><h4>Total Paradas Curtas</h4><p>{total_downtimes}</p></div>', unsafe_allow_html=True)
    elif msg_type == "fpr":
        st.markdown(f'<div class="metric-card"><h4>Volume Transportado</h4><p>{total_forwarded_vol:.1f} m³ <span style="font-size:0.8rem;color:#64748b;">({total_forwarded_mass_ton:.1f} t)</span></p></div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="metric-card"><h4>Espécies Cadastradas</h4><p>{species_count}</p></div>', unsafe_allow_html=True)

st.write("")

# ---------------------------------------------------------
# Abas de Detalhamento
# ---------------------------------------------------------
tab_overview, tab_ops, tab_tables, tab_xml = st.tabs([
    "📊 Visão Geral & Máquina",
    "⏱️ Operação & Produção",
    "📋 Tabelas Detalhadas",
    "📝 XML Bruto"
])

# ---------------------------------------------------------
# TAB 1: Visão Geral & Máquina
# ---------------------------------------------------------
with tab_overview:
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("🚜 Informações da Máquina & Sistema")
        mach_df = pd.DataFrame([
            {"Propriedade": "ID Máquina (UserID)", "Valor": parsed["machine"].get("MachineUserID", "-")},
            {"Propriedade": "Chassi / Serial ID", "Valor": parsed["machine"].get("BaseMachineManufacturerID", "-")},
            {"Propriedade": "Fabricante Máquina", "Valor": parsed["machine"].get("MachineBaseManufacturer", "-")},
            {"Propriedade": "Modelo Base", "Valor": parsed["machine"].get("MachineBaseModel", "-")},
            {"Propriedade": "Fabricante Cabeçote", "Valor": parsed["machine"].get("MachineHeadManufacturer", "-")},
            {"Propriedade": "Modelo Cabeçote", "Valor": parsed["machine"].get("MachineHeadModel", "-")},
            {"Propriedade": "Horímetro Motor (Engine)", "Valor": f"{engine_hours:.2f} h ({engine_minutes:.0f} min)" if engine_hours is not None else "-"},
            {"Propriedade": "Versão do Software", "Valor": parsed["machine"].get("MachineApplicationVersion", "-")},
            {"Propriedade": "Versão Criação", "Valor": parsed["header"].get("ApplicationVersionCreated", "-")},
            {"Propriedade": "País (CountryCode)", "Valor": parsed["header"].get("CountryCode", "-")},
        ])
        st.dataframe(mach_df, use_container_width=True, hide_index=True)

    with col_right:
        st.subheader("🌲 Talhão / Objeto Florestal")
        if parsed["objects"]:
            obj_df = pd.DataFrame(parsed["objects"])
            st.dataframe(obj_df, use_container_width=True, hide_index=True)
        else:
            st.info("Nenhum objeto/talhão especificado.")

        st.subheader("👷 Operadores Cadastrados")
        if parsed["operators"]:
            op_df = pd.DataFrame(parsed["operators"])
            st.dataframe(op_df, use_container_width=True, hide_index=True)
        else:
            st.info("Nenhum operador listado.")

        if parsed["deliveries"]:
            st.subheader("🏷️ Entregas / Sortimentos Cadastrados")
            deliv_df = pd.DataFrame(parsed["deliveries"])
            st.dataframe(deliv_df, use_container_width=True, hide_index=True)

        if parsed["locations"]:
            st.subheader("📍 Locais de Descarga Cadastrados")
            loc_df = pd.DataFrame(parsed["locations"])
            st.dataframe(loc_df, use_container_width=True, hide_index=True)


# ---------------------------------------------------------
# TAB 2: Operação & Produção
# ---------------------------------------------------------
with tab_ops:
    if msg_type == "mom":
        st.subheader("⏱️ Distribuição dos Tempos Operacionais (Work Time)")
        
        if parsed["work_times"]:
            df_work = pd.DataFrame(parsed["work_times"])
            df_work["Duration_min"] = df_work["Duration_s"] / 60.0
            df_work["Duration_h"] = df_work["Duration_s"] / 3600.0

            col_w1, col_w2 = st.columns([1, 2])

            with col_w1:
                cat_summary = df_work.groupby("Category")["Duration_min"].sum().reset_index()
                fig_pie = px.pie(
                    cat_summary,
                    names="Category",
                    values="Duration_min",
                    title="Tempo por Categoria (Minutos)",
                    hole=0.4,
                    color_discrete_sequence=px.colors.qualitative.Prism
                )
                fig_pie.update_traces(textposition='inside', textinfo='percent+label')
                st.plotly_chart(fig_pie, use_container_width=True)

            with col_w2:
                fig_bar = px.bar(
                    cat_summary,
                    x="Category",
                    y="Duration_min",
                    title="Duração Total por Categoria (Minutos)",
                    text_auto=".1f",
                    labels={"Category": "Categoria Operacional", "Duration_min": "Minutos"},
                    color="Category",
                    color_discrete_sequence=px.colors.qualitative.Prism
                )
                st.plotly_chart(fig_bar, use_container_width=True)

            st.markdown("#### Detalhamento das Sessões de Trabalho (RunTime e DownTime)")
            disp_work_cols = [
                "StartTime", "EndTime", "Category", "TimeType", "Duration_min",
                "SparePartIdentity", "SparePartDescription", "SessionId", "BreakReason", "MachineMode"
            ]
            rename_work_dict = {
                "StartTime": "Início",
                "EndTime": "Fim",
                "Category": "Categoria / Descrição",
                "TimeType": "Tipo de Tempo",
                "Duration_min": "Duração (min)",
                "SparePartIdentity": "Peça de Reposição",
                "SparePartDescription": "Observação (Texto Livre)",
                "SessionId": "Sessão",
                "BreakReason": "Motivo Quebra",
                "MachineMode": "Modo Máquina"
            }
            st.dataframe(
                df_work[[c for c in disp_work_cols if c in df_work.columns]].rename(columns=rename_work_dict),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("Nenhum registro de tempo operacional no arquivo.")

        st.divider()

        st.subheader("🛑 Apontamentos de Paradas & Manutenção (DownTimes)")
        if parsed.get("machine_downtimes"):
            df_mdt = pd.DataFrame(parsed["machine_downtimes"])
            
            # Mapeamento de operadores
            op_map = {str(op["OperatorKey"]): (f"{op.get('FirstName', '')} {op.get('LastName', '')}".strip() or op.get("OperatorUserID") or f"Operador {op['OperatorKey']}") for op in parsed["operators"]}
            df_mdt["Operador"] = df_mdt["OperatorKey"].map(lambda k: op_map.get(str(k), f"Operador {k}"))

            tot_down_hours = df_mdt["Duration_h"].sum()
            tot_down_count = len(df_mdt)
            spare_parts_count = len(df_mdt[df_mdt["SparePartIdentity"] != ""])
            notes_count = len(df_mdt[df_mdt["SparePartDescription"] != ""])

            kd1, kd2, kd3, kd4 = st.columns(4)
            with kd1:
                st.metric("Total de Paradas Apontadas", f"{tot_down_count}")
            with kd2:
                st.metric("Tempo Total em Paradas", f"{tot_down_hours:.2f} h ({tot_down_hours*60:.0f} min)")
            with kd3:
                st.metric("Apontamentos com Peças", f"{spare_parts_count}")
            with kd4:
                st.metric("Apontamentos com Observações", f"{notes_count}")

            st.write("")

            col_dt1, col_dt2 = st.columns(2)
            with col_dt1:
                dt_desc_summary = df_mdt.groupby("CodeDescription")["Duration_min"].sum().reset_index()
                fig_dt_desc = px.bar(
                    dt_desc_summary,
                    x="CodeDescription",
                    y="Duration_min",
                    title="Tempo de Parada por Motivo / Descrição (Minutos)",
                    text_auto=".1f",
                    labels={"CodeDescription": "Motivo da Parada", "Duration_min": "Minutos"},
                    color="CodeDescription",
                    color_discrete_sequence=px.colors.qualitative.Bold
                )
                fig_dt_desc.update_layout(showlegend=False)
                st.plotly_chart(fig_dt_desc, use_container_width=True)

            with col_dt2:
                dt_type_summary = df_mdt.groupby("DowntimeType")["Duration_min"].sum().reset_index()
                fig_dt_type = px.pie(
                    dt_type_summary,
                    names="DowntimeType",
                    values="Duration_min",
                    title="Distribuição por Tipo de Parada",
                    hole=0.4,
                    color_discrete_sequence=px.colors.qualitative.Prism
                )
                fig_dt_type.update_traces(textposition='inside', textinfo='percent+label+value')
                st.plotly_chart(fig_dt_type, use_container_width=True)

            st.markdown("#### 📋 Detalhamento Analítico de Paradas, Peças e Observações")
            show_dt_cols = [
                "StartTime", "Operador", "DowntimeType", "ManufacturerCode", "CodeDescription",
                "SparePartIdentity", "SparePartDescription", "SparePartsQuantity",
                "Duration_min", "Duration_h", "EngineMinutes", "DownTimeId", "SessionId"
            ]
            rename_dt_dict = {
                "StartTime": "Início da Parada",
                "Operador": "Operador",
                "DowntimeType": "Tipo Parada",
                "ManufacturerCode": "Cód. Fabricante",
                "CodeDescription": "Descrição / Motivo",
                "SparePartIdentity": "Peça de Reposição (Identity)",
                "SparePartDescription": "Observação / Texto Livre (Description)",
                "SparePartsQuantity": "Qtd Peças",
                "Duration_min": "Duração (min)",
                "Duration_h": "Duração (h)",
                "EngineMinutes": "Minutos Motor",
                "DownTimeId": "ID Apontamento",
                "SessionId": "Sessão"
            }
            df_mdt_show = df_mdt[[c for c in show_dt_cols if c in df_mdt.columns]].rename(columns=rename_dt_dict)
            st.dataframe(df_mdt_show, use_container_width=True, hide_index=True)
        else:
            st.info("Nenhum apontamento detalhado de parada longa (DownTime) registrado neste arquivo MOM.")

        st.divider()

        st.subheader("🛑 Análise de Paradas Curtas (FrequencyShortDownTimes)")
        if parsed["downtimes"]:
            df_dt = pd.DataFrame(parsed["downtimes"])
            dt_grouped = df_dt.groupby("FaixaTempo")["Quantidade"].sum().reset_index()

            fig_dt = px.bar(
                dt_grouped,
                x="FaixaTempo",
                y="Quantidade",
                title="Frequência de Paradas Curtas por Faixa de Duração",
                text_auto=True,
                labels={"FaixaTempo": "Faixa de Tempo (Segundos)", "Quantidade": "Número de Paradas"},
                color="Quantidade",
                color_continuous_scale="Blues"
            )
            st.plotly_chart(fig_dt, use_container_width=True)
        else:
            st.info("Nenhuma frequência de parada curta registrada.")

    elif msg_type == "fpr":
        st.subheader("🚜 Produção Forwarder (FPR) - Transporte & Cargas")

        if parsed["partial_loads"] or parsed["loads"]:
            df_pl = pd.DataFrame(parsed["partial_loads"])
            df_ld = pd.DataFrame(parsed["loads"])

            # Mapeamento de chaves para nomes amigáveis
            op_map = {str(op["OperatorKey"]): (f"{op.get('FirstName', '')} {op.get('LastName', '')}".strip() or op.get("OperatorUserID") or f"Operador {op['OperatorKey']}") for op in parsed["operators"]}
            deliv_map = {str(d["DeliveryKey"]): d["DeliveryName"] for d in parsed["deliveries"]}
            loc_map = {str(l["LocationKey"]): l["LocationName"] for l in parsed["locations"]}

            df_pl["Operador"] = df_pl["OperatorKey"].map(lambda k: op_map.get(str(k), f"Operador {k}"))
            df_pl["Entrega / Produto"] = df_pl["DeliveryKey"].map(lambda k: deliv_map.get(str(k), f"Entrega {k}"))
            df_pl["Local de Descarga"] = df_pl["LocationKey"].map(lambda k: loc_map.get(str(k), f"Local {k}"))
            df_pl["Massa_ton"] = df_pl["GreenMass_kg"] / 1000.0

            # Sub-KPIs operacionais
            avg_vol = total_forwarded_vol / total_loads if total_loads > 0 else 0.0
            avg_mass = total_forwarded_mass_ton / total_loads if total_loads > 0 else 0.0

            k1, k2, k3, k4 = st.columns(4)
            with k1:
                st.metric("Total de Cargas (Loads)", f"{total_loads}")
            with k2:
                st.metric("Volume Total Transportado", f"{total_forwarded_vol:,.2f} m³")
            with k3:
                st.metric("Massa Total Verde", f"{total_forwarded_mass_ton:,.2f} ton")
            with k4:
                st.metric("Média por Carga", f"{avg_vol:.2f} m³ / {avg_mass:.2f} t")

            st.divider()

            col_g1, col_g2 = st.columns(2)

            with col_g1:
                deliv_summary = df_pl.groupby("Entrega / Produto").agg(
                    Volume_m3=("Volume_m3", "sum"),
                    Massa_ton=("Massa_ton", "sum"),
                    Cargas=("LoadKey", "nunique")
                ).reset_index()

                fig_deliv = px.bar(
                    deliv_summary,
                    x="Entrega / Produto",
                    y="Volume_m3",
                    title="Volume Transportado por Tipo de Entrega / Produto (m³)",
                    text_auto=".1f",
                    color="Entrega / Produto",
                    color_discrete_sequence=px.colors.qualitative.Safe
                )
                fig_deliv.update_layout(xaxis_title="Produto / Entrega", yaxis_title="Volume (m³)")
                st.plotly_chart(fig_deliv, use_container_width=True)

            with col_g2:
                op_summary = df_pl.groupby("Operador").agg(
                    Volume_m3=("Volume_m3", "sum"),
                    Cargas=("LoadKey", "nunique")
                ).reset_index()

                fig_op = px.pie(
                    op_summary,
                    names="Operador",
                    values="Volume_m3",
                    title="Distribuição de Volume por Operador",
                    hole=0.4,
                    color_discrete_sequence=px.colors.qualitative.Prism
                )
                fig_op.update_traces(textposition='inside', textinfo='percent+label+value')
                st.plotly_chart(fig_op, use_container_width=True)

            # Timeline de descarregamento
            st.markdown("#### 🕒 Linha do Tempo de Descarregamento (Viagens)")
            df_timeline = df_pl[df_pl["UnloadingTime"] != ""].copy()
            if not df_timeline.empty:
                df_timeline["Data/Hora"] = pd.to_datetime(df_timeline["UnloadingTime"])
                fig_time = px.scatter(
                    df_timeline,
                    x="Data/Hora",
                    y="Volume_m3",
                    size="Volume_m3",
                    color="Entrega / Produto",
                    hover_data=["LoadNumber", "LoadKey", "Operador", "Local de Descarga", "GreenMass_kg"],
                    title="Histórico de Descarregamento das Viagens (Horário vs Volume)",
                    labels={"Data/Hora": "Horário de Descarregamento", "Volume_m3": "Volume (m³)"}
                )
                st.plotly_chart(fig_time, use_container_width=True)

            # Tabela Analítica
            st.markdown("#### 📋 Detalhamento Analítico das Cargas e Sub-Cargas")
            table_cols = [
                "LoadNumber", "LoadKey", "UnloadingTime", "Operador",
                "Entrega / Produto", "Local de Descarga", "Volume_m3",
                "GreenMass_kg", "Massa_ton", "SessionId"
            ]
            rename_dict = {
                "LoadNumber": "Nº Carga",
                "LoadKey": "LoadKey",
                "UnloadingTime": "Data/Hora Descarga",
                "Operador": "Operador",
                "Entrega / Produto": "Produto / Entrega",
                "Local de Descarga": "Local Descarga",
                "Volume_m3": "Volume (m³)",
                "GreenMass_kg": "Massa (kg)",
                "Massa_ton": "Massa (ton)",
                "SessionId": "Sessão"
            }
            df_display = df_pl[[c for c in table_cols if c in df_pl.columns]].rename(columns=rename_dict)
            st.dataframe(df_display, use_container_width=True, hide_index=True)

        else:
            st.info("Nenhum registro de carga (Load) encontrado no arquivo FPR.")

    elif msg_type == "hpr":
        st.subheader("🪵 Produção Harvester (HPR)")

        if parsed["species"]:
            st.markdown("#### Espécies Florestais Cadastradas")
            df_sp = pd.DataFrame(parsed["species"])
            st.dataframe(df_sp, use_container_width=True, hide_index=True)

        if parsed["products"]:
            st.markdown("#### Definições de Produtos / Sortimentos")
            df_pr = pd.DataFrame(parsed["products"])
            st.dataframe(df_pr, use_container_width=True, hide_index=True)

        if parsed["stems"]:
            st.markdown("#### Resumo das Árvores / Toras Processadas")
            df_st = pd.DataFrame(parsed["stems"])
            st.dataframe(df_st, use_container_width=True, hide_index=True)
        else:
            st.info("Este arquivo HPR contém as definições de espécies, cabeçalho e configurações da máquina.")


# ---------------------------------------------------------
# TAB 3: Tabelas Detalhadas & Exportação
# ---------------------------------------------------------
with tab_tables:
    st.subheader("📥 Exportação de Tabelas em CSV")

    if parsed["loads"]:
        with st.expander("🚜 Viagens / Cargas Consolidadas (Loads)", expanded=True):
            df_ld = pd.DataFrame(parsed["loads"])
            st.dataframe(df_ld, use_container_width=True, hide_index=True)
            csv_ld = df_ld.to_csv(index=False).encode("utf-8")
            st.download_button("💾 Baixar Cargas Consolidadas (CSV)", csv_ld, "cargas_forwarder.csv", "text/csv")

    if parsed["partial_loads"]:
        with st.expander("📦 Sub-Cargas / Detalhe de Produtos (PartialLoads)", expanded=True):
            df_pld = pd.DataFrame(parsed["partial_loads"])
            st.dataframe(df_pld, use_container_width=True, hide_index=True)
            csv_pld = df_pld.to_csv(index=False).encode("utf-8")
            st.download_button("💾 Baixar Detalhe de Sub-Cargas (CSV)", csv_pld, "partial_loads_forwarder.csv", "text/csv")

    if parsed["deliveries"]:
        with st.expander("🏷️ Definições de Entregas (DeliveryDefinition)", expanded=False):
            df_deliv = pd.DataFrame(parsed["deliveries"])
            st.dataframe(df_deliv, use_container_width=True, hide_index=True)
            csv_deliv = df_deliv.to_csv(index=False).encode("utf-8")
            st.download_button("💾 Baixar Entregas (CSV)", csv_deliv, "entregas_forwarder.csv", "text/csv")

    if parsed["locations"]:
        with st.expander("📍 Locais de Descarga (LocationDefinition)", expanded=False):
            df_loc = pd.DataFrame(parsed["locations"])
            st.dataframe(df_loc, use_container_width=True, hide_index=True)
            csv_loc = df_loc.to_csv(index=False).encode("utf-8")
            st.download_button("💾 Baixar Locais (CSV)", csv_loc, "locais_forwarder.csv", "text/csv")

    if parsed["species"]:
        with st.expander("🌲 Espécies Florestais (SpeciesGroupDefinition)", expanded=False):
            df_sp = pd.DataFrame(parsed["species"])
            st.dataframe(df_sp, use_container_width=True, hide_index=True)
            csv_sp = df_sp.to_csv(index=False).encode("utf-8")
            st.download_button("💾 Baixar Espécies (CSV)", csv_sp, "especies.csv", "text/csv")

    if parsed["work_times"]:
        with st.expander("⏱️ Sessões de Trabalho (Work Times)", expanded=False):
            df_wt = pd.DataFrame(parsed["work_times"])
            st.dataframe(df_wt, use_container_width=True, hide_index=True)
            csv_wt = df_wt.to_csv(index=False).encode("utf-8")
            st.download_button("💾 Baixar Tempos de Trabalho (CSV)", csv_wt, "work_times.csv", "text/csv")

    if parsed.get("machine_downtimes"):
        with st.expander("🛑 Apontamentos de Paradas e Peças (DownTimes)", expanded=True):
            df_mdt = pd.DataFrame(parsed["machine_downtimes"])
            st.dataframe(df_mdt, use_container_width=True, hide_index=True)
            csv_mdt = df_mdt.to_csv(index=False).encode("utf-8")
            st.download_button("💾 Baixar Apontamentos de Paradas (CSV)", csv_mdt, "apontamentos_paradas.csv", "text/csv")

    if parsed["downtimes"]:
        with st.expander("🛑 Paradas Curtas (FrequencyShortDownTimes)", expanded=False):
            df_dt = pd.DataFrame(parsed["downtimes"])
            st.dataframe(df_dt, use_container_width=True, hide_index=True)
            csv_dt = df_dt.to_csv(index=False).encode("utf-8")
            st.download_button("💾 Baixar Paradas Curtas (CSV)", csv_dt, "downtimes_curtas.csv", "text/csv")

    if parsed["objects"]:
        with st.expander("📍 Objetos / Talhões (ObjectDefinition)", expanded=False):
            df_obj = pd.DataFrame(parsed["objects"])
            st.dataframe(df_obj, use_container_width=True, hide_index=True)
            csv_obj = df_obj.to_csv(index=False).encode("utf-8")
            st.download_button("💾 Baixar Objetos (CSV)", csv_obj, "objetos.csv", "text/csv")


# ---------------------------------------------------------
# TAB 4: XML Bruto
# ---------------------------------------------------------
with tab_xml:
    st.subheader("📝 Conteúdo XML Completo")
    
    col_x1, col_x2 = st.columns([1, 4])
    with col_x1:
        st.metric("Tamanho", f"{len(st.session_state.loaded_xml):,} bytes")
        st.download_button(
            label="⬇️ Baixar Arquivo XML",
            data=st.session_state.loaded_xml,
            file_name=st.session_state.get("loaded_filename", "arquivo.xml"),
            mime="application/xml",
            type="primary"
        )

    st.code(st.session_state.loaded_xml, language="xml", line_numbers=True)
