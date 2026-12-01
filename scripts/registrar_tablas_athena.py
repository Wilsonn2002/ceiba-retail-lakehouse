"""Registra en el catalogo (Glue Data Catalog) las tablas de Bronze, Silver y Gold para consultarlas con Athena.

Alternativa a los crawlers: el DDL se genera a partir del esquema de los archivos Parquet.

  python scripts/registrar_tablas_athena.py --lake datalake --perfil ceiba
  python scripts/registrar_tablas_athena.py --lake datalake --solo gold
  python scripts/registrar_tablas_athena.py --lake datalake --solo gold --recrear

Lee el esquema de la copia local del lake (datalake/<zona>/<tabla>), que se genera con el mismo codigo, y
crea las tablas externas apuntando a S3. Es idempotente (CREATE EXTERNAL TABLE IF NOT EXISTS); --recrear
elimina la tabla antes de crearla, util cuando cambia el esquema (por ejemplo, llaves sustitutas).
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import pyarrow as pa
import pyarrow.dataset as ds

ZONAS = ("bronze", "silver", "gold")


def tipo_hive(t: pa.DataType) -> str:
    if pa.types.is_string(t) or pa.types.is_large_string(t):
        return "string"
    if pa.types.is_boolean(t):
        return "boolean"
    if pa.types.is_int8(t):
        return "tinyint"
    if pa.types.is_int16(t):
        return "smallint"
    if pa.types.is_int32(t):
        return "int"
    if pa.types.is_int64(t):
        return "bigint"
    if pa.types.is_float32(t):
        return "float"
    if pa.types.is_float64(t):
        return "double"
    if pa.types.is_decimal(t):
        return f"decimal({t.precision},{t.scale})"
    if pa.types.is_date(t):
        return "date"
    if pa.types.is_timestamp(t):
        return "timestamp"
    if pa.types.is_list(t):
        return f"array<{tipo_hive(t.value_type)}>"
    if pa.types.is_struct(t):
        return "struct<" + ",".join(f"`{f.name}`:{tipo_hive(f.type)}" for f in t) + ">"
    raise ValueError(f"Tipo sin mapeo a Hive: {t}")


def datasets(lake: Path, zona: str):
    """Devuelve (nombre_de_tabla, carpeta_relativa) de cada conjunto de una zona."""
    base = lake / zona
    vistas = set()
    for ruta in sorted(base.rglob("*.parquet")):
        carpeta = ruta.parent.relative_to(base).as_posix()
        if carpeta in vistas:
            continue
        vistas.add(carpeta)
        yield carpeta.replace("/", "_").lstrip("_"), carpeta


def athena(args: list[str], perfil: str, region: str) -> dict:
    out = subprocess.run(["aws", *args, "--profile", perfil, "--region", region, "--output", "json"],
                         capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit(out.stderr.strip())
    return json.loads(out.stdout) if out.stdout.strip() else {}


def ejecutar(sql: str, workgroup: str, perfil: str, region: str) -> None:
    qid = athena(["athena", "start-query-execution", "--work-group", workgroup, "--query-string", sql],
                 perfil, region)["QueryExecutionId"]
    while True:
        e = athena(["athena", "get-query-execution", "--query-execution-id", qid], perfil, region)["QueryExecution"]["Status"]
        if e["State"] in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        time.sleep(1)
    if e["State"] != "SUCCEEDED":
        sys.exit(f"Fallo ({e['State']}): {e.get('StateChangeReason')}\n{sql[:300]}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--lake", default="datalake")
    p.add_argument("--perfil", default="ceiba")
    p.add_argument("--region", default="us-east-2")
    p.add_argument("--cuenta", default="888513851640")
    p.add_argument("--prefijo", default="ceiba-retail")
    p.add_argument("--workgroup", default="ceiba-retail")
    p.add_argument("--solo", choices=ZONAS)
    p.add_argument("--recrear", action="store_true", help="elimina y vuelve a crear cada tabla")
    a = p.parse_args()

    identidad = athena(["sts", "get-caller-identity"], a.perfil, a.region)
    if identidad["Account"] != a.cuenta:
        sys.exit("La cuenta AWS activa no coincide con --cuenta.")
    for zona in ([a.solo] if a.solo else ZONAS):
        db = f"ceiba_{zona}"
        bucket = f"{a.prefijo}-{a.cuenta}-{zona}"
        for tabla, carpeta in datasets(Path(a.lake), zona):
            esquema = ds.dataset(str(Path(a.lake) / zona / carpeta), format="parquet").schema
            cols = ",\n  ".join(f"`{f.name}` {tipo_hive(f.type)}" for f in esquema)
            if a.recrear:
                ejecutar(f"DROP TABLE IF EXISTS `{db}`.`{tabla}`", a.workgroup, a.perfil, a.region)
            ddl = (f"CREATE EXTERNAL TABLE IF NOT EXISTS `{db}`.`{tabla}` (\n  {cols}\n)\n"
                   f"STORED AS PARQUET\nLOCATION 's3://{bucket}/{carpeta}/'\n"
                   f"TBLPROPERTIES ('parquet.compression'='SNAPPY')")
            ejecutar(ddl, a.workgroup, a.perfil, a.region)
            print(f"{db}.{tabla}  ({len(esquema)} columnas)")


if __name__ == "__main__":
    main()
