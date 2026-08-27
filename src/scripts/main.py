import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from Functions import *
import pprint as pp
import pandas as pd

#8950033503 #Exemplo de Serial Number
#'B20068'     #Bocaina ✅ Deu Certo
#'B20075'     #Bocaina ✅ Deu Certo
#'B20074'     #Bocaina ✅ Deu Certo
#'B20067'     #Bocaina ✅ Deu Certo
#'B20073'     #Bocaina ✅ Deu Certo
#'B20077'     #Bocaina ❌ Não Deu Certo, ❌ Não gerou dados na máquina
#'B20016'     #Urutu  ❌ Não Deu Certo, ❌ Não esta conextada por conta da rede oculta
#'8950033647' #Urutu ✅Deu Certo
#'8950033696' #Bocaina ❌ Não Deu Certo ✅ Gerou arquivo mas esta vazio


# Parameters
serial_number = '8950033647'
start_date = "2026-08-23T00:00:00.0Z"
end_date = "2026-08-27T00:00:00.0Z"

# Return a list of supported files
get_file_list = get_file_list()
pp.pprint(get_file_list)
# Trouxe Valores ✅

# Return all HPR files that meets the criteria
get_hpr_files = get_hpr_files(start_date, end_date, serial_number)
pp.pprint(get_hpr_files)

# Mostr o primeiro item da lista
hpr_file_id = get_hpr_files[21]
pp.pprint(hpr_file_id)

get_details_hpr = get_details_hpr(get_hpr_files[21])
pp.pprint(get_details_hpr)

# Exporta arquivo HPR para XML
filename = f"{get_hpr_files[21]}.xml" if not str(get_hpr_files[21]).endswith(".xml") else str(get_hpr_files[21])
with open(filename, "w", encoding="utf-8") as f:
    f.write(get_details_hpr)

# Return all MOM files that meets the criteria
get_mom_files = get_mom_files(start_date, end_date, serial_number)
# Mostra lista completa
pp.pprint(get_mom_files)
# Mostra o primeiro item da lista
pp.pprint(get_mom_files[9])
# Trouxe Valores ✅

# Return the file with the specified ID
get_details_mom = get_details_mom(get_mom_files[9])
filename = f"{get_mom_files[9]}.xml" if not str(get_mom_files[9]).endswith(".xml") else str(get_mom_files[9])
with open(filename, "w", encoding="utf-8") as f:
    f.write(get_details_mom)
# Trouxe Valores ✅

# Return all FPR files that meets the criteria
get_fpr_files = get_fpr_files(start_date, end_date, serial_number)
# Mostra lista completa
pp.pprint(get_fpr_files)
# Mostra o primeiro item da lista
pp.pprint(get_fpr_files[8])
# Trouxe Valores ✅

# Return the file with the specified ID
get_details_fpr = get_details_fpr(get_fpr_files[8])
pp.pprint(get_details_fpr)
filename = f"{get_fpr_files[8]}.xml" if not str(get_fpr_files[8]).endswith(".xml") else str(get_fpr_files[8])
with open(filename, "w", encoding="utf-8") as f:
    f.write(get_details_fpr)

# Return all machines that are configured for receiving PIN files
get_machines_communicating = get_machines_communicating()
pp.pprint(get_machines_communicating)
# Trouxe Valores ✅

# Sends the PIN file included in the payload (form-data) to all of your machines. 
send_pin_to_machine = send_pin_to_machine(BaseMachineManufacturerID=serial_number, arq="SamplePIN.pin")
pp.pprint(send_pin_to_machine.text)
# Trouxe Valores ✅

# Return all machines that are configured for receiving PIN files. Example shown for PIN file, but is the same for spi/oin/fdi and foi
get_latest_date = get_latest_date(serial_number)
pp.pprint(get_latest_date) 
# Trouxe Valores ✅

