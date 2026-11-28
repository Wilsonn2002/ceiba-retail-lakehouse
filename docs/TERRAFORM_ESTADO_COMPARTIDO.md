# Estado compartido de Terraform

Dos personas aplican la misma infraestructura, así que el estado (`terraform.tfstate`) debe vivir en un
lugar común y con bloqueo. **Nunca** se sube a GitHub (está en `.gitignore`).

## Una sola vez (lo hace UN integrante)

```powershell
aws sts get-caller-identity --profile ceiba        # confirmar cuenta y usuario
cd terraform\bootstrap
terraform init
terraform plan                                     # debe crear solo 4 recursos de S3
terraform apply
```

Crea el bucket `ceiba-retail-tfstate-<ID_CUENTA>` con versionado, cifrado y acceso público bloqueado.
El estado del bootstrap queda en el equipo de quien lo aplicó; no hace falta compartirlo.

## Cada integrante (en su equipo)

```powershell
cd terraform
copy backend.example.hcl backend.hcl              # reemplazar <ID_CUENTA_AWS>
copy terraform.example.tfvars terraform.tfvars    # poner los dos correos de alerta
terraform init -backend-config=backend.hcl
terraform plan
```

El bloqueo (`use_lockfile = true`) impide que dos personas ejecuten `apply` a la vez: el segundo recibe
un error de bloqueo y debe esperar.

## Reglas del equipo
1. Antes de `apply`, avisar por el grupo ("aplico Terraform") y esperar confirmación.
2. Siempre `terraform plan` y revisar que no destruya nada inesperado.
3. Cambios de infraestructura entran por pull request; no se edita `main` directamente.
4. Para la evidencia final: `terraform destroy` lo ejecuta una sola persona, con captura de pantalla.
