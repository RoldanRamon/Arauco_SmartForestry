# SmartForestry - MaxiFleet API & StanForD 2010 Explorer

[![Python Version](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![Streamlit App](https://img.shields.io/badge/streamlit-1.30%2B-FF4B4B.svg)](https://streamlit.io/)
[![Standard](https://img.shields.io/badge/StanForD-2010-green.svg)](https://www.skogforsk.se/stanford2010)
[![GitHub Release](https://img.shields.io/github/v/release/RoldanRamon/Arauco_SmartForestry?color=orange)](https://github.com/RoldanRamon/Arauco_SmartForestry/releases)
[![GitHub Projects](https://img.shields.io/badge/Roadmap-PROJECTS.md-purple)](PROJECTS.md)

SmartForestry is an interactive analytics dashboard and automated data integration client designed for forest harvesting and forwarding operations (Arauco / Komatsu Forest). It interfaces directly with the **Komatsu MaxiFleet REST API (v1.0)** to retrieve, parse, visualize, and export **StanForD 2010 XML** files (`.mom`, `.hpr`, `.fpr`) and manage machine instructions (`.pin`). For development roadmap, sprint milestones, and issue tracking, see [PROJECTS.md](PROJECTS.md).

---

## 🌲 Key Features

- **MaxiFleet REST API Integration**:
  - Direct connection to endpoints for MOM, HPR, FPR, and PIN files.
  - Multi-type batch search (`MOM`, `HPR`, `FPR` or `All Types`).
  - Batch downloading (`📥 Baixar Todos em Lote`) with progress indicator directly into machine data folders.
  - Machine connection status verification (`/PIN` endpoint).
- **StanForD 2010 XML Parsing & Visual Analytics**:
  - **MOM (Operational Monitoring)**:
    - Shift breakdown, operative run time vs. downtime duration.
    - Detailed downtime analysis (`CombinedMachineDownTime`) including disturbance, repair, maintenance, and waiting reasons.
    - Spare parts tracking (`SparePartIdentity`) and operator field notes (`SparePartDescription`).
    - Engine hour meter tracking (`EngineMinutes` converted to hours).
    - Frequency of short downtimes (`FrequencyShortDownTimes`).
  - **HPR (Harvester Production)**:
    - Individual stem and tree log production (`Stem`, `SingleTreeProcessedStem`).
    - Diameter at breast height (DBH), stem volume ($m^3$), log lengths.
    - Species group definitions (`SpeciesGroupDefinition`) and product definitions (`ProductDefinition`).
  - **FPR (Forwarder Production)**:
    - Load trips and transportation cycles (`Load`, `PartialLoad`).
    - Volume ($m^3$) and green mass ($t / kg$) breakdown per delivery sortment, operator, and unloading landing.
    - Delivery destinations (`DeliveryDefinition`) and unloading locations (`LocationDefinition`).
- **Interactive Multi-Tab Dashboard**:
  - **Tab 1: Overview & Machine**: Machine chassis, serial number, head model, software versions, operational objects/stands, and registered operators.
  - **Tab 2: Operation & Production**: Interactive charts (Plotly donut, pie, and bar distributions), KPI metric cards, and analytical session grids.
  - **Tab 3: Detailed Tables (CSV Export)**: Direct CSV download for loads, partial loads, downtimes, work sessions, deliveries, and forest stands.
  - **Tab 4: Raw XML**: Complete syntax-highlighted XML viewer with download capability.

---

## 📂 Project Structure

```text
Arauco_SmartForestry/
├── .env                     # MaxiFleet API credentials (API_KEY)
├── .gitattributes           # Git line-ending and binary file configurations
├── .gitignore               # Ignored files and directories (*.xml, .env, caches)
├── README.md                # Project documentation (English)
├── GEMINI.md                # Technical guide for AI assistants and developers
├── app.py                   # Main Streamlit web application (Root Entrypoint)
└── src/
    ├── assets/
    │   └── logo_arauco.png  # Arauco official corporate logo
    ├── data/
    │   ├── 8950033647/      # Forwarder XML data (.mom, .fpr)
    │   ├── B20016/          # Harvester XML data (.mom, .hpr)
    │   └── B20075/          # Harvester XML data (.mom, .hpr)
    ├── scripts/
    │   ├── Functions.py     # MaxiFleet API client wrapper & batch downloaders
    │   └── main.py          # Script for manual API testing and experiments
    └── Others/
        ├── SamplePIN.pin    # Sample Product Instruction file
        ├── StandforD_APIs.zip # API documentation & sample artifacts
        └── download_machine_data.py # Standalone batch CLI downloader
```

---

## 🚀 Getting Started

### 1. Prerequisites
- Python 3.9 or higher
- Pip package manager

### 2. Installation
Clone the repository and install required dependencies:

```bash
pip install streamlit pandas requests python-dotenv plotly
```

### 3. Environment Configuration
Create or verify the `.env` file in the root directory:

```env
API_KEY=YOUR_MAXIFLEET_API_KEY
```

---

## 💻 Usage

### Run the Interactive Dashboard
Launch the Streamlit web dashboard:

```bash
streamlit run app.py
```

### Run Batch Download CLI Script
To download files in batch across machines from the command line:

```bash
python src/Others/download_machine_data.py
```

### Test API Endpoints
To test individual endpoints and examine raw API responses:

```bash
python src/scripts/main.py
```

---

## 📊 StanForD 2010 Specification Notes

| File Type | Root Element | Primary Information |
| :--- | :--- | :--- |
| **`.mom`** | `<OperationalMonitoring>` | Operational run times, downtime classifications, spare parts, engine horimeter, operator work sessions. |
| **`.hpr`** | `<HarvestedProduction>` | Individual harvested trees, stem volume, DBH, product definitions, species classifications. |
| **`.fpr`** | `<ForwardedProduction>` | Forwarder load cycles, partial loads, delivered volumes, gross green mass, unloading landings. |
| **`.pin`** | `<ProductInstruction>` | Machine bucking matrices, length/diameter cutting instructions sent to the onboard computer. |

---

## 🔒 Security
- Never commit `.env` or sensitive API keys to version control.
- All credential loading is centralized through `python-dotenv` via `find_dotenv()`.
