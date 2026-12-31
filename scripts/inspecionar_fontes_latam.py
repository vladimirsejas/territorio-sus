"""Inspeciona estrutura e metadados dos arquivos oficiais do Equador e México."""
from __future__ import annotations
import csv, io, json, ssl, urllib.request, zipfile
from pathlib import Path
from openpyxl import load_workbook

TEMP = Path(".latam-audit")
TEMP.mkdir(exist_ok=True)
ECUADOR_APIS = ("https://datosabiertos.gob.ec/api/3/action/package_show?id=registro-estadistico-de-egresos-hospitalarios-2024", "https://www.datosabiertos.gob.ec/api/3/action/package_show?id=registro-estadistico-de-egresos-hospitalarios-2024", "https://data.amerigeoss.org/api/3/action/package_show?id=registro-estadistico-de-egresos-hospitalarios-2024")
MEXICO_DESCRIPTOR = "https://dgis.salud.gob.mx/descargas/datosabiertos/egresos/ssa_Descriptores_Bases_de_Datos_EGRESOS_2023_2025.xlsx?v=2026.06.05"
MEXICO_DATA = "https://dgis.salud.gob.mx/descargas/datosabiertos/egresos/ssa_egresos_2024.zip?v=2025.05.22"
MEXICO_CLUES = "https://gobi.salud.gob.mx/gobi/catalogos/catalogosmaestros/ESTABLECIMIENTO_SALUD_202609.xlsx?V=2026.10.27"

def baixar(url, path):
    req = urllib.request.Request(url, headers={"User-Agent":"territorio-sus/latam-source-inspection"})
    with urllib.request.urlopen(req, timeout=180) as response, Path(path).open("wb") as out:
        if response.status != 200: raise RuntimeError(f"HTTP {response.status}: {url}")
        while bloco := response.read(1024*1024): out.write(bloco)
    if Path(path).stat().st_size == 0: raise RuntimeError(f"Arquivo vazio: {url}")
    return Path(path)

def inspecionar_csv(nome, sample, obrigatorias):
    texto = None
    for encoding in ("utf-8-sig","cp1252","latin-1"):
        try: texto=sample.decode(encoding); break
        except UnicodeDecodeError: continue
    if texto is None: raise RuntimeError(f"Codificação não identificada: {nome}")
    try: delimiter=csv.Sniffer().sniff(texto[:20000],delimiters=",;\t|").delimiter
    except csv.Error as exc: raise RuntimeError(f"Separador não identificado: {nome}") from exc
    reader=csv.reader(io.StringIO(texto),delimiter=delimiter)
    header=[x.strip().lstrip("\ufeff") for x in next(reader,[])]
    missing=set(obrigatorias)-set(header)
    if missing: raise RuntimeError(f"{nome}: faltam {sorted(missing)}; cabeçalho={header!r}")
    print(f"{nome}: encoding={encoding}; delimiter={delimiter!r}; columns={len(header)}")
    print("HEADER:",repr(header))
    for _,row in zip(range(3),reader): print("SAMPLE:",repr(row[:12]))
    return encoding,delimiter,header

def inspecionar_xlsx(path,label,required):
    wb=load_workbook(path,read_only=True,data_only=True)
    print(label,"sheets",wb.sheetnames)
    found=set()
    for ws in wb.worksheets:
        for row in ws.iter_rows(min_row=1,max_row=min(ws.max_row or 0,100),values_only=True):
            values=[str(v).strip() for v in row if v is not None]
            for value in values:
                if value.upper() in {x.upper() for x in required}: found.add(value.upper())
            if values: print(label,ws.title,repr(values[:20]))
    wb.close()
    missing={x.upper() for x in required}-found
    if missing: raise RuntimeError(f"{label}: campos ausentes no arquivo oficial: {sorted(missing)}")

def equador():
    metadata = None
    erros = []
    for endpoint in ECUADOR_APIS:
        try:
            metadata = json.loads(baixar(endpoint,TEMP/"ecuador.json").read_text(encoding="utf-8"))
            if metadata.get("success"):
                print("ECUADOR METADATA ENDPOINT", endpoint)
                break
        except Exception as exc:
            erros.append(f"{endpoint}: {exc}")
    if metadata is None or not metadata.get("success"):
        raise RuntimeError("Não foi possível obter metadados do dataset INEC: " + "; ".join(erros))
    if not metadata.get("success"): raise RuntimeError("CKAN Ecuador package_show falhou.")
    package=metadata["result"]
    license_id=package.get("license_id")
    license_title=package.get("license_title")
    license_text=f"{license_id or ''} {license_title or ''}".lower()
    if not license_id or not ("cc-by" in license_text or "attribution" in license_text):
        raise RuntimeError(f"Licença de atribuição não confirmada: {license_id!r} / {license_title!r}")
    resources=package.get("resources",[])
    csv_r=next((r for r in resources if r.get("format","").upper()=="CSV" and "Egresos_Hospitalarios_2024" in r.get("name","")),None)
    dict_r=next((r for r in resources if r.get("format","").upper() in {"ODS","XLSX"} and "DD_2024" in r.get("name","")),None)
    if not csv_r or not dict_r: raise RuntimeError("CSV ou dicionário oficial 2024 ausente no CKAN.")
    path=baixar(csv_r["url"],TEMP/"ecuador_egresos_2024.csv")
    with path.open("rb") as stream: sample=stream.read(256*1024)
    encoding,delimiter,columns=inspecionar_csv(path.name,sample,{"prov_res","cant_res","prov_ubi","cant_ubi","anio_egr"})
    dictionary=baixar(dict_r["url"],TEMP/"ecuador_dictionary_2024.ods")
    with zipfile.ZipFile(dictionary) as z:
        xml=z.read("content.xml").decode("utf-8")
        for name in ("prov_res","cant_res","prov_ubi","cant_ubi","anio_egr"):
            if name not in xml: raise RuntimeError(f"Dicionário ODS sem {name}")
    print("ECUADOR LICENSE",license_id,package.get("license_title"))
    print("ECUADOR CSV URL",csv_r["url"])
    print("ECUADOR DICTIONARY URL",dict_r["url"])
    print("ECUADOR FORMAT",encoding,repr(delimiter),len(columns))

def mexico():
    descriptor=baixar(MEXICO_DESCRIPTOR,TEMP/"mexico_descriptor.xlsx")
    inspecionar_xlsx(descriptor,"DGIS_DESCRIPTOR",("CLUES","ENTIDAD","MUNIC"))
    archive=baixar(MEXICO_DATA,TEMP/"mexico_egresos_2024.zip")
    with zipfile.ZipFile(archive) as z:
        members=[x for x in z.infolist() if not x.is_dir()]
        print("DGIS ZIP MEMBERS",[(x.filename,x.file_size) for x in members])
        candidates=[x for x in members if x.filename.lower().endswith((".csv",".txt"))]
        if len(candidates)!=1: raise RuntimeError(f"Esperado um CSV/TXT no ZIP DGIS; encontrados {[x.filename for x in candidates]}")
        with z.open(candidates[0]) as f: sample=f.read(256*1024)
        encoding,delimiter,columns=inspecionar_csv(candidates[0].filename,sample,{"CLUES","ENTIDAD","MUNIC"})
    clues=baixar(MEXICO_CLUES,TEMP/"clues_202609.xlsx")
    inspecionar_xlsx(clues,"DGIS_CLUES_CATALOG",("CLUES",))
    print("MEXICO DATA URL",MEXICO_DATA)
    print("MEXICO CLUES URL",MEXICO_CLUES)
    print("MEXICO FORMAT",encoding,repr(delimiter),len(columns))

def colombia():
    endpoint = "https://www.datos.gov.co/api/views/4k9h-8qiu.json"
    metadata = json.loads(baixar(endpoint,TEMP/"colombia_rips_metadata.json").read_text(encoding="utf-8"))
    columns = metadata.get("columns", [])
    names = [column.get("fieldName") for column in columns]
    print("COLOMBIA RIPS TITLE", metadata.get("name"))
    print("COLOMBIA RIPS LICENSE", metadata.get("licenseId"), metadata.get("license"))
    print("COLOMBIA RIPS FIELDS", names)
    sample_url = "https://www.datos.gov.co/resource/4k9h-8qiu.json?$limit=1"
    sample = json.loads(baixar(sample_url,TEMP/"colombia_rips_sample.json").read_text(encoding="utf-8"))
    sample_fields = list(sample[0]) if sample else []
    print("COLOMBIA RIPS SAMPLE FIELDS", sample_fields)
    expected = {"departamento","municipio","a_o","tipoatencion","diagnostico","numeroatenciones"}
    if set(names) == expected:
        return {
            "status": "não_elegível",
            "motivo": (
                "O recurso público é agregado por departamento/município, ano, "
                "tipo de atendimento e diagnóstico; não publica separadamente "
                "município de residência e local do prestador."
            ),
            "campos": names,
            "licenca": metadata.get("licenseId"),
        }
    return {"status":"esquema_requer_revisão","campos":names,"licenca":metadata.get("licenseId")}

if __name__=="__main__":
    results={}
    for country, function in (("Equador",equador),("México",mexico),("Colômbia",colombia)):
        try:
            outcome=function()
            results[country]=outcome or {"status":"validado"}
        except Exception as exc:
            results[country]={"status":"não_validado","motivo":repr(exc)}
            print(f"::warning::{country}: fonte não validada; {exc!r}")
    report=TEMP/"inspection-report.json"
    report.write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\\n",encoding="utf-8")
    print("LATAM INSPECTION REPORT:",report)
    print("LATAM INSPECTION SUMMARY:",json.dumps(results,ensure_ascii=False))
