# Copia a backend.hcl y ajusta el bucket (no contiene secretos, solo el ID de cuenta).
# El bucket lo crea terraform/bootstrap. Ambos integrantes usan el MISMO bucket y la MISMA key.
bucket       = "ceiba-retail-tfstate-<ID_CUENTA_AWS>"
key          = "ceiba-retail/terraform.tfstate"
region       = "us-east-2"
profile      = "ceiba"
use_lockfile = true # bloqueo nativo en S3: impide que dos personas apliquen a la vez
encrypt      = true
