#!/bin/sh
# Ejecuta un job de /app/glue/jobs con spark-submit. Primer argumento: bronze | silver | gold.
set -eu
JOB="$1"; shift
case "$JOB" in bronze|silver|gold) ;; *) echo "Job desconocido: $JOB" >&2; exit 2 ;; esac
# shellcheck disable=SC2086
exec /opt/spark/bin/spark-submit \
  --driver-memory "${DRIVER_MEMORY:-12g}" \
  --conf spark.sql.shuffle.partitions="${SHUFFLE_PARTITIONS:-16}" \
  $SPARK_CONF_S3A \
  "/app/glue/jobs/${JOB}.py" "$@"
